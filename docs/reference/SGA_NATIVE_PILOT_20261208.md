# Pilote natif SGA Mini — 8 décembre 2026

**Mise à jour après demande explicite du chercheur :** le score du lot figé
est maintenant calculé hors modèle : **NEAURC1,382386**, sur64séries/graine455555.
Il ne représente pas encore les862séries de la ligne Traffic du tableau.
L'addendum en fin de rapport décrit cette phase séparée ; les constats du
pilote initial sans cibles ni métriques ci-dessous restent historiques.

## Autorisation et périmètre

Le chercheur répond « ok go » à la recommandation de préparation : premier
lot Traffic de64séries, graine455555, deux passes auteur N20, sans ouvrir les
cibles ni calculer NEAURC. Plafonds :20min murales,15min de processus modèle,
2Gio de sorties ; mémoire engagée du job limitée à12Gio. Cette autorisation
ne couvre ni les trois graines complètes ni FRED-MD ou les12autres datasets.

La préparation historique conserve sa clôture sans inférence. Les captures
du pilote se trouvent dans
`result/sga_preparation_20261208T170915Z/execution/` ; sa revue séparée dans
`result/sga_pilot_20261208T191550Z/`. Le budget approuvé est
`result/sga_preparation_20261208T170915Z/pilot_budget_APPROVED_20261208T1915Z.json`.
Le gel approuvé porte le SHA256
`573e1540a851765c0290033348077ae27a16bc5ceb6c063d0d3f440563dd517e`.

Le superviseur utilise le code gelé, un Windows Job contenant tous ses
descendants, un verrou exclusif et des checkpoints finalisés atomiquement.
Les18versions ciblées, l'environnement résolu complet, les sources auteur,
les poids, les données et le code sont contrôlés avant le modèle. Aucun
paramètre scientifique, fichier auteur ou environnement FPA n'est modifié.

## Collecte et limites

Les deux appels natifs conservent le batch64, contexte512, horizon24,
température1, top-k50 et couplage RNG auteur. Les captures enregistrent les
tokens retournés, les trajectoires numériques et, pour la passe multiple,
les20probabilités traitées utilisées par l'entropie auteur. Les logits
complets, probabilités non tronquées et activations ne sont pas conservés.
Le décodage capturé est comparé aux sorties auteur avant finalisation.

Les fichiers de cibles participent au contrôle d'intégrité par empreinte,
mais le chemin pilote ne les décode pas en tableaux numériques et n'utilise
aucune cible dans la génération ou la revue. « Sans ouvrir les cibles »
désigne cette absence de consultation numérique, pas une absence de lecture
des octets pour le contrôle d'intégrité.

Le pilote ne permet aucune conclusion sur l'écart de NEAURC à la publication,
ni sur la dispersion entre graines. Il mesure seulement la faisabilité de
la génération et de la capture sur ce premier lot. Les deux passes partagent
la graine et ne constituent pas deux ensembles Monte Carlo indépendants.

L'import de l'extension C optionnelle dtaidistance affiche l'avertissement
d'ABI NumPy déjà documenté pendant la préparation ; le processus poursuit
ensuite la génération. Le calcul DTW Python natif a été vérifié séparément
pendant la préparation ; aucun débit de graphes n'est mesuré par ce pilote.

## Résultats observés et contrôles

Le superviseur termine normalement, code0, après789,515s de processus
(13min09,5s), du19:15:50,038UTC au19:28:59,553UTC. La première génération
prend349,203s ; la seconde373,672s, soit722,875s au total. Le reste comprend
imports, chargement, contrôles et post-traitement. Le contrôle initial du
superviseur précède sa réservation ; son budget_state donne le départ mural
exact. Aucun dépassement des plafonds n'est observé.

Le pic de mémoire **engagée du job** est10 138 656 768octets (9,442Gio),
distinct de la mémoire résidente observée pendant la génération. Les sorties
execution occupent3 659 376octets à la revue, très en dessous de2Gio.
Deux passes atomiques sont finalisées ; aucun checkpoint partiel ne reste.
Les2560chemins calculés représentent61 440positions numériques, mais les
tokens des deux passes sont **identiques** : au plus1280chemins distincts,
pas deux ensembles indépendants. Cette observation confirme le couplage sur
ce seul batch, sans préjuger de tous les autres.

La revue indépendante hors modèle vérifie les marqueurs et leurs empreintes,
les formes1280×25tokens int64 (début décodeur inclus),64×20×24valeurs float32,
et1280×24×20probabilités traitées float32 pour la passe multiple. Elle compare
de nouveau les trajectoires aux sorties natives et la médiane de première
passe aux prévisions auteur. Le recalcul indépendant des30 720entropies
négatives diffère au plus de2,665e−15. Toutes les valeurs numériques vérifiées
sont finies. Aucune cible numérique, erreur, NEAURC ou graphe nouveau n'est
calculé. Les empreintes de cibles sont lues uniquement pour l'intégrité.

Preuves : execution/pilot_complete.json, execution/attempts/*.json et *.log,
execution/traffic/455555/batch_000000/{once,multiple}/complete.json ; revue
séparée review_pilot.py et review.json. Le contrôle final du gel utilise le
mode check sans charger le modèle. Aucun code de production ou test n'a été
modifié pendant ce pilote ; les suites hors ligne de préparation restent
datées dans le rapport précédent, sans les revendiquer comme réexécutées ici.

## Chiffrage révisé : extrapolations, pas benchmarks des datasets

Formule exploratoire :722,875s × nombre de séries ×3/64 × horizon/24.
Elle suppose un coût linéaire en positions et ignore les effets de contexte,
batch partiel, chargement, graphes et bootstrap. Elle n'est ni un intervalle
de confiance ni une borne. Une seule paire Traffic a été chronométrée.

| Dataset | Génération trois graines extrapolée, heures |
|---|---:|
| Traffic |8,11|
| FRED-MD |0,50|
| Australian Electricity |0,09|
| CIF2016 |0,34|
| Car Parts |12,58|
| ETT Hourly |0,13|
| Hospital |3,61|
| M1 Monthly |4,36|
| M3 Quarterly |2,37|
| M4 Yearly,23 000séries |54,12|
| NN5 Daily |2,44|
| NN5 Weekly |0,35|
| Tourism Yearly |0,81|
| Weather |35,41|
| **Total14** |**125,24**|

Traffic+FRED totalisent8,62h ; les captures réutilisables du pilote ramènent
la génération restante extrapolée à8,42h. Les durées de graphes/bootstrap
ne sont pas mesurées ici et s'ajoutent. Le scénario historique16,54–104,73h
reste historique ; ce point extrapolé125,24h ne constitue pas un benchmark
du panel. Les petits horizons et contextes courts rendent la formule fragile.

Le pilote ne télécharge rien et ne change aucune dépendance. Pour le stockage,
la base préparatoire reste2,35Go de tableaux raw et18,77Go d'enveloppe totale
proposée pour le panel, non remesurée sur les14datasets. La paire Traffic
mesurée ne suffit pas à prévoir le volume des graphes de tous les horizons.
Le pic9,44Gio ne valide **pas** les batchs64 H30/H48/H56 sous12Gio ; aucune
garantie de faisabilité mémoire du panel complet n'est acquise. Aucun coût
financier cloud ; consommation électrique locale non mesurée ni chiffrée.

## Une seule suite proposée, non autorisée

Préparer puis exécuter **Traffic et FRED-MD complets, trois graines**, en
réutilisant les deux passes finalisées. Proposition de plafonds :**24h murales,
20h de processus modèle,2Gio de sorties,12Gio de mémoire engagée**. Les20h
incluent le chargement, les graphes et le bootstrap exécutés dans le worker ;
c'est une enveloppe pratique, pas une prédiction. Arrêt humain après FRED,
même si le seuil passe ; aucun des12autres datasets ne part dans cette étape.

**Prérequis de mise en œuvre avant toute inférence suivante :** le stage
campagne actuel parcourt le panel entier si les gates passent. Il faut ajouter
et tester un arrêt explicite après FRED lié au budget, préserver le gel et le
code du pilote, puis figer cette nouvelle version et son budget. La proposition
stockée dans la revue n'est volontairement pas un budget exécutable approuvé.

Falsificateurs : non-conformité, dépassement de ressources, ou
abs(moyenne des3NEAURC FRED−0,380)>0,10. Dans ce dernier cas, suspendre et
rechercher une cause commune ; Traffic seul reste exempt. Les graines,
moyenne et bootstrap source seront publiés séparément. Ni sélection de graine
ni modification de paramètres pour rejoindre la publication. **STOP pour
validation du prochain budget.** Objectif complet encore ouvert.

## Addendum — scores du lot sauvegardé, demande du chercheur

Le chercheur précise : « mais du coup le but etant de reproduire le tableau
faut les scores ». Le lot défini avant consultation des cibles est évalué
sans aucun nouvel appel modèle, avec les fonctions auteur inchangées de
construction de graphes, SGA, MASE/GluonTS, AURC, NEAURC et bootstrap source.
Les cibles sont décodées dans cette nouvelle phase, à la différence du pilote
initial. Aucun des fichiers historiques de génération ou de clôture n'est modifié.

| Mesure | Valeur,64séries Traffic/graine455555 |
|---|---:|
| NEAURC SGA |**1,3823863110943386**|
| AURC sur pertes MASE |0,7468223423500124|
| MASE moyenne |0,6265482851011137|
| Écart-type bootstrap source,1000rééchantillonnages/graine0 |0,25629963223112945|
| Séries scorées/exclusions MASE |64/0|

Plus bas est meilleur pour NEAURC,1 étant la référence de classement aléatoire
de la définition normalisée. La publication donne0,706 sur le dataset complet ;
**la comparaison directe de réplication n'est pas valide avec ce sous-ensemble**.
Ce score n'est ni sélectionné parmi plusieurs graines ni utilisé pour adapter
les paramètres. La dispersion intergraines et le gate moyen à0,10 ne sont pas
évalués sur ce lot. Le bootstrap source est distinct d'une variation entre graines.

Contrôles réels : NEAURC recalculée par une intégration indépendante,
écart1,333e−15 ; MASE recalculées directement sur les contextes avec saison24,
maxΔ1,806e−7. Graphes+SGA0,141s, processus de calcul initial10,313s.
Une reprise hors modèle relit le checkpoint finalisé, code Python0 et tous
les fichiers byte-identiques. Le premier wrapper PowerShell a retourné1 en
redirigeant les avertissements ABI natifs sur stderr ; la validation directe
du code de sortie Python est conservée séparément. Aucune suite complète
n'est relancée, aucun code de production/dépendance n'est modifié.

Preuves atomiquement finalisées :
`result/sga_pilot_scoring_20261208T193534Z/evaluation/complete.json`, metrics.json,
per_series.json, scored_points.json et same-time_dtw/*.jsonl. Script reproductible
score_saved_pilot.py, scoring.log, resume_stdout.log, resume_stderr.log et
validation.json dans la même racine. Le script vérifie les empreintes des
captures originales et du gel avant tout calcul. Sources/poids/env inchangés.

Une seule suite proposée reste **Traffic complet puis FRED-MD complet sur les
trois graines**, plafonds24h murales/20h worker/2Gio/12Gio, arrêt humain après
FRED et arrêt budget lié à cette frontière à implémenter/tester avant inférence.
La clarification demande des scores ; elle ne confirme pas explicitement
ces plafonds. Une demande de validation du budget a été transmise au chercheur,
conformément à son plan. Aucune nouvelle inférence n'est lancée en l'attendant.
