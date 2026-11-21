# EA — Économie Artificielle

Une économie miniature peuplée d'agents dont les décisions ne sont pas codées,
mais produites par des LLM hétérogènes. L'idée : si on contraint assez le monde
(rareté, échange, monnaie qui fond) sans scripter les stratégies, est-ce que des
régularités économiques — inégalité, concentration, formation des prix —
apparaissent d'elles-mêmes ?

Tout est volontairement petit : 5 agents, 1 ressource, 1 bien, 1 marché,
5 actions possibles. Ce qui compte n'est pas le réalisme de la simulation, mais
le fait que chaque phénomène observé soit **recalculable** depuis un journal brut.

## Comment ça marche

Un tick se déroule en quatre phases, dans cet ordre :

1. **Dotation** — chaque agent reçoit une quantité d'énergie tirée au hasard
   (moyenne `ENERGIE_PAR_TICK`), plafonnée : au-delà, l'énergie se périme.
2. **Décision** — chaque agent reçoit un contexte purement numérique (son état,
   l'état public des autres, le dernier prix, ses K dernières actions et leurs
   effets réels) et renvoie **une** action en JSON.
3. **Effets locaux** — production et consommation s'appliquent immédiatement ;
   les intentions d'achat et de vente deviennent des ordres.
4. **Marché** — les ordres du tick sont appariés par priorité de prix, puis
   l'état complet est écrit dans le ledger.

Le cash subit un démurrage (−3 % par tick). C'est le seul ressort qui empêche
la stratégie triviale « ne rien faire » : garder de la monnaie coûte, donc il
faut produire, échanger ou consommer.

## Vocabulaire d'actions

Fermé, strictement JSON :

```json
{"action": "PRODUIRE",  "quantite": 2}
{"action": "VENDRE",    "quantite": 1, "prix": 12.5}
{"action": "ACHETER",   "quantite": 3, "prix_max": 9}
{"action": "CONSOMMER", "quantite": 1}
{"action": "RIEN"}
```

Une réponse mal formée n'est pas réparée : elle est journalisée telle quelle et
remplacée par `RIEN`. Le taux d'actions invalides ou irréalisables est un
résultat de mesure à part entière, pas un bug à masquer.

## Installation

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # puis renseigner GROQ_API_KEY
```

## Utilisation

```bash
python run.py        # lance N_TICKS cycles et écrit ledger.sqlite
python analyze.py    # Gini, HHI, série de prix, parts de marché
```

Pour tourner sur des modèles locaux plutôt que sur l'API Groq :

```bash
EA_BACKEND=hf python run.py
```

Voir [KAGGLE.md](KAGGLE.md) pour la recette complète sur GPU gratuit.

## Organisation du code

| Fichier | Rôle |
|---|---|
| `config.py` | Tous les paramètres : agents, modèles, cycles, monnaie, mémoire |
| `world.py` | État du monde — agents, cash, inventaire, énergie |
| `agent.py` | Prompt système, construction du contexte, validation des actions |
| `llm.py` | Abstraction des backends (Groq, HuggingFace local) |
| `market.py` | Carnet d'ordres d'un tick, appariement par prix |
| `ledger.py` | Journal SQLite append-only : décisions, transactions, snapshots |
| `run.py` | Boucle principale, les quatre phases d'un tick |
| `analyze.py` | Métriques calculées hors-ligne depuis le ledger |
| `agents_hf.py` | Populations prêtes à l'emploi pour le backend local |

Le modèle théorique — définitions, notations, hypothèses — est dans
[THEORIE.md](THEORIE.md). Il précède le code : une modification de
l'implémentation qui change une définition commence par ce document.

## Partis pris

- **Vocabulaire fermé** plutôt que texte libre : les runs restent comparables
  d'un modèle à l'autre, et aucune narration ne vient brouiller la mesure.
- **Journal brut** plutôt que métriques en ligne : Gini, HHI, cycles,
  détection de cartels se calculent après coup. Rien n'est câblé dans la boucle.
- **Contexte numérique** plutôt que prose des autres agents : on évite que les
  LLM se contentent de s'imiter entre eux.
- **Actions impossibles tolérées** : on les logue au lieu de les corriger.

## Pistes suivantes

1. Prêts entre agents (dette bilatérale)
2. R&D : investir du cash pour gagner en productivité (1 énergie → 2 biens)
3. Alliances explicites de fixation de prix, à surveiller via le HHI
4. Choc exogène : couper la dotation d'énergie au tick 15
5. Backend Ollama pour l'inférence locale

## Licence

MIT — voir [LICENSE](LICENSE).
