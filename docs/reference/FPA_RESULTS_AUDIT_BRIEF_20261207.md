# Audit des résultats — note de réunion, 7 décembre 2026

Un défaut numérique du calcul des distances est confirmé et corrigé : la
formule de Gram perd de petits écarts entre grands vecteurs proches. Deux
régressions protègent ce cas et les doublons. Sur les données réelles,
640 matrices recalculées changent au maximum de 2,88e-9; les ratios par source
de 5,63e-13. Les 334 décisions face aux seuils historiques sont inchangées.
Les conclusions publiées restent stables à leur précision d'affichage.

La forme P12 reste indéterminée : 1,948 % contre des seuils empiriques
2,173/2,235 %. Une non-détection ne prouve pas une absence. Le calcul
gaussien exact explique une limite : à N128, le terme de centrage appris
est 56 à 146 fois plus grand que le signal énergétique populationnel des
alternatives de covariance testées. Ce terme appartient à l'estimand fini;
ce n'est pas un second bug. Les puissances antérieures concernent deux lois
spécifiées, sans garantie uniforme pour les continuations Chronos.

La niche dispersion reste observée dans les simulations : variance
100/96,97 % à N64 sous forte variation d'échelle. Son transfert réel reste
une hypothèse. La covariance et les queues ne sont pas écartées.

Les 6/99 rejets nuls London ne contredisent pas automatiquement le test de
rang : le risque conditionnel varie avec le seuil calibré. Avec 199 nuls,
son intervalle central théorique 95 % est 0,82–5,07 %, malgré une moyenne
2,5 %. Aucun seuil n'a été retouché; aucune garantie Chronos n'en découle.

Validation : 545 tests offline passent. Les 2312 contrôles historiques sont
reproduits avec le code historique. Après correction, 31 dépassent l'ancienne
tolérance stricte, écart maximal 3,4e-10, conservés comme divergences.
Le rejeu puissance passe 1152 contrôles. Tous les nuls n'ont pas été recalibrés.

Audit limité à 45 minutes, zéro inférence ou écriture Git; résultats anciens
préservés. Rapport complet, CSV et reçus dans le handout global audité.
Seule suite proposée : abstract/plan en30min, zéro expérience, approbation
chercheur; rejeter tout argument exigeant absence de forme ou transfert réel
du seul benchmark gaussien. Aucune suite lancée.
