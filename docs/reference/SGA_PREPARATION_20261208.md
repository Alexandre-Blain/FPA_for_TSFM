# SGA Mini : préparation des 14 datasets et diagnostic Traffic

8 décembre 2026. **Préparation autorisée, zéro nouvelle inférence.**
Début 17:09:15 UTC (18:09:15 Luxembourg), plafond 60 min, arrêt impératif
18:09:15 UTC. La durée finale figure dans `complete.json` de la racine
`result/sga_preparation_20261208T170915Z/`.

## Livrable et autorisation

Le chercheur a approuvé la préparation/chiffrage local, les téléchargements
nécessaires et un environnement distinct. Périmètre : Chronos-T5-Mini,
14 datasets complets, SGA seule, graines 455555/455556/455557. Le but de
l'audit est d'expliquer les différences avec la publication ; la dispersion
entre trois graines est un contrôle descriptif. **Le benchmark modèle n'a
pas été exécuté et la reproduction des tableaux n'est pas encore réalisée.**

Les 14 moyennes et écarts-types de référence ont été vérifiés directement
dans le [tableau 6 Mini](https://arxiv.org/html/2609.28582v1#A2.T6), légende
sous le tableau. La conversion en NEAURC divise les valeurs imprimées par 100.
Le HTML de la table et `paper_reference_verification.json` sont conservés.

## Données et coût proposé

**Observed :** 14 datasets préparés, **32 624 séries éligibles à la génération**,
15 fichiers source totalisant 214 717 497 octets. Les fenêtres, cibles et
échelles saisonnières ont été reconstruites une seconde fois avec les helpers
auteur : valeurs float32, ordre des séries/canaux et échelles concordent
exactement. Aucun sous-échantillonnage de séries ni remplacement de dataset.
Les exclusions du chargeur sont enregistrées ; le filtrage des MASE non finies
appartiendra à l'évaluation, après la génération de toutes les séries éligibles.

| Ordre / dataset | Séries | H | Scénario rapide (h) | Scénario lent (h) |
|---|---:|---:|---:|---:|
| 1 Traffic | 862 | 24 | 1,07 | 6,78 |
| 2 FRED-MD | 107 | 12 | 0,07 | 0,42 |
| 3 Australian Electricity | 5 | 48 | 0,01 | 0,08 |
| 4 CIF 2016 | 72 | 12 | 0,04 | 0,28 |
| 5 Car Parts | 2 674 | 12 | 1,66 | 10,52 |
| 6 ETT Hourly | 14 | 24 | 0,02 | 0,11 |
| 7 Hospital | 767 | 12 | 0,48 | 3,02 |
| 8 M1 Monthly | 617 | 18 | 0,58 | 3,64 |
| 9 M3 Quarterly | 756 | 8 | 0,31 | 1,98 |
| 10 M4 Yearly | 23 000 | 6 | 7,15 | 45,26 |
| 11 NN5 Daily | 111 | 56 | 0,32 | 2,04 |
| 12 NN5 Weekly | 111 | 8 | 0,05 | 0,29 |
| 13 Tourism Yearly | 518 | 4 | 0,11 | 0,68 |
| 14 Weather | 3 010 | 30 | 4,68 | 29,61 |
| Total, trois graines et deux passes | 32 624 | variable | **16,54** | **104,73** |

Ces durées sont des **extrapolations**, pas un intervalle de confiance ni un
benchmark du nouvel environnement. Le scénario rapide extrapole les 639,248 s
de génération FP32 de l'ancien Traffic ; le lent extrapole les 283,359 s du
contrôle BF16 H48 sur cinq sources, chargement/tentatives compris. Le nouveau
batch64, les contextes courts, les bibliothèques et les effets thermiques
peuvent donner des durées hors de ces scénarios. Le scénario majoré de
planification (lent ×1,5 +300 s/dataset) vaut environ **158,26 h** ; ce n'est
pas une borne garantie. Traffic+FRED seuls représentent environ **1,14–7,21 h**
avant marge, **10,98 h** dans le scénario majoré.

Le calcul prévu représente 3 914 880 chemins calculés et 38 320 080 positions
de prévision. Les deux passes partagent leurs graines : ce ne sont pas autant
de tirages indépendants. Les tableaux bruts sont estimés à 2,35 Go ; une
enveloppe de stockage proposée de 18,77 Go couvre aussi JSON/graphes et marge.
Le superviseur propose une limite mémoire de 12 Gio sur ce PC de 16,60 Go.
Le disque disposait d'environ 320 Go libres après préparation. Estimations
par dataset et formules : `cost_estimate.json`.
L'estimation de stockage intégrée au premier marqueur de préparation des
données est intermédiaire ; `cost_estimate.json` la remplace en comptant
aussi les probabilités top20. Le marqueur des données finalisées est préservé.

ETT contient 14 canaux de deux fichiers : ce ne sont pas 14 sources physiques
indépendantes. Trois graines ne constituent ni un test de variance précis,
ni une inférence confirmatoire entre séries corrélées.

## Fidélité, environnement et artefacts

- Code auteur intact : commit `03d8133912c4e5c813cae084ca5f5358d7e5a206`.
  Données HF figées à `eeecad0b82a8c237e212ce6f8d1abecb513e2cec` ; ETT au
  commit `1d16c8f4f943005d613b5bc962e9eeb06058cf07`.
- Poids Mini déjà présents, révision
  `bd6a4fde8403b8469acd0abd52852b29dbe61c7b`, fichiers vérifiés. Aucun nouveau
  modèle, entraînement, cloud ou GPU externe.
- Environnement Python 3.12 sous `environment/`, 18 pins auteur ciblés,
  Torch 2.9.1+cpu, Transformers 4.57.6, Chronos 2.2.2 ; `.venv` FPA conservé.
  Versions transitives exactes et snapshot des nouveaux sources archivés.
- Adaptation Windows explicite : `manager.py` importe un écrivain TSV fondé
  sur `fcntl`. Seul le corps original de `bootstrap_std` est chargé par AST,
  sans changement de formule ; nos sorties sont atomiques en JSON.
  La roue dtaidistance expose un avertissement ABI NumPy pour une extension
  optionnelle ; le `dtw.distance` Python utilisé par le code auteur fonctionne
  et sa parité sur les chemins sauvegardés est vérifiée. Aucune accélération C
  n'est revendiquée.
- Le wrapper observe les retours du `generate` original sans changer les
  arguments ni l'objet retourné. Il conserve immédiatement tokens et top20
  probabilités traitées, puis trajectoires numériques et sorties auteur.
  Logits complets, probabilités non tronquées et activations : **non capturés**.
  La politique native auteur n'est pas renommée q50 à masque numérique FPA.

Le gel comprend `panel.json`, `author_sources.json`, `model_snapshot.json`,
`datasets/*/complete.json`, `window_provenance/*/complete.json`, les versions,
`source_snapshot/` et `ready_for_budget.json`. Les marqueurs/checksums sont
vérifiés avant exécution. Les propositions de budget sont explicitement non
approuvées et liées au hash de cette préparation. Les premiers marqueurs de
préparation intermédiaire restent dans `readiness_versions/` ; les essais
de tests en échec sont conservés, sans aucun tirage modèle.
Les 15 raw sont aussi archivés sous `raw_archive/`, hors du cache HF,
avec comparaison des empreintes. L'éviction du cache ne détruit donc pas les
sources ; un cache présent mais corrompu reste un échec, pas une substitution
silencieuse par une copie valide.

## Diagnostic Traffic effectué sans modèle

**Observed :** mêmes fichiers raw, mêmes contextes et ensembles de20trajectoires
pour les861séries finies de l'ancien contrôle, rejoués dans l'environnement
auteur épinglé.

- Entropies recalculées depuis les probabilités top20 : écart maximal
  1,78×10⁻¹⁵.
- Scores graphe auteur vs sauvegarde et port local : écart maximal
  5,69×10⁻¹⁴ ; NEAURC auteur **1,695276391674**, contrôle indépendant identique
  à l'arrondi.
- Échelles saisonnières natives float32 vs anciennes : écart maximal
  4,07×10⁻⁹. Leur substitution ne change aucun nombre de nœuds de graphe
  et laisse les scores identiques à l'arrondi.
- MASE GluonTS native vs ancienne : écart maximal 4,97×10⁻⁷ ; la NEAURC reste
  **1,695276391674**, loin du **0,706** publié.

**Refuted dans ce périmètre :** un écart de graphe, d'entropie ou de métrique
sur ces mêmes trajectoires expliquerait le passage de 1,695 à 0,706.
Cela ne valide pas toute l'implémentation pour toutes les entrées.
**Suggested :** il faut maintenant tester la génération et le protocole.
L'ancien essai complet utilisait CPU FP32, batch1, bibliothèques actuelles
et retirait avant génération la série constante T000181 ; la référence native
préparée conserve les 862 séries, batch64/offsets auteur et BF16. Une seule
modification ne peut pas être déclarée cause sans comparaison contrôlée.
**Hypothesis :** révisions auteur historiques ou éléments non publiés peuvent
aussi contribuer. Le code public est postérieur au papier ; aucune sélection
de résultats par les auteurs n'est établie.

Preuves : `offline_traffic_audit/complete.json` et
`offline_traffic_scale_loss_audit/complete.json`, tableaux par série et graphes.
Ces relectures ne produisent aucun nouveau tirage Chronos.

## Lanceur, contrôles et gate

La configuration est `configs/sga_reproduction/panel_v1.json`. Préparation :
`scripts/runs/prepare_chronos_sga_reproduction.py`. Contrôle/exécution :
`scripts/runs/run_chronos_sga_reproduction.py`.
Les commandes exactes sont dans le README de configuration et dans
`result/sga_preparation_20261208T170915Z/REPRODUCE.md`.

Le superviseur utilise un Windows Job, un verrou exclusif, un budget obligatoire
lié au gel, une limite murale, une limite de processus modèle et une limite
d'artefacts. Un budget interrompu conserve sa réservation si sa durée finale
est inconnue. Les stages pilote et campagne ont des budgets distincts.
Chaque passe est finalisée atomiquement, avec hashes. La reprise relit les
passes finalisées sans retirer de chemins ; un raw incomplet est préservé et
demande récupération hors modèle avant tout nouveau tirage de cette passe.

Après validation du budget de campagne : Traffic puis FRED sur trois graines.
Suspendre l'élargissement si `abs(mean(NEAURC des trois graines) - 0,380)>0,10`
pour FRED ; même règle pour toute autre référence non-Traffic. Traffic seul
peut rester discordant. Toute non-conformité bloque aussi la suite. Primaire,
deux sensibilités, moyenne et bootstrap source restent séparés ; aucune graine
choisie pour rejoindre la publication.

**Tests réellement exécutés :** suite FPA complète : 593 réussis, 4 ignorés,
3 avertissements de publication Windows, 140,97 s. Les 4 tests nécessitant
l'environnement auteur sont exécutés dans celui-ci : 20 tests ciblés réussis
(recouvrant la suite FPA), avec avertissements GluonTS/NetworkX.
Ils utilisent une génération factice, sans poids préentraînés : captures,
graines, fenêtres, saisonnalités, décodage, entropies, graphes, métriques,
budget, arrêt au second dataset, intégrité et interruption entre les passes.
Le pilote factice est aussi vérifié sans lecture des cibles. Les XML successifs
sont conservés ; la durée ciblée finale est donnée par son XML de livraison.

## Livraison et recommandation unique

Statut, décisions réelles et handoff sont actualisés ; handout régénéré.
Branche `main`, HEAD avant commit chercheur
`8021b88436cd52c0e8fbeb2ed004adf6ca01ad48`. Index, commits et remotes intacts.
État exact, raisons des fichiers et staging sélectif proposé dans
`result/sga_preparation_20261208T170915Z/GIT_HANDOFF.md`.
Le prochain SHA est inconnu avant votre commit. Données, environnement,
checkpoints, PDF, manifestes, résultats et ZIPs restent ignorés.
Les gels successifs des sources/données sont conservés dans readiness_versions ;
le dernier est daté dans ready_for_budget.json. La durée totale, clôture
documentaire et contrôles compris, est donnée dans complete.json.

**Une seule suite recommandée, non lancée :** pilote des 64 premières séries
Traffic, graine primaire, deux passes auteur, sans ouvrir les cibles.
Budget proposé : **20 min murales, 15 min de processus modèle, 2 Gio de sorties**.
Les checkpoints seront réutilisables par la campagne ; aucune NEAURC du pilote
ne sera utilisée pour choisir des paramètres. Falsificateur de faisabilité :
dépassement du budget, capture/non-conformité ou incompatibilité mémoire.
Il faudra alors revoir le chiffrage avant extension, sans réduire tacitement
le panel. **Approbation explicite requise ; arrêt à cette livraison.**
