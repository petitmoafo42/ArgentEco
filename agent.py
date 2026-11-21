"""Décision d'un agent : on l'interroge en JSON strict, on valide, on refuse si invalide.

Vocabulaire d'actions (fermé) :
  {"action": "PRODUIRE", "quantite": int}
  {"action": "VENDRE",   "quantite": int, "prix": float}
  {"action": "ACHETER",  "quantite": int, "prix_max": float}
  {"action": "CONSOMMER","quantite": int}
  {"action": "RIEN"}
"""
import json

import config
from world import Agent, World
from llm import creer_backend

_backend = creer_backend()

ACTIONS_VALIDES = {"PRODUIRE", "VENDRE", "ACHETER", "CONSOMMER", "RIEN"}

SYSTEM_PROMPT = """Tu es un agent économique dans une simulation. À chaque tick, tu choisis UNE action.
Objectif : maximiser ta richesse (cash + biens valorisés) et ta consommation cumulée.

Actions disponibles (réponds en JSON strict, un seul objet, sans texte autour) :
- {"action": "PRODUIRE", "quantite": N}   # transforme N énergie en N biens
- {"action": "VENDRE", "quantite": N, "prix": X}   # propose N biens à vendre au prix X l'unité
- {"action": "ACHETER", "quantite": N, "prix_max": X}   # propose d'acheter N biens au plus X l'unité
- {"action": "CONSOMMER", "quantite": N}   # consomme N de tes biens (utilité +N)
- {"action": "RIEN"}

Règles :
- Produire exige de l'énergie. L'énergie non utilisée se périme au-delà d'un seuil.
- Acheter exige du cash. Vendre exige des biens en stock.
- Attention : ton cash est **dilué** à chaque tick (démurrage). Garder du
  cash dormant te fait perdre de la valeur. Pour préserver ta richesse, soit
  tu convertis en biens (production, achat), soit tu consommes (utilité), soit
  tu vends tes biens à un prix couvrant la dilution.
- Tu reçois dans le contexte `mes_actions_passees` : tes K dernières actions
  avec ce que tu voulais faire, ce qui a été réellement réalisé, et la
  variation de ton cash et de tes biens. Utilise-le pour ajuster ta stratégie
  (prix trop élevé = pas vendu, production sans débouché, etc.).
- Pas de narration, pas de raisonnement : uniquement le JSON de l'action."""


def _contexte(world: World, moi: Agent) -> str:
    autres = [a for a in world.snapshot() if a["name"] != moi.name]
    return json.dumps({
        "tick": world.tick,
        "dernier_prix_observe": round(world.dernier_prix, 2),
        "taux_demurrage_par_tick": config.TAUX_DEMURRAGE,
        "moi": {
            "cash": round(moi.cash, 2),
            "biens": moi.biens,
            "energie": moi.energie,
            "utilite_cumulee": round(moi.utilite, 2),
        },
        "autres_agents": autres,
        "mes_actions_passees": moi.historique,
    }, ensure_ascii=False)


def _valider(brut: str) -> dict:
    """Retourne l'action parsée, ou {'action': 'RIEN'} si invalide."""
    try:
        obj = json.loads(brut)
    except Exception:
        return {"action": "RIEN", "_raison": "json_invalide", "_brut": brut}
    if not isinstance(obj, dict) or obj.get("action") not in ACTIONS_VALIDES:
        return {"action": "RIEN", "_raison": "action_inconnue", "_brut": brut}
    return obj


def decider(world: World, agent: Agent) -> dict:
    """Interroge le LLM (backend agnostique) et renvoie l'action validée."""
    brut = _backend.generer_json(
        model=agent.model,
        system=SYSTEM_PROMPT,
        user=_contexte(world, agent),
    )
    return _valider(brut)
