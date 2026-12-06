# Final bounded layer replay — 4 December 2026

**Decision C is best supported: the apparent advantages are sensitive to rare
extremes, numerical controls and limited candidate coverage. Stop this
white-box geometry/topology branch for now.** No tested layer or predefined
multilayer representation clears the frozen continuous-prediction gate.
Favorable early-layer retrieval estimates remain visible below. This is an
exploratory conclusion on eight repeatedly inspected sources, not proof that
hidden states contain no useful information.

The earlier [saved-state topology report](FPA_WHITEBOX_TOPOLOGY_SPRINT.md)
is preserved unchanged. This replay resolves its pending intermediate-layer
feasibility question. The [information/coarsening contribution](FPA_CENTRAL_CONTRIBUTION_SPRINT.md)
remains **suggested**; these results neither validate it nor establish a
forecasting, calibration, causal-mechanism or sampling-efficiency benefit.
The [French supervisor brief](FPA_LAYER_REPLAY_BRIEF_20261204.md) gives the
meeting version.

## Authorization, cohort and provenance

NEW=`result/whitebox_layer_replay_20261204/`. The exact final sections7–15
are preserved in NEW/`AUTHORIZED_REQUEST.txt`. The researcher explicitly
authorized one replay of the same eight sources, **300 cumulative model-process
seconds,600 additional offline seconds and zero new sampled paths**. Only
the pinned local Chronos-T5-mini was permitted. No download, dependency
change, training, cloud, new dataset or cohort expansion occurred.
No further model inference is authorized after this replay.

| Dataset | Original-series IDs | Forks/source | Labeled alternatives/source |
| --- | --- | --- | --- |
| Electricity | T000273, T000030 | 0,4,9 | 12 |
| London | T003110, T002478 | 0,4,9 | 12 |
| Pedestrian | T000047, T000052 | 0,4,9 | 12 |
| Traffic | T000505, T000037 | 0,4,9 | 12 |

Exact window/context/snapshot hashes are in NEW/`preflight/sources.json`.
Preflight verifies the previous sealed root's175 file hashes and eight raw
snapshots containing340 saved ensembles/9,664 paths, including data beyond
the particular N20 labels used here. Every candidate/reference task ID is
matched to the original independent sampling blocks. There is no Weather
source. The cohort was reused from white-box feasibility, not sampled anew.

Each of24 decisions has the original five q50-selected tokens: greedy,
three probability-ranked alternatives and one deliberately distant numerical
token. Thus there are120 candidate queries and96 labeled non-greedy
alternatives. These are not the complete q50 support. Only45 alternatives
have q50≥.05. No consequences are fabricated for other tokens or inferred
from residual-mixture labels.

Three prospectively frozen pools use the same candidates for every method:
all96;95 after excluding only Electricity T000273/b0/token4095; and72 after
excluding all24 deliberate extremes. Exclusion changes both the representation
cloud and train/evaluation rows. Every prefix retains at least three labeled
alternatives. Cloud sizes are five, four at the single excluded decision, or
four throughout the third pool. We compare methods within each pool; a
cross-pool score change does not isolate a geometric mechanism.

## Representations, conditioning and parity

Pinned revision: `amazon/chronos-t5-mini` at
`bd6a4fde8403b8469acd0abd52852b29dbe61c7b`; four encoder blocks, four decoder
blocks, width384. Configuration, generation configuration and local weight
hashes were verified before loading. CPU float32, eager attention, one thread,
evaluation/inference mode; no stochastic generation.

The frozen architectural layer set is **all four decoder blocks0–3**, with
the final post-stack-normalization representation reported separately.
`BlockCapture` copies each `decoder.block[i]` forward `output[0]` without
returning a replacement. Full sequences `[4,b+2,384]`, input embeddings,
final normalized states, final-query logits, decoder IDs, tokenized encoder
inputs/masks and contexts are saved in eight finalized window directories.
The analyzed point is the last position **after consuming the forced token**;
its logits predict b+1. Decoder input is start token0, all prior greedy
tokens, then the candidate. A parent KV cache also contains that full history.
One encoder forward per source is independently observed and shared.

All **888 named parity checks pass**: original root q50 and separate p_sel,
cached/full-prefix block outputs, final states and logits, hook-on/off logits,
post-token q50 and old final-state/logit replay. q50 support equality is exact.
Block outputs0–2 equal the corresponding hidden-state tuple entries; applying
the final stack norm to block3 exactly reproduces the final representation.
The largest absolute recorded error is0.000152587890625, in a cached/full
block comparison. The acceptance rule is **atol3e-5 + rtol3e-5×|reference|**;
it is not a pure absolute3e-5 bound. No parity failure was discarded.

The sampling policy remains **q50**: valid numeric-token mask, temperature1,
top-k50 including cutoff ties, top-p1. Untruncated p_sel stays separate.
This replay captures hidden states, not attention or Jacobians, and does not
provide a causal explanation of the model or the real time-series process.

For each fixed prefix/layer, candidate states form a valid point cloud.
Within-layer unit vectors remove activation-norm scale. Neighbor distances
and H0 deletions share the full cloud's median pair-distance scale, including
after deletion; raw relative L2 and norm ratio remain controls. PCA descriptors
describe the small selected cloud, not an identified manifold dimension.
No learned whitening or test-fitted metric is used.

The predefined multilayer summary averages the four within-layer descriptors
and adds an equal-weight product distance formed from independently normalized
within-layer pair distances. This avoids comparing coordinates across layers.
It is a limited comparison of candidate-versus-greedy layerwise trajectories;
no cross-layer persistent homology, aligned hidden dynamics or stochastic
hidden-trajectory population is claimed.

## Estimands and evaluation

Primary D is the mean marginal empirical W1 between forced A and greedy G
over **b+1…b+22**, divided by context IQR. The forced coordinate is excluded;
the signed dequantized direct jump J is separate. This report does not replace
the fixed22 estimand with the full remaining suffix. Labels are reused exactly
from saved independent N20 blocks. Secondary targets compare A with G+J
(`R_persistent`) and with G+J×phi^h (`R_ar1`, h=1…22, phi from historical
context). They measure discrepancy from simple numerical response laws,
not an automatically significant nonlinear residual. Importance is separately
defined as greedy-prefix q50 mass × candidate q50 × D. It is not conditional
sensitivity, nor an exhaustive mixture across overlapping prefix positions.

G0 includes raw/log q50, entropy, signed/absolute J/IQR, position, log prefix
mass and context phi. G1 adds previous final-state L2/cosine. `Numeric` adds
the five fixed numerical transformations from the previous audit: log1p|J|,
signed log jump, saturating signed jump and position/phi interactions.
`Numeric_G1` is the frozen stronger reference. Each G2 adds relative L2,
norm ratio, unit chord, four neighbor-distance summaries, centered radius,
PCA anisotropy and effective rank for one layer or the fixed multilayer summary.
MST adds candidate-deletion changes in total/max/entropy of H0 finite lifetimes.
T0 uses **exactly those same MST columns and predictions**, without duplicate
columns or an additional fit. The full22-method comparison is retained.

Every fixed ridge1 fit uses training-only centering/scaling and equal total
weight12 per source, even after candidate removal. Training labels are block0
in other sources; evaluation labels are block1 in the held-out source, or
both sources of a held-out dataset. No layer, penalty or outcome threshold is
chosen on held-out consequences. Predictions are not clipped. All fit
parameters, training IDs and candidate predictions are saved.

Rank correlation and selection regret are computed **within each prefix**
over four or three measured alternatives, averaged over the three positions
per source, then over eight sources. The oracle is only the best measured
alternative. RMSE is the square root of the corresponding source-balanced
mean squared error. These ranking units differ from the preceding report's
max-across12-alternatives/source retrieval task; its larger regret values
must not be compared as if the estimand were unchanged. Layers, candidates,
Monte Carlo paths and prefixes are not independent source replicates.

The frozen promising gate requires ≥10% continuous RMSE reduction versus
Numeric_G1 in at least3/4 held-out datasets, surviving influential-candidate
exclusion. Secondary retrieval cannot replace that primary gate.

## Results, including favorable counterexamples

All numbers below are observed point estimates on this inspected cohort.
Pairs are **source-held-out / dataset-held-out**; D units are context IQR.

| Full pool method | D RMSE | Within-prefix selection regret |
| --- | ---: | ---: |
| G0 | .289757 / .290422 | .081414 / .081414 |
| G1 | .290284 / .291176 | .081402 / .081402 |
| Numeric | .280686 / .279178 | .074161 / .083241 |
| Numeric_G1 | .282173 / .280244 | .074161 / .087095 |
| G2 block0 | .278688 / .272441 | .074566 / .019041 |
| G2 block1 | .282156 / .278117 | .074972 / .028842 |
| G2 block2 | .279902 / .281932 | .079719 / .092615 |
| G2 block3 | .282988 / .283813 | .079923 / .094132 |
| G2 final | .286468 / .281931 | .087483 / .088439 |
| G2 multilayer | .280732 / .275762 | .075117 / .089197 |
| Multilayer + MST = T0 | .280105 / .275794 | .075430 / .089309 |

Block0 gives a favorable dataset-held-out RMSE difference−.007803
(−2.78%) and regret difference−.068054 versus Numeric_G1. This is retained,
but its RMSE ratios in Electricity/London/Pedestrian/Traffic are approximately
.943/.978/.988/1.120: **0/4** meet10%. No G2 layer passes3/4; block2 reaches
1/4. Even the descriptively lowest source RMSE, MST_block0=.276730, is
insufficient evidence for selecting that descriptor after comparison.

| Pool | Numeric_G1 D RMSE | G2 block0 D RMSE | G2 multilayer D RMSE |
| --- | ---: | ---: | ---: |
| All96 | .282173 / .280244 | .278688 / .272441 | .280732 / .275762 |
| Drop influential token:95 | .248769 / .256605 | .253280 / .261453 | .255482 / .260834 |
| Drop all deliberate extremes:72 | .043156 / .041714 | .045826 / .049343 | .040894 / .042642 |

After the influential exclusion, **every G2 layer reaches0/4** datasets
at10% RMSE benefit. Block0 regret is .004707/.022108, versus reference
.004709/.020378: the favorable dataset retrieval disappears. Multilayer
source regret improves slightly to.003393 versus.004709, but dataset regret
worsens to.023089 and continuous error worsens in both splits. This exception
is retained rather than suppressed.

Without all deliberate extremes, gray and numerical controls are stronger
continuous predictors: G0 RMSE=.037777/.035786; Numeric=.038171/.036197.
Multilayer's .040894/.042642 exceeds both. Regret is .007314/.007635 versus
Numeric .004552/.003918. Some layer-versus-Numeric_G1 dataset comparisons
reach2/4, never3/4, while the simpler numerical comparator is better overall.
This does not show general geometry superiority among common tokens: the72
remaining candidates include only45 at q50≥.05.

For transparency, full-pool source-held-out mean prefix regret is:

| Source | Numeric_G1 | G2 block0 | G2 multilayer |
| --- | ---: | ---: | ---: |
| Electricity T000273 | .530498 | .530069 | .530498 |
| Electricity T000030 | .030932 | .034598 | .034598 |
| London T003110 | .014748 | .014748 | .013858 |
| London T002478 | .000000 | .000000 | .000000 |
| Pedestrian T000047 | .015677 | .015677 | .015677 |
| Pedestrian T000052 | .000000 | .000000 | .000000 |
| Traffic T000505 | .000000 | .000000 | .004871 |
| Traffic T000037 | .001433 | .001433 | .001433 |

Multilayer wins1/8 sources, loses2/8, ties5/8; block0 wins1, loses1,
ties6. Complete per-source/per-dataset RMSE, ranks, selections and all three
pools are saved, including both residual targets and weighted importance.
These are not prevalence estimates or eight new confirmatory observations.

| Full pool target | G0 RMSE | Numeric_G1 RMSE | G2 multilayer RMSE |
| --- | ---: | ---: | ---: |
| Persistence discrepancy | .287245 / .281630 | .560386 / .618601 | .587505 / .631623 |
| AR1 discrepancy | .399902 / .391965 | .234895 / .171004 | .217888 / .179421 |
| Weighted importance | .001193 / .001239 | .001536 / .001380 | .001866 / .001721 |

Stronger numerical features can themselves overfit: the persistence target
favors G0/G1. Multilayer improves AR1 discrepancy in source holdout but loses
in dataset holdout. Importance prediction worsens relative to both controls.
No favorable secondary target is substituted for D.

## Topology, alternative explanations and uncertainty

**Observed:** all120 within-layer unit-normalized clouds in each pool have
zero positive-lifetime H1 bars. Those120 are24 decisions×five representations,
not120 independent cases. No H1 predictor is pursued. This small, selected,
largely ordered construction lacks H1 variation; it does not rule out loops
in larger q50 clouds, other sources or other models. No PH is computed on
a lone embedding or arbitrary concatenation of layer coordinates.

**Observed:** finite Vietoris–Rips H0 lifetimes match independent MST edge
lengths in every full/deleted cloud. T0 and matched MST predictions differ
by exactly0. H0 is a connectivity/isolation summary here, not a distinct
topological information source.

**Suggested numerical explanation, not a causal demonstration:** median raw
hidden/numerical pair-distance rank correlations are .984732/.984732/.984732/
.970976/.984732 across block0/1/2/3/final. Median in-cloud state-on-numeric-ID
R² rises .733183/.804728/.873472/.933236/.953776. These are five-point
descriptive fits. Numerical ordering, q50 and jumps are controlled in every
G2 probe, but exact J nearly identifies token ID within a prefix; failure of
this finite probe to improve is not proof of conditional independence.
The review manifest's short phrase that controls “explain” gains should be
read with this qualification, not as a mechanistic identification result.

**Observed label noise:** median within-prefix block0/block1 D rank agreement
is only.4, and median block RMSE=.017909 IQR. The influential rare candidate
has q50≈1.1e−5, |J|/IQR≈23.21 and D≈.8155 versus1.6166 in its two N20 blocks
(preserved previous report). Its removal changes fits and the measured
candidate task, as explicitly intended by the robustness control. Existing
same-token nulls remain preserved under the preceding saved-state report's
`saved_state_v1/nulls.csv`; no independent third block or extra null is invented.
The bounded closure review matches all24 shared nulls to these same prefixes:
median null W1=.054158 IQR (range.011166–.115171), and49/96 block1 alternative
D estimates do not exceed their corresponding null. These dependent comparisons
describe estimator scale; they are not p-values, rejection counts or a
noise-subtracted target. See NEW/`noise_control_review/`.

Eight source-score-pair resamples give a descriptive multilayer-minus-reference
source-regret range [−.000222,.002333] in the full pool, and
[−.004103,.000156] after influential exclusion (1,999 fixed-seed resamples).
Fits and noisy N20 targets are held fixed. These ranges have no asserted
calibrated coverage and are not significance tests. Repeated source reuse,
only two sources/dataset, small cloud cardinality and limited labels preclude
confirmatory inference, equivalence claims and a general selector conclusion.
Previous candidate-deletion/subsampling checks are preserved; the current
frozen exclusions also recompute geometry rather than merely deleting scores.

![Layer replay controls](../../result/whitebox_layer_replay_20261204/review_v1/layer_replay_controls.png)

[Standalone PDF](../../result/whitebox_layer_replay_20261204/review_v1/layer_replay_controls.pdf).
The figure was visually inspected; all eight sources and unfavorable controls
are retained. Its lower-right comparison is multilayer versus Numeric_G1.

## Costs, failures and validation

The sole model process ran **15.8093578s of the300s ceiling**, including
loading, forwards, hooks, parity, serialization and parent monitoring.
Worker-internal loading was3.3987784s. Eight sources and120 queries completed;
each source uses45 candidate forwards across full/capture-off/cached passes
plus shared-prefix decoder calls. **Zero new autoregressive sampled paths.**

Mean per-source acquisition/description components are .424847s amortized
loading + .127056s encoding/tokenization + .064648s shared prefixes +
.308348s candidate capture + .061368s offline features = **.986267s**.
Validation parity adds .400900s/source. Full-pool fitting/evaluation totals
4.127801s across the pool (a repeated metadata column, not8×that number).
This retrospective acquisition decomposition is not an implemented prospective
selector latency or an equal-total-cost FPA-versus-natural-sampling experiment.
No speedup or decision utility is established.

External parent/native Windows Jobs enforce cumulative model/offline limits
including failures. NEW/`attempts/` contains all receipts. The first full-suite
launch was stopped after.022028s by the implementation's underestimated
0.05GiB storage monitor, before tests ran. The researcher did not impose
that storage ceiling in the final authorization. A recorded storage-only
addendum raised the local monitor to0.1GiB, retaining the original plan and
both time ceilings; no scientific grid was expanded. The suite retry passed.

The inherited implementation deadline17:10UTC expired during the interruption
before final review. The parent refused that review before starting a child.
After the user's “continue”, an offline-only addendum permits remaining
closure under the **same cumulative600s**, model allowance0, with a new
self-imposed wall deadline. Original plans/controllers/receipts are preserved.
Exact supervised totals, a conservative150s allowance for unsupervised
inspection/document-maintenance processes, and final bytes/closure times
are in NEW/`computation_ledger.json` and `complete.json`. Waiting or time spent
writing the interpretation is not model/analysis-process execution time.

**408 offline tests pass in80.95s**, including five new hook/parity/source-weight
checks; the five-test preflight also passed. No pretrained checkpoint is
loaded by tests. Handout-specific validation and final preservation/export
hash checks are recorded separately. No dependency was changed.

## Reproduction and immutable evidence

NEW/`pre_model_freeze.json` binds the original plan, all collection/analysis
sources and preflight marker before model execution; `source_before_model/`
retains those exact source bytes. `capture/`, `analysis_v1/` and `review_v1/`
publish complete markers after finalized outputs. Raw captures, full fit
parameters, candidate predictions, sources, parity, timings and all comparisons
remain local; compact CSVs/figures accompany the refreshed handout.

Historical commands actually executed, from the repository root:

```powershell
# Executed once; NOT authorization to execute again.
.venv/Scripts/python.exe scripts/runs/run_chronos_contribution.py --root result/whitebox_layer_replay_20261204 --kind model --stage sole_layer_replay --seconds 270 -- scripts/runs/replay_chronos_layers.py --root result/whitebox_layer_replay_20261204
# Read-only model inputs; new analysis directories are required for reproduction.
.venv/Scripts/python.exe scripts/viz/analyze_chronos_layer_replay.py --root result/whitebox_layer_replay_20261204
.venv/Scripts/python.exe scripts/viz/review_chronos_layer_replay.py --root result/whitebox_layer_replay_20261204
.venv/Scripts/python.exe -m pytest -q
```

The analysis/review commands are worker commands; actual launches used bounded
controllers, whose exact argv/receipts are retained. Completed destinations
refuse overwrite. Reproduction requires a new root, preserved preflight/capture
inputs and explicit authorization for any model work. Do not remove markers
to rerun. No current literature claim is added: the preceding report's dated
primary-source audit remains historical context, not evidence for these results.

Entry branch **main**, pre-user-commit HEAD
**b279a89a577d913573ef6cbe9f4725da7c628ad3**;50 entry-dirty paths were backed
up byte-for-byte, and81,902 prior data/result artifacts were inventoried.
NEW/`preservation.json` verifies prior artifacts and scientific sources;
NEW/`GIT_HANDOFF.md` gives exact final status, path reasons and selective
staging suggestions. No index, commit, branch or remote write occurred.
New commit SHA is unknown until the researcher commits. Keep result/data,
checkpoint caches, generated handout copies/ZIP and backups ignored.

## Scientific decision and single next gate

**Observed:** the incremental gate fails; rare-candidate exclusion removes
the favorable block0 dataset retrieval; H0=MST; no usable H1 variation.
**Suggested:** conclusion C, because rare extremes/numerical ordering/coverage
are sufficient competing explanations for the promising signals. **Hypothesis:**
other representations or independent cohorts could behave differently; they
were not tested. **Refuted within this tested construction:** a distinct H0
information source beyond matching MST descriptors. A universal geometry-null
or causal quantization claim is not established.

The prior paper framing remains numerical conditional-law measurement,
heterogeneity and information lost under branch coarsening, subject to its
own failed common-token and unresolved full-token efficiency controls.
This replay adds a defensible negative boundary, not a central new method.

**Exactly one next bounded recommendation, not run:** a30-minute
researcher/supervisor review of this report and the completed information/
coarsening report to choose the paper's claim. Cost: zero model work, zero new
paths or automated analysis. Falsifier for a central efficiency/method claim:
the completed evidence does not establish transferable full-token benefit
at matched total cost or defensible novelty; then retain a measurement/
characterization paper framing. Approval gate: the researcher decides the
framing and any later task; no further inference or automatic expansion.
