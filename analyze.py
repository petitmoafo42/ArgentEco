"""Lit le ledger et calcule quelques métriques de base.

Usage : python analyze.py
"""
import sqlite3
from collections import defaultdict

import config


def gini(valeurs: list[float]) -> float:
    """Coefficient de Gini. 0 = égalité parfaite, 1 = inégalité maximale."""
    xs = sorted(v for v in valeurs if v >= 0)
    n = len(xs)
    if n == 0 or sum(xs) == 0:
        return 0.0
    cumul = sum((i + 1) * x for i, x in enumerate(xs))
    return (2 * cumul) / (n * sum(xs)) - (n + 1) / n


def _ecart_type(xs: list[float]) -> float:
    n = len(xs)
    if n < 2:
        return 0.0
    moy = sum(xs) / n
    return (sum((x - moy) ** 2 for x in xs) / (n - 1)) ** 0.5


def _autocorr(xs: list[float]) -> float:
    """Autocorrélation de lag 1. 0 = bruit pur, 1 = tendance parfaite."""
    n = len(xs)
    if n < 3:
        return 0.0
    moy = sum(xs) / n
    num = sum((xs[t] - moy) * (xs[t - 1] - moy) for t in range(1, n))
    den = sum((x - moy) ** 2 for x in xs)
    return num / den if den > 0 else 0.0


def main() -> None:
    conn = sqlite3.connect(config.LEDGER_FILE)

    # Richesse finale par agent (cash + biens × dernier prix connu)
    last_tick = conn.execute("SELECT MAX(tick) FROM snapshots").fetchone()[0]
    prix = conn.execute(
        "SELECT prix FROM transactions ORDER BY tick DESC LIMIT 1"
    ).fetchone()
    prix = prix[0] if prix else 10.0

    etat_final = conn.execute(
        "SELECT agent, cash, biens, utilite FROM snapshots WHERE tick = ?",
        (last_tick,),
    ).fetchall()

    print(f"\n=== Tick final : {last_tick} | prix de référence : {prix:.2f} ===\n")
    print(f"{'agent':<6} {'cash':>8} {'biens':>6} {'richesse':>10} {'utilité':>8}")
    richesses = []
    for name, cash, biens, utilite in etat_final:
        r = cash + biens * prix
        richesses.append(r)
        print(f"{name:<6} {cash:>8.2f} {biens:>6d} {r:>10.2f} {utilite:>8.2f}")

    print(f"\nGini (richesse) = {gini(richesses):.3f}")

    # --- Formation des prix sur le marché des biens ---
    print("\n=== Marché des biens — formation des prix ===")
    serie = conn.execute(
        "SELECT tick, AVG(prix), SUM(quantite), COUNT(*) "
        "FROM transactions GROUP BY tick ORDER BY tick"
    ).fetchall()
    if serie:
        print(f"{'tick':>4} {'prix_moy':>9} {'volume':>7} {'trades':>7}")
        for t, p, vol, n in serie:
            print(f"{t:>4} {p:>9.2f} {vol:>7} {n:>7}")
        prix_serie = [p for _, p, _, _ in serie]
        print(f"\n  min={min(prix_serie):.2f}  max={max(prix_serie):.2f}  "
              f"ecart-type={_ecart_type(prix_serie):.2f}  "
              f"autocorr(1)={_autocorr(prix_serie):.2f}")
    else:
        print("  Aucune transaction : marché figé.")

    # Volume échangé et concentration des transactions
    rows = conn.execute("SELECT vendeur, acheteur, quantite FROM transactions").fetchall()
    print(f"\n{len(rows)} transactions totales, volume = {sum(r[2] for r in rows)} biens")

    par_vendeur = defaultdict(int)
    for v, _, q in rows:
        par_vendeur[v] += q
    if par_vendeur:
        print("\nParts de marché (ventes) :")
        total = sum(par_vendeur.values())
        for name, q in sorted(par_vendeur.items(), key=lambda kv: -kv[1]):
            print(f"  {name}: {q}/{total} = {100*q/total:.1f}%")
        hhi = sum((q / total) ** 2 for q in par_vendeur.values())
        print(f"HHI (ventes) = {hhi:.3f}  (0 = fragmenté, 1 = monopole)")

    # Taux d'actions invalides / impossibles
    decisions = conn.execute("SELECT action_json FROM decisions").fetchall()
    rien = sum(1 for (j,) in decisions if '"RIEN"' in j)
    print(f"\nDécisions totales : {len(decisions)}  dont RIEN : {rien}")

    conn.close()


if __name__ == "__main__":
    main()
