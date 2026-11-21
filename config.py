"""Paramètres de la simulation. Tout est centralisé ici pour l'auditabilité."""
import os
from dotenv import load_dotenv

load_dotenv()

# --- Backend LLM ---
# "groq" = API distante ; "hf" = modèles HuggingFace locaux (Kaggle, Colab).
BACKEND = os.getenv("EA_BACKEND", "groq")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if BACKEND == "groq" and not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY manquant dans .env")

# --- Agents ---
# Un modèle par agent. Dupliquer un modèle = plusieurs agents du même type.
# Modèles Groq valides au moment de l'écriture.
AGENTS = [
    {"name": "A1", "model": "openai/gpt-oss-120b"},
    {"name": "A2", "model": "openai/gpt-oss-120b"},
    {"name": "A3", "model": "qwen/qwen3.8-27b"},
    {"name": "A4", "model": "qwen/qwen3.8-27b"},
    {"name": "A5", "model": "openai/gpt-oss-120b"},
]

# --- Monde ---
N_TICKS = 30                 # nombre de cycles de la simulation
CASH_INITIAL = 100.0         # monnaie de départ par agent
ENERGIE_PAR_TICK = 3         # énergie reçue gratuitement par agent chaque tick
STOCK_ENERGIE_MAX = 5        # au-delà, l'énergie se périme (crée la rareté)

# --- Production ---
# Recette : 1 énergie -> 1 bien
ENERGIE_PAR_BIEN = 1

# --- Consommation ---
# Un bien consommé = 1 unité d'utilité (le "bonheur" de l'agent)
UTILITE_PAR_BIEN = 1.0

# --- Monnaie ---
# Démurrage (dilution) : cash multiplié par (1 - TAUX_DEMURRAGE) chaque tick.
# Casse la symétrie cash/biens et incite à l'échange. V0 : 3% par tick.
TAUX_DEMURRAGE = 0.03

# --- Mémoire ---
# Nombre de ticks passés que l'agent voit dans son contexte (K dans la théorie).
MEMOIRE_K = 5

# --- LLM ---
TEMPERATURE = 0.4
# Les modèles de raisonnement (gpt-oss, qwen3) consomment des tokens en interne
# avant de produire leur réponse. 2048 laisse largement la place au JSON final.
MAX_TOKENS = 2048

# --- Logs ---
LEDGER_FILE = "ledger.sqlite"
