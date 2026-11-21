# Faire tourner EA sur Kaggle (GPU gratuit)

Kaggle offre 30h de GPU T4 par semaine. C'est largement suffisant pour
exécuter la simulation avec des modèles 7B en local, ce qui donne la
reproductibilité qui manque à Groq (poids figés, pas de version serveur
opaque).

## 1. Préparer le notebook

1. Aller sur kaggle.com → *Code* → *New Notebook*
2. Dans *Settings* (panneau droit) :
   - **Accelerator** : `GPU T4 x2` (ou `GPU P100`, suffisant)
   - **Internet** : `On` (nécessite vérification compte par SMS)
   - **Persistence** : `Files only` (garde les résultats entre sessions)
3. *File* → *Upload* : charger tout le dossier `EA/` (sauf `ledger.sqlite` et `.env`)

   Ou plus simple : *Add data* → *Github* avec l'URL du repo (si tu le pousses).

## 2. Première cellule — setup

```python
# Installation (pip déjà présent sur Kaggle)
!pip install -q transformers accelerate bitsandbytes

# Pour les modèles Llama/Mistral (optionnel, nécessite token HF)
# from kaggle_secrets import UserSecretsClient
# import os
# os.environ["HF_TOKEN"] = UserSecretsClient().get_secret("HF_TOKEN")

import os, sys
sys.path.insert(0, "/kaggle/input/ea-code")  # chemin où tu as uploadé le dossier
os.environ["EA_BACKEND"] = "hf"
```

## 3. Deuxième cellule — override de la config

On force le backend HF et on choisit la cohorte d'agents :

```python
import config
from agents_hf import AGENTS_QWEN   # ou AGENTS_PHI, AGENTS_MISTRAL
config.AGENTS = AGENTS_QWEN
config.N_TICKS = 50
config.LEDGER_FILE = "/kaggle/working/ledger.sqlite"
```

## 4. Troisième cellule — exécuter

```python
from run import simuler
simuler(reset=True)
```

Première exécution : téléchargement du modèle (5–10 min).
Runs suivantes dans la même session : instantané (cache HF).

## 5. Analyser

```python
from analyze import main
main()
```

Le ledger est dans `/kaggle/working/ledger.sqlite` — téléchargeable via le
panneau de droite (*Output*).

## Modèles recommandés par cas d'usage

| Modèle | VRAM bf16 | Vitesse T4 | Note |
|---|---|---|---|
| `microsoft/Phi-3.5-mini-instruct` | ~8 Go | ~40 tok/s | Rapide, idéal pour itérer |
| `Qwen/Qwen2.5-7B-Instruct` | ~14 Go | ~25 tok/s | Bon suivi d'instruction |
| `mistralai/Mistral-7B-Instruct-v0.3` | ~14 Go | ~25 tok/s | HF auth requis |
| `meta-llama/Llama-3.1-8B-Instruct` | ~16 Go | ~20 tok/s | HF auth, limite VRAM |
| `deepseek-ai/DeepSeek-R1-Distill-Qwen-7B` | ~14 Go | ~15 tok/s | Raisonnement, lent |

## Pièges connus

1. **Timeout 9h** — session Kaggle max 9h. Pour des runs plus longues, splitter
   en checkpoints (sauvegarder l'état du `world` + `ledger`).
2. **Pas de systemd** — Ollama tel quel ne marche pas. On passe directement
   par `transformers` (c'est ce que fait `llm.py:_BackendHF`).
3. **Changer de modèle = recharger** — ~5 min. Pour une étude comparative,
   lancer une session par modèle plutôt que swap.
4. **Pas de RAM pour 2 modèles 7B simultanés** sur T4 unique. Soit T4×2
   (2× 16 Go), soit ne charger qu'un modèle à la fois.
5. **JSON mode manquant** — les modèles HF n'ont pas `response_format`.
   `llm.py:_extraire_json` récupère le premier `{...}` de la réponse.
   À améliorer avec `outlines` ou `xgrammar` si trop d'actions invalides.

## Budget indicatif

- 1 tick × 5 agents × 7B model ≈ 15 secondes sur T4
- 50 ticks ≈ 12 minutes
- 10 seeds ≈ 2 heures
- 3 cohortes (Qwen/Phi/Mistral) ≈ 6 heures = **ça tient largement dans 30h/semaine**
