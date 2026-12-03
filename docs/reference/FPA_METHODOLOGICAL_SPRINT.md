# FPA methodological research sprint — 3 December 2026

This report concerns **new exploratory offline analyses**, followed by a small
local-state feasibility probe. It does not replace the historical H1/H2 results
or the [December 3 bias audit](FPA_BIAS_AND_CONCLUSION_AUDIT.md). The researcher
authorized this sprint explicitly; a larger validation campaign is not authorized.

Evidence root: `result/methodological_sprint_20261203/` (SPRINT).
Historical source: `result/incremental_campaign_20261126T132759Z/` (RUN).
The saved-data collection remains Chronos-T5-mini, revision
`bd6a4fde8403b8469acd0abd52852b29dbe61c7b`, CPU float32, C512/H32,
**q50**: valid numerical-token mask, temperature 1, top-k 50 including ties,
top-p 1. Untruncated `p_sel` is a different measure and is never substituted.

## Provenance and scope

The first inspection found `main` at
`f34ccd4b5f0a34e62f83cdefba928aa1cd11901d`, with eleven uncommitted audit
paths. Before this sprint's source edits, the researcher committed those
changes as `2688cb4894bc0c7d9b16cce5aa97a351c1bb56dd` (`audit result`);
the worktree was clean when `SPRINT/initial_state.json` was captured. Codex
performed no staging, commit, branch, configuration or remote write.
Read-only GitHub inspection still returned remote `main` at `f34ccd4…`.
These are separate local and remote observations; no synchronization is inferred.

The December 3 audit exists locally, including its French report and scripts.
Code inspection confirms all seven concerns in the request: four-block tests,
log-transformed H1 target, unequal feature counts, null40/20 versus40/40,
missing full-suffix H1 features, failed primary H2 cost matching and dataset
heterogeneity. No historical values are reconstructed from memory.

Raw paths, tokens, probabilities and batch timings are available. Only windows
with an atomic `complete.json` are read; its bound object IDs, manifest hashes,
array checksums, scope and derived-file hashes are verified. H1 has320 original
IDs:153 train/51 validation/52 internal test/64 Weather OOD. H2 has29 complete
windows:9 London/9 Electricity/9 Weather/2 Traffic;11 windows have ten
repetitions,18 have one. Seven incomplete windows remain excluded and preserved.
Existing test outcomes informed the methodological questions: **every new
candidate and comparison is exploratory**, even when a train/validation/test
interface prevents direct test-target leakage.
The eligible snapshots contain29 910 immutable ensembles and825 544 saved
trajectories:386 560 H1 and438 984 H2. These are reused observations, not new
draws; the broader historical833 164 total also included other finalized work.

## Mathematical definitions and implementations

**No external information is created.** Given a fixed context X and model,
query randomization is independent of the actual future. Queries can expose
existing model information or estimate its functionals more efficiently;
empirical prediction of real error requires a relationship learned or evaluated
against observed futures. Internal dispersion is not real forecasting error.

**Representation.** At saved position b, let G index the exhaustive partition
of selected singleton tokens and one residual group; w_g is its q50 mass.
P_g is the conditional numeric continuation law after the fixed greedy prefix
and that group. The saved greedy policy is a constraint of these artifacts,
not a defining requirement of FPA. Let m_b be the natural probability of the
saved greedy prefix. Generic sensitivity is
`S_b(D)=sum_g w_g D(P_g,P_greedy)`; the across-position descriptor is
`sum_b m_b S_b / sum_b m_b`. Overlapping prefixes do **not** make this a
marginal predictive-distribution mixture. Moreover, a distance to a residual
mixture is not the average distance for every individual residual token.

M1 compares selected-token unweighted W1, q-only weighting, prefix-plus-q
weighting, and maximum historical sensitivity. W1 is the mean of exact marginal
empirical distances. ED uses the historical RMS-ground V-statistic.
Fixed22 always uses coordinates b+1..b+22; full uses b+1..31, lengths31/27/22
at b0/4/9. They are different estimands. Forced coordinate b is excluded and
direct numeric jump J remains a separate contextual/selector measurement.
Matched noise diagnostics compare reference block0 N20 with alternative block0
N20 and an independent null N20. Their signed difference is a diagnostic,
not an unbiased W1 effect estimate, physical effect or statistical test.

M2 uses one existing event, **E3**:
`mean(Y[24:32]) <= context[-1] - 0.5*context_IQR`, and one numerical outcome,
the mean over those same eight late coordinates. No threshold search is used.
The task sensitivity is `sum_g w_g |P_g(E3)-P_greedy(E3)|`; another feature is
model-expected late absolute deviation from the same natural-N60 point forecast.
This is a model-based error proxy, not the actual forecasting loss. Historical
F6 already measured event effects; the sprint isolates E3, late numerical
consequences, residual-aware probabilities and sparse acquisition.

M3 decomposes a **scalar late outcome**, preserving temporal covariance,
rather than averaging marginal coordinate variances as historical F4 does.
For Z equal to late mean/IQR or the E3 indicator,
`B=Var_G(E[Z|G])`, `W=E_G Var(Z|G)` and `Var(Z)=B+W`.
With independent blocks1/2, the between estimator is
`Bhat=sum_g w_g m_g1 m_g2 - (sum_g w_g m_g1)(sum_g w_g m_g2)`.
Within variance is a q-weighted unbiased pooled-group sample variance.
Negative Bhat is retained. The residual is a coarse group: these components
are not automatically between-token and within-token components. Historical
F4 already has corrected group and inverse-probability token estimators.
The variance identity and its correction are classical, not a novelty claim.

**Acquisition.** M4 selects one of the saved positions0/4/9 using fixed-first,
seeded random, entropy, or prefix-mass-weighted numerical jump. A separate
task pilot selects using block0 E3 sensitivity and evaluates block1, charging
all three block0 forks plus the selected block1 production. Gray selectors
conservatively pay both saved blocks although their displayed task score uses
block1. This is a retrospective restricted-position ablation, not a dense
screening benchmark or a window-adaptive policy. No windows receive an adaptive
budget; hence no adaptive-window natural-sampling gain is claimed.

M5 probes eight validation IDs, two per dataset, selected lexicographically
before querying the local checkpoint. At each saved singleton candidate, it
measures final decoder hidden-state displacement after consuming exactly the
prefix and forced token, at query b+1. The proxy is
`m_b*q50(token)*L2(h(prefix+token)-h(prefix+greedy))`.
It competes with probability, entropy, numeric jump and random selection of
one saved candidate. Full-prefix/cache q50 and logit parity and capture-on/off
parity are checked. Local-state distance does not establish a causal mechanism
or approximate a whole autoregressive outcome by mathematical identity.
All candidate query costs are charged to the white-box selector. A native
Windows Job Object enforces a300-second process-tree ceiling. No sampled
trajectory is generated by this probe.

**Estimation.** Objective A evaluates realized MASE and MAE/context-IQR of the
**same fixed natural-N60 mean forecast**. Squared-loss Ridge on raw losses
targets a linear approximation to `E[L|features]`, which supports expected-loss
ranking; historical log1p-Ridge targets a different conditional expectation.
The original35/49-feature log models are reproduced separately, then raw-target
versions change only their response transformation. New interpretable risk
models have eight common features, or nine with a single added conventional,
generic FPA, task, between, within or sparse feature. The conventional ninth
feature is natural interval width. Standardization and fixed z clipping at±5
use training data only; the intercept is recentered after clipping. Raw risk
scores may be negative and are reported. Alpha0.1/1/10/100 is selected by
validation squared error; there is no train+validation refit.

Risk-coverage retains the least-scored fraction. **Code convention** integrates
by trapezoid over1/n..1, with random AURC=`mean(L)*(1-1/n)`.
**Published discrete convention** averages all n coverage risks, with random
AURC=`mean(L)`. In each case
`NEAURC=(AURC-oracle)/(random-oracle)` uses its matching integration;
ties receive their expected risk and a constant-loss denominator is undefined.
One convention is never normalized by the other's random/oracle areas.

B1 estimates `p_q50(E)` with the historical exhaustive first-token or
first-deviation partition: `phat=sum_g w_g mean(E_g)` and conditional variance
`sum_g w_g^2 s_g^2/n_g`. Classical cost-aware Neyman allocation has
`n_g proportional to w_g*sigma_g/sqrt(c_g)`. M7's new E3 replay starts from
fixed proportional-production pools. The independent N4 pilot provides a
Jeffreys-smoothed variance, shrunk halfway toward1/4; a greedy rule purchases
complete recorded batches by predicted variance reduction per measured second.
All pilot and touched-batch costs are charged. Every stratum remains represented.
The natural comparator takes the largest whole completed endpoint within the
method's recorded cost. References never choose allocations or endpoints.
Saved generation times were not proven independent of outcomes: this is a
retrospective timing replay, not an unbiased sequential-stopping theorem or a
prospective runtime guarantee. Reference N2000 is finite; split-N1000 sensitivity
and signed reference-variance corrections remain available in exports.

B2 uses actual futures. A small linear probability regression, projected
to[0,1], compares affine natural probabilities, affine b0-mixture probabilities,
and equal-dimensional natural-plus-passive versus natural-plus-FPA features.
The proper score is E3 Brier. It is separate from loss prediction. Empirical
weighted CRPS also scores natural N60 and the b0 mixture against observed
values; this V-form scores the supplied finite predictive distributions and
has finite-ensemble bias. Their acquisition budgets differ, so it is not an
efficiency or recalibration claim. H2 Brier is averaged **after scoring each
individual estimate**, preventing the previous mixture of ten-repetition
averages with single estimates.

## Statistical and computational interpretation

H1 bootstrap intervals resample datasets then original IDs with fitted models
fixed; H2 first averages squared errors over repetitions within each original
window. Repeated estimates share a pilot, and MC endpoints are reused across
methods; neither becomes additional forecast-series observations. There are
only four internal/H2 dataset blocks, correlated channels and one Weather OOD
dataset. No permutation significance claims or equivalence claims are made.
Intervals omit refitting, pilot-to-pilot and unresolved channel dependence.
Per-dataset results, scale/extrapolation diagnostics and both normalizations
are required alongside aggregate scores. Comparisons are not multiplicity-
adjusted confirmations; candidate selection used previously examined evidence.

Method costs are composed from saved shared setup, amortized loading, natural
sampling, SGA replay/graph and conditional generation. The full new feature
extraction is conservatively charged to each FPA model; it is not independently
timed for every feature. Saved I/O/process overhead is not fully attributable.
Offline analysis wall/CPU time and new model-process wall time are separate
receipts. Reusing raw samples avoids new inference but does not make their
original acquisition free in a deployment comparison.

## Literature and novelty audit

The original [FPA methods, Sections2.1–2.4](https://arxiv.org/html/2412.07961v1)
define prefix-conditioned alternate completions, task outcome representations,
weighted outcome distributions and across-prefix CPD/survival analysis.
Greedy is an example base path. Our independent conditional q50 draws use
ordinary sample means, not an additional multiplication by sampled path
likelihood. The ICLR proceedings PDF and arXiv v2 endpoint were unavailable
through the browser; this review explicitly read arXiv v1's methods.

[Forking Fast, Section2](https://arxiv.org/html/2608.19611) combines lower
sampling density with PELT segmentation and kernel-weighted Dirichlet pooling,
with tuning on held-out sample folds. It addresses model-distribution estimation;
it does not establish forecasting-error prediction or TSFM calibration.
The sprint does not reproduce its smoothing algorithm or claim sparse sampling
or generic pooling as new.

[SGA, Section3 and AppendixB.1](https://arxiv.org/html/2609.28582)
uses slicing, DTW graph merging and entropy-aware graph complexity. The
[pinned author implementation](https://github.com/zhangsq-nju/SGA/tree/03d8133912c4e5c813cae084ca5f5358d7e5a206)
uses seasonal scaling, length-normalized DTW, first-match merging, root weight1,
node weight1+entropy and trapezoidal AURC; these differ from printed equations.
Our port uses H32/q50 and averages three K20 graph scores; it is not a full
reproduction of published benchmark performance. Author fixtures and prior
regression tests remain intact. SGA is a baseline; FPA representations here do
not use its graph. Variance decomposition, stratification, importance sampling,
proper scoring and Ridge are classical. No methodological novelty is established.

## Five central findings

### 1. Measurement corrections matter; they do not establish utility — observed

Matched20/20 full-suffix W1 has median0.08850 IQR for selected-alternative
averages versus0.06127 for independent same-token controls;16.46% of the960
position-level alternative averages are at or below their matched null.
The scalar late between-group estimator is negative at40.63% of positions;
its median is0.000025 versus within-group0.02589. The median residual mass is
0.6483. Small coarse-group effects therefore do not establish small effects
for every unobserved residual token. No noise subtraction is promoted to a test.

A **pure** aggregation-weight ablation uses identical b0 groups, reference,
N40 paths and full suffix, including the residual group and the zero-distance
reference. Uniform-group versus q50 weighting gives internal MASE NEAURC
1.00047 versus0.71058: delta−0.28989, conditional95%CI[−0.61788;−0.01861].
Weather gives0.35012 versus0.34520, delta−0.00493[−0.08737;0.09342].
This supplements the initial benchmark because historical F1 versus F2 changes
more than weights. It was added after the first comparative scores and remains
exploratory. Uniform **groups** are not uniform individual residual tokens.

Full-suffix versus fixed22 changes the mean weighted descriptor by0.000899 IQR
across960 positions, with range[−0.19259;0.05410]. Recomputed fixed22 features
match historical F2 to1.12e−16; all historical log-Ridge predictions reproduce
to8.51e−14. These checks protect historical behavior rather than replacing it.
Alternative explanations include coarse grouping, finite-N distance bias and
different regularization chosen by validation. Weighting and variance correction
are established techniques. The informative follow-up is independent
event-specific estimation with an exhaustive partition, not a significance
claim about these selected exploratory risk differences.

### 2. Correcting H1's target and feature count does not yield robust practical A gains — observed

With the same historical35/49 features, raw-loss M3−M1 MASE delta is
−0.10228 internally[−0.73256;0.22613] and+0.02831 Weather[−0.20889;0.26200].
There is a positive normalization-specific result: raw MAE/IQR M3 improves
0.25576→0.20147 internally and0.10324→0.07080 Weather. The Weather delta is
−0.03244[−0.08884;−0.00898]. It retains unequal feature counts and is not a
robust efficiency result; the smaller conventional control gives0.06811 Weather.

In nine-feature designs, the numerical task proxy improves internal MASE from
0.88266 to0.77112, delta−0.11154[−0.41459;0.00741], but worsens Weather from
0.26844 to0.34492, delta+0.07648[0.01302;0.16456]. Internal risk at25% and50%
coverage is unchanged,0.59221 and0.67746. The **raw natural-SD score** already
gives0.58010 internally at a much smaller cost. A favorable change against one
learned baseline is therefore not a practical advantage against passive methods.

The corrected extra-MC subset comparisons refit on the same80 training IDs,
with identical forecasts and observed targets. Task-numeric minus extra-MC MASE
is+0.08746 internally[−0.28061;0.40712] and+0.32228 Weather
[−0.00463;0.63235]; all added FPA MASE point differences against extra MC are
unfavorable. They do not prove equivalence or absence of FPA information.
Extra MC was budgeted for the original **full** conditional collection;
comparisons against the cheaper sparse/b0 representations spend unequal budgets
and do not resolve their efficiency. Full-collection matching retains the
historical157/160 sources within25% tolerance.

Counts of coefficients are matched in the new scalar ablations, but effective
degrees of freedom are not identical: MASE conventional control8.02, generic
FPA9.73, numerical task8.38, including intercept. Validation-chosen penalties,
feature correlation, chronology, scales and limited training remain competing
explanations. Raw-target learning is an estimand correction, not a novelty.
An A follow-up would first have to beat a monotone natural-SD baseline and an
equally informed extra-MC control on new IDs; it is not the next recommended run.

### 3. B1 has a narrow event-specific signal; the new adaptive allocation fails — observed/suggested

The original primary comparison remains failed at runtime ratio1.879.
The **new retrospective endpoint comparisons** have100% within25% tolerance
for first-token proportional,96.21% for first-deviation proportional and98.97%
for Neyman, averaged first over repetitions within source. MC endpoints spend
less time than their conditional comparator; they are not exactly equal costs.

For all four events, conditional/MC RMSE ratios remain unfavorable:
P1 proportional1.1475, P2 proportional1.2238, P2 Neyman1.2587, new E3 batch
replay1.3853. For the pre-existing E3 event alone, P1 is0.7746 and P2 is0.8746.
P1 RMSE is0.009171 versus0.011840, at28.795 versus27.201 recorded variable
seconds; delta MSE−0.0000560, conditional95%CI[−0.000154;0.000018].
P2's delta is−0.0000383[−0.000190;0.000079]. Neither interval establishes
an independent generalization result. P1 loses in London; P2 loses in London
and Electricity. Full per-dataset intervals are in the synthesis CSV.

The **new** pilot-shrunk E3 allocation has E3 RMSE0.013599 versus0.012754,
ratio1.0663, at24.811 versus23.331 seconds. All128 replays reconstruct exactly
from their declared raw objects, counts and charged costs. This particular
allocation offers no observed aggregate advantage. Pilot noise, indivisible
saved batches, group coarseness and limited between-group variation remain
explanations; no optimal-allocation theorem is contradicted.

P1's favorable E3 direction persists against both independent N1000 blocks:
RMSE0.010282/0.010720 versus MC0.013018/0.012780. The N2000 reference variance
for E3 averages about0.000025, so finite-reference error is material. Ordinary
stratification is classical. The only surviving scientific hypothesis is
**event-dependent finite-budget usefulness on this TSFM**, requiring a new
prospective comparison with full method-specific overhead.

### 4. B2 remains distinct from B1, with a large prevalence shift — observed/hypothesis

E3 occurs11/153 train,12/51 validation,23/52 internal test and8/64 Weather.
Electricity changes from0/38 training events to7/13 test; Traffic from0/58
to13/19. These are actual observed futures, not model probabilities. This
unconditional shift is consistent with chronology/domain effects; it does not
by itself identify conditional miscalibration or establish a leakage defect.

On Weather, natural-plus-FPA Brier0.04202 improves on the matched two-feature
passive calibrator0.05671, delta−0.01469[−0.03003;0.00106]. Internally it worsens
0.15076→0.16042; raw natural probabilities are better still at0.13774.
Weather raw natural versus raw b0-mixture Brier is0.05030 versus0.04461.
The latter uses more acquisition; an improvement can reflect less probability
estimation noise rather than correction of model bias against reality.

Empirical CRPS/IQR natural versus b0 is0.309287/0.309165 internally and
0.385634/0.377871 Weather, at unequal acquisition costs and finite-ensemble
bias. These values do not demonstrate recalibration. Proper-score regression
is conventional; no TSFM calibration contribution is established. The useful
follow-up would require independent labeled windows and a prevalence-aware
development/evaluation protocol. Additional model sampling cannot create
the missing observed-future calibration evidence.

### 5. Sparse acquisition is feasible; white-box superiority is unestablished — observed

The mass/jump selector chooses b0 on313/320 windows, b4 on5 and b9 on2.
Among the96 windows with nonzero held-out E3 sensitivity, mean captured
prefix-weighted sensitivity is0.7432 for mass/jump versus0.7646 for the task
pilot, at14.281 versus25.694 seconds of conditional generation. The other224
windows have zero denominator and no retention fraction. High median retention
largely reflects early-prefix probability mass, not a proven detector of all
consequential decisions. The selection pilot does not improve the H1 ranking
enough to beat conventional baselines.

The eight-window M5 probe passes full-prefix/cache q50/logit and capture-on/off
parity. It makes120 local candidate/reference state queries, generates zero
new trajectories, and finishes in66.790 seconds including interpreter/loading
overhead, under the300-second external limit. Its choice agrees with numerical
jump on7/8 windows. The mean selector query/encoder increment is0.940 seconds;
selected-law generation plus this increment is3.333 seconds versus2.396 for
jump. Shared historical setup, loading and validation-parity work are separate.

The probability-weighted conditional effects are reported alongside unweighted
effects in `review_v1/whitebox_summary.csv`; a raw conditional W1 maximum does
not establish predictive importance. This is a feasibility comparison at the
same saved law sample counts, **not an actual-runtime-matched performance
benchmark**: indivisible saved batches cannot spend the gray selector's
remaining fractional budget, and no independent high-budget candidate reference
was collected. Eight previously observed validation IDs cannot validate a
learned selector or real-error improvement. Local state displacement and sparse
selection are existing ideas. There is no evidence here justifying a larger
white-box campaign ahead of simpler B1 controls.

## Method comparison

The complete requested columns, objectives, costs and limitations are in
[method_comparison_all_objectives.csv](../../result/methodological_sprint_20261203/synthesis_v1/method_comparison_all_objectives.csv).
Lower scores are better. A runtimes are composed saved costs, not standalone
end-to-end benchmarks. B1 runtimes are recorded variable costs including any
pilot, with shared setup and unallocated historical I/O distinguished above.

| Method | Objective | Estimand | Dataset/cohort | Performance | Runtime | Baseline | Limitations |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Natural SD | A | passive dispersion/risk ranking | internal52 / Weather64 | NEAURC0.5801 /0.6921 | 6.99 s/window | common N60 forecast | proxy, no supervised fit |
| Conventional9 | A | raw expected loss in feature space | same | 0.8827 /0.2684 | 9.72 s | context+natural+SGA | fixed fits, shift |
| q/prefix generic fixed22 | A | coarse conditional W1 | same | 0.8904 /0.3486 | 50.01 s | Conventional9 | residual coarsening |
| q/prefix generic full suffix | A | different suffix estimand | same | 0.8268 /0.3495 | 50.01 s | fixed22 and Conventional9 | overlapping prefixes |
| Numerical task feature | A | expected late deviation proxy | same | 0.7711 /0.3449 | 50.01 s | Conventional9 / extra MC | not actual model-generated error |
| Between-group scalar | A | variance of late conditional means | same | 0.8429 /0.3292 | 50.01 s | within-group / Conventional9 | noisy, signed estimates |
| Sparse mass/jump | A | one saved-position E3 feature | same | 0.8503 /0.3551 | 24.04 s | fixed-first / random / entropy | only b0/4/9 available |
| P1 proportional | B1 | q50 E3 probability | H2:29 sources | RMSE0.009171; MC0.011840 | 28.795 vs27.201 s | completed MC endpoint | CI includes zero; all4 ratio1.1475 |
| P2 proportional | B1 | same E3 probability | same | RMSE ratio0.8746 | 31.037 vs28.567 s | its MC endpoint | dataset dependence; all4 ratio1.2238 |
| New E3 batch replay | B1 | same E3 probability | same | ratio1.0663 | 24.811 vs23.331 s | its MC endpoint | finite pools/shared pilot |
| Natural+FPA calibration | B2 | observed-future E3 probability | internal52 / Weather64 | Brier0.16042 /0.04202 | saved acquisition; small offline fit | passive0.15076 /0.05671 | shift; CIs include zero |
| Local hidden-state selection | acquisition feasibility | local post-token state proxy | validation8 | same jump choice7/8 | selector+0.940 s/window | strong gray selectors | no runtime-matched utility claim |

Per-dataset H1 MASE NEAURC, fixed nine-feature fits:

| Dataset | Test N | Conventional9 | Generic q/fixed22 | Numerical task | Between-group |
| --- | ---: | ---: | ---: | ---: | ---: |
| Electricity | 13 | 0.47552 | 0.43835 | 0.44512 | 0.46102 |
| London | 13 | 1.59234 | 1.51224 | 1.16422 | 1.37594 |
| Pedestrian | 7 | 0.66203 | 0.66203 | 0.66203 | 0.66203 |
| Traffic | 19 | 0.40741 | 0.40741 | 0.36686 | 0.39246 |
| Weather OOD | 64 | 0.26844 | 0.34863 | 0.34492 | 0.32915 |

Per-dataset B1 E3 RMSE ratio to each method's own MC endpoint:

| Dataset | Windows | P1 proportional | P2 proportional |
| --- | ---: | ---: | ---: |
| Electricity | 9 | 0.75662 | 1.11837 |
| London | 9 | 1.08780 | 1.04728 |
| Traffic | 2 | 0.92016 | 0.73649 |
| Weather | 9 | 0.55747 | 0.60875 |

Traffic's two-window source-only interval cannot establish population certainty.
Aggregate intervals above and all per-dataset MSE intervals are in
[H2_E3_per_dataset_intervals.csv](../../result/methodological_sprint_20261203/synthesis_v1/H2_E3_per_dataset_intervals.csv).
Both AURC integrations, risk at fixed coverage, MAE/IQR sensitivities, raw SGA,
extra-natural controls and negative cases are retained in the exported tables.

## Executed artifacts and reproduction

The first benchmark completed in916.474 s wall /107.031 s CPU; independent
review154.140 s /17.563 s CPU; pure-weighting/control supplement140.099 s
/20.234 s CPU. These timings include substantial saved-file I/O and are
different from deployment acquisition costs. The main offline controller
receipt is918.117 s. The first run completed well below its two-hour ceiling;
the final reproduction launcher additionally uses native Windows process-tree
containment, as the model probe already did. Executed source snapshots are
retained, including the earlier controller version; estimands did not change.
Model-process wall time is conservatively charged66.790 s, versus the
researcher's180-minute maximum. No new dataset/model download, dependency,
TSFM training, cloud/GPU job or sampled trajectory was used.

Final offline suite: **346 tests passed in101.98 s**, including24 new tests.
The earlier345-test pass and all logs remain. The pure-weighting source copies
and new comparison plan explicitly record the supplementary analysis timing.

Finalized evidence, each with a complete marker and hashes:

- `SPRINT/offline_v1/`:320 H1 and29 H2; features, forecasts' realized losses,
  fits, predictions, costs, B1/B2 estimates and comparisons; `manifest.json`.
- `SPRINT/whitebox_v1/`: eight fixed validation windows; candidate prefixes,
  local states/logits, choices and parity manifest. Parent plan/controller/log
  record the external limit and exact elapsed time.
- `SPRINT/review_v1/`: historical prediction parity, all128 raw allocation
  reconstructions, strong passive baselines, diagnostics, reference splits,
  and the original figure export, preserved unchanged.
- `SPRINT/figures_v2/`: four inspected figures and `methodological_figures.pdf`;
  adds the strong natural-SD control visibly and shortens a clipped interval
  axis label. The underlying numerical tables are unchanged.
- `SPRINT/weighting_v1/`: identical-partition uniform/q ablation, completed
  extra-MC controls, all raw input IDs, fits and event prevalence by split.
- `SPRINT/synthesis_v1/`: full method comparison, per-dataset B1 intervals,
  strong-passive comparisons and effective-capacity diagnostics.
- `SPRINT/initial_state.json`, `closure.json`, `GIT_HANDOFF.md`,
  `pytest_final.json` and `CHATGPT_RESEARCH_HANDOUT.md`: state, preservation,
  tests, selective staging proposals and self-contained transmission.

Reproduce into **new destinations**; do not overwrite these completed analyses:

```powershell
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe scripts/viz/benchmark_chronos_methodological.py --output result/REPRO_SPRINT/offline_v1
.venv/Scripts/python.exe scripts/viz/ablate_chronos_methodological_weights.py --offline result/REPRO_SPRINT/offline_v1 --output result/REPRO_SPRINT/weighting_v1
.venv/Scripts/python.exe scripts/viz/review_chronos_methodological.py --offline result/REPRO_SPRINT/offline_v1 --whitebox result/methodological_sprint_20261203/whitebox_v1 --output result/REPRO_SPRINT/review_v1
```

These commands reuse local raw trajectories and need no pretrained inference.
The completed model probe command is recorded in its plan/controller; rerunning
it would consume a new model-work authorization. Raw data and model checkpoints
are ignored local artifacts and are not supplied by a Git clone alone.

## Prioritized hypotheses and one next bounded recommendation

Only two **simple B1 partitions** retain weak, event-specific plausibility;
neither is a validated superior algorithm. No A or B2 practical-advantage
claim survives all the present controls. New E3-adaptive allocation and M5
do not receive priority over these simpler challengers.

| Priority / approach | Why it remains testable | Remaining competing explanation | Smallest falsifier and cost |
| --- | --- | --- | --- |
| 1: P1 proportional, fixed E3 | exhaustive known q50 weights, no noisy local allocation pilot; E3 ratio0.7746 and two-reference direction agree | extra5.9% runtime, finite-reference noise, Weather composition | fresh equal-budget E3 estimates; reject practical promise if improvement<10% or cost audit fails; about20 min production for this arm in the shared pilot below |
| 2: P2 proportional, fixed E3 | tests whether early first-deviation partitioning adds useful event structure; no pilot overhead | Weather/Traffic dependence; higher stratum overhead; two datasets already lose | same fresh windows and budgets; reject if no improvement versus MC or P1; about20 min production for this arm, shared reference and MC costs |

**One suggested next experiment, requiring researcher approval:** a prospective
paired B1 E3 feasibility pilot on12 new original IDs, three each from the four
available H2 datasets, selected using context/identity only. Freeze P1, P2 and
natural MC allocations from a separate technical timing rule before production;
four independent repetitions per method/window and independent2×N1000
references. Keep all four historical events as secondary diagnostics. Charge
selection, setup, conditional generation, estimation and shared loading
explicitly; keep allocation and observed-future targets separate.

Assumptions: about25 s/method/repetition, about115 s/reference2000/window,
roughly83 min total before overhead; allow20% contingency under an external
**120-minute model-process cap**. Reserve0.5 GB including raw tokens/values,
metadata and partials; an estimated96 000 H32 paths alone need about37 MB
uncompressed at int64 tokens/float32 values. These are planning estimates, not
measured new-campaign outcomes. If timing cannot meet the cap, stop at atomic
checkpoints without an adaptive grid expansion.

Predeclare failure if fewer than80% of source-averaged comparisons meet
runtime tolerance[0.8;1.25], or neither partition reduces E3 RMSE by at least10%
with a consistent direction in at least three datasets. Passing only motivates
a separately approved larger validation; four datasets and12 IDs are still
insufficient for a broad confirmatory claim. **This pilot is proposed, not run.
The present sprint stops for researcher review.**
