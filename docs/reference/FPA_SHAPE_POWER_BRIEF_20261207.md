# Puissance et spécialisation — 7 décembre 2026

**Verdict : augmenter à N128 ne suffit pas pour l'énergie de forme générale.
Une spécialisation aux fortes différences de dispersion fonctionne dans les
modèles simulés; son transfert à Chronos reste à établir.**

Suite hors ligne autorisée, plafond 90 minutes. Deux premiers contextes du
manifeste P12 : London T001134 et Electricity T000268. Poids q50 complets,
b=0, 22 pas après le token forcé, deux blocs N32/64/128. **5352 expériences
mathématiques terminées, aucun nouveau tirage Chronos.**

**Observé — énergie :** à N128, puissance maximale 48,48 % sur London
(Wilson 95 % : 38,88–58,20 %) et 24,24 % sur Electricity (16,87–33,54 %).
Toutes les alternatives d'échelle, covariance et t5 restent sous la cible
opérationnelle de 80 %. Cela ne démontre pas une absence de forme réelle;
la conclusion P12 précédente reste indéterminée.

**Observé — spécialisation :** sous changement d'échelle 0,50, la variance
atteint 100 % et 96,97 % à N64, puis 100 % dans les deux profils à N128.
La règle fixe des trois diagnostics atteint aussi 100/92,93 % à N64. Le
cas d'échelle 0,25 est moins robuste. Les changements de covariance et t5
restent difficiles; les lags 1/4/8 ne renversent pas le diagnostic.

**Limite scientifique :** calibration gaussienne connue, 199 nuls et 99
évaluations/scénario, profils historiques figés. Wilson conditionne sur le
seuil; son incertitude est séparée. Le contrôle nul London N32 rejette
6/99 fois : ne pas revendiquer 2,5 % conditionnellement pour chaque seuil.
Deux profils ne mesurent ni la puissance d'un panel de douze séries, ni
la validité sous les queues réelles. Un rejet momentiel de t5 ne prouve
pas une modification des moments, conservés par construction.

**Validation :** 538 tests offline réussis; sept tests ciblés puis treize
tests du handout réussis séparément. 1152 contrôles de reproduction passent.
Résultats historiques préservés, aucune dépendance ou écriture Git.
[Rapport complet](FPA_SHAPE_POWER_SIZING_20261207.md).

**Seule suite proposée, non lancée :** 45 minutes de revue/rédaction,
zéro nouveau calcul scientifique, pour cadrer la résolution numérique et
ses limites. Falsificateur : un argument qui nécessite de convertir la
non-détection en absence, ou le succès gaussien en validation Chronos.
Approbation explicite du chercheur requise; pas de collecte automatique.
