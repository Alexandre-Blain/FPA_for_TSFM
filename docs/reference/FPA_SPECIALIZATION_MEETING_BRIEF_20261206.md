# Note de réunion — spécialisation numérique, 6–7 décembre 2026

**Le gain de résolution est reproduit ; l'avantage d'estimation reste indéterminé.**
Sur 12 nouvelles séries originales, trois dans chacun des quatre datasets,
les quantiles numériques à neuf groupes conservent **87,78 %** de la dépendance
énergétique complète, contre **22,61 %** pour top-probabilité. Le gain est de
**1,726 point de B/T**, intervalle source à 95 % **[0,927 ; 2,663]**, positif sur
**12/12 sources et 4/4 datasets**. Cette dépendance complète vaut seulement
**2,65 % de T** : la rétention ne représente pas autant de variance future expliquée.

- **Un contrôle pratique fait mieux :** la DP numérique pondérée conserve
  **94,23 %**. Elle était prévue comme contrôle ; le candidat quantile reste celui
  choisi avant les nouvelles données. Sur R exploratoire, quantiles et DP retenaient
  respectivement 90,82 % et 90,16 %, contre 16,11 % pour top.
- **Même cible B_G :** le mélange forcé par quantiles a une RMSE corrigée
  **26,80 % plus élevée** que HT naturel centré, à 15,015 contre 15,214 secondes.
- **Cible B complet :** le quantile est un proxy biaisé, avec une amélioration
  ponctuelle de **12,62 %**, mais aucun avantage établi. L'intervalle descriptif
  du gain est **[−99,58 % ; 56,98 %]**, conditionnel aux MSE positives
  (79,74 % des bootstrap). Pour B_G, il est [−188,47 % ; 53,84 %], fraction
  définie 70,19 %. Les MSE négatives sont conservées dans un export séparé.
  Les 12 sources respectent la bande de coût relative.
- **Oracle tenu à part :** 94,33 % de rétention, contre 86,41 % pour quantiles
  sur exactement le même estimateur U ; ni borne globale ni politique de déploiement.
- **Potentiel temporel :** les 18 issues et les contrôles sont publiés. Sur P,
  la sensibilité moyenne de early8 atteint **14,49 %**, contre **3,08 %** pour late8.
  Le ratio idéal sqrt(1−S) concerne E[Z] par source, avant coûts ; il ne promet
  ni amélioration de B ni gain de prévision.
- **Allocation seule :** oracle empirique régularisé **+11,55 %** de gain RMSE
  moyen face à uniforme, mais règle q-proportionnelle **+11,85 %**. Ces diagnostics
  utilisent des pools finis ; aucun avantage de déploiement n'est démontré.

La coordonnée forcée est exclue ; les références couvrent tout q50, avec deux
blocs N32 par token. **272 360 nouveaux chemins** sont sauvegardés, dont
**262 824 prospectifs** ; le benchmark réutilise les mêmes 12 identités.
Les **87 847 fichiers historiques** contrôlés gardent leurs tailles et mtimes.
Le défaut confirmé de labels fractionnaires est corrigé sans changer les anciens
résultats entiers. La dernière suite complète passe **503 tests**, puis le nouveau
test d'export des frontières passe séparément. **52 CSV** du sous-ensemble prospectif
déclaré sont reproduits octet par octet ; les huit pipelines n'ont pas tous été
réexécutés pendant la reprise.

Calcul modèle : **147,35 minutes**. Les plafonds cumulés de calcul sont respectés.
La pause demandée puis la reprise explicite prolongent le temps calendaire au-delà
des huit heures initiales ; la collecte s'était terminée avant l'échéance initiale.
La reprise ne réalise aucun nouveau tirage Chronos. Un checkpoint et b0 seulement,
sources potentiellement corrélées, références N32 et nouveauté non établie limitent
la portée. Aucun gain de forecasting, calibration ou causalité n'est revendiqué.

[Rapport complet](FPA_NIGHT_SPECIALIZATION_20261206.md),
[résumé machine](../../result/specialization_night_20261206T181706Z/specialization_result_summary.json),
[matrices compactes](../../result/specialization_night_20261206T181706Z/compact_token_matrices.zip).
Le reçu de livraison donne le chemin, la taille et le SHA256 du handout vérifié.

**Une seule suite proposée, non lancée :** revue de cadrage scientifique de
**45 minutes**, zéro nouveau tirage et zéro nouvelle expérience. Examiner un papier
centré sur la résolution numérique des lois conditionnelles et la frontière
coût/précision. Falsificateur : gain non robuste aux sources influentes ou entièrement
couvert par une antériorité proche. Revue du chercheur et approbation explicite avant
toute nouvelle expérience.
