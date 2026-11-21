"""Couche d'abstraction LLM. Deux backends : Groq (API) et HuggingFace (local).

Choisi via config.BACKEND. Le reste du code ne connaît que `generer_json()`.
"""
import json
import os
from typing import Any

import config


class _BackendGroq:
    """Appels distants via l'API Groq."""

    def __init__(self):
        from groq import Groq
        self.client = Groq(api_key=config.GROQ_API_KEY)

    def generer_json(self, model: str, system: str, user: str, **kw) -> str:
        extra: dict[str, Any] = {}
        if model.startswith("openai/gpt-oss"):
            extra["reasoning_effort"] = "low"
        if model.startswith("qwen/qwen3"):
            extra["reasoning_effort"] = "none"
        resp = self.client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": user}],
            response_format={"type": "json_object"},
            temperature=kw.get("temperature", config.TEMPERATURE),
            max_tokens=kw.get("max_tokens", config.MAX_TOKENS),
            **extra,
        )
        return resp.choices[0].message.content


class _BackendHF:
    """Inférence locale via transformers. Un modèle chargé en mémoire GPU.

    Pour plusieurs modèles, on recharge (swap) — ou on tourne un modèle à la
    fois sur toute la population (recommandé pour une étude comparative).
    """

    _cache: dict[str, Any] = {}

    def _charger(self, model: str):
        if model in self._cache:
            return self._cache[model]
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        tok = AutoTokenizer.from_pretrained(model)
        mdl = AutoModelForCausalLM.from_pretrained(
            model, torch_dtype=torch.bfloat16, device_map="auto"
        )
        self._cache[model] = (tok, mdl)
        return tok, mdl

    def generer_json(self, model: str, system: str, user: str, **kw) -> str:
        import torch
        tok, mdl = self._charger(model)
        msgs = [{"role": "system", "content": system},
                {"role": "user", "content": user}]
        prompt = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
        inputs = tok(prompt, return_tensors="pt").to(mdl.device)
        out = mdl.generate(
            **inputs,
            max_new_tokens=kw.get("max_tokens", config.MAX_TOKENS),
            temperature=kw.get("temperature", config.TEMPERATURE),
            do_sample=True,
            pad_token_id=tok.eos_token_id,
        )
        gen = tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
        return _extraire_json(gen)


def _extraire_json(text: str) -> str:
    """Isole le premier objet JSON dans la réponse — garde-fou pour les
    modèles locaux qui n'ont pas de mode JSON natif."""
    debut = text.find("{")
    fin = text.rfind("}")
    if debut == -1 or fin == -1 or fin < debut:
        return text  # sera rejeté par le validateur
    return text[debut:fin + 1]


def creer_backend():
    """Factory : instancie le backend selon config.BACKEND."""
    if config.BACKEND == "groq":
        return _BackendGroq()
    if config.BACKEND == "hf":
        return _BackendHF()
    raise ValueError(f"Backend inconnu : {config.BACKEND}")
