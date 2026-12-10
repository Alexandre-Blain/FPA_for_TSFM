# Validation nocturne des estimateurs séquentiels — 9–10 décembre 2026

**État : terminé, hors modèle.** Ce rapport ne vaut pas autorisation d'inférence.

La mission autorisée commence le **9 décembre à 22:39:52 UTC**, préparation
comprise ; plafond le 10 décembre à 06:39:52 UTC, réserve de clôture 30 min,
sorties 128 Mio.
Zéro inférence préentraînée, téléchargement, installation, coût externe ou Git
d'écriture. La campagne SGA suspendue n'a pas été reprise.

Racine : `result/sequential_validation_night_20261209T223952Z/`.
Le prompt exact, `mission.json`, `protocol_v1.json`, `protocol.json` v2,
`estimands.json`, `rng_audit.json`, les amendements et les sources préservées
documentent le gel. Les [preuves et conventions](FPA_SEQUENTIAL_MATH_20261209.md)
et le [pilote proposé, non lancé](FPA_SEQUENTIAL_PILOT_20261209.md) sont séparés.

## Résultats décisionnels

| Affirmation / candidat | Niveau et décision |
|---|---|
| Identités pick-freeze, produits indépendants et contraste distributionnel | **Observed : GO mathématique**, sur lois énumérées et sous les indépendances déclarées |
| Formule ANOVA finie reconstruite | **Observed : GO**, vérification indépendante par formes quadratiques et moments gaussiens/Rademacher |
| Profils faibles estimables précisément avec128 préfixes | **Refuted comme règle générale** : des régimes simples restent très bruités ; aucune extrapolation universelle à Chronos |
| Innovations communes toujours bénéfiques | **Refuted** : covariance négative augmente le bruit ; les marginales seules ne garantissent pas l'efficacité |
| Pilote d'allocation toujours rentable à budget total égal | **Refuted comme garantie** ; ici son coût réduit les observations fraîches et peut annuler le gain |
| Reconstruction temporelle hiérarchique | **Suggested : GO développement synthétique** ; amélioration sur profils gaussiens simples, petit pic faible souvent manqué |
| Gain incrémental des features FPA historiques | **INCONCLUSIF / pas de gain établi** ; ce résultat n'évalue pas toute la FPA multi-position |
| Signal des futurs naturels | **Suggested**, amélioration ponctuelle, pas confirmation et pas meilleur AURC pooled que tout passif |
| SGA dépend de l'ordre d'un pool fixé | **Observed**, sur les deux panels ; rangs plus stables que les scores |
| Cette sensibilité explique le tableau Traffic | **Hypothesis non démontrée** ; aucune cause ni mauvaise conduite établie |

GO mathématique, précision utile, calibration des IC et gain de risque réel sont
quatre décisions distinctes. Un résultat négatif sur l'une ne réfute pas les
autres. Les contributions signées et échecs restent dans les exports.

## A — contrôles analytiques et reprise

Huit petites lois autorégressives discrètes H4, 16 feuilles chacune, probabilités
inégales et dépendance ; résultats scalaires fixés, événements, chemins
numériques et géométrie euclidienne. Le nul scalaire ne signifie pas que les
trajectoires numériques sont toutes identiques. Les lois gaussiennes ajoutent
un nul non dégénéré avec bruit résiduel. Les profils d'innovations indépendantes
à pics connus sont un contrôle supplémentaire distinct.

Les résultats scalaires sont des fonctionnelles synthétiques fixes : ils ne
sont pas tous des MASE littérales des chemins. Le commentaire générique du
noyau à propos d'un forecast nul ne décrit donc pas chaque loi. Ce commentaire
est conservé avec la source gelée ; il ne définit pas la cible des calculs.
Le nom `null` désigne le résultat scalaire nul, pas une loi de trajectoires
dégénérée ni un effet énergétique nul.

**49 contrôles exacts** énumèrent les latents et les quatre continuations,
vérifient normalisation, télescopage et facteurs. Pour ANOVA, la preuve est
testée indépendamment du simulateur : K3/n2/B1 donne **2+5/12**, pas2+13/36.
Les tests vérifient également groupes absents, couplages illégaux, contributions
négatives, invariance Haar et perte de dépendance par marginalisation des bandes.

Un vrai sous-processus s'arrête après un lot, reprend, puis rejoint une
exécution continue : résultats des réplications identiques, aucun doublon,
lot finalisé inchangé, répertoire incomplet invisible. Un second contrôle tue
brutalement le processus après publication et avant progression ; il retrouve
également l'exécution continue après reprise. RNG indexé par
SHA256(master,étape,cellule,réplication), PCG64 indépendant par réplication ;
599040 graines B sans alias exact connu, sans prétendre prouver une indépendance
mathématique des générateurs.

### Complément de clôture : perte numérique et coordonnée révélée

Ce contrôle exact manquait à la première clôture. Il a été ajouté dans la
même autorisation de huit heures, **sans nouveau tirage**, sous
`result/sequential_coordinate_addendum_20261210T0219Z/`. La racine principale
scellée à 02:16:57 UTC reste intacte ; ses versions documentaires et son ZIP
sont préservés dans `before_sources/` et `prior_handout/` du complément.
Le bilan global actualisé est son `time_and_storage_ledger.json` ; le premier
bilan décrit uniquement la livraison précédente.

**32 cas exacts**, huit lois × quatre positions, utilisent un forecast 0,25
et une même perte numérique absolue sur tout H=4. Si J est la coordonnée
révélée et S le suffixe strict, normalisés par le même H,
`D_full = D_J + D_S + 2 E[delta M_J * delta M_S]`.
Résidu maximal **3,89e−16** ; le préfixe déjà connu contribue au plus 1,54e−32.
La covariance prend les deux signes : retirer la coordonnée ne donne pas une
soustraction additive de deux influences. Le suffixe moyen normalisé par sa
propre longueur est une autre cible, changeante avec la position ; ses huit
cas vides sont explicitement manquants. Il s'agit de révélation naturelle,
pas d'une intervention générée ou d'une preuve causale.

Un replay descriptif des **18 cellules gaussiennes nulles existantes** donne
4,10–6,35 % d'IC normaux plug-in excluant zéro. Aucune répétition n'est ajoutée
et aucune calibration générale n'en découle. Enfin, 15 contrôles analytiques
quantifient le biais ANOVA naïf : E[variance des moyennes]=B+E[V]/n ;
la correction retire exactement E[V]/n. CSV :
[décomposition](../../result/sequential_coordinate_addendum_20261210T0219Z/exact_coordinate_decomposition.csv),
[rejets au nul](../../result/sequential_coordinate_addendum_20261210T0219Z/gaussian_null_falsepositive.csv),
[biais plug-in](../../result/sequential_coordinate_addendum_20261210T0219Z/plugin_bias.csv).
Leurs helpers, preuves et reçus sont conservés dans le complément.

## B — grille synthétique et précision

Grille figée : **585 cellules, 1 024 réplications indépendantes chacune**,
outer 32/128 et inner 1/4/16 ; ratios de variance 0/0,5/1/2/5/50 % et corrélations
de bruit −0,8/0/+0,8. Les estimateurs naturels, HT historiques, HT centré oracle,
poststratification énergétique corrigée, dense/crossfit et ANOVA ont des cibles
et coûts explicitement différents. Le centrage oracle utilise ici une moyenne
exacte connue ; il n'est pas présenté comme un pilote gratuit déployable.

<!-- B_FINAL_RESULTS -->
La grille est entièrement finalisée : **585 cellules, 599040 réplications**.
Une alerte de biais au seuil pratique préspécifié |z|>5 concerne le HT rare :
son espérance exacte est correcte, mais la distribution à queue rare rend
l'erreur standard empirique trompeuse. Ce régime reste **INCONCLUSIF en
précision**, sans nouvelles répétitions ajoutées après observation.
Le reviewer principal couvre **489 cellules** avec formule de variance,
dont **0 alertes** au seuil diagnostique |z|>5. Les contrôles
exacts complémentaires portent la couverture à **585/585 variances théoriques**.
Le quatrième moment des 15 poststratifiés reste non certifié ; les écarts
standardisés sont des diagnostics, pas des tests normaux calibrés.
Leur disposition détaillée figure dans `scientific_review.json`.
Les alertes restent dans les exports ; elles ne sont pas transformées en
preuve d'équivalence. Le statut brut des cellules reste inchangé.
La décision de précision porte sur chaque cellule et estimand ; les nuls
n'emploient pas d'erreur relative.
<!-- B_FINAL_RESULTS_END -->

Dans le cas gaussien, à **B/T=0,5 %, 128 unités et 16 continuations/bras/bloc** :
SD de l'estimation/cible **117,3%** sans couplage, **32,6%** avec corrélation+0,8,
**209,7%** avec−0,8. La formule complète, variance extérieure comprise, demande
environ **2 905 / 211 / 8 768 unités** respectivement pour 25 % de SE relative.
Ces nombres concernent ce modèle connu, pas un dimensionnement Chronos acquis.

Les IC normaux utilisant la variance empirique ne sont pas déclarés calibrés :
la couverture observée va de **87,99 % à 96,39 %** sur les 108 cellules
gaussiennes. L'audit distingue variance théorique, précision Monte Carlo
de sa mesure et couverture avec variance connue.

Contrôles supplémentaires préspécifiés avant leurs propres tirages :

- Importance sampling, événement de masse1%, N128 : variance observée environ
  **24,8 fois plus faible** que MC naturel ;28,4% de pools naturels manquent
  l'événement contre0 dans ces répétitions IS. ESS moyenne IS104,7 contre128
  en naturel : l'ESS globale n'est pas, seule, un critère d'efficacité pour
  cet événement. L'auto-normalisation est gardée comme comparateur biaisé.
- Allocation d'une moyenne, budget128 : variance uniforme0,006849 ; oracle
  0,005359 ; pilote indépendant32 puis estimation fraîche96 :0,007896.
  Aucun réemploi adaptatif des observations n'est présenté comme sans biais.
- Rao-Blackwell exact sur petits supports : réduction importante sur certains
  cas, presque aucune sur la branche rare dominée par la variance extérieure.
  L'énumération du suffixe complet n'est pas une procédure Chronos scalable.
- DP, quantiles et masses équilibrées : borne Lipschitz vérifiée et loi marginale
  reconstruite exactement ; hiérarchie indexée imbriquée séparée des DP.
- Reconstruction temporelle,15cellules ×1024 :256unités extérieures par
  répétition. Sur le pic localisé, RMSE moyenne du profil0,09335 en dense et
  0,05702 en hiérarchie ; sur le pic tardif0,11033 et0,05555. Avec petit effet
  précoce1% et terminal99%, rappel des deux pics environ0,5 : le petit est
  souvent manqué. Les positions non détaillées reçoivent une moyenne de bloc,
  donc une approximation localement biaisée, pas une estimation fine sans biais.

Fichiers : `B_summary.csv`, `B_variance_audit.csv`, `B_optional_controls.csv`,
`B_exact_coarsening.csv`, `B_known_temporal_profiles.csv`,
`B_temporal_acquisition.csv` et lots immuables sous `batches/`.
`B_cost_accounting.csv` distingue tirages RNG effectifs, outcomes utiles et
positions décodées théoriques ; certains pools préparés mais inutilisés dans
le harness de comparaison restent comptés dans les temps synthétiques.

### Décision par estimateur

« GO mathématique » signifie que l'identité et les indépendances ont été
vérifiées dans le cadre indiqué ; cela n'approuve aucune collecte Chronos.
Les comptes « précision » ci-dessous sont les statuts **empiriques bruts** de
la grille au seuil de 25 % de SE relative, avant diagnostic des queues rares.
Ils ne certifient ni les IC ni le transfert à une autre loi.

| Estimateur / cible | Preuve et comparaison | Précision brute | Décision scientifique |
|---|---|---:|---|
| MC naturel / r=E Z | Loi complète, variance exacte Var(Z)/(4n) ; aucune branche forcée | 6/15 | GO référence ; INCONCLUSIF selon régime |
| HT scalaire / B | Deux blocs indépendants, masses exactes ; variance bilinéaire et somme finie indépendantes | 0/15 | GO identité ; NO-GO pour revendiquer ici une mesure fine à ce budget |
| HT scalaire centré / B | Même cible ; centrage population connu hors estimation | 1/15 | GO diagnostic oracle ; INCONCLUSIF pour un pilote déployable, coût du centrage non mesuré |
| Dense crossfit / B | Support complet, blocs indépendants ; variance bilinéaire | 8/15 | GO sur support fini ; transfert/coût Chronos INCONCLUSIF |
| ANOVA débiaisée / B | K=32 groupes naturels, n réplications ; formule finie et contrôle quadratique indépendant | 5/15 | GO identité ; précision dépend du régime |
| HT énergétique / B_RMS=2D/sqrt(H) | Noyau historique ; moments exacts jusqu'à l'ordre 4 et projection de Hoeffding | 3/15, 1 alerte | GO identité ; NO-GO des IC plug-in et de la mesure fine dans le cas rare signalé |
| Poststratification énergétique / même B_RMS | Correction d'inclusion des groupes absents, deux blocs indépendants ; variance exacte par covariance des coefficients | 6/15 | GO identité et variance sur support fini ; précision du quatrième moment et transfert INCONCLUSIFS |
| Différence pick-freeze / D_s:t | Deux collections indépendantes, V_s−V_t ; cible fixe et préfixes naturels | 15/48 | GO identité ; soustraction bruitée, pas de garantie de précision faible effet |
| Cross-product scalaire / D_s:t | Conditionnement U,A,B puis blocs indépendants ; moments indépendants | 131/288 finis ; 14/108 gaussiens | GO identité ; NO-GO de la précision universelle avec 128 préfixes |
| Cross-product distributionnel / D hilbertien | Contraste /4, distance euclidienne de type négatif ; B historique distinct | 25/36 | GO sous cette géométrie ; INCONCLUSIF pour DTW et d'autres lois |
| Rao–Blackwell exact / D | Moyennes conditionnelles énumérées sur huit suffixes ; bruit extérieur conservé | Trois lois | GO contrôle oracle ; INCONCLUSIF pour une procédure Chronos scalable |
| IS pondéré / probabilité rare | Proposition à support complet, rapports exacts ; variance Bernoulli connue | Gain observé ≈24,8× | GO sous proposition fixée ; auto-normalisation reste comparateur biaisé |
| Allocation pilotée / moyenne stratifiée | Pilote indépendant puis estimation fraîche ; coût total fixé | Moins bonne que l'uniforme ici | GO non-biais dans ce protocole ; NO-GO de la garantie de gain universel |
| Groupes exacts / B_G | Mélange intra-groupe exact, borne Lipschitz ; cible différente de B_full | Énumération exacte | GO contrôle ; efficacité MLMC et signal prédictif INCONCLUSIFS |
| Acquisition hiérarchique / profil D | Pilote puis masses fraîches ; reconstruction grossière localement biaisée | 15 cellules | GO exploratoire sur lois gaussiennes ; petits pics souvent manqués |

**Diagnostic rare conservé.** Dans `cell0527`, cible HT énergétique 0,00966418,
moyenne −0,00074066 et z empirique −8,30. La variance exacte est 0,0818748,
contre 0,0016104 empirique : sous-estimation d'un facteur **50,84**.
Le replay des mêmes graines, sans nouvelle répétition, trouve zéro couple
de pools contenant chacun une branche rare. La probabilité exacte de cet
événement sur 1 024 répétitions est **20,37 %**. La kurtosis exacte vaut 1 475,27
et le SD relatif de la variance empirique environ **120 %**. L'erreur moyenne
standardisée par la variance exacte vaut −1,164, sans interprétation en test
normal. Les 45 contrôles de noyau et la preuve sont dans
`independent_ht_audit/`. L'alerte n'est ni supprimée ni corrigée dans B_summary.

Les compléments exacts ajoutent 48 différences pick-freeze, 18 contrastes
distributionnels CRN et 15 poststratifiés, sans nouveau tirage. Avec les 15 HT
énergétiques absents du premier reviewer, **585/585 espérances et variances
théoriques sont couvertes**. Les formules se comparent aux mêmes répétitions
figées ; aucun écart supplémentaire ne dépasse cinq unités de précision
diagnostique. Pour les 15 poststratifiés, le quatrième moment utilisé pour cette
précision reste empirique et non certifié. Aucun de ces contrôles n'est une
preuve d'équivalence ou de normalité des intervalles.

## C — développement historique : alternatives et ablations

**176 sources**, une origine chacune : électricité 44, London 44, Traffic 47,
pedestrian 25, Weather 16. Les 64 anciennes sources de test font désormais partie
du développement. Aucun test prospectif, nouvelle origine temporelle ou
généralisation leave-dataset-out n'est revendiqué.

H32, forecast historique commun N60, pertes réelles MASE brutes et mêmes
sources pour toutes les méthodes. Les 112 captures historiques de forecast sont
vérifiées contre leur provenance ; les 64 snapshots additionnels et les contextes
contre leurs hashes. Quatre plis par source, répartis sans les labels au sein
de chaque dataset ; deux plis de fit, un de sélection alpha et un d'évaluation.
Prétraitement uniquement dans le fit ; même grille ridge pour toutes les
familles. Les corrélations physiques entre canaux restent non résolues.

| Features | Nombre | AURC pooled | AURC macro égale/dataset | MSE du risque pooled |
|---|---:|---:|---:|---:|
| Contexte |9|0,681715|0,699354|0,689687|
| Passif fort |5|**0,628275**|0,646651|0,695896|
| Contexte + passif |14|0,653383|0,674229|0,530262|
| + signal Haar |19|0,640390|**0,641150**|**0,457837**|
| + géométrie |18|0,650568|0,663673|0,531119|
| + FPA historique |19|0,669399|0,674165|0,511210|
| + SGA |16|0,641807|0,666972|0,515955|
| + FPA + SGA |21|0,665838|0,672591|0,539341|

La MSE vise l'espérance de perte, mais ne garantit pas les meilleurs rangs.
Les différences pooled vs macro empêchent de désigner un vainqueur universel.
Le contrôle de capacité +5 features indépendantes atteint 0,654044 ; il a été
implémenté après la première analyse C et reste explicitement exploratoire.

IC95 descriptifs de différence AURC, prédictions OOF fixées, 499 bootstraps de
sources au sein des datasets : signal vs contexte+passif **[−0,04125;+0,01280]** ;
FPA **[−0,00355;+0,03802]** ; SGA **[−0,02534;−0,00014]**. Pas d'IC simultanés,
pas d'incertitude d'apprentissage complète ni correction de dépendance entre
canaux. Le signal ne bat donc pas encore de façon établie le meilleur passif.
Ces modèles FPA utilisent les captures b0 disponibles, pas un nouveau profil
naturel multi-position. Leur résultat ne justifie pas d'abandonner cet axe.

32 prédictions de modèles/plis rejouées, erreur maximale 2,63e−14.
Fichiers : `C_protocol.json`, `C_metrics.csv`, `C_macro_metrics.csv`,
`C_comparisons.csv`, `C_models.json`, `C_development_features_predictions.csv`,
contrôle de capacité et reçus de replay.

## D — pools SGA natifs : ordre, seuil et faible couverture

Sources et captures auteur inchangées. Recalcul hors modèle des scores complets :

| Dataset / graine | Générées / MASE finies | NEAURC native recalculée | Publication |
|---|---:|---:|---:|
| Traffic455556 |862/861|1,680090945|0,706|
| FRED-MD455555 |107/107|0,481916568|0,380|

Traffic T000181 a un dénominateur MASE nul, enregistré individuellement.
L'écart ponctuel FRED est 0,101917 ; la règle historique portant sur la moyenne
de trois graines ne peut pas être appliquée à cette seule graine. Les deux
Traffic déjà disponibles ne sont pas une estimation suffisante de variance.

Chaque source du panel dispose ici d'un seul pool : on mesure la variance
conditionnelle à ce pool due à l'ordre, pas Var_pool(E[score|pool]). Les deux
passes natives once/multiple sont couplées ; elles ne créent pas deux pools
indépendants. ICC de sampling, convergence N20/64/128 et probabilité inter-seed
de battre le hasard restent non évaluées faute de pools indépendants vérifiés
dans cette analyse. Aucun bootstrap de chemins ne remplace ces tirages.

Premier panel de 24 IDs triés par dataset, sans sélection par performance ;
20 permutations plus ordre original, seuils 0,225/0,25/0,275 : **3 024 sorties
de variantes**, plus contrôles indépendants de parité du score original.
Trajectoires et entropies sont déplacées ensemble. Parité avec les incertitudes
natives et le port indépendant à1e−9 ; contrôles SD/risque MC invariants.

Au seuil auteur, fractions moyennes de permutations changeant le score :
Traffic 90,8 %, FRED 96,0 %. Mais Spearman des rangs médians **0,962/0,969** ;
Jaccard des 25 % acceptés médian 1,0/0,714. Score, rang et qualité prédictive sont
donc des stabilités différentes. Sur ces panels, NEAURC des permutations
Traffic 1,284–1,398 ; FRED 0,408–0,548. Ces 24 sources ne reproduisent pas une ligne
complète du tableau.

Les graphes admettent des chemins recombinés non observés ; le ratio est un
**compte combinatoire**, pas une masse de probabilité ni une impossibilité
sous le modèle. Un contrôle structurel post hoc supplémentaire décompose
exactement GC en marches observées/non observées : au seuil auteur, la fraction
moyenne pondérée non observée est **0,337% sur Traffic** et **0,158% sur FRED**,
maxima 1,367 % / 0,681 %. Alpha 0,1 atténue les marches longues. Beaucoup de chemins
complets recombinés n'impliquent donc pas une forte inflation de GC. Une faible
perturbation du score peut encore changer les rangs ; cela ne borne pas l'AURC
et ne permet pas d'extrapoler aux 861 sources. MST et SD donnent des comparateurs invariants à l'ordre,
sans démonstration de supériorité générale. Les ablations base/entropie et
les classements sont tous conservés, sans seuil choisi sur les résultats.

Sur la cohorte Traffic complète, les premières 5 % de séries dans le classement
SGA contribuent **46,87 %** de l'AURC ; FRED 16,40 %. Aucune grande perte n'est
retirée. Cela localise le poids des faibles couvertures, sans identifier la
cause de leur mauvais classement ni l'écart de publication.

Fichiers : `D_full_cohort_metrics.csv`, `D_aurc_contributions.csv`,
`D_order_threshold_graphs.csv`, `D_panel_rank_stability.csv`,
`D_panel_comparators.csv`, `D_mst_passive.csv`, `D_exclusions.csv`.
La décomposition pondérée est dans `D_weighted_recombinations.csv`.

## Reproductibilité, limites et suite

L'arrêt intermédiaire B provenait d'un verrou Windows sur `progress.json`,
après publication du lot ; les1216lots déjà finalisés dans la racine, toutes
étapes confondues, ont été préservés.
Amendement v2 : utilisation de la routine de retry existante, sans changement
de grille, graines ou estimateur. L'ancienne source et le protocole v1 restent
conservés. Un second échec ciblé venait de la limite12points du helper historique
MST ; un Prim séparé20points, testé contre la référence, corrige ce candidat.

Le contrôle final a rencontré deux erreurs de sérialisation sans effet sur
les simulations : lecture CSV de la loi nommée `null` comme valeur manquante,
puis compteur NumPy non sérialisable en JSON strict. Les sources et journaux
des deux échecs restent sous `source_versions/review_v1/`, `review_v2/` et
`*_failed.*`. Le lecteur préserve maintenant ce nom et le compteur est un int
Python. Le CSV de variance déjà produit est comparé octet par octet et réutilisé,
jamais remplacé par le contrôle corrigé.

La garde d'échelle positive ajoutée au module C après son gel ne modifie aucun
de ses inputs valides ; sa version exacte au gel est conservée et hashée.
Les scripts de replay vérifient les résultats sans relancer les simulations.

Suite générale : **622pass,6skip,2warnings** de retry Windows,207,51s.
Les contrôles de moments, d'acquisition temporelle, de décomposition des marches
et d'arrêt brutal ajoutés ensuite ne sont pas présentés comme inclus dans cette
suite antérieure. La dernière suite ciblée reprend tous les nouveaux tests ;
**41 tests ciblés passent en 26,77 s** ; les relances se recouvrent et ne sont
pas additionnées. La vérification profonde valide 4 680 lots B, tous les
599 040 identifiants de réplications sans perte/doublon, huit replays individuels
exacts, 112 captures historiques et 32 modèles/plis C (erreur max 2,63e−14).

Les tableaux synthétiques ne sont pas une mesure de temps Chronos. Ni MLMC
générique, ni Forking Fast continu, ni backtests/sondes nouvelles ne sont
présentés comme implémentés. Le couplage de suffixes énumérés n'est pas encore
le sampler token-par-token d'un TSFM. L'audit bibliographique de34références
n'est pas qualifié d'intégral.

### Hiérarchie des contributions candidates

1. **Mesure rigoureuse** : protocole de préfixes naturels, outcome fixe,
   indépendances, facteurs et coût. Les identités statistiques sont des
   fondements connus, pas une nouveauté revendiquée.
2. **Caractérisation séquentielle** : profils et régimes où le signal interne
   est mesurable, versus entropie locale, saut numérique et passifs. La nuit
   valide un outillage synthétique ; le profil naturel Chronos reste à collecter.
3. **Utilité empirique** : valeur incrémentale sur risque réel, puis trois cibles
   distinctes et données inédites. Ni la FPA b0 ni Haar ne sont validés comme
   gain prospectif ici. Le résultat négatif contre les passifs est conservé.
4. **Diagnostic SGA** : comportement algorithmique vérifié et non-reproduction
   documentée. Il ne prouve ni cause commune de l'écart ni faute des auteurs.

![Précision des faibles effets et dimensionnement gaussien](../../result/sequential_validation_night_20261209T223952Z/figures/weak_effect_precision.png)

![Développement historique et stabilité de classement SGA](../../result/sequential_validation_night_20261209T223952Z/figures/development_and_sga_order.png)

La troisième figure, `figures/recombined_counts_and_weights.png`, distingue
comptes combinatoires et poids dans GC. Ces figures n'ajoutent pas de tests.

## Temps et ressources constatés

Bilan documentaire au **10 décembre 02:11:48 UTC** :
**3.532 h murales** depuis le départ, sur un plafond de 8 h.
Le bilan inclut préparation, IO/checkpoints, tests, revue, documentation,
attente et interruption liée à la limite de tokens. Le compteur final exact
et le stockage, y compris sources, tests, échecs, manifestes, caches et handout,
figurent dans `time_and_storage_ledger.json` scellé après la génération du ZIP.

| Mesure réellement disponible | Secondes | Limite |
|---|---:|---|
| Calculs internes B, somme des lots | 469.269 | Hors checkpoints, IO et agrégation ; ce n'est pas le temps mural B |
| Étape C mesurée | 39.262 | Développement offline, pas inférence TSFM |
| Boucles de variantes graphes D | 1.180 | Hors pré-calculs DTW et IO |

Les pics de mémoire et le CPU total de campagne n'ont pas été instrumentés.
Le PC expose 14 cœurs logiques et environ 15,46 Gio physiques ; au snapshot
23:33 UTC, environ 1,99 Gio physiques étaient disponibles. Ce snapshot n'est
pas une mesure du pic. Aucun nouveau poids/dataset téléchargé, aucune
installation, aucun coût externe et zéro seconde d'inférence préentraînée.

Handout rafraîchi ; ses **13 tests passent en 4,39 s**, avec recouvrement de la
suite générale. L'audit final des liens est sans lien cassé ; compte exact et
reçu conservés. Les sources et sorties finales sont listées dans
`delivery_manifest.json`, avec SHA256, et le seal dans `complete.json`.

**Prochaine recommandation unique :** le pilote technique d'un contexte,
D_0:8/R64/n4, décrit dans [le budget séparé](FPA_SEQUENTIAL_PILOT_20261209.md).
Il vise la faisabilité et les variances, pas un gain prédictif ; aucune
inférence supplémentaire sans validation explicite du chercheur.

Branche `main`, HEAD pré-commit chercheur
`85aff35900bee25f64de1810ab8e7c1301eaacad`. Aucun staging/commit/push effectué.
Les sept modifications documentaires héritées sont préservées. Sources,
reçus, comptage final et commandes : `REPRODUCE.md`, `GIT_HANDOFF.md`,
`time_and_storage_ledger.json` sous la racine d'exécution.
