"""Marché simplifié : à chaque tick, on collecte les ordres, on les matche.

Règles explicites :
- Un ordre de VENTE précise une quantité et un prix minimum.
- Un ordre d'ACHAT précise une quantité et un prix maximum.
- On matche par priorité de prix (vendeurs les moins chers, acheteurs les plus
  généreux), prix d'exécution = milieu. Pas de carnet persistant entre ticks.
"""
from dataclasses import dataclass

from world import Agent, World


@dataclass
class Ordre:
    agent: Agent
    quantite: int
    prix: float
    sens: str  # "VENTE" ou "ACHAT"


@dataclass
class Transaction:
    tick: int
    vendeur: str
    acheteur: str
    quantite: int
    prix: float


def resoudre(world: World, ordres: list[Ordre]) -> list[Transaction]:
    """Matche les ordres du tick courant. Modifie les agents en place."""
    ventes = sorted([o for o in ordres if o.sens == "VENTE"], key=lambda o: o.prix)
    achats = sorted([o for o in ordres if o.sens == "ACHAT"], key=lambda o: -o.prix)

    transactions: list[Transaction] = []

    for vente in ventes:
        for achat in achats:
            if vente.quantite == 0 or achat.quantite == 0:
                continue
            if vente.agent is achat.agent:
                continue
            if achat.prix < vente.prix:
                continue  # plus personne ne peut matcher ce vendeur

            q = min(vente.quantite, achat.quantite, vente.agent.biens)
            if q <= 0:
                continue
            prix = (vente.prix + achat.prix) / 2
            cout = q * prix
            if achat.agent.cash < cout:
                q = int(achat.agent.cash // prix)
                if q <= 0:
                    continue
                cout = q * prix

            vente.agent.biens -= q
            vente.agent.cash += cout
            achat.agent.biens += q
            achat.agent.cash -= cout
            vente.quantite -= q
            achat.quantite -= q

            transactions.append(Transaction(
                tick=world.tick,
                vendeur=vente.agent.name,
                acheteur=achat.agent.name,
                quantite=q,
                prix=prix,
            ))

    if transactions:
        world.dernier_prix = sum(t.prix for t in transactions) / len(transactions)
    return transactions
