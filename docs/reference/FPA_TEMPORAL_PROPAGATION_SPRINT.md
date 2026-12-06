# Temporal propagation: replicated conditional departures, limited natural importance

Completed 3 December 2026 for the 7–11 December discussion. **Recommendation:
Direction 3, a targeted prospective dynamics check; STOP for researcher review.**
This report concerns generated-token interventions in pinned Chronos-T5-mini,
not real-world causation, forecasting-error prediction or event stratification.
The preceding [B1 NO-GO](FPA_DECISIVE_B1_SPRINT.md) remains unchanged.

## Evidence and definitions

`NEW=result/temporal_propagation_20261203/`;
`RUN=result/incremental_campaign_20261126T132759Z/`.
The exact request, frozen `analysis_plan.json`, pre-test interpretation
clarification, runtime ledger, original worktree backup and checksum-bound
outputs are under NEW. See the [execution handout](../../result/temporal_propagation_20261203/EXECUTION_HANDOUT.md)
and [Git handoff](../../result/temporal_propagation_20261203/GIT_HANDOFF.md).

Verified all 320 finalized H1 windows, each a distinct original-series identity
within its dataset: London64, Electricity64, Weather64, Pedestrian32, Traffic96.
The historical candidate policy is **not the five most probable tokens**:
greedy plus three probability-ranked alternatives, then one token in q50
support maximizing its minimum numeric-ID distance from that set. Thus the
3,840 alternatives comprise2,880 probability-ranked and960 deliberately
numerically extreme candidates. This design must qualify “plausible”: all
are policy-supported, but the explicit extreme is a stress case, often rare.
The 13,600 saved ensemble objects contain 386,560 complete H32 paths, including
natural/extra-MC objects that are audited but not used as invented controls.
There are 3,840 explicit alternatives, 12 per source, and 7,680 alternative-block
comparisons. All required groups exist: G0/G1 and A0/A1 each N20, **one** N20
same-token null N per position, and two residual-mixture blocks. Prefixes,
forced dequantized values, support, checksums and manifest RNG identities pass.
All 13,600 effective 32-bit seeds are distinct; uniqueness does not prove
statistical independence. No observed-future arrays or forecasting targets are
used. Model revision: `bd6a4fde8403b8469acd0abd52852b29dbe61c7b`, C512/H32.

The effective policy is **q50**: valid numeric-token mask, temperature1,
top-k50 including cutoff ties, top-p1. Probabilities below are q50, never
untruncated `p_sel`; the latter remains separate in historical source artifacts.
The base prefix and forced greedy token are deterministic; G/A suffixes are
stochastic model draws conditioned on the complete generated prefix.

For fixed context X, prefix p_b and alternative a, write
Δ(h)=E[Y_h|p_b,a]−E[Y_h|p_b,g], J=d_X(a)−d_X(g), and
φ=corr(X[:-1],X[1:]). J is the signed **forced-coordinate** numerical jump,
not an estimated suffix displacement. Dequantized forced values match raw
paths exactly. Negative φ is retained; invalid/unstable parameters are rejected,
not clipped or replaced. Context IQR is positive in every source.

Compare A directly with three numerical laws, all using parameters fixed
without alternative outcomes: B0=G; B1=G+J; B2=G+Jφ^(h−b).
Primary support is h=b+1,…,b+22 at b0/4/9, excluding the forced coordinate.
Secondary supports are the full suffix b+1,…,31; early relative1…8; late15…22;
and final absolute24…31. Their averages are different estimands; full=fixed22
only at b9. W1 averages the 22 marginal empirical Wasserstein distances. ED is
the V-statistic energy discrepancy using RMS path distance ‖x−y‖₂/√L, without
a final square root. Divide these distances and Δ by context IQR.

Before new H1 outcomes, select **one** alternative per source by maximum
block0 min{ED(A0,B0),ED(A0,B1),ED(A0,B2)}, with b/token ties. N and block1 are
unused for selection. On block1, perform 19,999 whole-path label permutations
against each law; IUT p=max(p0,p1,p2), then Holm over all320 source choices.
This tests the union null that at least one of the three laws is adequate.
ED is primary; W1 has its own secondary Holm320 family. No study-wide FWER
across questions is claimed. Reported rejections are of equality of numerical
laws, not practical-equivalence tests or population prevalence estimates.

The 499 bootstrap resamples move whole trajectories. Every contrast shares its
appropriate G indices, and both blocks share the same N resampling indices.
No doubled null, independent-timepoint inference or synthetic independent
model draws are manufactured. Intervals are pointwise, finite-ensemble
percentile summaries; distances-minus-null are descriptive biased statistics.
The cohort was already inspected previously: this is sampling-block separation,
not a new prospective confirmatory cohort.

Historical parity precedes the new implementation: 1,104 Stage-A N40 distance
values, 3,760 extended N60 values and 705 horizon profiles reproduce with maximum
relative errors below3.0e−16. The original transformations used independent
same-token null samples; the new tests transform G within each block. These
estimate the same population prediction law using different empirical arrays.
Old p-values/conclusions are not recomputed. All 2,560 existing H1 feature
values reproduce, maximum error5.94e−15; their original N40-vs-N20 null feature
is retained only for parity, never used for new scientific comparisons.

## Finding 1 — Some selected conditional laws depart reproducibly from all three predictions

**Observed:** 107/320 source choices reject all three laws by primary ED at
Holm≤.05; 102 reject by W1, and96 pass both families. The null/exchangeability
test compares independent A1 and G1 paths, so the shared single N does not
generate these primary rejections.

| Dataset | Sources | ED primary | W1 secondary | Late8 ED, exploratory |
| --- | ---: | ---: | ---: | ---: |
| London smart meters | 64 | 31 | 32 | 5 |
| Electricity hourly | 64 | 33 | 29 | 13 |
| Weather | 64 | 9 | 8 | 1 |
| Pedestrian counts | 32 | 6 | 6 | 0 |
| Traffic | 96 | 28 | 27 | 5 |
| Total | 320 | 107 | 102 | 24 |

Discovery/validation median min3 ED falls from.11657 to.09669 IQR units;
median min3 ED minus matched null falls from.08034 to.06207. Positive residuals
fall from311 to288 sources. These descriptive contrasts show selection/noise;
they do not supply extra statistical rejections. Median within-source rank
correlation across12 candidates is.545 for min3 ED and.531 for the null-subtracted
contrast, with residual-rank interquartile range.264–.741 and negative cases.

All five dataset maxima selected on discovery are plotted, including failures:
London T001251/b0/a2119, Electricity T000204/b9/a4095 and Traffic
T000047/b9/a4095 pass ED/W1 (adjusted p=.016); Pedestrian T000043/b0/a4095 fails
(ED.9699), as does Weather T001428/b4/a2135 (ED.5525). The latter examples are
retained despite large distances. This extends earlier local evidence to more
sources; it does not newly discover token intervention or baseline rejection.

**Limit:** rejecting unit-gain persistence and context AR(1) does not establish
an irreducible neural mechanism. Other gains, contextual dynamics, saturation
and quantization remain possible explanations. Failure to reject in213 sources
does not prove equality. **Falsifier for extension:** the single prospective
check proposed below fails to reproduce residual laws on common-probability
choices with adequate precision.

## Finding 2 — Strong conditional sensitivity usually has little probability mass

**Observed:** among the107 ED-positive choices, q50 has median.001207,
range3.02e−6–.05443; 94 have q50<.01 and106 have q50<.05. Of the28 primary
choices with q50≥.05, only one rejects; this is a descriptive subdivision of
the original choices, not a separately validated common-token screen.
Median |J|/IQR among positives is.728, versus.395 among non-rejections.
Sixteen positives use upper-edge token4095; 91 do not, so edge saturation is
an important example, not a complete explanation.

A post-primary audit reconstructs the original selection policy from all320
fork files, with exact policy matches and hashes:262 primary choices are the
deliberate numerical extreme and58 probability-ranked alternatives. **101/107
ED positives are deliberate extremes; six are probability-ranked.** The late8
positives split22/2. “Not token4095” therefore does not imply an ordinary
candidate: non-boundary deliberate extremes dominate too. These subdivisions
are descriptive; the58 chosen probability-ranked cases do not represent all
2,880 such candidates. We did not independently test all those alternatives.
The broader claim that common likely decisions routinely show residual
dynamics is unvalidated, not established by the107 count.

A useful exception is Electricity **T000292/b0/a2091**, the largest-q50
primary ED-positive choice: q50=.05443, J/IQR=−.15009. It is probability-ranked,
not the deliberate extreme. Block1 ED to G/persistence/AR1 is.57311/.40152/
.44652, versus null.01202; ED and W1 Holm p=.016. Both mean profiles show a
negative response much larger than J over roughly the first twelve steps,
then recovery. The exploratory late8 ED passes (.016), while late8 W1 does
not (.813); this discrepancy is retained and does not isolate a dependence
mechanism. The [supplementary profile](../../result/temporal_propagation_20261203/common_case/largest_probability_positive.png)
is explicitly a post-hoc illustration among corrected primary positives,
not a new validation. One such ≥5% case does not establish typical behavior.

Median probability of the **greedy prefix and selected token jointly** is
5.80e−7 among positives. The b0/4/9 positive counts are39/20/48, from111/79/130
primary choices respectively; these are selection counts, not position-specific
prevalence estimates. Prefix probability can be extremely small at later forks.

For example, Electricity T000204 has J/IQR23.81, q50.0001456 and joint
prefix/token mass.0001059. London T001251 has J/IQR.8362 and q50.005141.
A single output token is not necessarily a small numerical perturbation.
Conditional branch sensitivity and natural predictive importance must remain
separate. q50-weighted or joint-mass-weighted distance products are descriptive
impact proxies, **not** distances between mixture laws or validated uncertainty
decompositions. Residual-mixture distances are reported separately without
inventing a singleton jump for a mixture.

**Limit/novelty:** probability qualification was already essential to FPA;
the new contribution is its quantitative importance in this larger collection.
No forecasting, calibration, allocation or sampling-cost benefit follows.
**Falsifier for broader usefulness:** no residual effect survives the proposed
common-probability prospective check. The narrow existence of rare conditional
effects would still stand.

## Finding 3 — Temporal persistence is less widespread than the fixed22 test suggests

**Observed:** raw late-minus-early W1 is positive for2,017/3,840 alternatives
in each block. Ordinary same-token W1 also rises in635/960 distinct
source-position controls in block0 and630/960 in block1, sharing N. After
subtracting that growth, only1,446 and1,401 candidate contrasts remain positive.
This reproduces the earlier warning that raw W1 growth cannot establish
amplification. No taxonomy or phase transition is inferred.

After seeing the primary profiles, a logged **exploratory** extension tested
relative15…22 with the original320 choices, unchanged and without reselection:
24 ED/20 W1 rejections, all24 ED cases inside the original107. Separate
Holm320 adjustments do not remove this post-analysis support choice. Lack of
late rejection cannot establish attenuation/equality. Final absolute24…31 and
full suffix remain separate descriptive tables, not replacement primary tests.

London T001251 illustrates localization: block1 ED versus G is24.365 over
early8 but.009991 over late8, versus late-null.014254. Its fixed22 ED14.501 and
full-suffix ED11.318 therefore describe different temporal averages. The
forced coordinate is excluded in every calculation; the large first
**post-fork** response is nevertheless sufficient to dominate fixed22.

Electricity T000187/b4/a2208 illustrates an exploratory sign reversal. Early/late
means are +.30769/−.06043 in block0 and+.40373/−.14652 in block1. Pointwise
95% whole-path bootstrap intervals are[.21015,.42365]/[−.11364,−.00851] and
[.31116,.49667]/[−.24311,−.07345]. Its directional exchangeability diagnostic
has adjusted p=.016, but q50≈1.19e−5. Regional label permutations are not exact
tests of all equal-mean nulls with unequal distributions; **no mean-sign FWER
or dynamical-phase claim** is made. This limitation was recorded before tests.

Separately, centering each horizon by its empirical ensemble mean reduces the
selected block1 median ED-minus-null from.06207 to.007322. This is descriptive,
not a test that mean response explains a given percentage of ED or proof of
changed dependence. It differs from earlier per-path temporal centering.

Simple-compatible examples are retained. For Weather T000751/b4/a2169,
J/IQR=.82165 and q50=.05684: persistent ED is.13988/.16991 in blocks0/1,
versus G.29578/.27461 and matched null.28249/.19725. It was chosen exploratorily
by maximum discovery improvement of persistence over G among candidates with
persistent ED≤null; block1 was unused for that choice. Noise and a simple
numerical law remain adequate explanations at this resolution, not proven
equality. Pedestrian T000063 and Traffic T000327 additionally show near-null
small-jump alternatives. **Novelty:** temporal localization, reversals and
null growth are historical themes; the larger matched-block evidence is new.
**Falsifier:** the prospective check shows only early excursions or null-scale
late responses, preventing a broader persistent-dynamics claim.

## Finding 4 — Conventional descriptors do not yet yield a transferable identification method

**Observed:** within-source block1 residual ranks correlate descriptively with
q50 (median Spearman−.483) and |J| (median+.527). These correlated candidate
observations are not independent samples or population coefficient laws.
Dequantization roundoff can produce apparent within-source bin-width variation.

Fit source-balanced, unregularized least squares on block0 from four datasets,
then evaluate all candidates in block1 of the fifth. Target=min3 ED−null ED;
controls=log1p|J|/IQR, sign J, b4/b9, φ, std/IQR. The added bundle is log q50,
entropy_q50, log prefix probability and log1p bin width/IQR. Standardization
uses training data only; no hyperparameter search or observed future target.

| Omitted dataset | IQR-target MSE: controls | With added bundle | MSE change | Std-target MSE change |
| --- | ---: | ---: | ---: | ---: |
| Electricity | .06159 | .05814 | −5.60% | −1.76% |
| London | .72574 | .72983 | +.56% | +15.35% |
| Pedestrian | .02616 | .02961 | +13.18% | +1.91% |
| Traffic | .03944 | .03975 | +.79% | +3.42% |
| Weather | .45226 | .43871 | −2.99% | +11.73% |

The IQR-target intercept-only MSE for Weather is.02228, much better than either
descriptor model; for Pedestrian it is.01514. Raw-unit fits also fail to
transfer consistently and mix incomparable dataset units. Positive rescaling
preserves per-source normalized law comparisons algebraically and in synthetic
tests; aggregate effect sizes/regressions remain normalization dependent.

**Limit/novelty:** these are deliberately simple models, not proof that q50 or
entropy contain no information. Five fixed datasets, correlated candidates,
finite shared references/nulls, outliers and previously inspected data limit
generalization. The added bundle is not an isolated causal contribution of
probability. There is no validated efficient screener, new representation or
sampling-efficiency method. **Falsifier for a common-token mechanism:** failure
of the single prospective check below would remove the main reason to invest
in a general identification method now.

## Novelty audit and Paper 1 decision

| Prior primary source | Already established | Scope of this sprint |
| --- | --- | --- |
| [Bigelow et al., Forking Paths](https://arxiv.org/html/2412.07961v1), §2 | Fixed greedy-prefix resampling, conditional and probability-weighted outcomes | Numerical trajectory-law contrasts with explicit propagation/null controls; no new intervention principle |
| [Forking Fast](https://arxiv.org/html/2608.19611), §2 | Sampling noise, categorical outcome curves, PELT/kernel Dirichlet pooling and efficiency | Our Δ(h) varies over continuation horizon h at fixed b; it is not their outcome-distribution curve over fork b. No efficiency result or CPD-on-W1 reinterpretation |
| [Yoon et al. 2022](https://proceedings.mlr.press/v151/yoon22a/yoon22a.pdf), §3 | Compare perturbed-input predictive laws with transformed original laws using Wasserstein sensitivity | Related distributional/pushforward mathematics; our intervention is on generated output, not historical input |
| [Chronos](https://arxiv.org/html/2403.07815v2), §3 | Scaling, quantization, autoregressive categorical sampling and a loss without explicit numeric distance awareness | Quantization is an alternative explanation to study, not a newly discovered property |
| [Wiliński et al.](https://arxiv.org/html/2409.12915v3), §3.3; [ICML proceedings](https://proceedings.mlr.press/v267/wilinski25a.html) | Latent concept steering and representational intervention, including Chronos encoders | No first-TSFM-intervention or white-box mechanism claim |
| [Extended batch](FPA_EXTENDED_BATCH_REPORT.md), [Phase3](CHRONOS_PHASE3_DESIGN.md), [exploratory benchmark](FPA_EXPLORATORY_BENCHMARK_AND_FINDINGS.md) | Persistence/AR1 rejection successes and failed replication; horizon effects, asymmetry, reversals and null growth | Matched H1 N20 characterization at larger scale; original estimands and counterevidence preserved |

**Suggested:** Direction3. C2/C3 can support a bounded empirical contribution
about heterogeneous, often rare and temporally localized numerical responses.
These observations do not identify their neural mechanism. Direction1 lacks a
transferable selector/cost result; Direction2 lacks evidence that a new
representation solves a measured problem. Direction4 is premature for the
narrow generation-dynamics question, while the earlier practical B1 NO-GO stays.
The hypothesis that ordinary high-probability alternatives commonly exhibit
these residual dynamics remains **unvalidated**. Do not frame this as a ready
Paper1 methodological advance.

**Exactly one next bounded recommendation, proposed only:** a prospective
common-branch check on10 new original IDs, two per dataset, chosen from local
context-QC eligible IDs by frozen identity ordering without futures. At b0,
take the highest-q50 non-greedy token with q50≥.05, without alternative-outcome
selection. Collect two independent N50 blocks each for G, A and same-token N
(3,000 paths total), retain separate blocks and pooled N100 primary inference.
Keep strict fixed22, the same three laws, ED IUT/Holm10 and descriptive late8.
Cost ceiling:30 minutes total local pretrained-model process time including
eligibility/probes/retries,30 minutes offline,≤0.1 GiB; stop outcome-independently
if the target cannot fit. A proposed continuation gate is at least3/10 primary
rejections across at least two datasets; otherwise stop this common-branch
method extension, without claiming equality or refuting rare conditional effects.
This rule/precision/power must be frozen before new outcomes. **Requires explicit
researcher approval; no part of this future experiment ran.**

## Execution, validation and review material

**0 new model seconds,0 new model paths; no downloads, dependencies, cloud/GPU
or training.** All offline jobs, including two failed summary attempts, are
charged in `computation_ledger.json`; a300-second inspection reserve is a
conservative allowance, not measured runtime. Timed science/tests before the
first export total1,234.56 seconds; the subsequent candidate-design audit takes
41.48 supervised seconds. Final export/preservation time and conservative
artifact accounting are in the ledger and `handout_verification.json`, below
the7,200-second/107,374,182-byte limits. Original data are excluded from the
artifact budget; backups, failed reductions and generated export copies are
counted. Historical data/results and pre-existing B1 scientific files are
checked against `initial_state.json` in `preservation.json`.

**374 offline tests pass in116.94 seconds**, including16 new synthetic/formula
checks: strict supports, signed J, AR indexing/negative φ, sample matching,
shared-reference bootstrap cancellation, null/persistence/AR/reversal/delayed
cases, cached-permutation parity, rescaling, block selection and IUT/Holm.
No scientific module from previous iterations was rewritten. New measurement
runtime599.42 s worker/618.51 s supervised; held-out test stage298.78 s supervised;
exploratory late8 108.22 s worker/109.40 s supervised. Summary failures were an
optional SciPy requirement and Pandas read-only weights; fixed without installing
anything. All320 finalized per-window test checkpoints were hash-verified and
reused in `review_v3`, preserving failures and executed-source copies.

Review tables: `h1_v1/candidate_blocks.csv`, `sample_manifest_index.csv`,
`selections_block0.csv`, `residual_mixtures.csv`, `raw_receipts.json`;
`review_v3/whole_path_tests.csv`, `selected_source_decisions.csv`,
`paired_bootstrap_intervals.csv`, dataset/position/source tables and C2 fits;
`late8/` and `simple_case/` explicitly exploratory.
Source-design reconstruction is in `candidate_design/`; `common_case/` is
a post-hoc probability-qualified illustration, without new tests. Each output has
a complete marker and file hashes. Independent G/A blocks and the shared N are
always identified; bootstrap intervals do not create new model draws.

Plots: [eight-example atlas](../../result/temporal_propagation_20261203/figures/temporal_examples.pdf),
[replication and dataset view](../../result/temporal_propagation_20261203/figures/replication_and_dataset.png),
[compatible persistence](../../result/temporal_propagation_20261203/simple_case/compatible_persistence.png).
All inspected PNGs/PDFs use IQR units, relative1…22 and identical colors/styles;
selected/supplementary mean bands are pointwise95%, not simultaneous.
The atlas includes all five discovery maxima, two near-null controls and one
explicitly post-hoc reversal illustration. The added persistence illustration
is separately labeled exploratory. Its discovery-selected compatibility is
not a new statistical success claim.

Branch `main`; existing/pre-user-commit HEAD
`b279a89a577d913573ef6cbe9f4725da7c628ad3`, matching GitHub main by read-only GET.
Sixteen local changes existed at entry; their originals are backed up. New
work remains uncommitted. Codex made no Git writes; a new SHA is unknown until
the researcher commits. Keep raw data/results/checkpoints and generated
handout/ZIP ignored. The Git handoff distinguishes preserved B1 paths, current
edits, selective staging suggestions and the commit proposal.
