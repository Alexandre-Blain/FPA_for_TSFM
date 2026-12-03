# Audit des biais et des conclusions — 3 décembre 2026

**La conclusion précédente était trop générale.** Les résultats sauvegardés
montrent l'absence de gain primaire robuste **dans le pipeline de classement
log-Ridge testé**. Ils ne démontrent pas l'absence d'information FPA.
La question d'efficacité H2 à coût égal reste non résolue.

Audit du code, des choix statistiques et des conclusions de la campagne
H1/H2 du26–27 novembre, avec trois revues indépendantes et contrôles offline.
Le [rapport de campagne](FPA_INCREMENTAL_VALUE_AND_EVENT_SAMPLING.md) conserve
ses résultats d'origine et porte les corrections datées. Les campagnes
antérieures n'ont pas fait l'objet d'un nouvel audit brut exhaustif.

Branche `main`, HEAD audité `f34ccd4b5f0a34e62f83cdefba928aa1cd11901d`.
Preuves nouvelles : `result/bias_audit_20261203/` (AUDIT);
preuves d'origine : `result/incremental_campaign_20261126T132759Z/` (RUN).
Aucune inférence préentraînée, acquisition, modification de dépendances,
réécriture des résultats ni opération Git d'écriture. Les diagnostics sont
postérieurs à l'observation des résultats et ne deviennent pas confirmatoires.

## Problèmes qui changent l'interprétation

### 1. Haute — le test interne ne pouvait jamais rejeter à5%

Dans [le test H1](../../code/chronos_fpa/analysis/chronos_incremental_risk.py),
quatre blocs dataset donnent16 permutations exhaustives. La plus petite p
unilatérale possible vaut1/16=0,0625, même avec un avantage extrême; Holm
ne peut que l'augmenter. Le test H2 utilise également quatre blocs.
«Aucun test primaire significatif» est arithmétiquement vrai, mais ne constitue
pas une preuve défavorable : l'échec au seuil5% était imposé par le dessin.
Ce constat ne concerne pas le test Weather par64 IDs, dont l'indépendance
physique reste néanmoins inconnue. Les IC sont conditionnels aux modèles
ajustés et ne démontrent ni équivalence ni généralisation à d'autres datasets.

### 2. Haute — échec H2 du contrôle de coût et de la réduction équilibrée

Défauts déjà signalés, confirmés dans
[l'allocation](../../code/chronos_fpa/pipeline/chronos_incremental_h2.py) et
[l'ordre de préparation](../../scripts/data/prepare_chronos_incremental.py).
Le débit naturel figé était0,030981 s/chemin; le contrôle N480 ultérieur
mesure0,057735 s/chemin. Le MC primaire a reçu **1,879 fois le temps de Neyman**,
avec0% de paires dans la tolérance. Sa meilleure précision ne réfute donc
pas une efficacité à coût égal. La cause physique du changement de débit
n'est pas identifiée. Le secondaire N480 reste défavorable globalement à
Neyman, avec des exceptions par dataset; il ne remplace pas le primaire.

La réduction a suivi un ordre H2 groupé, alors que seul H1 avait été équilibré.
Résultat :9 London/9 Electricity/9 Weather/2 Traffic,11 sources à dix répétitions,
18 à une. Cela ne représente pas les36 sources prévues ou une population
générale. Les7 fenêtres non complètes demeurent préservées et exclues.

### 3. Modérée — la sonde de risque n'optimise pas l'estimand du classement

[Ridge](../../code/chronos_fpa/analysis/chronos_incremental_risk.py) vise une
approximation de E[log(1+L)|X], tandis que l'AURC mesure la perte brute L. Les classements
optimaux peuvent différer : A vaut0 avec probabilité0,9 et20 sinon;
B vaut toujours1. E[L] vaut2 contre1, mais E[log(1+L)] vaut0,304 contre0,693.
Même un apprentissage parfait sur le log classe alors A comme plus sûr.
L'inverse `expm1` ne restaure pas l'espérance arithmétique. Le classement
utilise les scores log non tronqués; les pertes numériques exportées utilisent
une transformation tronquée. Ce choix déclaré n'est pas une fuite de cibles.
Le contre-exemple prouve une limite théorique, pas sa responsabilité dans
chaque delta observé. M3 possède aussi49 coefficients contre35 pour M1 :
même famille/grille, mais capacité différente sur153 exemples d'entraînement.

### 4. Modérée — extrapolations et métrique numérique omises du récit

Sur Weather `T001428`, perte MASE réelle1,2145, M1 prédit718,18 et M3 prédit5,22.
La largeur d'intervalle vaut50,83 écarts-types d'entraînement. La MSE numérique
OOD est **8032,03 pour M1 contre0,4173 pour M3**, malgré le classement M3 moins
bon. Retirer cette même source, diagnostic uniquement, inverse la comparaison :
0,1140 contre0,1690. Les contrôles cheap et échelles donnent déjà0,2094 et0,3234
sur les64 sources : le bénéfice numérique apparent n'est pas spécifique à FPA.

Sur Electricity test `T000155`, les échelles contextuelles atteignent59,15 et
122,53 écarts-types train. Les sept sondes exportent une perte prédite nulle
pour une MASE réelle1,2688; les scores log M1/M3 sont−9,12/−6,76.
Cela expose une fragilité du prédicteur, sans prouver que cette source explique
le delta M3−M1. Ne pas confondre classement, prévision numérique de perte
et calibration probabiliste du TSFM. Aucun point n'a été retiré du primaire.

### 5. Modérée — résultat secondaire favorable insuffisamment rapporté

Le sous-ensemble préspécifié montre **M3−M1 Weather MAE/IQR =−0,11572 NEAURC**,
IC conditionnel95%[−0,37456;−0,03539], réduction AURC11,25%.
Il figurait dans `RUN/analysis_v2/H1_incremental_comparisons.csv`, mais pas
dans le récit. Le résultat complet est de signe opposé (+0,01926).
Les sondes sont réajustées sur80 train au lieu de153, avec32 tests OOD au lieu
de64 : cela montre une sensibilité à la population et à l'ajustement, pas une
validation primaire ou face au MC supplémentaire. Les comparaisons secondaires
multiples et ces IC conditionnels ne doivent pas être promus après sélection.

### 6. Modérée — contrôle du suffixe complet absent

[Les features](../../code/chronos_fpa/analysis/chronos_incremental_features.py)
utilisent bien22 coordonnées strictement post-fork. Toutefois, la sensibilité
sur tout le suffixe restant, demandée par AGENTS, manque : b0/b4 omettent9/5
coordonnées terminales; b9 atteint déjà la fin. Un effet tardif pourrait être
manqué; son existence n'est pas établie ici. Le protocole gelé fixed22 demeure
inchangé : aucune substitution silencieuse après observation des cibles.

## Autres corrections et limites

- **Null non apparié en N :** distances alternatives40/40, same-token40/20.
  Sous une même loi Bernoulli, W1 attendu vaut0,08893 et0,10918 (+22,8%)
  respectivement. Ce contre-exemple exact n'est pas une estimation du biais
  de nos données. Les nulls observés avertissent qualitativement du bruit;
  leur ratio n'est pas un effet corrigé du bruit.
- **Task B :** les probabilités des estimateurs sont moyennées sur dix
  répétitions pour11 sources et une pour18. Leur Brier correspond donc à des
  budgets hétérogènes, sans comparaison d'une seule estimation par ancre.
  Le Brier0,1561 de la référence indépendante N2000 reste inchangé.
- **Temps :** chargement amorti par lot, et non complet par fenêtre.
  Dans les29 fenêtres H2 finalisées,1 273,10 s sur29 897,83 s (4,26%) dépassent
  génération+setup et restent non attribuées par méthode. Ce coût commun
  n'explique pas le ratio1,879. Le dépassement historique du plafond16 h
  de24,883 s reste un échec; les petits gains n'ont pas de seuil d'utilité
  économique préétabli permettant de déclarer qu'ils «compensent» le coût.
- **Dépendance et exposition :** les IDs ne garantissent pas des stations
  indépendantes; plusieurs contextes sont fortement corrélés. Les fractions
  d'exposition potentielle publiées étaient groupées train/validation/test.
  Sur les cibles test seules : London84,6%, Electricity25,0%, Pedestrian85,7%.
  Cela ne prouve pas une appartenance effective au préentraînement.
- **Garde RNG corrigée :** le CPU Torch2.11 peut donner la même séquence
  multinomiale pour des seeds séparés par2³². L'ancien audit vérifiait seulement
  les seeds64 bits et scopes SHA. L'inventaire des30 225 objets finalisés trouve
  **zéro collision effective32 bits**. Le nouvel audit rejette ces alias et
  parle de scopes distincts, sans prétendre prouver l'indépendance statistique.
  Le sampler, les seeds historiques et les trajectoires n'ont pas changé.

## Contrôles et provenance

**Non observé :** nouvelle fuite de cibles test, erreur des valeurs AURC
primaires, erreur de poids q50/résidu/IS ou de conditionnement autorégressif.
Les deltas sauvegardés sont reproduits. Une énumération indépendante d'une loi
réellement dépendante de l'historique retrouve la même probabilité d'événement
avec les deux partitions, à3,33×10⁻¹⁶ près. Ces contrôles ne prouvent pas
l'absence de tout défaut. La suspicion d'une double soustraction d'horizon
pour l'exposition est réfutée par la carte locale épinglée : le split HF train
contient les séries complètes.

Reproduction : `AUDIT/h1/check_h1.py`, `AUDIT/h2/exact_oracle.py`,
`AUDIT/h2/quick_decomposition.py`, `AUDIT/h2/secondary_comparison.py`,
`AUDIT/check_rng.py`; sorties JSON/CSV voisines. Un inventaire exhaustif H2
lent a été interrompu et ne constitue pas une preuve de validation.
Les originaux des documents et de l'audit sont dans `AUDIT/provenance/`.
Le rapport sauvegardé ne perd pas sa provenance Git; les29 tables numériques,
figures, configurations et modules scientifiques demeurent inchangés.

Validation de cette itération : **322 tests offline réussis en237,58 s**,
dont les deux nouvelles régressions RNG; preuves dans `AUDIT/pytest.json` et
`AUDIT/pytest.log`. Les62 Markdown canoniques ont233 liens locaux valides.
Liens et hashes du handout contrôlés à la finalisation.
L'audit brut complet historique n'a pas été relancé ni son manifeste réécrit.

## Une seule suite proposée, non exécutée

Conserver le diagnostic offline d'appariement H2 déjà proposé : règle fixée
uniquement sur les temps/frontières des pools existants, mêmes événements et
sources. Plafond proposé2 h de travail,30 min CPU offline,0 s modèle.
Falsification : moins de80% de sources dans[0,8;1,25], ou absence d'un gain
RMSE≥10% avec IC de delta MSE entièrement négatif. Données déjà vues :
diagnostic exploratoire. **Revue et approbation chercheur avant exécution.**
La présente demande d'audit n'autorise pas ce nouveau calcul expérimental.
