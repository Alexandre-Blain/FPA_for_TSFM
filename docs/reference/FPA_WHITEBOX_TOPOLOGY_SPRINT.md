# White-box geometry and topology — saved-state pilot, 4 December 2026

**Observed: the existing five-candidate, final-layer construction supplies no
H1 signal, and richer geometry does not improve the primary continuous
consequence prediction over the gray-box baseline.** This is a feasibility
result on eight previously inspected sources, not a rejection of topology in
Chronos generally. The intermediate-layer construction remains unexecuted:
the supplied request and first continuation both end mid-sentence, before an
execution budget. Its remaining scope and model-runtime ceiling are pending.

The preceding [numerical-information sprint](FPA_CENTRAL_CONTRIBUTION_SPRINT.md)
and [methodological pilot](FPA_METHODOLOGICAL_SPRINT.md) remain unchanged.
Nothing here establishes a new central paper contribution, intrinsic nonlinear
dynamics, causal explanation, forecasting improvement or sampling speedup.

## Evidence, bounded scope and provenance

NEW=`result/whitebox_topology_20261204/`. Saved captures are in
`result/methodological_sprint_20261203/whitebox_v1/`; original raw paths are in
`result/incremental_campaign_20261126T132759Z/H1/`.

The researcher requests a bounded methodological geometry/topology pilot and
explicitly requires simpler baselines, independent consequence blocks, MST
controls, meaningful point clouds and negative findings. The attachment ends
at “Never silently replace”; the first supplied continuation ends during
section7. Those incomplete instructions are not permission to invent a model
budget. The implemented **offline phase** chooses zero new model seconds,
1,800 cumulative supervised offline seconds, 0.1 GiB new artifacts, and the
earlier day's conservative17:10 UTC wall deadline. These are implementation
limits, not researcher-specified numbers. No new model run, path, dataset or
dependency was needed. No Git operation changed repository state.

Entry branch `main`, pre-researcher-commit HEAD
`b279a89a577d913573ef6cbe9f4725da7c628ad3`; connected read-only GitHub branch
inspection returned that same SHA. There were42 dirty paths at entry. Their
exact bytes are backed up in NEW/`before_worktree/`; NEW/`initial_state.json`
inventories81,726 prior data/result artifacts. The manually entered remote
verification timestamp in that initial JSON is approximate and must not be
interpreted as a measured timestamp; the Git SHA itself is the returned value.
Only the researcher stages, commits or synchronizes Git. Any new commit SHA
remains unknown until the researcher commits.

The eight fixed sources are Electricity T000273/T000030, London
T003110/T002478, Pedestrian T000047/T000052 and Traffic T000505/T000037.
There is no Weather source in these saved captures. Positions are b0, b4, b9.
Each decision has greedy, three probability-ranked alternatives and one
deliberate numerical extreme within q50 support: **24 clouds,120 states,
96 labeled alternatives**. All methods use the identical candidate sets.
The five points are not all positive-q50 tokens or an independently sampled
representation population. Residual-mixture ensembles do not provide
individual consequence labels for their unobserved constituent tokens.

## Measurement and implementation

Pinned original Chronos-T5-mini has four encoder blocks, four decoder blocks
and hidden width384. Configuration was read and hashed without loading model
weights. Existing captures contain120 final decoder state vectors and120 full
4,096-vocabulary logit vectors. The state is `decoder_hidden_states[-1]` at
the final query after consuming the forced token, with the entire earlier
greedy prefix and shared encoder output. It predicts b+1. Intermediate layers,
attention, Jacobians and stochastic hidden trajectories were not saved.

The original capture tested full-prefix versus cached logits, identical q50
support, and capture-on versus capture-off forward logits at atol/rtol3e-5.
This phase verifies its completed marker/hashes, source snapshots, context
hashes, full prefixes, forced tokens and exact tokenizer dequantization.
It reproduces every old hidden displacement and old full-suffix W1 for these
96 candidates. It does not claim a new replay, full intermediate-layer parity
or causal intervention merely from reading the old parity manifest.

The policy remains **q50**: valid numeric-token mask, temperature1, top-k50
including ties, top-p1. Untruncated `p_sel` is a separate column. Next-step
logit controls use the same mask/truncation and the exact deterministic
numerical tokenizer grid, including distinct IDs that decode to one center.
No additional probability weight is attached to each already sampled path.

Primary target D is mean marginal empirical W1 over b+1 through b+22,
divided by context IQR, comparing A with G using matched independent N20
blocks. The forced coordinate is excluded. Secondary R targets compare A
with G+J and G+J*phi^(h-b), where signed J is the direct dequantized jump and
phi is context-only lag1 correlation. R is a baseline discrepancy, not an
automatically significant nonlinear component. A separate importance target
is greedy-prefix-q50 mass times candidate-q50 times D. Positions on overlapping
greedy prefixes are not treated as an exhaustive predictive mixture.

G0 includes log q50, entropy, signed and absolute J/IQR, position, log prefix
mass and context phi. G1 adds L2/cosine; G2 adds four sorted neighbor distances,
centered radius and cloud PCA/effective-rank descriptors. H0 adds changes in
total/max/entropy of finite lifetimes after deleting each candidate, using
the **same full-cloud median distance scale** for all deletions. The deleted
cloud always has four points. Independent Kruskal computations establish
H0=MST on every full and deleted cloud. H1 uses exact GF(2) boundary reduction
of vertices, edges and triangles, with edge-length filtration; essential H0
and numerically zero lifetimes are excluded. This small reference algorithm
rejects clouds larger than12; no general-purpose TDA library was installed.

Fixed ridge penalty1, an unpenalized intercept and training-only scaling are
used throughout. Train on block0 labels in other sources; evaluate block1
in the held-out source. Source and dataset holdouts keep every candidate and
position of a source together. Continuous raw D is primary; no favorable
binary threshold or tuned layer is selected. Eight previously inspected
sources cannot support confirmatory inference. The plan was frozen before
these new topology/probe outputs, after earlier scientific analyses of the
same sources had already occurred.

## Findings and competing explanations

**Observed — no usable H1 variation in Construction A as saved.** All24 raw
clouds, all candidate deletions, unit-norm clouds and four-point subsamples
have zero positive-lifetime H1 bars. Appending these zero columns changes
predictions by at most1.07e-14. The fixed promising gate fails. This diagnoses
the present small selected construction; it does not establish that full-q50
clouds, earlier layers or other models lack loops.

**Observed — H0 is exactly a geometric MST summary.** It cannot add information
beyond the corresponding MST representation. Any correlation of its deletion
features must be described as multiscale connectivity/isolation. Global cloud
descriptors alone are identical for candidates at a fixed decision; the
candidate-specific deletion construction avoids calling such a constant a
selector. An H0 result would not by itself establish a distinct topological
mechanism.

| Continuous D predictor | Source-held-out RMSE/IQR | Dataset-held-out RMSE/IQR |
| --- | ---: | ---: |
| Gray G0 | 0.289171 | 0.288951 |
| G0 + L2/cosine | 0.289564 | 0.289325 |
| Rich geometry | 0.291669 | 0.289894 |
| Geometry + MST/H0 | 0.291555 | 0.289708 |
| Same + H1 | 0.291555 | 0.289708 |
| G0 + next-step numeric W1/JS | 0.298469 | 0.295115 |

Next-step output descriptors are an independent G0 augmentation, not another
layer added to the preceding row. The nearly equal values are descriptive;
no superiority or equivalence test is asserted. For probability-weighted
importance, G0 RMSE is0.001177/0.001225 in source/dataset holdout; MST/H0 gives
0.001357/0.001497, respectively. All residual-target results and per-dataset
contradictions remain in the tables.

**Observed — raw correlation is insufficient.** Mean within-source rank
correlation with D is0.546 for L2 versus0.409 for |J|/IQR. Yet G1 does not
improve primary prediction. A direct largest-|J| selector retrieves mean
D0.462230 with regret0.190442; largest-L2 retrieves0.426573 with
regret0.226099. MST and nearest-neighbor selectors retrieve0.454256 at
regret0.198416. Next-step W1 retrieves0.473595 at regret0.179076, a small
exploratory retrieval difference accompanied by worse continuous prediction
and additional query cost. No metric is silently substituted for the primary.

**Suggested — quantization explains much of the geometry.** Median within-cloud
rank correlation between hidden and numerical pair distances is0.9847.
A linear fit of state vectors on numerical token ID explains a median95.38%
of centered state variation in these five points (in-sample descriptive R²,
not held-out prediction). The first PC explains72.17–99.19%, and effective
rank is1.016–1.795. Five deliberately selected points cannot identify a latent
manifold dimension. Within a fixed prefix, exact numerical J almost identifies
the token; these results do not prove information conditional on exact J.

**Observed — candidate-set sensitivity remains.** Removing one non-greedy
point preserves the H0-total deletion argmax among surviving candidates in
90/96 comparisons (93.75%); H0-max in81/96 (84.38%); nearest-neighbor in95/96
(98.96%). These are dependent diagnostics on the same24 clouds, not96 source
replications. Constant H1 scores have undefined rank agreement; their tied
argmax agreement is not evidence of stable topology. Unit normalization
still finds zero H1 bars. No data-fitted whitening or cross-layer alignment
is claimed.

**Observed qualification — normalization changes secondary retrieval, but the
gain is fragile.** The researcher's first continuation explicitly requests
relative and norm-normalized G1 distances. A dated later sensitivity adds raw
q50 to every gray representation and L2/greedy-norm, unit-vector chord and
candidate/greedy norm ratio to G1 and its supersets. Original outputs and
primary gates remain unchanged; all block target columns are exactly equal.
Normalized rich geometry gives D RMSE0.292482/0.288773 versus augmented gray
0.289757/0.290422 in source/dataset holdout. Thus one split improves slightly
and the other worsens; there is no10% primary benefit.

Top-1 regret nevertheless falls from0.218774 to0.022673 in source holdout,
and0.219579 to0.017414 in dataset holdout. This favorable secondary finding
must be retained. Source-wise it wins in only2/8, loses in3/8 and ties in3/8;
most aggregate gain comes from Electricity T000273/b0/token4095, whose
q50 is about1.1e-5 and |J|/IQR23.21. This is a rare deliberately extreme
token. The source's N20 D estimate changes from0.8155 in block0 to1.6166 in
block1. It is not evidence about a common decision or robust label precision.

A further explicitly dated exploratory control adds five fixed numerical
transformations (log jump, signed log jump, saturating signed jump and two
position/phi interactions), without tuning. Strong numeric D RMSE is
0.280686/0.279178; adding geometry worsens it to0.286450/0.281570. Adding
those same numerical controls to geometry also changes source-held-out
retrieval regret back to0.214154, versus0.213637 for strong numeric alone.
Dataset-held-out retrieval remains favorable. The discrepancy shows
representation/split sensitivity, not a result to resolve by choosing the
best table. Normalized geometry also worsens probability-weighted-importance
RMSE versus its gray comparator. Complete tables: `saved_state_norm_controls/`
and `numeric_controls_v1/`; the [combined figure](../../result/whitebox_topology_20261204/figures_v2/whitebox_topology_controls.png)
shows the primary and contradictory sensitivities together.

**Observed — consequences are noisy measurements.** Pooled block0/block1 rank
correlation is0.8808 for D,0.9557 for persistence discrepancy,0.9031 for AR1
and0.9919 for importance. Per-source values and block RMSE are saved.
The24 independent same-token W1 controls have median0.05416/IQR and range
0.01117–0.11517. Their shared use across alternatives does not create
independent controls. These noise magnitudes are not significance thresholds.
There are21 q50<.01 and45 q50>=.05 alternatives among96; probability-weighted
and conditional sensitivity therefore answer materially different questions.

**Observed — no computational benefit established.** The original mass*L2
and mass*jump choice agrees in7/8 sources, exactly reproduced. Archived mean
encoder/query overhead is0.94046s/source. Composed selected N20 pair costs
are3.33334s for mass*L2 versus2.39593s for mass*jump. The former retrieves
slightly higher mean importance in this eight-case replay, but both lose to
the simple probability selector on that target, and no equally timed,
independent high-budget candidate reference exists. Gray methods can also
spend their saved time on continuations. Offline PH extraction is cheap for
five points; that alone is not total computational utility.

## Construction B: mathematical scope and current feasibility boundary

Four decoder blocks are known from the pinned configuration, but their raw
outputs are absent from the saved final-layer arrays. Reconstructing them
requires a new deterministic model replay and an explicit runtime budget.
The current offline code does not fabricate layers or consequences.

A defensible layer-trajectory **geometric** comparison uses the implemented direct-sum
metric sqrt(sum_l ||h_l(a)-h_l(g)||²/s_l²), with positive, target-free
within-layer scales s_l and fixed layer weights. This compares candidates
within each layer before aggregation; it does not regard arbitrarily
concatenated layers as points or assign topological meaning to scale jumps.
Raw block outputs and the final post-normalization state must be named
separately. A five-state layer cloud would remain very small, and a shared
residual coordinate basis alone does not establish metric comparability.
Cross-layer PH therefore needs alignment/stability justification beyond
merely obtaining activations. It is not executed or recommended as an
automatic extension of this negative saved-state result.

`layer_product_metric` is implemented and tested offline with independent
orthogonal coordinate changes and positive rescaling in every layer, and
triangle inequalities. It uses no distances between different layers. Those
mathematical checks do not constitute a real-model Construction B experiment.

## Primary literature audit

The full source/version record is NEW/`literature_audit.json`. Technical
claims use primary papers; indexing dates are not publication dates.

- Fay et al.'s requested *Holes in Latent Space* is now *The Shape of
  Adversarial Influence*, arXiv v3 dated24 April2026. A primary indexed
  OpenReview PDF identifies an ICLR2026 publication; its live forum/PDF
  encounters a browser challenge, so this audit distinguishes that evidence
  from a fully accessible final proceedings text. The accessible arXiv
  methodology uses large cross-input, fixed-layer final-token clouds and
  barcode summaries; a separate local object uses neuron pairs across two
  layers. Neither is our five-candidate consequence-prediction task.
  [arXiv methodology](https://arxiv.org/html/2505.20435v3),
  [ICLR PDF](https://openreview.net/pdf?id=v2PglvLLKT).
- Jiang et al.'s current title is *TIPS: Topological Ill-Posedness Probing and
  Steering in Large Language Models*, v2 dated4 October2026; conference
  acceptance was not verified. Each question supplies a prompt-token cloud
  at one prefill layer. Training-fitted PCA, H0/H1 descriptors, classification
  and topology-conditioned contrastive retrieval support activation steering.
  Prompt-token clouds and activation steering differ from forced-token
  candidate clouds and sampled numerical outcomes.
  [Primary text](https://arxiv.org/html/2606.23590v2).
- *TopoCast*, v1 dated24 June2026, is verified as a preprint; conference
  acceptance was not verified. It delay-embeds predicted and observed
  **numerical sequences**, computes persistence/cocycles and evaluates
  structural and temporal fidelity. It is not a hidden-state selector.
  Takens reconstruction and diagram stability do not give unconditional
  guarantees for short, noisy finite signals or arbitrary barcode summaries.
  [Primary text](https://arxiv.org/html/2606.25439v1).
- *Predictive Geometry of Hidden Trajectories in Transformers*, v1 dated
  29 September2026, studies local loss-to-go/Fisher pullbacks and downstream
  Jacobian products in decoder-only models. Its distillation section explicitly
  uses a weaker readout-Fisher proxy. An official NeurIPS2026 slide deck
  advertises a poster on11 December, which is **future** relative to this
  audit. No Chronos Fisher calculation, local-smoothness transfer or discrete
  token-replacement theorem is established here.
  [Paper](https://arxiv.org/html/2609.37717v1),
  [official slides](https://neurips.cc/media/neurips-2026/Slides/155827_ID8ibTY.pdf).
- Original FPA intervenes on generated tokens and studies sampled semantic
  outcome distributions. *Forking Fast* smooths low-sample categorical
  outcome-frequency profiles with segmentation and kernel/Dirichlet pooling;
  it does not predict numeric branch consequences from hidden topology.
  Forking Fast is verified as an August2026 preprint; no conference acceptance
  was verified. Its cost claims are not automatically transferable here.
  [Original FPA](https://arxiv.org/html/2412.07961),
  [Forking Fast](https://arxiv.org/html/2608.19611v1).

Classical filtered-complex persistence motivates the exact reference
algorithm; diagram stability has explicit assumptions and does not guarantee
stable candidate deletion rankings or persistence entropy in every case.
[Edelsbrunner–Letscher–Zomorodian2002](https://www.math.uchicago.edu/~shmuel/AAT-readings/Data%20Analysis%20/Edelsbrunner-Letscher-Zomordian.pdf),
[Cohen-Steiner–Edelsbrunner–Harer2007](https://link.springer.com/content/pdf/10.1007/s00454-006-1276-5.pdf).
Neighborhood/manifold geometry needs adequate sampling, and learned metrics
need a separate training/evaluation design; neither is identified by five
selected states. Probe predictability also needs simple controls.
[Isomap](https://doi.org/10.1126/science.290.5500.2319),
[LMNN](https://www.jmlr.org/papers/volume10/weinberger09a/weinberger09a.pdf),
[probe controls](https://nlp.stanford.edu/pubs/hewitt2019control.pdf).

## Artifacts, validation and stopping gate

- NEW/`sprint_plan.json`: frozen offline grid, estimands, source/dataset splits
  and promising gate; NEW/`review_addendum.json` explicitly dates the later
  exploratory normalization/subsampling/direct-selector controls.
- NEW/`saved_state_v1/`: completed features, all continuous targets in both
  blocks, predictions, train-only fit parameters/source IDs, source metrics,
  dataset metrics, barcodes, pair distances, nulls and source snapshots.
- NEW/`review_v1/`: completed exact old-selector parity, direct selectors,
  costs, numerical-order/scale/subsampling controls, target-noise diagnostics,
  PNG and PDF figure. The plot was visually inspected.
- NEW/`saved_state_norm_controls/`, `numeric_controls_v1/`, `figures_v2/`:
  explicitly later normalization/numerical sensitivities and the combined
  figure. Their addenda preserve timing and the original primary gate.
  The earlier `figures_v1/` is retained; v2 fixes a clipped title and uses
  points instead of nonzero-origin RMSE bars, with identical plotted values.
- NEW/`attempts/`: native Windows Job receipts/logs, including tests and
  actual elapsed time. All reductions read atomically finalized inputs and
  publish a completed marker last. Historical outputs were not rewritten.

**403 offline tests pass in77.54s**, including eleven new exact topology,
invariance, MST, q50/tie, numeric-grid, train-only-probe and layer-product
metric checks. One expected Windows directory-publication retry warning is
retained. The earlier401-test pass and initial9/9 subset remain in the logs.
No dependency was installed.

**Current gate:** saved-state phase complete; new captures and any larger
cohort await the remainder of the researcher's instructions and runtime
ceiling. A larger topology campaign is not justified by these data alone.
This report will be updated only if that explicitly supplied scope permits a
further bounded phase; completed analysis directories remain immutable.

**Exactly one next bounded recommendation, proposed and unexecuted:** complete
the required technical layer-capture feasibility on these same eight sources,
all four decoder block outputs plus the final normalized state, the identical
five tokens at b0/4/9, no new sampled paths. Estimated80s local CPU model work;
hard caps300s model,600s offline,0.05GiB. Reuse shared encoders and full prefixes,
check cached/uncached and hook-on/off parity and full hidden capture. Apply
the predefined within-layer product metric; exclude cross-layer PH absent
alignment/sample-size justification. Falsifier: parity/full-capture failure
or no>=10% continuous RMSE reduction over strong numerical controls across
at least3/4 datasets; either outcome stops expansion. This is a feasibility
gate on inspected sources, not confirmation or a sampling-utility test.
**Run only after the remaining researcher instructions establish that scope
and an adequate model ceiling. No larger campaign follows automatically.**
