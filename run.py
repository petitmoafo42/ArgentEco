"""Boucle de simulation. Un tick = 4 phases explicites :

  1. Distribution d'énergie
  2. Chaque agent décide (LLM)
  3. Application des actions locales (produire, consommer) + collecte des ordres
  4. Résolution du marché, snapshot

Chaque phase est auditable depuis le ledger.
"""
import config
from world import World
from market import Ordre, resoudre
from agent import decider
from ledger import ouvrir, log_decision, log_transactions, log_snapshot


def appliquer_action(world: World, agent, action: dict) -> Ordre | None:
    """Exécute les effets locaux, retourne l'ordre de marché éventuel.

    Les actions impossibles (pas assez de ressources) sont enregistrées telles
    quelles dans le ledger mais ne modifient pas l'état. C'est volontaire :
    on veut voir combien d'actions LLM sont irréalisables.
    """
    a = action.get("action")
    q = int(action.get("quantite", 0) or 0)

    if a == "PRODUIRE":
        possible = min(q, agent.energie // config.ENERGIE_PAR_BIEN)
        agent.energie -= possible * config.ENERGIE_PAR_BIEN
        agent.biens += possible
        action["_realise"] = possible

    elif a == "CONSOMMER":
        possible = min(q, agent.biens)
        agent.biens -= possible
        agent.utilite += possible * config.UTILITE_PAR_BIEN
        action["_realise"] = possible

    elif a == "VENDRE":
        if q > 0 and agent.biens > 0:
            prix = float(action.get("prix", world.dernier_prix))
            return Ordre(agent=agent, quantite=min(q, agent.biens), prix=prix, sens="VENTE")

    elif a == "ACHETER":
        if q > 0 and agent.cash > 0:
            prix = float(action.get("prix_max", world.dernier_prix))
            return Ordre(agent=agent, quantite=q, prix=prix, sens="ACHAT")

    return None


def simuler(reset: bool = True) -> None:
    world = World.from_config()
    conn = ouvrir(reset=reset)

    try:
        for tick in range(1, config.N_TICKS + 1):
            world.tick = tick
            world.distribuer_energie()
            world.appliquer_demurrage()

            # Snapshot pré-action pour mesurer les deltas (alimente la mémoire).
            avant = {a.name: (a.cash, a.biens) for a in world.agents}

            ordres: list[Ordre] = []
            actions_tick: dict = {}
            for agent in world.agents:
                action = decider(world, agent)
                log_decision(conn, tick, agent.name, agent.model, action)
                actions_tick[agent.name] = action
                ordre = appliquer_action(world, agent, action)
                if ordre is not None:
                    ordres.append(ordre)

            transactions = resoudre(world, ordres)

            # Historique privé : chaque agent mémorise son action + effets réels.
            for agent in world.agents:
                d_cash = agent.cash - avant[agent.name][0]
                d_biens = agent.biens - avant[agent.name][1]
                agent.memoriser(tick, actions_tick[agent.name], d_cash, d_biens)

            log_transactions(conn, transactions)
            log_snapshot(conn, world)
            conn.commit()

            print(
                f"tick {tick:>3} | prix {world.dernier_prix:>6.2f} | "
                f"trades {len(transactions):>2} | "
                + " ".join(f"{a.name}:{a.cash:>5.0f}$/{a.biens}b/{a.energie}e/{a.utilite}" for a in world.agents)
            )
    finally:
        conn.close()


if __name__ == "__main__":
    simuler()
