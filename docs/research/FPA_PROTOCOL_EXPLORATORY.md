<!-- CONTEXT_PANEL_20261210 -->
## Terminé : extension bornée du pilote D0:8, 10 décembre 2026

London T002788 (64/64) réutilisé ; Electricity Hourly T000091 (58/64) et
Traffic T000289 (24/64) arrêtés proprement au plafond de temps. Total :
146 paires extérieures, 2 336 suffixes conditionnels et 58 400 positions.
Les D observés sont positifs ; les RSE descriptives sont 16,85 %, 20,98 % et
42,54 %, sans IC calibré ni inférence de population. Parités réelles, audit
des entrées/seeds et revue indépendante des deux premières unités par contexte
passent. Analyse sans nouveaux appels modèle.

Temps modèle cumulé avec le pilote : 1 793,03/1 800 s. **18 tests ciblés hors
ligne passent en 5,83 s.** Résultats, décompositions, reçus et limites dans le
[rapport](../reference/FPA_SEQUENTIAL_CONTEXT_PANEL_20261210.md) et
`result/sequential_context_panel_20261210T101322Z/`.
Résultats partiels préservés ; aucun retry, quatrième contexte ou nouveau run
n'est autorisé. STOP pour revue du chercheur.
<!-- CONTEXT_PANEL_END -->

<!-- SEQUENTIAL_REAL_PILOT_20261210 -->
## Terminé : pilote naturel D0:8 — 10 décembre 2026

**Observed** : 64/64 paires, 128 préfixes et 1 024 suffixes conditionnels ;
25 600 nouvelles positions, un contexte London Smart Meters T002788, H32.
D = 0.021696397, SE Monte Carlo descriptive =
0.0036553772. Parité réelle et audits passent dans leur
périmètre ; aucun gain de risque réel ni généralisation déduit d'un contexte.
658 tests pass/6 skip ; 22 ciblés finaux et 13 handout pass, avec recouvrement.
Budget autorisé 4 h depuis 09:09:47 UTC ; consommation et limites au [rapport](../reference/FPA_SEQUENTIAL_REAL_PILOT_20261210.md).
Racine `result/sequential_chronos_pilot_20261210T090947Z/`.
**STOP après livraison.** Aucun élargissement, nouvelle inférence ou reprise SGA.
Les anciens états ci-dessous sont historiques ; seule cette autorisation bornée
a supersédé leur STOP. La prochaine étape exige une décision du chercheur.
<!-- SEQUENTIAL_REAL_PILOT_END -->

<!-- SEQUENTIAL_NIGHT_20261209 -->
## Variante autorisée : validation synthétique du 9–10 décembre 2026

La mission hors modèle distingue préfixes naturels intégrés, préfixes greedy
historiques, cible fixe sur tout l'horizon et propagation stricte. Définitions,
indépendances et facteurs dans l'[annexe](../reference/FPA_SEQUENTIAL_MATH_20261209.md).
La grille figée, achevée, est sous
`result/sequential_validation_night_20261209T223952Z/`.
Ces définitions ne constituent pas une autorisation d'inférence Chronos.

<!-- SEQUENTIAL_NIGHT_END -->

## Dated result-audit clarification -7 December2026

Confirmed Gram cancellation repaired by direct differences for ambiguous
pairs; signed U remains signed. Historical outputs not rewritten. Old-source
parity, corrected-source sensitivity and full null recalibration are distinct;
only first two completed here. For independent Gaussian centers learned onN,
off-diagonal mean distance inflates bysqrt(1+1/N), within-token unchanged.
Positive centering term is part of finite-N estimand, not a bug. Fixed-null
known-law power is not uniform composite-null or real Chronos power.
[Derivation and actual limits](../reference/FPA_RESULTS_AUDIT_20261207.md).

## Dated offline variant - completed 7 December 2026

The translation/shape reanalysis uses U diagonals without self-pairs, cross-fitted centers learned on independent blocks, exact token-before-group q50 mixtures and fitted whole-vector nulls. The authorized 90-minute follow-up sizes the same centered-U statistic and fixed moments under known Gaussian/scale/covariance/t5 laws, two manifest-order profiles, N32/64/128, independent calibration/evaluation seed scopes. Its finite-MC rank tests, conditional Wilson intervals and separate calibration quantile precision are not population inference or real-law validity guarantees. Historical V/cross definitions below remain unchanged. [Translation report](../reference/FPA_TRANSLATION_SHAPE_20261207.md), [power-sizing report](../reference/FPA_SHAPE_POWER_SIZING_20261207.md). Both tasks complete; no new run is authorized by this protocol.

Dated variant — completed6 December2026 night specialization:exact numerical-token groups K3/5/9/17,primaryK9 strict22,2xN32 exhaustive prospective references12original IDs,q50,C512/H32,b0;exact group-mixture forcing and same-target/full-proxy cost estimates. Scope,pre-outcome freezes and technical cost amendment:[report](../reference/FPA_NIGHT_SPECIALIZATION_20261206.md). This authorizes no further run and changes no historical definition.

## Dated variant — completed prospective replication,6 December2026

The researcher explicitly authorized the separately bounded full-token replication:all positive-q50 first-token strata,2xN64 references,20 context-only new IDs;16-source/eight-repetition same-B_full benchmark after outcome-blind cost sizing. C512/H32,b0,strict22,J separate;full31 suffix secondary. This dated variant supersedes the older selected-token/N20 cap only for this completed mission. Exact frozen statistical definitions,independent pilots/references,time/cost conventions and deviations:[report](../reference/FPA_PROSPECTIVE_REPLICATION_20261206.md),`result/replication_prospective_20261206/protocol.json`. It does not authorize new runs or change historical estimands. Generic/historical definitions below are preserved.

# Définitions expérimentales — Chronos H32

**Variante autorisée le26 novembre 2026 :** la campagne H1/H2 emploie les
estimands de distance ci-dessous, avec le dessin et les événements spécifiques
du [rapport courant](../reference/FPA_INCREMENTAL_VALUE_AND_EVENT_SAMPLING.md)
et de `configs/chronos_incremental/campaign_v1.json`. H1 : sparse0/4/9,
cap5, deux N20 par loi, nullN20 et naturel3N20. H2 : stratification exhaustive
et première déviation b0..4, références indépendantes et allocations figées.
Ces variantes sont explicitement autorisées par le chercheur. Les sections
de collecte dense et CPD ci-dessous définissent les pilotes historiques et
n'imposent aucune collecte dense/CPD supplémentaire à cette campagne.

Ce document est la source des définitions scientifiques. L'autorisation
d'exécution est distincte : [tâche courante](../../codex-prompts/CURRENT_TASK.md)
et [décisions](FPA_DECISIONS.md). L'[état d'exécution](FPA_STATUS.md) est distinct
des définitions; le protocole seul ne déclenche aucune inférence.

## Modèle et unités

Chronos-T5-mini `amazon/chronos-t5-mini`, révision
`bd6a4fde8403b8469acd0abd52852b29dbe61c7b`.
Contexte **512**, horizon **32**, positions d'intervention **b0..9**.
Hiérarchie : dataset → série originale → fenêtre → position → ensemble → trajet.
Les fenêtres d'une même série et les tokens d'une même fenêtre ne sont pas des
réplications indépendantes entre séries.

## Échantillonnage

- **N20** continuations par token imposé; référence greedy et contrôle greedy
  indépendant utilisent des flux aléatoires distincts.
- **q50** : masque des tokens numériques valides, température 1, top-k 50,
  top-p 1. Les égalités au seuil top-k sont conservées : le support peut
  dépasser 50 IDs. **p_sel** est la softmax valide non tronquée, stockée séparément.
- Sélection greedy d'abord, puis q50 décroissant et ID croissant en cas
  d'égalité; arrêt à **90 %** de masse ou **8 tokens incluant greedy**.
- Le résidu contient toute la masse q50 positive non sélectionnée. Si elle
  est positive, un ensemble N20 tire son premier token conditionnellement au
  résidu, puis reprend q50 ordinaire. Poids sélectionnés + résidu = 1.
- Le décodeur conditionne toujours sur tous les tokens précédents. Caches,
  batching et replay doivent conserver la loi et le support de sampling.
- Conserver les chemins numériques **et** tous les IDs de tokens, paramètres,
  préfixes, probabilités, graines, échelles et hashes.

## Distances et saut direct

Pour un préfixe greedy fixe et un token imposé à b, comparer les lois des
coordonnées **b+1..31**, en excluant le token imposé. Rapporter séparément
le saut signé J et |J|. Exporter deux supports : suffixe restant complet
(longueur 31..22) et **premières 22 coordonnées strictement post-fork**.

W1 : distance empirique marginale exacte à chaque horizon, puis moyenne sur
le support déclaré. ED : V-statistique
`2 E rho(A,B) - E rho(A,A') - E rho(B,B')`, avec
`rho(u,v)=||u-v||_2/sqrt(L)`, diagonales incluses, sans racine finale.
Les [définitions détaillées](../reference/CHRONOS_METRICS.md) et
[l'audit mathématique](../reference/CHRONOS_MATH_AUDIT.md) complètent ces conventions.

Rapporter valeurs brutes et divisées par l'IQR du **contexte**. Une échelle
invalide entraîne exclusion/diagnostic, sans normalisation de remplacement.
Le contrôle indépendant same-token fournit un niveau de bruit, pas un seuil
universel ni un test à lui seul. Aucun score composite nouveau.

## Lois d'issues fixes P0..P15

Même issue sur toute la fenêtre : écart absolu à la trajectoire greedy figée,
soit au terminal Y31, soit moyen sur les huit coordonnées 24..31; division
par l'IQR du contexte. Seuils : **0.05, 0.10, 0.25, 0.50, 1.00**.
Conserver aussi les valeurs continues.

- P0..P9 : mélange des ensembles conditionnels, pondéré par q50, résidu inclus.
- P10 : réutilisation de la référence greedy imposée à b9.
- P11..P15 : **N60** continuations directes indépendantes depuis chaque préfixe.
- Calibration : tirages directs N60 supplémentaires à P0, P9 et P10.

L'identité théorique `P(t,greedy)=P(t+1)` ne signifie pas égalité bit à bit de
deux échantillons indépendants. La réutilisation induit de la covariance.
Les erreurs Monte Carlo conditionnelles ne sont pas des intervalles de
confiance entre séries; les estimateurs changent de variance à P10/P11.
Ne pas conclure à une rupture structurelle sur cette seule frontière.
Aucun ajustement BEAST/PELT n'est lancé par ce protocole.

## Sélection, conservation et interprétation

Définir et figer population éligible, origine, règles, strates représentative
et diversité, graines et exclusions **avant** les nouveaux résultats FPA.
La sélection et l'échelle n'utilisent que le contexte, jamais le futur ni
un score FPA favorable. Conserver les clusters de séries et l'exposition
antérieure; un contexte déjà étudié n'est pas une nouvelle réplication.

Privilégier la capture exhaustive faisable; distinguer clairement ce qui est
capturé immédiatement et reconstructible par replay. Aucun trajet/token
essentiel n'est supprimé. Les objets incomplets restent invisibles aux analyses.
Les [contrats techniques](../reference/FPA_TECHNICAL_GATES.md) décrivent les tests.

Comparer les effets à J, q50, p_sel, entropie, bruit same-token, propagation
numérique et géométrie des bins. Inspecter les deux ensembles pour la morphologie.
Les résultats du petit pilote seront descriptifs, sans prévalence de population.
La réplication historique Stage A **H64/N50 seed2718** reste séparée et non exécutée.
