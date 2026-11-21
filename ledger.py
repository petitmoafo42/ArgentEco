"""Ledger append-only en SQLite. Toute métrique est recalculée depuis cette table.

Trois tables, une ligne = un événement brut :
- decisions : ce que chaque agent a tenté de faire à chaque tick
- transactions : trades effectivement conclus
- snapshots : état complet des agents à la fin de chaque tick
"""
import json
import sqlite3
from pathlib import Path

import config
from market import Transaction
from world import World

SCHEMA = """
CREATE TABLE IF NOT EXISTS decisions (
    tick INTEGER, agent TEXT, model TEXT, action_json TEXT
);
CREATE TABLE IF NOT EXISTS transactions (
    tick INTEGER, vendeur TEXT, acheteur TEXT, quantite INTEGER, prix REAL
);
CREATE TABLE IF NOT EXISTS snapshots (
    tick INTEGER, agent TEXT, cash REAL, biens INTEGER, energie INTEGER, utilite REAL
);
"""


def ouvrir(path: str = config.LEDGER_FILE, reset: bool = False) -> sqlite3.Connection:
    if reset and Path(path).exists():
        Path(path).unlink()
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    return conn


def log_decision(conn, tick: int, agent_name: str, model: str, action: dict) -> None:
    conn.execute(
        "INSERT INTO decisions VALUES (?, ?, ?, ?)",
        (tick, agent_name, model, json.dumps(action, ensure_ascii=False)),
    )


def log_transactions(conn, transactions: list[Transaction]) -> None:
    conn.executemany(
        "INSERT INTO transactions VALUES (?, ?, ?, ?, ?)",
        [(t.tick, t.vendeur, t.acheteur, t.quantite, t.prix) for t in transactions],
    )


def log_snapshot(conn, world: World) -> None:
    conn.executemany(
        "INSERT INTO snapshots VALUES (?, ?, ?, ?, ?, ?)",
        [(world.tick, a.name, a.cash, a.biens, a.energie, a.utilite) for a in world.agents],
    )
