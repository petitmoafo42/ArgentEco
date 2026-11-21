# Modèle théorique — EA

Document de travail. Ce qui est figé ici précède le code : toute modification
de l'implémentation qui change une définition d'ici doit d'abord mettre à jour
ce document.

---

## 1. Objet d'étude

Un système d'agents artificiels dont les décisions sont produites par des LLM
hétérogènes, plongés dans une économie minimale **suffisamment contrainte pour
produire des phénomènes mesurables**, et **suffisamment ouverte pour qu'ils
émergent au lieu d'être codés**.

Hypothèse centrale : les régularités économiques observées (inégalité,
concentration, cycles, coopération) ne sont pas des propriétés que l'on
"programme" dans les agents mais des **conséquences d'un petit nombre de
contraintes structurelles** — rareté, échange, information asymétrique.

Rôle du LLM : la **politique de décision** π. Il n'est pas le système ; il est
un composant interchangeable dont on étudie l'effet.

---

## 2. Formalisation

### 2.1 Entités

- Ensemble d'agents  **A = {a₁, …, a_N}**, N fixé ex ante.
- Chaque agent **aᵢ** est caractérisé par un couple **(mᵢ, πᵢ)** où :
  - **mᵢ** est le modèle LLM utilisé (identifiant versionné),
  - **πᵢ** est la politique induite : πᵢ : *S* → *A*, de l'espace d'états
    observables vers l'espace d'actions.
- Temps discret **t ∈ {1, …, T}**. T est fixé.

### 2.2 État

État d'un agent à l'instant t :

> **sᵢ,ₜ = (cᵢ,ₜ, eᵢ,ₜ, bᵢ,ₜ, uᵢ,ₜ)**

avec :
- **cᵢ,ₜ ∈ ℝ₊** : cash (monnaie)
- **eᵢ,ₜ ∈ ℕ**, **eᵢ,ₜ ≤ Ē** : énergie en stock, plafonnée (rareté)
- **bᵢ,ₜ ∈ ℕ** : stock de biens finaux
- **uᵢ,ₜ ∈ ℝ₊** : utilité cumulée (consommation passée)

État global : **Sₜ = (s₁,ₜ, …, s_N,ₜ, pₜ)** où **pₜ** est le dernier prix
observé sur le marché.

### 2.3 Dynamiques exogènes

À chaque tick, avant les décisions, deux processus exogènes s'appliquent.

**(a) Dotation idiosyncratique d'énergie**

Chaque agent reçoit :

> **eᵢ,ₜ ← min(eᵢ,ₜ₋₁ + Δeᵢ,ₜ, Ē)**  avec  **Δeᵢ,ₜ ∼ 𝒟(θ)**

où 𝒟 est une loi de probabilité (paramètres θ) tirée indépendamment pour
chaque agent, chaque tick. Choix V0 : loi discrète uniforme sur {0, 1, 2, 3, 4}
(moyenne = 2, support borné pour rester dans ℕ). D'autres choix explicitement
envisagés : Poisson(λ) pour une queue plus longue, tirage lognormal pour
produire des "chanceux" systémiques.

**Rationale** : une dotation constante produit des trajectoires qui ne
divergent que par les décisions des agents — on observerait alors uniquement
l'effet de la politique πᵢ. Un bruit idiosyncratique injecte du **chaos
exogène dans les revenus**, reproduisant le fait stylisé qu'une partie de
l'inégalité provient de la chance (ressources, timing, naissance). C'est la
condition pour pouvoir **séparer** dans l'analyse :
- la part d'inégalité due à la chance (variance de 𝒟),
- la part due à l'exploitation stratégique de cette chance (effet de π).

Le plafond Ē conserve son rôle : il crée la **péremption**, rend
l'accumulation passive d'énergie non rentable, et oblige à agir.

**(b) Dilution monétaire (démurrage)**

À chaque tick, le cash de chaque agent est multiplié par un facteur < 1 :

> **cᵢ,ₜ ← cᵢ,ₜ · (1 − π)**  avec  **π ∈ [0, 1)**

π est le **taux de démurrage** par tick (V0 : π = 0,03 soit 3%/tick). C'est
une inflation régulière appliquée uniformément à toutes les encaisses.

**Rationale théorique** : sans démurrage, cash et biens ont la même valeur
de rétention — thésauriser du cash n'a aucun coût d'opportunité. Les agents
rationnels (ou prudents) choisissent donc de **ne pas échanger**, ce qu'on
observe empiriquement dans la V0 (prix figé, 0 trade).

La démurrage :
- **brise la symétrie** entre cash et biens : garder du cash coûte π par tick ;
- crée un **coût d'opportunité** du non-échange ;
- force la **circulation monétaire** → vélocité > 0 ;
- reproduit un fait stylisé réel (érosion du pouvoir d'achat) sans avoir à
  modéliser une banque centrale.

Cette dilution est **équivalente en premier ordre** à une inflation sur les
prix, mais mécaniquement plus simple : au lieu d'ajuster un indice global de
prix, on taxe directement les stocks de monnaie. Formellement, π joue le
rôle d'un **taux d'intérêt négatif** sur les encaisses.

**Choix de π** : trop faible, pas d'effet. Trop fort, les agents dumpent
leur cash immédiatement (hyperinflation jouet). π ∈ [1%, 5%] par tick est la
plage à explorer. V0 : 3%.

**Horizon** : dans une version ultérieure, la dotation d'énergie ne sera
plus gratuite. Elle sera **produite par un sous-ensemble d'agents "mineurs"** qui
dépensent de l'énergie pour en créer davantage (rendement > 1, type « or »
ou « or numérique »). L'énergie devient alors un bien endogène, et la
dotation gratuite actuelle représente la **limite jouet** où la friction
d'extraction est nulle. Détaillé en §8.

### 2.4 Espace d'actions (vocabulaire fermé)

Une action est un objet JSON valide parmi :

| Action | Paramètres | Effet (si réalisable) |
|---|---|---|
| `PRODUIRE` | q | eᵢ ← eᵢ − qβ ; bᵢ ← bᵢ + q |
| `CONSOMMER` | q | bᵢ ← bᵢ − q ; uᵢ ← uᵢ + qα |
| `VENDRE` | q, prix | ordre public sur le marché |
| `ACHETER` | q, prix_max | ordre public sur le marché |
| `RIEN` | — | identité |

Paramètres de production : **β** énergie par bien, **α** utilité par bien
consommé. Choix V0 : α = β = 1.

### 2.5 Information reçue par l'agent

πᵢ ne voit qu'une **projection numérique** de Sₜ, pas de prose :

> **oᵢ,ₜ = { tick, pₜ, sᵢ,ₜ, { (aⱼ.cash, aⱼ.biens, aⱼ.energie) : j ≠ i }, Hᵢ,ₜ }**

où **Hᵢ,ₜ** est l'**historique privé** de l'agent i :

> **Hᵢ,ₜ = { (actionᵢ,ₜ₋ₖ, réaliséᵢ,ₜ₋ₖ, Δcashᵢ,ₜ₋ₖ, Δbiensᵢ,ₜ₋ₖ) : k = 1..K }**

K est une **fenêtre glissante** (V0 : K = 5). Pour chaque action passée on
conserve :
- l'action intentée (type + paramètres),
- la quantité effectivement réalisée (peut différer : ressource insuffisante,
  ordre non matché),
- la variation de cash et de biens induite.

**Rationale** : sans cet historique, πᵢ ne peut pas détecter qu'un prix de
vente à X échoue systématiquement, ni qu'une consommation améliore son
utilité, ni qu'une production vide son énergie pour rien si elle n'est pas
suivie d'une vente. L'historique crée le **signal de feedback** qui rend
possible l'émergence de stratégies adaptatives : essayer, observer,
ajuster. C'est l'**incitation à apprendre** dans la limite d'un seul run.

**Choix de K** : grand K = plus d'apprentissage mais prompts plus longs et
risque de bruit. V0 : K = 5. À faire varier dans les expériences : on
devrait observer **Gini(K=0) < Gini(K=5) < Gini(K=20)** si l'exploitation
stratégique est réelle (plus de mémoire → plus de capture de rente).

**Hypothèse d'information conservée** : l'agent voit son propre passé mais
pas celui des autres. Il peut inférer un comportement adverse uniquement via
les agrégats numériques instantanés (cash, biens, énergie des autres), pas
via leur historique d'actions. Ceci préserve l'**asymétrie d'information
privée/publique** caractéristique d'un marché réel.

### 2.6 Marché(s)

Chaque bien échangeable possède son **propre carnet d'ordres**. Les carnets
sont indépendants : un ordre de vente d'énergie n'interagit pas avec un
ordre d'achat de biens. Chaque carnet produit son propre prix d'équilibre
endogène **pₜ^(r)** où r désigne la ressource (biens, énergie, …).

**V0** : un seul carnet, pour les **biens finaux**.
**V0.1 (avec mineurs, cf. §8.1)** : second carnet pour l'**énergie**.

Mécanisme de résolution, identique pour tout carnet :

1. Collecter les ordres soumis au tick courant.
2. Trier les ventes par prix croissant, les achats par prix décroissant.
3. Pour chaque paire (v, a) compatible (prix_a ≥ prix_v), exécuter à
   **prix = (prix_v + prix_a) / 2** sur la quantité disponible.
4. Mettre à jour cash et inventaires.
5. **pₜ^(r)** ← moyenne des prix d'exécution du tick sur r, sinon pₜ₋₁^(r).

C'est une **double enchère à cadence discrète**, sans carnet persistant
entre ticks. Choix volontaire : minimal et produit un prix d'équilibre
endogène observable tick par tick.

**Conséquence architecturale** (reportée dans le code à l'ajout du minage) :
les structures `Ordre` et `Transaction` doivent porter un champ `ressource`
∈ {`biens`, `energie`}, et la fonction `resoudre()` doit s'appeler une fois
par carnet. Le ledger stocke ce champ pour que la formation des prix soit
analysable **par marché**.

### 2.7 Actions irréalisables

Une action peut échouer (pas assez d'énergie, cash, biens). Politique :
**silencieuse** — l'effet est l'intersection avec le possible, mais l'action
originale est archivée dans le ledger. Le taux d'écart entre intention et
réalisation est lui-même un **observable** (qualité de la politique πᵢ).

---

## 3. Fonction objectif (implicite)

Aucune fonction objectif n'est imposée. Le prompt système suggère :
*"maximiser richesse et consommation cumulée"*. C'est une **suggestion**, pas
une contrainte.

Conséquence méthodologique : on ne peut pas dire "l'agent optimise".
On peut seulement dire : "étant donné la suggestion U, le modèle m produit la
politique π". Changer U ou m change π ; c'est précisément ce qu'on étudie.

Deux fonctions candidates pour **évaluer** (hors-ligne) une politique :

> **W_i(T) = c_{i,T} + b_{i,T} · p_T**  (richesse valorisée)
> **V_i(T) = u_{i,T}**                   (utilité cumulée)

Ces deux grandeurs peuvent diverger : un agent peut thésauriser sans jamais
consommer (W↑, V=0). Signal intéressant.

---

## 4. Observables et métriques

Toutes recalculées hors-ligne depuis le ledger.

### 4.1 Inégalité
Coefficient de **Gini** sur {W_i(T)} ou sur {u_i(T)}.
Gini=0 : égalité parfaite ; Gini→1 : concentration.

### 4.2 Concentration de marché
**HHI** = Σ (part_i)² sur les ventes totales par agent.
HHI = 1/N : marché fragmenté ; HHI = 1 : monopole.

### 4.3 Structure de coopération
Graphe orienté **G = (A, E)** où (i → j) ∈ E ssi i a vendu à j au moins une
fois. Détection de communautés (Louvain) → **clusters stables** = indice de
cartel ou de spécialisation.

### 4.4 Thésaurisation vs circulation
**Vélocité** vᵢ = Σₜ |flux cash entrant/sortant de i| / cᵢ moyen.
Faible vélocité + cash élevé = thésaurisation.

### 4.5 Rationalité de la politique
Taux d'actions **invalides** (JSON cassé) et **irréalisables** (pas de
ressources). Varie-t-il entre modèles ?

### 4.6 Formation des prix — par marché

Pour chaque carnet r (biens, énergie, …) :

- **Trajectoire** {pₜ^(r)} ticks → détection de phases (découverte, stabilité,
  crise).
- **Volatilité** σ(pₜ^(r)) sur fenêtre glissante.
- **Autocorrélation** ρ(pₜ, pₜ₋₁) → régime rationnel (ρ > 0) vs bruit pur.
- **Écart au coût marginal** : si α=β=1, prix walrasien de référence = 1 pour
  les biens. Un écart persistant signale une rente (pouvoir de marché).
- **Spread bid-ask** par tick : distance entre meilleur achat et meilleure
  vente non matchés → mesure l'illiquidité.
- **Ratio inter-marchés** pₜ^(energie)/pₜ^(biens) (quand le second carnet
  existe) → analogue direct du ratio or/biens de consommation.
- **Nombre de trades** et **volume** par tick → activité du marché.

Ces grandeurs sont **par carnet**. Un marché peut être très actif pendant
qu'un autre se fige, c'est précisément ce qu'on veut pouvoir observer.

---

## 5. Hypothèses de recherche

Formulées **avant** toute exécution, pour éviter le data-dredging.

- **H1 — Convergence des prix** : pₜ converge vers un intervalle stable après
  k ticks (k à déterminer).
- **H2 — Inégalité émergente** : Gini(W) strictement croissant jusqu'à un
  plateau, même sans asymétrie initiale.
- **H3 — Effet-modèle** : Gini et HHI diffèrent significativement entre
  cohortes mono-modèle, pour mêmes conditions initiales et seed du monde.
- **H4 — Thésaurisation** : au moins un agent affiche W élevé et V ≈ 0 à T
  (richesse sans bien-être).
- **H5 — Rareté active** : réduire 𝔼[Δeᵢ,ₜ] augmente Gini et HHI (choc énergétique).
- **H5c — Vélocité par démurrage** : la vélocité moyenne du cash est
  strictement croissante en π sur [0, π*], au-delà duquel les agents dumpent
  leur monnaie et la vélocité décroche (régime hyperinflation). π* est à
  identifier empiriquement.
- **H5b — Chance vs stratégie** : à T, Gini(W) > Gini(Δe cumulé). Autrement
  dit, les décisions **amplifient** l'inégalité produite par la chance.
  Falsifiable : si Gini(W) ≤ Gini(Δe cumulé), les agents sont neutres
  stratégiquement et on observe juste du bruit.

Chaque hypothèse est **falsifiable** : elle a une métrique associée et un seuil.

---

## 6. Variables de contrôle et conditions

Pour comparer des runs :

| Variable | Rôle |
|---|---|
| Seed | Reproductibilité (côté monde ; LLM reste non-déterministe) |
| N | Taille de la population |
| T | Horizon |
| Δe, Ē | Régime de rareté |
| Composition des modèles | Variable d'intérêt principale |
| Température LLM | Diversité des politiques |

Protocole minimal : **≥ 5 seeds par condition**, intervalles de confiance
rapportés.

---

## 7. Limites assumées du modèle V0

Explicites pour qu'on ne les oublie pas :

1. **Pas d'anticipations** — chaque agent décide sur l'état courant, sans
   modèle interne du futur ni des autres.
2. **Pas de communication** entre agents.
4. **Marché à cadence** (pas d'asynchrone intra-tick).
5. **Pas d'entrée/sortie** d'agents (population fermée).
6. **Monnaie non créable** (pas de banque centrale).
7. **Une seule ressource, un seul bien** — on ne peut pas encore observer la
   spécialisation sectorielle.

Chaque limite est un **axe d'extension** à activer séparément (cf. §8).

---

## 8. Extensions prévues (ordonnées par rapport signal/complexité)

| # | Extension | Débloque |
|---|---|---|
| 1 | **Mineurs d'énergie** (cf. §8.1) | Rente, concentration, PoW |
| 2 | Prêts bilatéraux (dette + taux) | Finance, défaut |
| 3 | R&D : cash → efficacité β↓ | Croissance endogène |
| 4 | Choc exogène à t = T/2 | Robustesse, adaptation |
| 5 | Second bien, besoins multiples | Spécialisation |
| 6 | Communication limitée (messages publics) | Alliances explicites |
| 7 | Entrée/sortie d'agents | Démographie économique |

*(L'ancienne extension "Mémoire de ses propres actions" est désormais
intégrée à la V0 — cf. §2.5 Hᵢ,ₜ.)*

### 8.1 Mineurs d'énergie (extension prioritaire)

Dans la V0, Δeᵢ,ₜ est une dotation gratuite : l'énergie tombe du ciel.
L'extension "mineurs" rend cette énergie **endogène et coûteuse**.

**Mécanisme proposé** :

- Une nouvelle action **MINER(q)** devient disponible. Elle consomme q unités
  d'énergie du stock de l'agent et produit, avec rendement γ > 1, **γ·q
  unités d'énergie supplémentaires** au tick suivant.
- La dotation gratuite Δeᵢ,ₜ **diminue** voire disparaît : l'énergie n'arrive
  plus qu'en amorçage initial ou via un flux résiduel.
- Un agent peut donc choisir entre :
  - **miner** (investir de l'énergie pour en produire plus — gain différé),
  - **produire** des biens (gain immédiat en bien final),
  - **acheter** de l'énergie (si un marché de l'énergie existe — cf. ci-dessous).

**Conséquence théorique** : l'énergie devient un **actif stockable
reproductible** avec rendement interne. On récupère la logique de l'or (coût
d'extraction) et de l'or numérique (coût énergétique de minage — PoW). Les
agents qui minent accumulent de la **capacité productive**, pas seulement du
stock.

**Marché de l'énergie** : symétriquement au marché des biens, on ouvrira un
second carnet d'ordres pour l'énergie. Un mineur peut alors arbitrer entre
consommer sa production (produire des biens) ou la vendre (rente).

**Observables supplémentaires** :
- **Taux de minage** : fraction d'énergie allouée à MINER par agent.
- **Spécialisation** : émergence de rôles "mineurs" vs "producteurs" vs
  "consommateurs" (clustering sur le vecteur d'allocation d'actions).
- **Prix relatif énergie/bien** : analogue au ratio or/biens de consommation.
- **Difficulté endogène** (optionnel, à trancher) : γ peut décroître avec le
  taux de minage global, pour reproduire la montée en difficulté du PoW.

**Hypothèses attendues** (à pré-enregistrer avant la run) :
- H6 — L'ouverture du minage **réduit** le Gini à court terme (nouvelle
  stratégie accessible) mais **l'augmente** à long terme (rendement cumulatif).
- H7 — Les premiers mineurs capturent une rente durable (effet "early
  adopter"), détectable par la richesse finale conditionnée au tick de
  première action MINER.

Règle : **on n'ajoute pas plusieurs extensions à la fois** — sinon on ne peut
plus attribuer les effets observés.

---

## 9. Ce qui doit être vrai du code

Contraintes de design dérivées du modèle :

- Le ledger doit permettre de **tout recalculer**. Si une métrique ne peut
  pas être recalculée hors-ligne depuis le ledger, c'est que le ledger est
  incomplet.
- Le vocabulaire d'action est **la seule interface** entre LLM et monde.
  Aucun effet secondaire ne passe par le texte libre.
- Les paramètres (Δe, Ē, α, β, N, T) sont **tous dans `config.py`**, nulle
  part ailleurs.
- Une action invalide ne lève **jamais** d'exception — elle est archivée
  telle quelle et remplacée par `RIEN`.

---

## 10. Points ouverts (à trancher)

À décider avant d'étendre :

1. **Dotation de cash** uniforme ou tirée (loi) ? V0 = uniforme, mais tirage
   initial créerait de l'inégalité "naturelle" à t=0 — utile pour isoler
   l'effet du comportement. (Note : la dotation d'énergie Δeᵢ,ₜ est déjà
   tirée aléatoirement — cf. §2.3. Appliquer le même principe au cash
   serait cohérent.)
2. **Prix de référence initial p₀** : arbitraire (V0 = 10). Doit-on le poser
   à 1 (coût marginal) pour avoir une ancre économique ?
3. **Rôle de la température LLM** : variable d'intérêt ou de contrôle ?
4. **Longueur T** : combien faut-il de ticks pour atteindre un régime
   stationnaire ? (Hypothèse de travail : 30 trop court, viser 100-200.)
