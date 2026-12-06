# Note superviseur — géométrie et topologie, 4 décembre 2026

**Le pilote sauvegardé ne justifie pas une contribution centrale fondée sur
la topologie.** H1 est absent dans les24 nuages étudiés; H0 est exactement
une représentation MST. La géométrie normalisée donne un résultat de
retrieval favorable, mais fragile. [Rapport complet](FPA_WHITEBOX_TOPOLOGY_SPRINT.md),
[figure avec tous les contrôles](../../result/whitebox_topology_20261204/figures_v2/whitebox_topology_controls.png).

Le travail utilise huit séries déjà inspectées, quatre datasets, b0/4/9,
cinq candidats identiques par décision,120 états finaux et96 alternatives.
Aucune inférence ni trajectoire nouvelle. Les conséquences sont des W1
marginales moyennées sur22 pas strictement après le token imposé, normalisées
par l'IQR du contexte. Les deux blocs N20 sont distincts; la validation garde
toute une série, ou tout un dataset, hors apprentissage.

Les questions ont des réponses différentes :

- **RQ1, association : observée.** L2 des états corrèle avec la conséquence,
  mais la distance numérique entre tokens explique aussi fortement la
  géométrie : corrélation médiane des distances0,985 et R² descriptif médian
  de l'ajustement état~valeur numérique95,4% sur cinq points.
- **RQ2, information incrémentale : non établie.** Le RMSE primaire ne
  s'améliore pas avec L2/cosine, géométrie enrichie ou H0. Les contrôles
  numériques renforcés obtiennent0,281/0,279 en holdout série/dataset;
  ajouter la géométrie donne0,286/0,282. H1 n'apporte aucune variable non nulle.
- **Qualification positive à conserver.** La géométrie normalisée réduit le
  regret moyen de retrieval de0,219 à0,023 en holdout série. Elle gagne pourtant
  seulement2/8 séries, en perd3 et fait égalité3; le gain agrégé dépend surtout
  d'un token4095 délibérément extrême, q50≈1,1e-5, sur Electricity T000273.
  Avec les contrôles numériques ajoutés à la géométrie, le regret remonte
  à0,214 en holdout série; le résultat dataset reste favorable. Cette
  instabilité doit être expliquée, pas masquée par un choix de métrique.
- **RQ3, utilité de calcul : non démontrée.** Le surcoût historique des
  requêtes d'états est0,94s/série; la comparaison mass*L2 contre mass*saut
  retrouve7/8 choix identiques et des coûts composés3,33s contre2,40s.
  Il manque une comparaison prospective à temps total égal avec référence
  indépendante. Les conséquences conditionnelles et l'importance pondérée
  par probabilité restent séparées.
- **RQ4, mécanisme : hypothèse numérique prioritaire.** Les états reflètent
  largement l'ordre des bins; les résultats H0 sont des mesures de
  connectivité/isolation. Aucun mécanisme causal ou topologique non linéaire
  n'est établi. Cinq points sélectionnés ne permettent pas d'identifier une
  variété latente.

Les quatre blocs décodeur et la dimension384 sont vérifiés dans la
configuration. Les états intermédiaires n'avaient pas été sauvés. Un métrique
produit comparant les candidats **à l'intérieur de chaque couche** est
implémenté/testé; aucun état d'une couche manquante n'est inventé. La capture
réelle multicouche reste en attente de la fin du prompt et du plafond modèle.

La revue bibliographique distingue les grands nuages de réponses de Fay
(titre changé, ICLR2026), les nuages de tokens de question et le steering de
TIPS (titre changé), la topologie des signaux numériques de TopoCast, et la
géométrie locale Fisher des trajectoires cachées. Ces résultats LLM ne se
transfèrent pas automatiquement à Chronos. Détails et sources primaires
dans le rapport. La piste précédente d'information numérique et de perte par
regroupement reste une contribution **suggérée**, sans nouveau résultat
positif de ce pilote qui la remplacerait.

Une seule suite bornée proposée : huit mêmes séries, capture déterministe des
quatre blocs, zéro nouveau chemin, caps300s modèle/600s offline/0,05GiB;
arrêt si la parité échoue ou si le gain RMSE sur les contrôles numériques
n'atteint pas10% dans3/4 datasets. Proposition non exécutée; la fin des
instructions et le plafond doivent d'abord confirmer ce périmètre.
