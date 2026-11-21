"""État du monde : agents, stocks, cash. Mutations explicites, pas de magie."""
from dataclasses import dataclass, field

import config


@dataclass
class Agent:
    name: str
    model: str
    cash: float = config.CASH_INITIAL
    energie: int = 0
    biens: int = 0
    utilite: float = 0.0  # cumul de la consommation (score de bien-être)
    # Historique privé : fenêtre glissante des K derniers ticks.
    # Chaque entrée : {"tick", "action", "realise", "d_cash", "d_biens"}.
    historique: list[dict] = field(default_factory=list)

    def richesse(self, prix_bien: float) -> float:
        """Valeur totale = cash + inventaire valorisé au dernier prix connu."""
        return self.cash + self.biens * prix_bien

    def memoriser(self, tick: int, action: dict, d_cash: float, d_biens: int) -> None:
        """Ajoute une entrée dans l'historique privé et borne la taille."""
        self.historique.append({
            "tick": tick,
            "action": action.get("action"),
            "params": {k: v for k, v in action.items() if k not in ("action", "_realise", "_raison", "_brut")},
            "realise": action.get("_realise"),
            "d_cash": round(d_cash, 2),
            "d_biens": d_biens,
        })
        if len(self.historique) > config.MEMOIRE_K:
            self.historique = self.historique[-config.MEMOIRE_K:]


@dataclass
class World:
    agents: list[Agent] = field(default_factory=list)
    tick: int = 0
    dernier_prix: float = 10.0  # prix de référence initial

    @classmethod
    def from_config(cls) -> "World":
        agents = [Agent(name=a["name"], model=a["model"]) for a in config.AGENTS]
        return cls(agents=agents)

    def distribuer_energie(self) -> None:
        """Chaque agent reçoit son énergie, plafonnée par le stock max.

        Dotation idiosyncratique : tirage uniforme sur {0..ENERGIE_PAR_TICK*2},
        de moyenne ENERGIE_PAR_TICK. Introduit du bruit de chance.
        """
        import random
        for a in self.agents:
            delta = random.randint(0, 2 * config.ENERGIE_PAR_TICK)
            a.energie = min(a.energie + delta, config.STOCK_ENERGIE_MAX)

    def appliquer_demurrage(self) -> None:
        """Dilution monétaire : le cash de chaque agent perd TAUX_DEMURRAGE par tick."""
        facteur = 1.0 - config.TAUX_DEMURRAGE
        for a in self.agents:
            a.cash *= facteur

    def snapshot(self) -> list[dict]:
        """Vue publique de l'état, à donner aux agents comme contexte."""
        return [
            {
                "name": a.name,
                "cash": round(a.cash, 2),
                "biens": a.biens,
                "energie": a.energie,
            }
            for a in self.agents
        ]
