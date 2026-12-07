# Audit des résultats — 7 décembre 2026

Mission autorisée : 45 minutes d'audit, départ 15:37:39 UTC, plafond
16:22:39 UTC; arrêt des nouveaux calculs scientifiques à 16:12:39 UTC.
Aucune inférence Chronos, nouvelle campagne Monte Carlo, dépendance ou écriture
Git. Les calculs nouveaux sont déterministes; les tirages rejoués utilisent
exclusivement des graines déjà exécutées. Racine de preuves :
`result/results_audit_20261207T153739Z/`. Les deux missions précédentes restent
intactes, avec leurs sources, sorties et conclusions datées.

## Verdict et impact

**Observé : un défaut de précision numérique est confirmé et corrigé.** La
formule de Gram des distances peut effacer une petite distance réelle entre
vecteurs éloignés de l'origine, ou attribuer une distance positive à des
doublons. L'impact sur les données présentes est minime : 640 matrices réelles
recalculées; changement maximal 2,88410e-9; changement maximal des ratios B/T
bruts par source 5,62300e-13. Les 334 comparaisons source/panel face aux seuils
historiques gardent leur décision. Les chiffres publiés et la conclusion P12
ne changent pas à leur précision d'affichage. Il ne s'agit pas d'une validation
de la précision pour toutes les échelles possibles.

**Observé : la forme P12 reste indéterminée.** Son B recentré/T brut =1,94844 %
reste sous les quantiles empiriques 2,17264 % et 2,23526 %. Aucun résultat
autorise à transformer cette non-détection en absence de forme. La faible
puissance de l'énergie est observée dans deux lois gaussiennes spécifiées,
pas démontrée uniformément pour les lois conditionnelles de Chronos.

**Suggéré : la spécialisation dispersion reste défendable.** Dans les
simulations antérieures, amplitude d'échelle 0,50, la variance atteint
100/96,97 % à N64, contre une énergie nettement moins puissante. Le transfert
aux continuations réelles reste une **hypothèse**. La covariance et les queues
à moments identiques ne sont pas invalidées par un benchmark négatif.

## Défaut confirmé, correction et régression

L'ancien noyau calcule `||x||²+||y||²-2*x@y`, puis tronque les valeurs négatives
avant racine. Cette soustraction de grands nombres proches perd les petits
écarts. Le cas adverse déterministe de deux chemins constants à 1e7 et
1e7+0,01 donne une distance RMS intra-token nulle au lieu de
0,00999999977648. Ce cas est un test de robustesse, pas l'échelle observée des
données réelles. Des doublons dans les rééchantillonnages rendent le problème
visible même à des échelles ordinaires.

Le noyau conserve le calcul matriciel, détecte les soustractions ambiguës à
l'échelle de l'arrondi et recalcule ces seules paires par différences directes,
par blocs bornés de 8192. Les statistiques U restent signées; aucune
troncature d'une estimation scientifique négative n'est introduite. Deux tests
protègent petite distance à grand décalage, doublons, blocs et distances
croisées. Les cinq nouveaux tests analytiques gaussiens couvrent également
lois isotropes, singulières, changement d'échelle et espérance de centrage.

Contrôle indépendant : 80 sous-matrices complètes en N, quatre sources dont
London T000624, deux supports, cinq méthodes et deux blocs. Écart maximal à
la distance littérale : ancien noyau 2,88409e-9, nouveau 4,62741e-13. Les 320
scores historiques sont aussi recalculés par sommes explicites indépendantes
(écart maximal 1,20043e-15). Les 378 lignes de comptes de puissance et Wilson
sont reconstruites depuis les CSV enregistrés. Voir `saved_result_checks_v3/`
et `active_audit.json`; les deux tentatives de développement précédentes sont
conservées et ne constituent pas les résultats actifs.

## Reproductibilité : distinguer code historique et code corrigé

Avec les sources historiques copiées à l'entrée, **2312/2312 contrôles passent**,
écart maximal 1,77636e-15. Les données et graines historiques sont donc
reproductibles avec leur implémentation d'origine.

Avec le noyau corrigé, **31/2312 contrôles échouent à l'ancienne tolérance
stricte** `rtol=3e-11, atol=1e-10`; écart maximal 3,39284e-10. Ils concernent
le bootstrap de résidus de la branche greedy P12, où des doublons sont
rééchantillonnés. Le critère n'a pas été relâché après observation. Cet écart
est une conséquence mesurée du correctif; il doit rester visible dans les
reçus. Les 334 décisions inchangées utilisent les seuils historiques fixes :
ce contrôle de sensibilité ne remplace pas un recalibrage complet de tous les
nuls. Ce recalibrage n'a pas été lancé pendant l'audit.

Le rejeu du dimensionnement avec le noyau corrigé passe **1152/1152 contrôles**,
écart maximal 9,95298e-17. Chaque famille/cellule rejoue seulement les deux
premières répétitions déjà enregistrées, pas les 5352 expériences entières.
Reçus : `historical_kernel_replay/`, `translation_seed_replay/`,
`power_seed_replay/`, `strict_reproduction_failures_after_intended_fix.csv`.

## Pourquoi le centrage domine certains signaux de covariance

Calcul nouveau, déterministe et postérieur aux résultats. Pour un vecteur
gaussien centré Z de covariance Σ, posons F(Σ)=E||Z||/sqrt(d). L'identité de
Laplace donne

\[
F(\Sigma)=\frac1{\sqrt{\pi d}}\int_0^1
\frac{1-\det(I+2[s/(1-s)]^2\Sigma)^{-1/2}}{s^2}\,ds.
\]

Le calcul utilise les valeurs propres et une quadrature Gauss–Legendre.
L'écart maximal entre ordres 256 et 512 sur dix matrices est 7,21645e-16;
ce diagnostic de convergence numérique n'est pas une borne d'erreur formelle.
Les cas isotropes/scalaires sont comparés à leurs expressions fermées.

Pour Mij=F(Σi+Σj), Mii=F(2Σi), et une moyenne apprise sur N chemins
indépendants pour chaque token, les distances hors diagonale sont multipliées
en espérance par sqrt(1+1/N). La distance intra-token ne change pas, car la
même moyenne apprise s'annule dans la différence. Ainsi,

\[
E\widehat B_{centre}=B_{population}
+(\sqrt{1+1/N}-1)\sum_{i\ne j}q_iq_jM_{ij}.
\]

La moyenne des deux directions de crossfit conserve cette espérance malgré
leur dépendance. Sous une translation pure gaussienne de covariance commune,
B populationnel=0 mais le second terme reste positif. Ce terme est une
propriété de l'estimand à centrage appris, **pas un second bug**. Crossfit
sépare apprentissage et évaluation; il ne fournit pas les centres de population.

À N128, pour les alternatives de covariance déjà simulées :

| Contexte | Amplitude | B populationnel/T | Terme de centrage / B populationnel |
|---|---:|---:|---:|
| London T001134 | 0,30 | 0,002819 % | 122,82 |
| London T001134 | 0,60 | 0,006142 % | 56,38 |
| Electricity T000268 | 0,30 | 0,002320 % | 145,88 |
| Electricity T000268 | 0,60 | 0,005391 % | 62,78 |

Ces changements de paramètres donnent donc des signaux énergétiques de
population très petits. Sous échelle 0,50, B/T populationnel vaut 0,27833 % et
0,19466 %, ce qui éclaire le régime plus favorable de dispersion. Les trente
espérances gaussiennes sont comparées aux moyennes déjà simulées : écart
maximal 2,05 erreurs standard Monte Carlo, diagnostic descriptif sans test
global ou correction de multiplicité. CSV :
`gaussian_expectations/gaussian_population_and_centering_bias.csv`.

Un contre-factuel déterministe remplace la covariance commune du nul par la
moyenne q des covariances alternatives. Dans ces cas précis, le changement de
covariance commune **augmente** le contraste moyen contre le nul original;
l'hypothèse d'un masquage par ce changement n'est pas confirmée. Seules les
espérances sont calculées : aucune puissance sous un nul recalibré n'est
inventée. Le benchmark initial concerne un nul paramétrique fixe, pas une
garantie uniforme sur toute famille composite de translations pures.

## Calibration : ce que signifie London 6/99

Avec M=199 nuls continus échangeables et le seuil au rang 195, le risque
conditionnel au seuil réalisé varie entre calibrations suivant Beta(5,195).
Sa moyenne est 2,5 %, son intervalle central théorique 95 % est
[0,82075 %;5,06630 %]. Pour une composante de la règle Bonferroni fixe des
trois métriques, le seuil est le maximum (rang 199), donc Beta(1,199), moyenne
0,5 %, intervalle [0,01272 %;1,83663 %]. L'union est bornée à 1,5 %
inconditionnellement, sans hypothèse d'indépendance des métriques.

La probabilité d'au moins six rejets sur 99 est 0,03830 si le risque était
fixé exactement à 0,025; en intégrant une calibration indépendante réitérée,
la loi bêta-binomiale donne 0,07197. Il ne s'agit ni d'un posterior ajusté aux
six rejets ni d'une preuve de validité des nuls empiriques Chronos. Ce résultat
réfute seulement l'idée que 6/99 contredit nécessairement le théorème de rang.
Les Wilson antérieurs conditionnent sur le seuil; l'incertitude du quantile
reste séparée. Aucun seuil n'a été retouché. Les mêmes calculs M399 sont
enregistrés dans `calibration_risk/` avec leurs hypothèses.

## Validité scientifique des comparaisons

- **Observé :** q50 est la mesure de mélange effective; p_sel non tronquée
  reste distincte. Préfixe greedy, intervention sur token généré et suites
  stochastiques restent distincts. Aucune inférence nouvelle ni modification
  du décodeur n'est revendiquée par cet audit.
- **Observé :** les supports sont strictement post-fork (1..22 et 15..22);
  le saut forcé J est exclu. Les résumés sur supports différents ne représentent
  pas le même estimand. Une moyenne de ratios n'est pas le ratio des moyennes.
- **Observé :** standardisé/T propre et recentré/T brut ont des unités et
  dénominateurs différents. Le succès brut de résolution K9 n'est pas une
  rétention de forme après soustraction du bruit.
- **Observé :** P12 et R20 diffèrent aussi par séries et N; R20 n'est pas une
  réplication prospective isolant l'effet de N. Deux profils fixes ne donnent
  aucune prévalence entre séries. Bootstrap de chemins finis ne crée pas de
  nouveaux tirages indépendants du modèle.
- **Observé :** un rejet momentiel sous t5 à mêmes moments peut venir de la
  loi de bruit/normalisation du score; il ne prouve pas une covariance
  populationnelle différente. Les lags secondaires restent exploratoires.
- **Hypothèse :** des statistiques dédiées à la covariance ou aux queues
  pourraient être pertinentes dans d'autres régimes. Le présent audit ne
  démontre ni leur puissance réelle ni leur efficacité à coût égal.

Formulation scientifique défendable : « Les continuations numériques
conditionnelles de Chronos présentent une dépendance au token et une perte
de résolution lors de la réduction de support. Après translation apprise,
le résidu P12 est compatible avec les contrôles de bruit étudiés. Des
simulations connues montrent une puissance limitée de l'énergie et une niche
plus favorable aux changements de dispersion. Ces résultats ne permettent
pas de conclure à l'absence de différences de forme réelles. »

## Tests, ressources et livraison

Suite complète offline : **545 tests passent, 156,33 s**, sans avertissement.
Tests ciblés noyau/math :29 passent en 2,06 s; tests math seuls5 en3,21 s;
tests du handout13 en3,92 s. Ces exécutions se recouvrent et ne s'additionnent
pas en nombre de tests distincts. XML et reçus effectifs dans la racine.
Les tentatives échouées sont conservées : découverte du défaut, erreur de
développement du comparateur indépendant corrigée, et rejeu strict après
correctif. Aucun résultat partiel n'est promu en contrôle réussi.

Les reçus `preservation_exit_receipt.json`, `time_ledger.json`,
`delivery_verification.json`, `complete.json` fixent les UTC et coûts finaux.
La préservation compare taille et mtime nanoseconde de 98977 fichiers
historiques, et SHA256 des sources d'entrée; ce n'est pas un rehash intégral
des données. Les anciens ZIP sont conservés avant rafraîchissement.

[Handoff global audité](FPA_GLOBAL_AUDITED_HANDOFF_20261207.md),
[note d'une page](FPA_RESULTS_AUDIT_BRIEF_20261207.md),
[handoff exécutif](../research/FPA_HANDOFF.md).
Le ZIP global contient sources finales de tous les changements non commités,
patch, propositions Git sélectives, protocoles, CSV, preuves de rejeu,
tentatives et ZIP de revue; pas les trajectoires brutes ou modèles.

**Une seule recommandation non lancée :** rédaction/revue d'un abstract et
plan Paper 1 en 30 minutes, zéro expérience ou modèle. Falsificateur : un
argument central nécessitant l'absence de forme ou la validation Chronos
d'un succès gaussien. Approbation explicite du chercheur avant cette étape.
L'audit s'arrête à la livraison; aucune campagne automatique.
