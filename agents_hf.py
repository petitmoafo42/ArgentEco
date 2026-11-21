"""Configurations d'agents pour backend HuggingFace (Kaggle, Colab, local).

Modèles choisis pour tenir sur T4 16 Go en bfloat16 avec `device_map="auto"`.
Pour varier les familles sans faire exploser la VRAM, on charge un modèle à la
fois (cf. `llm._BackendHF._charger`) — c'est à dire qu'une run doit idéalement
utiliser UN SEUL modèle sur toute la population, ou un petit modèle + swap.

Usage dans un notebook Kaggle :
    import os
    os.environ["EA_BACKEND"] = "hf"
    import config
    from agents_hf import AGENTS_QWEN
    config.AGENTS = AGENTS_QWEN   # avant d'importer world/agent/run

Modèles vérifiés sur T4 16 Go (bf16) :
- Qwen/Qwen2.5-7B-Instruct      (7B,  ~14 Go)
- mistralai/Mistral-7B-Instruct-v0.3  (7B,  ~14 Go, HF auth)
- meta-llama/Llama-3.1-8B-Instruct    (8B,  ~16 Go, HF auth, tight)
- microsoft/Phi-3.5-mini-instruct     (3.8B, ~8 Go, rapide)
- deepseek-ai/DeepSeek-R1-Distill-Qwen-7B  (7B, raisonnement)
"""

AGENTS_QWEN = [
    {"name": f"A{i}", "model": "Qwen/Qwen2.5-7B-Instruct"} for i in range(1, 6)
]

AGENTS_PHI = [
    {"name": f"A{i}", "model": "microsoft/Phi-3.5-mini-instruct"} for i in range(1, 6)
]

AGENTS_MISTRAL = [
    {"name": f"A{i}", "model": "mistralai/Mistral-7B-Instruct-v0.3"} for i in range(1, 6)
]

# Mélange : utile uniquement si on accepte le coût de swap entre modèles (lent).
AGENTS_MIX = [
    {"name": "A1", "model": "Qwen/Qwen2.5-7B-Instruct"},
    {"name": "A2", "model": "Qwen/Qwen2.5-7B-Instruct"},
    {"name": "A3", "model": "microsoft/Phi-3.5-mini-instruct"},
    {"name": "A4", "model": "microsoft/Phi-3.5-mini-instruct"},
    {"name": "A5", "model": "mistralai/Mistral-7B-Instruct-v0.3"},
]
