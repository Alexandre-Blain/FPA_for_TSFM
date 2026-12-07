# Dimensionnement de puissance de la mesure de forme — 7 décembre 2026

**L'énergie recentrée n'atteint pas la cible opérationnelle de 80 % à N128
dans les douze combinaisons contexte/alternative testées. Une spécialisation
aux changements assez forts de dispersion fonctionne sous les lois simulées.**
Ce résultat borne le protocole actuel; il ne réfute ni toute structure de
forme de Chronos, ni la FPA numérique en général. La conclusion réelle P12
reste **indéterminée**, avec faible puissance documentée.

[Note de réunion](FPA_SHAPE_POWER_BRIEF_20261207.md),
[handoff global des changements non poussés](FPA_GLOBAL_UNPUSHED_HANDOFF_20261207.md),
[réanalyse translation/forme précédente](FPA_TRANSLATION_SHAPE_20261207.md).

## Autorisation, sélection et réalisations

Le chercheur autorise explicitement la suite de 90 minutes et un handout
global, sans push. Départ 14:56:28 UTC, plafond 16:26:28 UTC, réserve finale
20 minutes. Racine `result/shape_power_sizing_20261207T145628Z/`. Aucun appel
Chronos, téléchargement, apprentissage, changement de dépendances ou écriture
Git. Les calculs scientifiques sont terminés à 15:19:09 UTC; les reçus de
clôture donnent la durée totale, incluant développement, tests et restitution.

Les **deux premiers contextes P12 dans l'ordre du manifeste existant** sont
London T001134 (`248e5473…d55d`) et Electricity T000268 (`74c60adf…bc4d`). Ils
n'ont pas été choisis selon leurs nouveaux effets. Leurs poids q50 exacts
portent sur 50 tokens; le nombre effectif 1/somme(q²) vaut 8,936 et 7,583.
Leurs IQR fixes valent 0,2912499905 et 2528. Les quatre ensembles historiques
de référence sont checksum-validés; 6400 chemins existants servent uniquement
à fixer les profils marginaux et la provenance. Les IDs complets, tokens,
valeurs décodées, poids et hashes figurent dans `profiles/`.

La grille exhaustive comporte **six cellules**, deux profils × N32/64/128,
deux blocs indépendants par token, 22 coordonnées strictement post-fork.
Elle vise Chronos-T5-mini, q50, b=0 pour ses paramètres de référence, mais
les nouvelles trajectoires sont des **simulations mathématiques**, pas des
tirages Chronos. Chaque cellule contient 199 simulations nulles de calibration,
99 validations nulles indépendantes et 99 répétitions de chacune des six
alternatives : **5352 expériences**, soit 1194 calibrations, 594 validations
nulles et 3564 alternatives. Elles génèrent 39961600 vecteurs mathématiques.
Ce nombre n'accroît pas le nombre de séries réellement observées.

Un microbenchmark précède les effets : environ 0,027–0,034 s par expérience
à N32, 0,109–0,132 à N64 et 0,415–0,487 à N128. Une règle de coût conservatrice,
incluant facteur 1,3 et marge supplémentaire, fixe les effectifs 199/99 avant
les résultats. Aucun ajustement ultérieur selon les effets. Cette prudence
laisse de la marge au plafond de 90 minutes, avec une précision Monte Carlo
limitée explicitement rapportée. La collecte simulée prend 1044,24 s; ses
six checkpoints sont finalisés atomiquement, sans lecture des `.pending`.

## Lois connues, estimateurs et décisions figées

La loi de base est gaussienne AR1 stationnaire, rho=0,7, avec le profil
d'écarts-types appris une fois dans les anciens chemins, puis **traité comme
une constante connue**. Une translation vectorielle token-spécifique connue,
J_i exp(−h/8), est ajoutée. Les centres sont réestimés sur A pour évaluer B,
puis inversement. Les deux sens sont moyennés dans une seule expérience,
sans les traiter comme réplications indépendantes.

On conserve exactement l'estimateur U du rapport précédent : distance
euclidienne divisée par sqrt(22), coordonnées exprimées en IQR du contexte;
diagonales sans auto-paire, n(n−1), produits inter-token n²; B=q'Mq−q'diag(M).
Le produit de deux blocs recentrés l'un par l'autre n'est jamais présenté
comme un produit de blocs indépendants. Les estimations signées sont conservées.
Les contrastes de covariance et variance utilisent le produit des différences
entre deux blocs indépendants; leurs versions normalisées ont un dénominateur
de dispersion estimé et restent des diagnostics descriptifs. Les vérités
populationnelles sont aussi calculées analytiquement.

Les alternatives sont reprises **sans changer leurs amplitudes** :

- échelle : exp(a f_i), a=0,25/0,50;
- covariance : rho_i=0,7−a(f_i+1)/2, a=0,30/0,60, variances marginales identiques;
- forme : mélange gaussien/t5 de probabilité a(f_i+1)/2, a=0,50/1,00.

f_i est le rang numérique original ramené dans [−1,1], centré selon q puis
normalisé par son maximum absolu, comme précédemment. Pour t5, un même facteur
radial sqrt(3/chi²_5) multiplie tout le vecteur; son second moment vaut 1.
Cette alternative conserve donc les deux premiers moments populationnels.
Les coordonnées ne sont pas rééchantillonnées indépendamment.

Trois statistiques principales sont figées : énergie recentrée, contraste
de covariance normalisé et contraste de variance normalisé. Les deux versions
momentielles brutes et les lags 1/4/8 déjà définis sont tous exportés en
secondaire. L'addendum de revue le précise avant lecture de toute valeur
d'effet de cette suite, après finalisation du premier checkpoint. Il n'ajoute
ni scénario, ni simulation, ni lag sélectionné selon son résultat.

La calibration nulle et chaque scénario utilisent des flux distincts :
SeedSequence[2026120790, contexte, N, famille, répétition]. Le test unilatéral
utilise p=(1+nombre de nuls ≥ statistique)/(M+1). Avec M199, la coupure individuelle
est l'ordre 195 et sa borne de niveau **inconditionnelle sur la calibration**
vaut 5/200=2,5 %. Le strict dépassement rend les égalités conservatrices.
La règle « au moins un des trois » applique Bonferroni, sans sélectionner la
meilleure statistique après coup : chaque coupure est ici le maximum des
199 nuls, niveau discret ≤1/200; borne de l'union ≤1,5 %, donc conservatrice.
Ces garanties valent sous la loi gaussienne commune spécifiée, pas pour
une famille arbitraire de résidus Chronos.

Les intervalles Wilson 95 % portent sur les 99 évaluations **conditionnellement
au seuil commun estimé**. Ils n'incluent pas son incertitude. Celle-ci est
rapportée séparément par un intervalle d'ordres calculé avec la loi binomiale,
ici rangs 189..199 pour le quantile populationnel 97,5 %, et par les taux
obtenus aux deux extrémités. Ce dernier encadrement n'est pas un intervalle
conjoint à 95 %, ni un intervalle entre séries. Les nombreuses lignes secondaires
ne constituent pas une famille de découvertes confirmatoires.

## Résultats : limites générales et régime de spécialisation

![Puissance des quatre règles figées, tous les scénarios](../../result/shape_power_sizing_20261207T145628Z/review/shape_power_sizing.png)

### Énergie recentrée : effectif insuffisant dans ces scénarios

Taux de détection en pourcentage; chaque entrée repose sur 99 expériences.
Les variations non monotones restent visibles et ne motivent aucun réglage.

| Contexte | Alternative | N32 | N64 | N128 |
| --- | --- | ---: | ---: | ---: |
| London | échelle 0,25 | 3,03 | 1,01 | 4,04 |
| London | échelle 0,50 | 12,12 | 9,09 | 48,48 |
| London | covariance 0,30 | 1,01 | 1,01 | 1,01 |
| London | covariance 0,60 | 3,03 | 3,03 | 1,01 |
| London | t5 0,50 | 3,03 | 3,03 | 2,02 |
| London | t5 1,00 | 5,05 | 4,04 | 5,05 |
| Electricity | échelle 0,25 | 1,01 | 6,06 | 7,07 |
| Electricity | échelle 0,50 | 3,03 | 3,03 | 24,24 |
| Electricity | covariance 0,30 | 1,01 | 1,01 | 2,02 |
| Electricity | covariance 0,60 | 1,01 | 0,00 | 1,01 |
| Electricity | t5 0,50 | 1,01 | 3,03 | 4,04 |
| Electricity | t5 1,00 | 0,00 | 3,03 | 5,05 |

À N128, le meilleur cas énergétique London compte 48/99 détections, Wilson
[38,88;58,20] %, contre 24/99, [16,87;33,54] %, pour Electricity. Les maxima
de la sensibilité aux bornes du quantile nul restent 67,68 % et 46,46 %.
Les douze bornes Wilson supérieures restent sous 80 %. **L'idée que N128
suffirait pour atteindre 80 % avec cette énergie est réfutée dans ces lois
et ces profils fixes**, pas pour toute puissance de panel ou tout effet réel.

Sous covariance seule, les autres statistiques principales donnent 0–2,02 %
à N128; même le lag1 secondaire reste à 1,01–7,07 %. Les vrais contrastes de
covariance normalisés sont petits, mais non nuls : London 0,000336/0,000693,
Electricity 0,000254/0,000568. Les tableaux de structure pondérée distinguent
les grandes variations extrêmes de rho de la différence effectivement portée
par q et par rapport au token glouton. Ne pas interpréter le nom de l'amplitude
comme une taille d'effet énergétique constante entre contextes.

Sous t5, l'énergie reste à 2,02–5,05 % à N128. Les moments peuvent rejeter
jusqu'à 15,15 % malgré leurs vérités populationnelles nulles : la loi de bruit
du produit de covariances/variances change avec les queues et la normalisation.
Ce n'est pas une preuve d'un changement des moments, ni une attribution à la
copule. La standardisation, les partitions et les supports tardifs ne sont pas
recherchés à nouveau dans cette suite.

### Dispersion forte : spécialisation observée, transfert réel non établi

Sous échelle 0,50, le diagnostic de variance normalisé est beaucoup plus
puissant que l'énergie :

| Contexte | N | Variance : taux [Wilson 95 %] | Sensibilité au quantile nul | Règle fixe des trois |
| --- | ---: | --- | --- | ---: |
| London | 32 | 98,99 [94,50;99,82] % | 57,58–100 % | 58,59 % |
| London | 64 | 100 [96,26;100] % | 100–100 % | 100 % |
| London | 128 | 100 [96,26;100] % | 100–100 % | 100 % |
| Electricity | 32 | 40,40 [31,27;50,25] % | 7,07–58,59 % | 9,09 % |
| Electricity | 64 | 96,97 [91,47;98,96] % | 92,93–100 % | 92,93 % |
| Electricity | 128 | 100 [96,26;100] % | 98,99–100 % | 98,99 % |

Les deux règles fixes à N64 ont des bornes Wilson inférieures >80 % sous
cette alternative, conditionnellement à la calibration. Ce régime mérite
d'être décrit plutôt qu'effacé par le résultat négatif de l'énergie. En revanche,
échelle 0,25 à N128 donne 88,89 % pour la variance London mais une sensibilité
de calibration de **15,15–90,91 %**; Electricity donne 51,52 %. Le premier
point favorable isolé ne constitue donc pas une robustesse établie.

Les vrais contrastes de variance normalisés d'échelle 0,50 valent 0,09108
et 0,04885, contre 0,01757 et 0,01126 à 0,25. Ce sont des différences sous
une famille connue, pas des seuils d'importance pratique justifiés pour Chronos.
**Observé :** potentiel de mesure d'une dispersion forte sous ce modèle.
**Suggéré seulement :** utilité sur un régime réel de lois conditionnelles
dont le bruit serait correctement calibré. Les queues du cas London T000624
dans l'étude précédente restent précisément une difficulté pour ce transfert.

### Validation nulle : conserver le contre-exemple conditionnel

| Contexte | N32 énergie | N64 énergie | N128 énergie |
| --- | ---: | ---: | ---: |
| London | 6/99 = 6,06 % | 4/99 = 4,04 % | 1/99 = 1,01 % |
| Electricity | 4/99 = 4,04 % | 2/99 = 2,02 % | 4/99 = 4,04 % |

London N32 donne Wilson [2,81;12,60] %, au-dessus de 2,5 % à sa borne basse.
Le contrôle de rang est inconditionnel sur le tirage de calibration; il
n'assure pas que **chaque seuil réalisé** possède un taux conditionnel de
2,5 %. Avec 199 calibrations, cette variabilité est visible. Aucun seuil n'a
été retouché pour faire disparaître ce contre-exemple. La borne théorique
de rang ne doit pas être présentée comme une validation empirique de tous
les taux conditionnels. Les tableaux livrent les contrôles de chaque métrique.

## Portée, validation et arrêt

Deux profils fixes ne permettent ni prévalence entre séries, ni comparaison
causale entre datasets, ni puissance d'une synthèse équilibrée sur douze séries.
La nuisance est estimée dans d'anciens chemins puis figée; aucune garantie
n'est intégrée sur son estimation ou sur les résidus réels. Le nul est connu
gaussien, sans nouveau contrôle empirique poolé/glouton. Une absence de rejet
réelle reste indéterminée. Le seuil 80 % est un critère opérationnel proposé
avant cette suite, pas une définition d'effet appréciable.

Une référence réelle N128 demanderait 12800 chemins/fenêtre au lieu de 3200
à N32, soit quatre fois plus de chemins. Aucun temps d'inférence ni gain de
forecast n'est mesuré ici. Ces coûts supplémentaires ne sont pas justifiés
pour une collecte générique de forme sur la seule base du présent résultat.
Le régime de dispersion fort est conservé comme possibilité bornée; il ne
remplace pas une validation prospective ni une calibration robuste aux queues.

**538 tests offline passent en 194,97 s**, sans avertissement. Après ajout
de l'export des diagnostics secondaires déjà calculés, les sept tests ciblés
passent séparément en 7,59 s; les treize tests du handout passent en 4,79 s.
La suite complète précède cette seule extension de tableaux : ne pas additionner
ces exécutions comme des tests indépendants supplémentaires. **1152 contrôles
de reproduction passent**, écart maximal 9,95e-17, en 19,90 s : les deux premières
répétitions de chaque cellule/famille repartent de leurs graines. Les 5352
expériences ne sont pas toutes réexécutées. Aucun nouveau défaut scientifique
confirmé, ni modification du noyau historique de distances ou des anciens résultats.

Les artefacts comprennent le protocole figé et l'addendum secondaire, les
profils et vérités connues, les 48 CSV de simulation, 378 lignes de puissance,
seuils et précision, la figure, les graines, coûts, snapshots source et
commandes `REPRODUCE.md`. `complete.json`, `time_ledger.json`,
`delivery_verification.json`, `preservation_exit_receipt.json`, `GIT_HANDOFF.md`
donnent les comptes et empreintes définitifs sous la racine. Le handout global
inclut cette suite, la réanalyse précédente et tous les changements locaux;
aucune trajectoire brute n'est jointe.

**Une seule prochaine recommandation, non lancée :** revue scientifique et
rédaction bornée à 45 minutes, zéro modèle et zéro nouvelle expérience, pour
formuler la contribution de résolution numérique en conservant la forme
indéterminée et le régime synthétique de dispersion. Falsificateur : si
l'argument exige de transformer une non-détection en absence de forme, ou
un succès gaussien en validation Chronos, ne pas promouvoir cet argument.
Approbation explicite du chercheur requise. Aucune collecte ni suite automatique.
