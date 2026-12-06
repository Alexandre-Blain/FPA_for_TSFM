# Decisive B1 sprint — 3 December 2026

**Decision: NO-GO for the prospective P1 pilot. Recommend Direction 3:
stop prioritizing the current B1 partitions.** The offline mechanism does not
support a credible 10% RMSE benefit at historical measured cost across datasets.
No new pretrained inference, timing probe or trajectory was generated:
**0 / 10,800 authorized model-process seconds**. This is a bounded negative
result about these partitions, events and implementation, not all FPA.

The [French meeting brief](FPA_SUPERVISOR_BRIEF_20261203.md) is intended for
7–11 December. The [previous methodological report](FPA_METHODOLOGICAL_SPRINT.md),
[bias audit](FPA_BIAS_AND_CONCLUSION_AUDIT.md) and
[original campaign report](FPA_INCREMENTAL_VALUE_AND_EVENT_SAMPLING.md)
remain unchanged. This report has three central findings below.

## Provenance, execution and definitions

Evidence root: `result/decisive_b1_20261203/` (NEW). Raw historical run:
`result/incremental_campaign_20261126T132759Z/` (RUN). Prior sprint:
`result/methodological_sprint_20261203/`. Initial local branch `main`, clean
worktree, pre-researcher-commit HEAD
`b279a89a577d913573ef6cbe9f4725da7c628ad3`; GitHub main independently returned
that same SHA. New source/doc edits remain uncommitted; all raw runs and NEW
are ignored local artifacts, absent from a Git clone. Codex made no Git writes.
The exact request, initial file inventory, gate plan, decision, source snapshots
and closure are retained under NEW. A new commit SHA is unknown until the
researcher commits.

Only the **29 atomically finalized H2 windows** were read: 9 London, 9 Australian
Electricity, 9 Weather, 2 Traffic. Seven incomplete windows remain excluded and
preserved. These are one window per original ID; 11 IDs have ten production
repetitions, 18 have one. Repetitions are not extra sources. We verified all
16,310 bound ensembles and 438,984 saved complete H32 paths, array/manifest
checksums, prefixes/supports, exact partition reconstruction, production
probabilities, references, recorded generation costs and all 128 adaptive
replays. No effective low-32-bit RNG alias occurred within those ensembles;
this does not prove statistical independence. No observed future targets were
read in this diagnostic. The three local checkpoint files match their historical
hashes; the pretrained model was not loaded.

Historical policy: Chronos-T5-mini revision
`bd6a4fde8403b8469acd0abd52852b29dbe61c7b`, CPU float32, C512/H32,
four CPU threads, sampling batch32, valid numerical tokens, T1, top-k50 with
ties retained, top-p1: **q50**, distinct from untruncated `p_sel`.
E3 is `mean(values[:,24:32]) <= context[-1] - .5*context_IQR`, zero-based,
including coordinates24–31. Other events remain minimum8–31 below last−IQR,
maximum8–31 above last+IQR, and terminal direction disagreement with the greedy
path, with neutral band ±.05 IQR. These fixed outcome events are different from
strictly post-fork W1/ED; no distance estimand was changed.

P1 partitions the first output token into greedy, two highest-q50 alternatives
and exhaustive residual. P2 partitions the first deviation from the greedy
prefix over positions0–4, plus the all-five-greedy branch. Weights are exclusive,
exhaustive and sum to one. The historical greedy prefix is an artifact policy,
not a defining restriction of FPA. Interventions are on generated tokens, not
historical observations or the real physical system.

## Mathematics and cost assumptions

For event indicator Z, stratum probabilities p_s and exact q50 weights w_s:

\[
p=\sum_s w_sp_s,\quad
W=\sum_s w_sp_s(1-p_s),\quad
B=\sum_s w_s(p_s-p)^2,\quad T=p(1-p)=W+B.
\]

For n_s fixed independent whole-path draws, let m_s be the event frequency and
u_s the unbiased Bernoulli sample variance. The diagnostic uses

\[
\widehat W=\sum_s w_su_s,\qquad
\widehat B=\sum_s w_s(m_s-\widehat p)^2
 -\sum_s w_s(1-w_s)u_s/n_s,
\]
\[
\widehat T=\widehat p(1-\widehat p)+\sum_s w_s^2u_s/n_s
 =\widehat W+\widehat B.
\]

Negative corrected B is retained. It indicates estimation uncertainty, not
negative population variance. P1 uses independent proportional-production
paths pooled within each source; P2 pools independent uniform and proportional
production paths, improving measurement of small strata. Pilots, natural MC
and references do not enter these stratum measurements. Their historical
allocations depend on weights/timing, not event successes. Sources remain
equally weighted in pooled comparisons despite unequal Monte Carlo precision.

Let c_s and c_0 be measured conditional and natural seconds/path, C a fixed
budget, and h_P,h_0 relevant setup/selection/pilot costs. With locally linear
costs and continuous allocations:

\[
V_{MC}=Tc_0/(C-h_0),\qquad
V_{prop}=W\bar c/(C-h_P),\quad\bar c=\sum_s w_sc_s,
\]
\[
n_s^*=\frac{(C-h_P)w_s\sqrt{p_s(1-p_s)/c_s}}
 {\sum_jw_j\sqrt{p_j(1-p_j)c_j}},\qquad
V_{oracle}=\frac{(\sum_sw_s\sqrt{p_s(1-p_s)c_s})^2}{C-h_P}.
\]

The oracle follows by Cauchy–Schwarz/Lagrange optimization. It knows all
variances for free and ignores integer minima; it is a diagnostic bound under
this cost model, not an implementable new method. Thus

\[
R^2=\frac{V_{prop}}{V_{MC}}=
(1-B/T)\frac{\bar c}{c_0}\frac{C-h_0}{C-h_P}.
\]

At equal path costs/overheads, a 10% RMSE reduction requires B/T≥.19. With
larger conditional costs it requires more. None of these classical identities
establishes a new stratification theorem.

The budget per source is its mean recorded anchor480 proportional generation
plus aggregation and setup, around 30 seconds. Per-stratum costs pool actual
generation timings/counts; natural costs pool saved natural timings/counts.
The main diagnostic charges all recorded window setup to the conditional
method and zero to MC. Sensitivities remove setup entirely or charge it
symmetrically. Unknown extra overhead is zero in optimistic calculations;
shared model loading/reference generation are separate. Fixed proportional
methods require no outcome pilot. Recorded Neyman/IS comparisons charge their
full local pilot, about 6.38 seconds on average. Unattributed historical I/O
cannot be assigned retrospectively and is not claimed to have been measured.

The [allocation table](../../result/decisive_b1_20261203/review_v2/allocation_gaps.csv)
separates actual integer counts from ideal proportional counts. P2 proportional
has about 6.56 strata at the minimum n2, with a mean estimated allocation
variance ratio1.024 versus ideal proportional at the same N; P1 is0.9994.
Batch effects are already present in measured unit costs, not separately
identified causal overheads. These are local cost extrapolations, not new
end-to-end timing measurements or universal bounds on optimized implementations.

Parameter uncertainty uses20,000 independent conditional binomial diagnostic
posterior draws/source/event with Beta(.5,.5), plus Beta(.1,.1)/Beta(1,1)
sensitivities. The ranges condition on weights, selected windows and fixed
timings; they exclude future hardware/throughput and dataset uncertainty.
Exact individual Clopper–Pearson intervals, computed by tested binomial CDF
inversion without a new dependency, protect zero/all-success boundaries.
They are not simultaneous intervals across all comparisons.

## Finding 1 — The measured partition explains too little event variance (observed/suggested)

P1 E3 has mean W=.0521872 and corrected B=.00007216: **B/T=.1381%**.
The ideal equal-path RMSE ratio is **.99931**, about.07% improvement, far below
10%. P2 gives B/T=.0915% and ratio 0.99954. These are ratios of source-averaged
variance components, not averages of source ratios. Four P1 E3 between estimates
are negative; eleven sources have zero estimated total variance. Neither is
silently clipped or interpreted as exact absence of model events.

| Event | P1 corrected B/T | Ideal equal-path RMSE ratio | P2 corrected B/T |
| --- | ---: | ---: | ---: |
| E1 downside | −.0496% | 1.00025 | .2505% |
| E2 upside | −.1037% | 1.00052 | .0945% |
| **E3 late mean** | **.1381%** | **.99931** | **.0915%** |
| E4 terminal direction | .5091% | .99745 | .4499% |

E3 is not distinguished by a large measured between-stratum component.
P1 residual mass has median.8406, range.0498–.9123. Coarsening can hide
differences between individual residual tokens, so this does not prove every
token is uninformative. Late trajectories may also lose dependence on these
early decisions; that is a hypothesis, not a tested causal explanation.

The source-averaged conditional/natural unit costs are .06775/.05733 seconds.
At equal measured budget, the pooled P1 diagnostic median RMSE ratio is1.1086
with fixed-cost95% range[1.1054,1.1107]; P2 is1.1009. Even free variance knowledge
does not yield a favorable pooled oracle under the recorded cost model.

| Dataset | IDs | Historical P1 E3 RMSE ratio | Expected ratio, setup charged | Optimistic zero-setup95% range |
| --- | ---: | ---: | ---: | --- |
| Electricity | 9 | .7566 | 1.0994 | [1.0776,1.0831] |
| London | 9 | 1.0878 | 1.1155 | [1.0901,1.1021] |
| Traffic | 2 | .9202 | 1.1192 | [1.1019,1.1046] |
| Weather | 9 | .5575 | 1.1107 | [1.0854,1.0982] |

These expected ratios are conditional diagnostics; the historical column uses
retrospectively selected completed MC endpoints, a different comparison.
All three priors leave every dataset's optimistic lower range above1.07.
Two all-zero windows, London T001156 and Weather T000209, permit favorable
zero-setup tails without observed event evidence. They are retained as boundary
exceptions; neither validates screening or a multi-dataset practical benefit.

![Cost mechanism versus historical error](../../result/decisive_b1_20261203/review_v2/cost_mechanism.png)

**Interpretation:** fixed-cost evidence fails the prospectively declared utility
gate; `offline_gate.json` records NO-GO before any inference. This is a decision
under historical cost evidence, not proof that future P1 cannot ever win.
Alternative implementations or refined partitions could differ. Equal-cost
theory and oracle allocation are classical; the scientific contribution here
is measuring their unfavorable conditions in this TSFM setting. A follow-up
would first need evidence of a materially stronger partition, rather than a
more elaborate allocation of almost identical event distributions.

## Finding 2 — The favorable historical realization is real but not a reproducible mechanism (observed)

Raw replay reproduces E3 P1 RMSE 0.009171 versus MC.011840, ratio 0.774557;
P2 ratio 0.874606. All-four-event ratios remain unfavorable: P1 1.147457,
P2 1.223802. The E3 pilot-guided replay remains worse,1.066279; Neyman1.163585.
No favorable result is removed or substituted for the failed original primary.
Historical primary runtime ratio1.879 and its0% matching compliance remain
unchanged. Retrospective P1 endpoint compliance is100%, at mean 28.795 versus
27.201 recorded variable seconds; it is not prospective validation.

Weather and Electricity contribute approximately−.0000331 and−.0000230 to
the pooled P1 delta MSE−.0000560; London offsets about+.0000032.
Removing any single ID leaves ratios 0.7215–.8389. Removing any two gives
.6688–.9184: deleting Electricity `ac38382f…` and Weather `ae8ff779…`
removes the practical10% point benefit while retaining a favorable sign.
Removing Weather as a dataset gives 0.8665; removing London gives 0.7194.
The result is not solely one outlier, but it is sensitive to composition.

The additional paired source bootstrap within the **four fixed dataset blocks**
gives delta MSE95% interval[−.000129,+.00000614], still including zero.
This conditions on the fitted historical design, saved references, shared MC
pools and pilots; it is not an interval over a population of datasets.
Traffic has only two sources. No four-block permutation significance claim,
equivalence claim or multiplicity-adjusted discovery is made.

Observed versus variance-predicted MSE, including finite references:

| E3 comparison | Observed method/MC MSE | Predicted method/MC MSE | Predicted RMSE ratio |
| --- | --- | --- | ---: |
| P1 | .0000841 / .0001402 | .0001481 / .0001350 | 1.0473 |
| P2 | .0001225 / .0001601 | .0001536 / .0001313 | 1.0819 |

Predictions use actual saved counts and estimated stratum variances; they are
diagnostics with measurement error, not independent truths. On the eleven
ten-repetition sources, the descriptive RMS replicate-variance P1/MC ratio is
.977, rather than a10% improvement. Those sources are an uneven selected subset.
The favorable realized errors are consistent with Monte Carlo/reference
fluctuations and selection among exploratory events; this does not identify
which fluctuation caused each window's result.

Both independent N1000 reference blocks retain P1's favorable direction.
Their combined N2000 reference variance averages about.000025 for E3.
For shared reference r, the error difference is
`(a-r)^2-(b-r)^2=a^2-b^2-2(a-b)r`; its conditional reference variance is
`4(a-b)^2 Var(r)`, not the sum of two independent error variances.
After averaging repetitions within source, the aggregate plug-in SD from
reference uncertainty alone is 0.0000249, or.0000258 at individual CP upper
variance sensitivities. These are contributions to uncertainty, not complete
confidence intervals. Reference splits and boundary controls do not turn
finite r into model truth.

![Variance fractions and deletion sensitivity](../../result/decisive_b1_20261203/review_v2/variance_and_deletions.png)

The left dashed line is the19% variance fraction required for10% RMSE benefit
at equal path costs; actual costs demand more. All deletion pairs, negative
cases and signed estimates are included. Novelty is an empirical mechanism
audit, not a new Monte Carlo method. Independent production repetitions on a
genuinely more informative partition would be needed to establish an advantage;
this report does not authorize or launch them.

## Finding 3 — Current evidence favors returning to generation dynamics (suggested)

**Recommend Direction 3 for the current B1 approach.** Direction1, task-specific
partition/allocation development, lacks evidence that allocation is the main
limitation: P1 is already near proportional and its between-event component
is tiny; its free oracle also loses at measured cost. Direction2, screening,
has no validated beneficial regime here. Entropy/residual-mass associations
are only retrospective measurements; computing the variance diagnostic itself
requires conditional samples and is not a free screening feature. Unobserved
future targets are unnecessary for model-law benefit assessment, but cheap
pre-query identification has not been demonstrated.

This preserves the broader distinction: B1 estimates a functional of q50;
A predicts actual forecast error; B2 evaluates probabilities against observed
futures. The previous sprint's A gains were not robust against passive/extra-MC
controls, B2 Weather improvement was uncertain and changed direction internally,
and the white-box probe established feasibility only (66.790 seconds,
zero new trajectories, choice equal to numerical jump on7/8 windows).
These are preserved prior findings, not new A/B2/white-box experiments.
SGA remains a forecasting-reliability baseline, not a required FPA component.
For Paper1, this strengthens C1 measurement and C2's characterization of an
unfavorable regime. It does not establish C3 temporal interpretation, a new
efficient algorithm, or a publication-ready contribution by itself.

The actual [FPA sampling method](https://arxiv.org/html/2412.07961v1)
resamples alternative tokens after a fixed prefix and represents weighted
outcomes; greedy is an example policy. Our unconditional E3 estimator adds
an exhaustive q50 partition but uses classical stratification.
[Forking Fast, Methods](https://arxiv.org/html/2608.19611) estimates conditional
outcome dynamics with PELT segmentation and kernel-weighted Dirichlet pooling,
cross-validated over sample folds. Its temporal smoothing target differs from
our single unconditional event probability; pooling unequal prefix laws could
introduce bias. No Forking Fast reproduction occurred here.
[SGA, Section3.2](https://arxiv.org/html/2609.28582) builds a DAG from sliced
sampled forecasts, merges similar nodes and scores graph complexity for
reliability. It does not establish this B1 variance advantage.

Classical comparators include
[Étoré–Jourdain, introduction and Section1](https://arxiv.org/html/0711.4514v2),
which derive stratified variance/optimal allocation and study adaptive sampling,
and [Wright, Section2](https://www.census.gov/content/dam/Census/library/working-papers/2019/adrm/RRS2019-03.pdf),
which derives unequal-cost allocation and discusses integer constraints.
Owen's author-hosted chapter is relevant but its PDF could not be retrieved
through the browser; it is not represented as read in this iteration.
No novelty, improved forecasting accuracy/calibration, or causal physical
interpretability follows from the present negative diagnostic.

**Exactly one next bounded recommendation, proposed and unexecuted:** a two-hour
offline C2/C3 analysis on the already finalized H1 numerical paths at b0/4/9,
splitting saved N40 into independent N20 blocks. Predefine one temporal
propagation contrast, excluding the forced coordinate, and ask whether it
replicates beyond matched same-token noise, q50 and direct jump J. Cost:
0 pretrained model seconds, no download, ≤0.1 GiB new artifacts. Falsifier:
no residual numerical-trajectory effect replicates on held-out blocks after
those controls. Researcher approval of that bounded contrast is required;
no analysis or next campaign is auto-launched. This is a generation-dynamics
question, not another claim of B1 sampling efficiency.

## Artifacts, validation and reproduction

NEW contains `offline_plan.json`, `offline_gate.json`, `OFFLINE_GO_NO_GO.md`,
`model_budget_ledger.json`, `initial_state.json`, `closure.json`,
`GIT_HANDOFF.md`, `CHATGPT_RESEARCH_HANDOUT.md` and `pytest_final.json`/log.
`offline_v2/` completed in 702.009 seconds wall /102.594 CPU seconds;
`review_v2/` in 31.384 /30.625 seconds. The first raw attempt failed on a valid
zero-count IS stratum; a review attempt needed a dependency-free interval helper,
then an explicit pandas column lookup. Failed pending directories and receipts
are preserved. These were offline failures, with no model-budget consumption.

Final suite: **358 tests pass in 106.32 seconds**, including 12 new mathematical
tests. Exact binomial enumeration validates unbiased W/B/T, literal cost
examples and Cauchy optimality, shared-reference covariance, signed negative
estimates and exact boundary intervals. No dependency change was needed.
The raw analysis's executed math snapshot predates the appended CP helper;
both source versions are preserved, with unchanged decomposition/cost functions.

The [mechanism table](../../result/decisive_b1_20261203/offline_v2/mechanism_sources.csv)
contains232 source×partition×event rows, including weights, within/between
components, ideal/cost-adjusted/observed ratios and uncertainty. The
[stratum table](../../result/decisive_b1_20261203/offline_v2/strata.csv) gives
exact weights, counts, successes and measured costs. Other finalized tables:
`potential_by_dataset.csv`, `measured_allocations.csv`, `observed_repetitions.csv`,
`observed_sources.csv`; review tables `observed_intervals.csv`,
`theory_vs_observed.csv`, `replication_variances.csv`, `reference_sensitivity.csv`,
`reference_uncertainty.csv`, `boundary_intervals.csv`, `leave_one_two.csv`,
`dataset_contributions.csv`, `prior_sensitivity.csv`, `allocation_gaps.csv`,
`variance_summary.csv`, `screening_proxies.csv`, `proxy_correlations.csv`.
Both analyses have hash-bound complete markers and manifests; completed
per-window reductions are atomic. PNG/PDF figures were visually inspected.

Reproduce into **new destinations**, using local raw files, without inference:

```powershell
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe scripts/viz/diagnose_chronos_b1.py --output result/REPRO_B1/offline
.venv/Scripts/python.exe scripts/viz/review_chronos_b1.py --offline result/REPRO_B1/offline --output result/REPRO_B1/review
.venv/Scripts/python.exe scripts/maintenance/prepare_chatgpt_handout.py
```

There is no prospective cohort/result to report because the mandatory gate
failed. The target16 IDs, three repetitions and2×N2000 references remain
unexecuted. Historical outputs, scientific reports, frozen configurations and
source modules were preserved; the closure records exact checks and new size.
The handout contains this report, the French brief, active documents and
explicitly selected scientific tables/figures. Stop for researcher review.
