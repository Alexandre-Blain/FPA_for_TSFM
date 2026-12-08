# Validation SGA sur un dataset complet — 8 décembre 2026

**Observed : la chaîne locale utilisant les fonctions originales est vérifiée ;
la proximité du chiffre primaire reste insuffisante selon notre critère fixé
avant calcul.** Australian Electricity complet,5séries, Chronos-T5-Mini,
contexte512, dernierH48, N20, BF16CPU, un lot5 comme le dernier/premier lot
auteur lorsque la cohorte contient moins de64séries. Aucun nouveau dataset,
poids ou paquet installé. Mission rapide début12:18:43UTC, plafond opérationnel
60min jusqu'à13:18:43UTC, science jusqu'à13:03:43UTC, modèle≤30min.
Le chercheur a demandé « ok do it try to do it fast » ; ces plafonds sont
notre choix opérationnel conservateur, pas une durée imposée par lui.

## Résultats gardés intégralement

| Source / graine | NEAURC médiane20 | Écart-type bootstrap source, procédure auteur |
|---|---:|---:|
| Papier, Mini / Australian Electricity |1,180|0,591|
|455555, primaire fixée avant calcul |**1,476309**|0,481759|
|455556, sensibilité fixée |1,439834|0,517355|
|455557, sensibilité fixée |1,167142|0,676273|

Hasard=1 ; plus petit est préférable. Le chiffre primaire est celui de la
graine de base du code public, pas celui qui ressemble le plus au tableau.
Notre critère descriptif, fixé avant inférence, était un écart absolu≤0,10
et le même côté du hasard. L'écart primaire0,296309 **échoue** au premier
critère ; les trois graines sont toutes du même côté du hasard que le papier.
La troisième ne peut pas remplacer rétrospectivement la primaire.

La référence est le [tableau6 de la prépublication](https://arxiv.org/pdf/2609.28582v1#page=21).
Le ± publié est un écart-type source rapporté, pas un intervalle de confiance
sur la graine ni une tolérance de reproduction. Une compatibilité visuelle
avec cette bande très large ne suffit pas à valider le benchmark. Avec cinq
sources et trois pools sur les mêmes sources, nous n'avons pas15observations
indépendantes. Le seuil0,10 est une exigence pratique descriptive, pas un test
statistique issu de la publication.

![Validation complète et sensibilité aux graines](../../result/sga_validation_20261208T121843Z/review_assets/sga_validation_complete5.png)

## Pourquoi ce dataset et ce qui a été exécuté

Australian Electricity est le plus petit dataset complet du papier déjà
disponible localement. Le parquet contient exactement5IDs, tous conservés,
sans exclusion technique. Chaque source utilise ses48derniers pas :
T000000/1/4, origine230688 (28février2015) ; T000002, origine232224
(1avril2015) ; T000003, origine230736 (1mars2015). Fréquence30minutes,
saisonnalité48. Les dates de fin diffèrent entre sources ; elles ne sont
pas alignées sur la source la plus courte. Le choix dépend de disponibilité,
complétude et coût, avant les nouveaux résultats. Les exports ERCOT/FX
mentionnés par un ancien inventaire ne sont plus présents aux chemins
indiqués ; cet inventaire n'a pas été traité comme preuve de données disponibles.
Les petits panels ÉlectricitéHourly/Weather antérieurs ne sont pas substitués
au dataset Australian Electricity du tableau publié.

Les deux appels par graine sont réellement exécutés : prévision ponctuelle
via inference_once_batch → ChronosPipeline.predict_quantiles → predict →
ChronosModel.forward ; trajectoires/entropies via inference_multiple_batch
et la génération HF native. Le code officiel Chronosv2.2.2 et les fonctions
SGA au commit03d8133912c4e5c813cae084ca5f5358d7e5a206 sont chargés depuis
leurs corps AST non modifiés. Les sources publiques, licences, URLs et SHA
sont archivés. Pas d'installation d'une bibliothèque Chronos différente.

Les deux appels utilisent20trajectoires et la même graine par lot, comme le
code auteur ; ils sont couplés. Sur les trois graines, leurs tokens sont
identiques. Les600chemins calculés correspondent à300trajectoires
d'incertitude (5sources×3graines×20), recalculées dans le passage ponctuel.
Ils ne constituent pas600tirages indépendants. Les14400positions des pools
d'incertitude sont conservées.
Des EOS existent dans le support natif à certaines positions, mais aucun
token spécial n'est émis ici. Cela ne prouve pas une identité globale entre
la loi native et notre q50 à masque numérique. Les deux appels n'ont pas été
remplacés par un partage de pool décidé après résultat.

Le constructeur auteur est appelé par son interface complète __call__, avec
sérialisation des graphes, puis SGA.__call__, AURC/NEAURC et bootstrap_std.
Les statistiques GluonTS originales seasonal_error et absolute_scaled_error
sont exécutées avec tableaux masqués et saisonnalité48, avant agrégation
par source. La précision de cette évaluation a été figée avant ouverture des
cibles dans analysis_version.json ; elle n'a pas été choisie selon le score.
Les prévisions et marqueurs sont hashés avant la lecture des cibles scellées.

## Contrôles indépendants et erreurs techniques

Les tokens, masques et échelles du tokenizer original égalent exactement
notre version locale sur les5contextes. Les décodages numériques des300
trajectoires égalent aussi la version locale. Le test offline couvre en plus
tous les4096IDs à cinq échelles, les contextes nuls/manquants, l'entropie
connue, les offsets de graine, le decoder-start et les paramètres de génération,
la MASE masquée et le comportement de la métrique sur pertes constantes.

**32tests ciblés offline passent** en10.20s (suiteJUnit8.91s) :8contrôles de
source originale/atomicité,11tests SGA existants et13tests handout. Ils se
recouvrent avec les contrôles antérieurs et ne s'ajoutent pas aux578tests de
la suite complète du précédent audit, non relancée ici. Aucun modèle préentraîné
n'est chargé par ces tests.

La revue indépendante recalcule12lignes de métriques,15graphes via une
programmation topologique distincte et14400entropies. Écarts maximums :
métriques1.33e-15, graphes8.53e-14,
entropies0. Les hashes des checkpoints sont vérifiés.

Une erreur du nouveau collecteur plaçait le dossier temporaire dans un parent
différent de sa destination. Le garde-fou a refusé la publication après le
premier tirage complet. Le snapshot intact a été copié avec vérification de
tous ses SHA, puis publié atomiquement ; aucun tirage n'a été refait. Les deux
autres graines ont seules été générées lors de la reprise. La correction est
protégée par un test de publication/reprise qui vérifie les octets finalisés.
Versionsv1/v2, analysev3 et livraisonv4 sont conservées. Deux erreurs de
préparation, sans appel modèle, sont aussi consignées : source randomness
absente de l'ancien cache partiel puis dépendance d'un helper inutilisé.
Ces erreurs techniques ne sont pas des défauts mathématiques de SGA.

## Ce qui reste différent de la publication

Cette exécution est plus fidèle que l'ancienne adaptationH32 : dataset complet,
bonne origine/H48, médiane20 auteur, BF16, lot complet5 et graine de lot0,
classes Chronos originales, vrai chemin génération→graphe→erreur→métrique.
Nous n'avons cependant pas reproduit l'environnement historique : CPU au lieu
du GPU déclaré, Transformers/Torch actuels, révisions originales de poids et
données non identifiées. Les packages GluonTS/OmegaConf/dtaidistance ne sont
pas installés ; nous utilisons les statistiques originales pour les données
finies, un accès de configuration dict/attribut, un adaptateur de sérialisation
NetworkX et le DTW précédemment validé indépendamment sur480cas. Le chargeur
HF local fournit les poids figés déjà présents. Ces substitutions sont explicites.

Le tableau ne fournit pas la MASE absolue permettant de comparer directement
la qualité de nos prévisions aux sorties de publication. Les MASE/MAE sont
exportées dans sga_validation_forecast_quality.csv ; leur calcul est vérifié,
mais leur reproduction au chiffre auteur ne peut pas être affirmée. Le code
public postérieur à la v1 n'identifie toujours pas le pipeline exact du tableau.

## Interprétation et conséquence pour FPA

**Observed :** même ordre de grandeur et même direction au hasard sur ce
petit dataset ; critère primaire de proximité échoué ; une graine de sensibilité
est proche du papier, sans sélection. Chaîne locale à fonctions originales
vérifiée dans ce périmètre, pas une reproduction exacte du benchmark.
**Suggested :** le sampling peut contribuer aux écarts sur cinq séries.
**Hypothesis :** une sélection de graines ou de résultats par les auteurs
est possible, mais non démontrée. Le statut de prépublication ne constitue
pas une preuve ; le tableau inclut même cet échec de SGA face au hasard.
**Refuted :** choisir notre seule graine1,167 et annoncer une reproduction
réussie serait une validation indépendante suffisante. Les résultats complets
restent publiés et aucune modification n'a cherché à atteindre1,180.

Cette validation ne résout pas Traffic : l'essai861H24 du précédent audit
reste à1,695 contre0,706 publié. Elle ne transforme pas le gain FPA local8,25%
en supériorité sur la SGA publiée. Les rapports et données précédents restent
inchangés ; aucune nouvelle expérience FPA n'a été lancée.

## Reproduction, livraison et arrêt

Racine result/sga_validation_20261208T121843Z/ : mission/cohort/sprint_plan,
references et reçus, inputs/cibles séparés, source_versions, collection complète,
prédictions verrouillées/evaluation, revue indépendante, tests XML, tentatives,
REPRODUCE.md, GIT_HANDOFF.md, ledger et reçus finaux. Les poids/datasets bruts
ne sont pas inclus dans le ZIP compact ; les600chemins calculés restent locaux.
[Handout global actualisé](../chatgpt-handout.zip).
[État Git, raisons et propositions sélectives](../../result/sga_validation_20261208T121843Z/GIT_HANDOFF.md).
main, HEAD avant commit chercheur23759535e477a993ea1773ad7d0142bd85e17fe7,
18chemins déjà modifiés/nouveaux à l'entrée, aucune écriture de l'index ou de
Git. Nouveau SHA inconnu tant que le chercheur n'a pas committé.

**Une seule recommandation suivante, non lancée :**45min maximum pour un
dataset complet plus informatif, FRED-MD, modèle≤15min après mesure de
faisabilité mémoire/débit. Le tableau6 donne NE0,380±0,044 pour Mini.
Figer deux graines et un critère descriptif d'écart primaire≤0,10 avant calcul ;
falsificateur : écart>0,10 ou signe incohérent persistant, sans sélectionner la
meilleure graine. L'autorisation suivante devra inclure explicitement le
téléchargement de ce dataset absent localement ; aucun lancement présent.
STOP à cette livraison, dans le plafond choisi pour la demande rapide.
