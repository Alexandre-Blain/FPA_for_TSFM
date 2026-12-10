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
[rapport](reference/FPA_SEQUENTIAL_CONTEXT_PANEL_20261210.md) et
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
Budget autorisé 4 h depuis 09:09:47 UTC ; consommation et limites au [rapport](reference/FPA_SEQUENTIAL_REAL_PILOT_20261210.md).
Racine `result/sequential_chronos_pilot_20261210T090947Z/`.
**STOP après livraison.** Aucun élargissement, nouvelle inférence ou reprise SGA.
Les anciens états ci-dessous sont historiques ; seule cette autorisation bornée
a supersédé leur STOP. La prochaine étape exige une décision du chercheur.
<!-- SEQUENTIAL_REAL_PILOT_END -->

<!-- SEQUENTIAL_NIGHT_20261209 -->
Dernière mission terminée : [validation nocturne des estimateurs séquentiels](reference/FPA_SEQUENTIAL_VALIDATION_20261209.md).
[Preuves](reference/FPA_SEQUENTIAL_MATH_20261209.md),
[pilote futur non autorisé](reference/FPA_SEQUENTIAL_PILOT_20261209.md),
[handoff](research/FPA_HANDOFF.md). Zéro nouvelle inférence ; STOP.
Les états précédents ci-dessous sont historiques.

<!-- SEQUENTIAL_NIGHT_END -->

<!-- SGA_NATIVE_PAIR_20261209 -->
Etat actuel : deux tests natifs Traffic455556 puis FRED-MD455555 lancés,
sans nos hooks de capture, sans plafond de calcul pour ces deux jobs seulement.
[Rapport](reference/SGA_TRAFFIC_FRED_20261208.md),
[handoff](research/FPA_HANDOFF.md). Aucun nouveau score complet au lancement.
Les etats suivants sont historiques.

<!-- SGA_ADVERSARIAL_AUDIT_20261209 -->
État actuel : [audit contradictoire SGA/Traffic terminé](reference/SGA_ADVERSARIAL_AUDIT_20261209.md).
CLI auteur1,640621 contre0,706 publié ; nouvelles trajectoires et nos calculs
concordants. Limites environnement/publication et variance explicites.
Zéro nouvelle inférence pendant l'audit ; campagne principale suspendue.
[Handoff](research/FPA_HANDOFF.md). Les états suivants sont historiques.

<!-- SGA_TRAFFIC_FRED_20261208 -->
Étape active autorisée : [Traffic puis FRED complets, trois graines](reference/SGA_TRAFFIC_FRED_20261208.md),
24h murales/20h worker/2Gio/12Gio ; arrêt après FRED. Calcul en cours, les
résultats de datasets complets seront distingués du pilote64ci-dessous.

<!-- SGA_PILOT_SCORING_20261208 -->
Dernier résultat : NEAURC1,382386 sur le lot Traffic64/graine455555, calculée
hors modèle ; bootstrap source std0,256300. Cohorte partielle, pas la ligne
complète du tableau. [Rapport](reference/SGA_NATIVE_PILOT_20261208.md).
STOP avant nouvelle inférence ; budget Traffic+FRED complet en attente.

<!-- SGA_NATIVE_PILOT_20261208 -->
# Pilote courant — Traffic64, SGA Mini

[Rapport du pilote natif](reference/SGA_NATIVE_PILOT_20261208.md).
Autorisation limitée au premier batch64, graine455555, deux N20, sans
consultation numérique des cibles ;20min murales/15min modèle/2Gio.
[Handoff](research/FPA_HANDOFF.md). Aucun élargissement automatique.
La préparation sans inférence ci-dessous est une phase historique distincte.
Pilote terminé et vérifié :789,515s worker,9,442Gio engagés. STOP avant extension.

<!-- SGA_PREPARATION_20261208 -->
# Préparation courante — SGA Mini, 14 datasets

[Rapport et coûts](reference/SGA_PREPARATION_20261208.md),
[configuration et commandes](../configs/sga_reproduction/README.md).
32 624 séries préparées, environnement isolé, zéro nouvelle inférence.
Audit des anciens chemins Traffic : code/métriques concordants, écart publié
non résolu. STOP pour validation du budget ; aucun lancement automatique.
[Handoff courant](research/FPA_HANDOFF.md). Les sections datées ci-dessous
restent la provenance des expériences antérieures.

<!-- SGA_VALIDATION_20261208 -->
# Latest completed validation — full Australian Electricity

[Scientific report](reference/FPA_SGA_VALIDATION_20261208.md).
Original-source pipeline checked on all5series; primaryNE1.476 versus paper
1.180±.591, fixed sensitivities1.440/1.167. Primary proximity gate fails;
no best-seed selection, no full-paper validation claimed.32offline tests pass.
[Current handoff](research/FPA_HANDOFF.md). Traffic gap remains unresolved.
STOP for researcher review; dated sections below preserve provenance.

<!-- SGA_PAPER_AUDIT_20261208 -->
# Latest completed audit — SGA paper reproduction, 8 December 2026

[Full scientific audit](reference/FPA_SGA_PAPER_AUDIT_20261208.md),
[French supervisor note](reference/FPA_SGA_PAPER_AUDIT_BRIEF_20261208.md).
No prior full-paper replication; authentic code/replay checks pass, but
new all861Traffic lastH24 NE1.695 contradicts reported0.706 under an
approximate environment. Cause remains unresolved; panel16 alone insufficient.
578offline tests pass. [Current handoff](research/FPA_HANDOFF.md).
STOP for researcher review; dated results below remain historical provenance.

<!-- SGA_RISK_NIGHT_NAV -->
# Latest completed campaign: SGA and real-risk prediction

[Scientific report](reference/FPA_SGA_RISK_NIGHT_20261207.md), [French one-page brief](reference/FPA_SGA_RISK_BRIEF_20261207.md).
64 new sources/four datasets; FPA alone beats SGA in a predefined secondary
contrast, primary incremental gain beyond passive controls remains unestablished.
No intervention-attribution or efficiency claim.567 offline tests pass;456
compact reproduction checks. [Executive handoff](research/FPA_HANDOFF.md).
STOP for researcher review; no automatic follow-up. Previous dated reports
below preserve historical findings and are not current execution instructions.
<!-- SGA_RISK_NIGHT_NAV_END -->

<!-- RESULTS_AUDIT_START -->
# Current audited global handoff -7 December2026

[Full audit](reference/FPA_RESULTS_AUDIT_20261207.md),
[GLOBAL current handoff](reference/FPA_GLOBAL_AUDITED_HANDOFF_20261207.md).
User-authorized45min,start15:37:39UTC,deadline16:22:39UTC. Gram precision
fix confirmed;640 real matrices recomputed,max2.88410e-9;334 decisions
against historical fixed thresholds unchanged.545 offline tests pass156.33s,
13 handout tests3.92s. Historical-source replay2312 pass; corrected-source
31 strict divergences/2312,max3.393e-10,documented; power1152 pass.
Full historical-null recalibration NOT run. Learned-centering term56-146x
population covariance energy atN128 in the specified Gaussian alternatives.
P12 shape indeterminate; known strong-dispersion niche retained. No Chronos
inference,new Monte Carlo campaign,dependency or Git write. Evidence:
result/results_audit_20261207T153739Z/,active_audit.json,REPRODUCE.md,
failed attempts,final receipts,global ZIP. Exactly one next recommendation:
30min abstract/outline,zero experiments,explicit researcher approval;
falsifier requiring absence-of-shape or real transfer from Gaussian success.
STOP. Older recommendations below are dated provenance, not run orders.
<!-- RESULTS_AUDIT_END -->

**Latest global handoff - 7 December 2026:** [ALL pending changes](reference/FPA_GLOBAL_UNPUSHED_HANDOFF_20261207.md), [power sizing](reference/FPA_SHAPE_POWER_SIZING_20261207.md), [French brief](reference/FPA_SHAPE_POWER_BRIEF_20261207.md). Both translation/shape and its authorized follow-up; no inference or Git writes. [Executive handoff](research/FPA_HANDOFF.md). Stop for researcher review.

**Previous completed task - 7 December 2026:** [offline translation/shape](reference/FPA_TRANSLATION_SHAPE_20261207.md), [French one-page brief](reference/FPA_TRANSLATION_SHAPE_BRIEF_20261207.md). P12 residual indeterminate under empirical centering-noise controls; low power documented. No new Chronos paths. [Handoff](research/FPA_HANDOFF.md). STOP for researcher review.

**Previous completed task —7 December2026:** [numerical-token specialization](reference/FPA_NIGHT_SPECIALIZATION_20261206.md),[French meeting brief](reference/FPA_SPECIALIZATION_MEETING_BRIEF_20261206.md).12-source prospective validation,full matrices and actual-cost boundary. [Handoff](research/FPA_HANDOFF.md). STOP for researcher review.

**Previous completed task —6 December2026:** [prospective resolution replication](reference/FPA_PROSPECTIVE_REPLICATION_20261206.md),[French meeting brief](reference/FPA_REPLICATION_MEETING_BRIEF_20261206.md). Resolution:replicated_in_this_panel;full-target efficiency:indeterminate. 20 new IDs,16 reused for benchmark;434 offline tests. [Executive handoff](research/FPA_HANDOFF.md). STOP for researcher review;earlier reports remain provenance.

# Documentation FPA / Chronos

**Earlier global handoff -5 December2026:** [all work absent from GitHub](reference/FPA_GLOBAL_UNPUSHED_HANDOFF_20261205.md).
All six pending research iterations,61 final dirty paths, exact status/remote SHA,
source snapshots/patches, test history, ignored-evidence inventory and selective
researcher-only staging guidance. No Git writes or new scientific computation.
Source bundle: `result/global_unpushed_handoff_20261205/GLOBAL_UNPUSHED_HANDOFF.zip`.
[Executive handoff](research/FPA_HANDOFF.md). Large raw artifacts remain local.


**Earlier completed framing review -5 December2026:** [paper framing review](reference/FPA_PAPER_FRAMING_REVIEW_20261205.md),
[French meeting brief](reference/FPA_PAPER_FRAMING_BRIEF_20261205.md).
Recommended direction: empirical numerical token dependence and branch-resolution
loss in Chronos-T5-mini. Concrete title, abstract, contribution/evidence matrix
and paper outline are ready for researcher review. No new scientific computations
or inference; full-token efficiency and novelty remain unresolved. Prior reports
are unchanged. [Current handoff](research/FPA_HANDOFF.md). STOP before any new task.


**Earlier completed bounded phase -4 December2026:** [final eight-source layer replay](reference/FPA_LAYER_REPLAY_SPRINT.md),
[French supervisor brief](reference/FPA_LAYER_REPLAY_BRIEF_20261204.md).
Decision C; stop geometry/topology as a central contribution for now.120 candidate
queries, four decoder blocks plus final norm,888 parity checks,15.809 model seconds,
zero new paths;408 offline tests pass. The incremental gate fails and favorable
early-layer retrieval does not survive the influential-candidate control. H0=MST,
no usable H1. No further inference authorized. [Current handoff](research/FPA_HANDOFF.md).
The [preceding saved-state report](reference/FPA_WHITEBOX_TOPOLOGY_SPRINT.md) is
preserved unchanged; its pending replay is now resolved by this separate report.

**Iteration precedente terminee -4 decembre2026 :** [information numerique et resolution des branches](reference/FPA_CENTRAL_CONTRIBUTION_SPRINT.md), [note superviseur](reference/FPA_CONTRIBUTION_SUPERVISOR_BRIEF_20261204.md).43 360 nouveaux chemins;392 tests. Pilote courant0/9 (extension arretee); reference complete adaptative5/5, avec information modeste et limites de regroupement. Precision prometteuse pour la cible grossiere, sans gain de prevision etabli. STOP pour revue chercheur. Les rapports precedents sont preserves.


Pour comprendre et reprendre le projet, lire **l'objectif, le statut puis le
handoff**. Les six documents actifs ci-dessous font autorité pour le workflow
courant. Les rapports et archives ne constituent pas des ordres d'exécution.

**Iteration precedente -3 decembre2026 :**
[propagation temporelle C2/C3](reference/FPA_TEMPORAL_PROPAGATION_SPRINT.md) et
[note française pour le superviseur](reference/FPA_TEMPORAL_SUPERVISOR_BRIEF_20261203.md).
320 sources H1,386 560 chemins sauvegardés vérifiés;107/320 choix rejettent
trois lois numériques simples sur bloc tenu à part, mais94/107 ont q50<1%.
101/107 viennent du token numériquement extrême délibérément inclus dans H1;
six des alternatives classées par probabilité. Pas de généralisation aux tokens courants.
L'extension tardive exploratoire conserve24 rejets ED. Direction3 suggérée,
zéro nouvelle inférence;374 tests passent. STOP pour revue chercheur.
Le [sprint B1 précédent](reference/FPA_DECISIVE_B1_SPRINT.md) reste **NO-GO**;
sa [note française](reference/FPA_SUPERVISOR_BRIEF_20261203.md) est préservée.
Le [sprint méthodologique précédent](reference/FPA_METHODOLOGICAL_SPRINT.md)
et les audits restent des références distinctes et préservées.

## Documentation active — docs/research/

| Question | Source de vérité |
| --- | --- |
| Quel est l'objectif scientifique ? | [Objectif et contributions candidates](research/FPA_NORTH_STAR.md) |
| Quel protocole utiliser ? | [Protocole expérimental](research/FPA_PROTOCOL_EXPLORATORY.md) |
| Qu'a-t-on réellement exécuté et appris ? | [Statut et limites](research/FPA_STATUS.md) |
| Où reprendre et quelle est la prochaine étape ? | [Handoff](research/FPA_HANDOFF.md) |
| Quelles décisions ont été validées ? | [Journal chronologique](research/FPA_DECISIONS.md) |
| Comment travailler entre chercheur, Codex et ChatGPT ? | [Workflow](research/README_WORKFLOW_V2.md) |

La **campagne H1/H2 du26–27 novembre2026 est terminée** :320 H1 et29 H2 complets,
audit et320 tests validés lors de la campagne. Aucun gain primaire robuste
démontré par le classement log-Ridge testé; cela n'établit pas l'absence
d'information FPA. L'[audit du3 décembre](reference/FPA_BIAS_AND_CONCLUSION_AUDIT.md)
précise résultats secondaires favorables, limites des tests et erreurs de portée.
Appariement primaire H2 manqué et dépassement de temps restent explicites.
Revue chercheur avant toute suite.
L'autorisation originale, ses plafonds et son arrêt sont conservés dans
[la tâche courante](../codex-prompts/CURRENT_TASK.md).

## Documentation de référence — docs/reference/

- **[Rapport historique : propagation temporelle, masse et limites](reference/FPA_TEMPORAL_PROPAGATION_SPRINT.md)**.
- **[Note historique pour la réunion du7–11 décembre](reference/FPA_TEMPORAL_SUPERVISOR_BRIEF_20261203.md)**.
- [Sprint B1 précédent : mécanisme et gate NO-GO](reference/FPA_DECISIVE_B1_SPRINT.md),
  [note française préservée](reference/FPA_SUPERVISOR_BRIEF_20261203.md).
- [Sprint précédent : comparaison méthodologique M1–M7](reference/FPA_METHODOLOGICAL_SPRINT.md).
- **[Campagne précédente : valeur incrémentale et estimation d'événements](reference/FPA_INCREMENTAL_VALUE_AND_EVENT_SAMPLING.md)**.
- **[Audit du3 décembre : biais, erreurs et portée des conclusions](reference/FPA_BIAS_AND_CONCLUSION_AUDIT.md)**.
- [Itération exploratoire précédente, terminée](reference/FPA_EXPLORATORY_BENCHMARK_AND_FINDINGS.md).
- [Lot précédent terminé : baselines directes et N60](reference/FPA_EXTENDED_BATCH_REPORT.md).
- [Analyse précédente : précision MC du pilote](reference/LOCAL_PILOT_OFFLINE_ANALYSIS.md).
- [Rapport original : pilote multi-séries et calibration](reference/LOCAL_PILOT_REPORT.md),
  [sélection, tests et preuves](reference/LOCAL_PILOT_EVIDENCE.json).
- [Hypothèses et explications concurrentes](reference/FPA_HYPOTHESES.md),
  [sources scientifiques](reference/FPA_REFERENCES.md).
- [Définitions des métriques](reference/CHRONOS_METRICS.md),
  [audit mathématique](reference/CHRONOS_MATH_AUDIT.md),
  [contrats techniques](reference/FPA_TECHNICAL_GATES.md).
- [Benchmark Prompt 2](reference/BENCHMARK_REPORT.md),
  [preuves originales](reference/FPA_PROMPT02_EVIDENCE.json),
  [addendum de sérialisation N20](reference/FPA_PROMPT02_EVIDENCE_ADDENDUM.json),
  [tests de ce benchmark](reference/FPA_PROMPT02_TESTS.txt).
- Rapports scientifiques : [Phase 1](reference/CHRONOS_PHASE1.md),
  [Phase 2 terminée](reference/CHRONOS_PHASE2.md),
  [Phase 3 : contrôles offline et ancien design](reference/CHRONOS_PHASE3_DESIGN.md).
- [Guide pratique](reference/README_CHRONOS.md),
  [structure du code](reference/PROJECT_STRUCTURE.md),
  [tests](../tests/README.md), [figures](reference/CHRONOS_FIGURES_GUIDE.md).

## Archives — docs/archive/

[Anciens travaux et preuves de maintenance](archive/) : plans remplacés,
prompts terminés, notes historiques et audits. Ils conservent leur provenance
et ne gouvernent pas le travail actuel. Les anciens chemins dans les manifestes
figés décrivent leur instantané d'origine. Les données et résultats n'ont pas
été déplacés.

## Transmission à ChatGPT

`docs/chatgpt-handout/CHATGPT_HANDOUT.md` et `docs/chatgpt-handout.zip` sont
des copies locales jetables, ignorées par Git. Les régénérer avec :

```powershell
.venv/Scripts/python.exe scripts/maintenance/prepare_chatgpt_handout.py
```

Le générateur exporte les documents actifs et les références nécessaires,
avec des liens vérifiés. **Les archives ne sont pas exportées automatiquement.**

