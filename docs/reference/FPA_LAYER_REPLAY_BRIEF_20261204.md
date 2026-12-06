# Réunion superviseur — bilan du replay des couches, 4 décembre 2026

**Décision C : arrêter pour l'instant la piste géométrie/topologie comme
contribution centrale.** Le replay autorisé est terminé. Aucun travail modèle
supplémentaire n'est autorisé. Le [rapport complet](FPA_LAYER_REPLAY_SPRINT.md)
conserve les effets favorables, leurs contre-exemples et les coûts.

Nous avons repris les mêmes huit séries : Electricity T000273/T000030,
London T003110/T002478, Pedestrian T000047/T000052, Traffic T000505/T000037.
Aux positions0/4/9, les cinq candidats historiques donnent24 nuages,
120 requêtes et96 alternatives avec conséquences mesurées. Nous avons capturé
les quatre blocs décodeur de Chronos-T5-mini, largeur384, et l'état final
normalisé, après consommation du token imposé. Les888 contrôles de parité
passent, avec support q50 exactement identique. Le préfixe complet et un
encodeur partagé par série sont vérifiés.

L'expérience utilise les blocs indépendants N20 déjà sauvegardés, sans aucun
nouveau chemin. La cible principale est W1 sur les22 pas strictement après
la bifurcation, normalisée par l'IQR du contexte. Saut numérique direct,
écarts aux réponses persistante/AR1 et importance pondérée restent distincts.
Les régressions et normalisations sont ajustées sur les autres séries,
sans choix de couche selon les performances du test. Le classement porte
sur les alternatives d'un même préfixe, puis les résultats sont moyennés
par série. Les huit séries déjà inspectées ne constituent pas une confirmation.

| Résultat principal | Valeur observée |
| --- | --- |
| RMSE, jeu complet, exclusion d'un dataset | Numérique+géométrie simple .280244 ; bloc0 .272441 |
| Regret de sélection, même comparaison | .087095 → .019041, effet secondaire favorable |
| Après retrait du rare token influent | RMSE .256605 → .261453 ; regret .020378 → .022108 |
| Sans les24 extrêmes délibérés, même validation | Numérique seul RMSE .036197 ; multilayer .042642 |
| Gate ≥10% RMSE dans≥3/4 datasets | Échec de toutes les couches ; après retrait influent, G2 atteint0/4 |
| H0 / MST | Prédictions exactement identiques |
| H1 | Aucun intervalle positif dans les120 nuages normalisés de chaque pool |

Le token influent Electricity T000273/b0/4095 a q50≈1,1×10⁻⁵ et un saut
≈23,21 IQR. L'avantage de sélection ne permet donc pas une affirmation
générale sur les décisions plausibles fréquentes. Seulement45 des96
alternatives ont q50≥.05. La corrélation médiane entre distances numériques
et cachées est proche de.98 ; l'ordre numérique reste une explication
concurrente, pas une causalité démontrée. La médiane de concordance des rangs
de D entre les deux blocs N20 n'est que.4 : les labels ne sont pas exacts.
Le contrôle même-token partagé a une W1 médiane de.054158 IQR ;49/96 écarts
alternatifs du bloc1 ne le dépassent pas. Ce diagnostic dépendant n'est pas
un test de significativité.

Les exceptions restent visibles : le multilayer améliore légèrement le regret
en exclusion de série après retrait du token influent (.004709 → .003393),
mais détériore l'erreur continue et le résultat en exclusion de dataset.
L'écart à AR1 s'améliore dans un split et se dégrade dans l'autre. L'importance
pondérée est moins bien prédite que par les contrôles. Aucun de ces résultats
ne remplace la cible principale.

Coût réel : **15,81 secondes de processus modèle sur300 autorisées**, chargement,
parités et sauvegarde compris ; **zéro nouveau chemin**, aucune installation,
aucun téléchargement. L'acquisition et la description représentent environ
.986 seconde/série hors parités ; cela ne démontre aucun gain à coût égal.
Les408 tests offline passent en80,95 secondes. Le registre local détaille
tous les processus offline sous600 secondes, les tentatives interrompues,
la réserve de maintenance et la clôture après interruption. Git reste
entièrement sous le contrôle du chercheur ; aucun stage/commit/push effectué.

**Conséquence pour le papier :** conserver cette piste comme limite négative
documentée. La contribution suggérée reste la mesure de l'information
numérique conditionnelle et de sa perte lors du regroupement des branches,
avec les limites de généralisation et de coût déjà établies dans le
[sprint précédent](FPA_CENTRAL_CONTRIBUTION_SPRINT.md). Ni avantage de prévision,
ni mécanisme topologique, ni méthode plus efficace ne sont démontrés ici.

**Une seule suite proposée, non exécutée :** revue chercheur/superviseur de30min
des deux rapports pour choisir la revendication centrale, sans calcul ni
nouvelle inférence. Falsificateur d'une revendication de méthode/efficacité :
absence de bénéfice full-token transférable à coût total égal ou de nouveauté
défendable ; dans ce cas, cadrer le papier comme mesure/caractérisation.
Le chercheur décide du cadrage et de toute tâche ultérieure. Les rapports
historiques sont préservés ; aucune extension automatique.
