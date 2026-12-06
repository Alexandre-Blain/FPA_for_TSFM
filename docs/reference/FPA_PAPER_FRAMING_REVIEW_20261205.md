# Paper framing review — 5 December 2026

**Recommendation: write an empirical measurement and characterization paper
about numerical trajectory information and its loss under branch coarsening
in Chronos-T5-mini.** The completed evidence supports this direction more
strongly than a new efficient estimator, a general consequential-token
selector, or a white-box/topological mechanism. This is a Codex recommendation
for researcher/supervisor review; the researcher has not yet adopted the
framing, and no supervisor has been contacted.

Proposed title: **Token Forks in Chronos: Numerical Trajectory Information
and Loss under Branch Coarsening**.

Proposed central claim:

> In a bounded study of Chronos-T5-mini, the probability-weighted dependence
> between a generated token and its numerical continuation is not adequately
> summarized by one selected alternative or a coarse residual branch.
> Same-draw full-support comparisons quantify what branch aggregation misses,
> while independent Monte Carlo blocks and numerical controls limit what can
> be inferred from large conditional effects.

The recommendation is **ready for a writing decision**, not a declaration of
publication-ready novelty. Full-token efficiency is unestablished. If the
supervisor requires a new method with transferable benefit at matched total
cost, that requirement is not currently met for the full-token target.

## Review scope and evidence

The researcher authorized the previous30-minute review recommendation on
5 December2026. Start15:33:35UTC /16:33:35 Luxembourg; deadline16:03:35UTC /
17:03:35 Luxembourg. Work is limited to reading completed reports/tables/code,
targeted primary-source checking, editorial synthesis and required repository/
export maintenance. **Zero model calls, zero new trajectories and zero new
scientific computations**: no fitted probe, metric recomputation, permutation,
bootstrap, benchmark or collection is performed. Document/hash/export
bookkeeping is not a new experiment. No historical scientific output is rewritten.

Evidence roots are `result/contribution_sprint_20261204/` and
`result/whitebox_layer_replay_20261204/`; the earlier saved-state topology
root remains provenance. NEW=`result/paper_framing_review_20261205/` records
the exact review scope, entry-state backups, source/manifest verification,
targeted literature audit, manually transcribed claim matrix and closure.
The [contribution report](FPA_CENTRAL_CONTRIBUTION_SPRINT.md) and
[layer report](FPA_LAYER_REPLAY_SPRINT.md) retain their original conclusions.
All numerical values below are read from their finalized tables, not new analyses.

The large historical cohort has320 original-series identities; the December4
contribution collection adds nine new-source cases and fresh draws in four
selected old sources. Its five precision/full-support contexts are reused
from the nine, not five additional independent cohorts. The white-box eight
are also repeatedly inspected sources. Do not combine these counts into an
invented confirmatory sample size.

## What the central quantity means

Fix historical context and a greedy prefix. W is the next generated token
under **q50**, and P_w is the numerical continuation law after forcing w.
Only the22 coordinates strictly after the forced coordinate are used; direct
signed jump J is separate. q50 uses the valid-token mask, temperature1,
top-k50 including cutoff ties and top-p1. Untruncated p_sel is not its mixture
weight. A full reference covers every positive-q50 token at this prefix,
not every vocabulary token or another decoding policy.

The energy-based dependence quantity in the completed work is

```text
B = sum_(u<v) q_u q_v ED(P_u, P_v).
```

It concerns the entire probability-weighted token decision. A large W1
distance between a single forced alternative and greedy is a different
quantity. Marginal-horizon W1, whole-path energy distance, conditional effects
and probability-weighted importance must retain separate labels.

For a coarse branch label C=g(W), the population decomposition is
`B_full = B_coarse + sum_c q_c B_within_c`. It explains why accurately
estimating a coarse quantity need not accurately measure the full-token
quantity. The identity is established energy/kernel variance accounting,
not a new theorem. With a distance-induced kernel, B is proportional to the
variance of conditional kernel means; coarsening is a loss of conditioning
information. This is a connection to prior distributional sensitivity
analysis, not a proof of independent input components across decoder steps.
We make no ANOVA decomposition over mutually dependent generated positions.

B/total-energy is an energy-dispersion ratio. It is not Shannon mutual
information, a fraction of forecast-error variance, or skill on observed
future values. B/2 has an expected energy-score interpretation under the
model's own joint law; that is not an empirically measured forecasting gain.
The paper should use **energy-based token dependence** when “information”
would otherwise be ambiguous.

## Claim-by-claim decision

| Candidate claim | Completed evidence | Review verdict |
| --- | --- | --- |
| Coarse and full-token analyses can give materially different answers | Five adaptive full-support references; same-draw coarse reconstructions | **Lead empirical claim; observed locally** |
| Most token information is concentrated in one likely alternative | Prospective common-alternative pilot0/9; full-support results differ in test, budget and estimand | **Unsupported; do not infer equality or attribute different rejection counts solely to coarsening** |
| Probability mass coverage guarantees information coverage | Electricity:16 explicit tokens cover87.1% mass, estimated59.3% information; Traffic72.4% mass,32.5% information | **Counterexamples for these measured partitions; descriptive estimates, not a universal bound** |
| FPA improves measurement precision at comparable cost | Five contexts/eight fresh repetitions, same three-stratum target, strong natural comparators | **Retain as bounded secondary utility evidence** |
| This precision gain extends to the full token support | No repeated-draw equal-cost experiment for that target | **Hypothesis; not established** |
| Numerical effects remain after four specific response prescriptions | Full-support four-law Holm5 rejects5/5 fixed contexts | **Observed within the adaptive family; not prevalence or intrinsic nonlinearity** |
| Hidden geometry selects consequential tokens generally | Eight-source layer gate fails; rare-candidate exclusion removes favorable dataset retrieval | **Do not promote; retain negative boundary** |
| H0 adds an independent topological mechanism | Matching MST features give exactly identical predictions | **Refuted for that distinction in this construction** |
| New mathematical dependence measure or decomposition | Energy/kernel sensitivity and scoring-rule prior art | **Do not claim novelty** |
| Better forecast accuracy, calibration or real-world decisions | No observed-future utility evaluation in these sprints | **Unestablished** |

The strongest clean resolution comparison uses **the same full-support
draws** to construct coarse and fine estimates. The0/9 common-token pilot
versus5/5 full-support reference is not that comparison: their budgets,
contrasts and tests differ. Likewise, population monotonicity does not force
finite noisy estimates or their ratios to be positive and monotone. Negative
estimates are retained; they are not truncated into evidence of zero dependence.

The five full-support contexts are London T002551, Electricity T000240,
Weather T002848, Pedestrian T000045 and Traffic T000795. Each has50 actual
positive-q50 tokens,2×N32 per token. Raw full B/total-energy estimates are
.79%,1.61%,3.80%,.26%,1.79%, respectively. Corresponding same-draw
greedy/likely-alternative/residual retention estimates are .363,.028,.632,
−.072,−.042. The negative values are estimator noise, not negative population
information or proof that coarse dependence vanishes. The ratios are small
and noisy; statistically detected dependence need not be practically dominant.

These values come from
[full measurements](../../result/contribution_sprint_20261204/full_token_review/measurements.csv),
[bounded-family tests](../../result/contribution_sprint_20261204/full_token_review/tests.csv)
and [partition curves](../../result/contribution_sprint_20261204/partition_resolution/curves.csv).
The320-source historical raw ratio2.284% measures a coarse partition; its
plug-in upper endpoint56.863% is not a confidence limit. Do not substitute
either endpoint for a well-measured full-token population effect.

## Equal-cost requirement: what passes and what does not

The completed coarse utility experiment has five contexts and eight actual
fresh-draw repetitions per method/context. Both FPA and natural sampling use
192 paths/repetition to estimate **the same three-stratum B**. Strong natural
poststratification gives FPA/MC variance ratios .052/.221/.673/.062/.059 at
measured cost ratios .962/.946/.923/.999/.951. All five point estimates are
favorable. Descriptive uncertainty ranges include no gain in Electricity and
Weather. The independent-pilot-centered comparator has Weather cost.7997,
outside the frozen [.8,1.25] band; its matched count is4/5. These qualifications
must accompany the positive table.

Source tables are [context costs/variances](../../result/contribution_sprint_20261204/precision_review/by_context.csv)
and [strong-comparator uncertainty](../../result/contribution_sprint_20261204/uncertainty_supplement/variance_ratio_intervals.csv).
Variance reduction is not by itself a measured real-future accuracy benefit.
The estimator identities and unbiasedness checks are documented in the prior
code/tests; this review does not recompute MSE or rerun those tests.

The empirical gate therefore supports **promising coarse measurement utility**.
It does not support a new general efficient FPA method. The full-support
reference and its resolution curves reuse an expensive exhaustive collection;
they do not measure the runtime/variance of collecting fewer branches. Accurate
measurement of a lower-resolution target is useful only when that target is
the declared task. The earlier B1 event-estimation NO-GO concerns another
task and remains unchanged.

## Novelty audit and its consequences

This targeted check on5 December2026 is not a systematic literature review.
It strengthens the prior-art boundary rather than clearing originality.

| Primary source checked | Prior contribution relevant here | Consequence for our wording |
| --- | --- | --- |
| [Bigelow et al., original FPA](https://arxiv.org/abs/2412.07961) | Generated-token resampling to study outcome uncertainty | Token forking itself is established |
| [Rizzo–Székely, DISCO](https://arxiv.org/abs/1011.2288) | Between/within distributional energy decomposition | No new energy decomposition claim |
| [Sejdinovic et al.](https://arxiv.org/abs/1207.6076) | Energy-distance/RKHS equivalence | Kernel reformulation is prior art |
| [Da Veiga, kernel sensitivity analysis](https://arxiv.org/pdf/2101.05487), §3.2.1, Definition2, Proposition1 | Distributional sensitivity indices and generalized total-variance accounting | Even kernel-based distributional importance is prior art; the token application and empirical result must carry the contribution |
| [Gneiting–Raftery](https://sites.stat.washington.edu/people/raftery/Research/PDF/Gneiting2007jasa.pdf), §4.3 | Energy scoring rule | Expected score interpretation is not a new score or observed-future validation |
| [Forking Fast](https://arxiv.org/html/2608.19611v1), §2 | Weighted categorical outcome curves, sampling-noise modeling and smoothing | Neither probability weighting nor noise-aware FPA is new; our candidate distinction is numerical continuation laws and branch-resolution loss at a fixed prefix |
| [Internal Semantics of TSFMs](https://arxiv.org/abs/2511.15324), abstract | Layer-wise concept probing | No first TSFM interpretability claim |
| [Dynamical Parameters](https://arxiv.org/abs/2609.34316), abstract | Hidden accessibility versus forecast response to dynamical changes | No first temporal-response/intervention claim |

The mathematical relationship between our B and conditional kernel means is
our interpretive connection to these sources. We do not transfer their
multi-input independence assumptions to autoregressive positions. The
comparison with Forking Fast is scoped to its verified methods section;
it is not a claim that no prior work studies numerical token resolution.

The potentially close [activation-intervention submission](https://openreview.net/forum?id=cnC9lw94Q2)
remains **unverified**: its primary forum and PDF again return a browser
challenge; the official public API was inaccessible through the browsing tool.
An aggregator surfaced its title, but its technical text and review scores
are not used as evidence. Publication novelty remains open, especially for
claims about persistence, emitted-value replay, cache routes and numerical
controls. There is no “first” claim or claim that all competing work has been
excluded. NEW/`literature_review.json` records verification scope and failures.

## Concrete paper package

Use three contributions, each with a different evidentiary role:

1. **C1 — operational measurement.** Adapt established distributional
   sensitivity to q50 token decisions on numerical continuation laws, with
   exact policy accounting, strictly post-fork support, independent blocks,
   signed finite estimates and reproducible artifacts. Treat this as the
   measurement foundation, not a standalone theorem or sufficient novelty.
2. **C2 — empirical resolution finding.** Quantify what selected/coarse
   branches miss using same-draw exhaustive references, and characterize
   heterogeneity on the historical cohort. Scope all conclusions to the
   specified sources, partitions, model and decoding law.
3. **C3 — interpretation and limits.** Relate effects to numerical propagation,
   probability and estimator noise; retain common-token failures, near-null
   controls, uncertainty, selected-case limits and the failed geometry gate.
   The coarse utility experiment is supporting evidence, not the headline.

Suggested abstract draft:

> Generated-token interventions can produce large changes in an autoregressive
> time-series model's continuations, yet such changes do not quantify the
> information of the whole token decision. We study this distinction in a
> pinned Chronos-T5-mini checkpoint using probability-weighted numerical
> continuation laws, established energy-based dependence measures and
> independent Monte Carlo blocks. A320-series historical characterization is
> complemented by five adaptive full-support references. Reconstructing coarse
> branches from the same exhaustive draws shows that probability coverage can
> retain substantially less estimated trajectory information; one three-group
> partition retains approximately3% in an Electricity context. Full-support
> raw dependence represents only0.26–3.80% of energy dispersion across the
> five references, qualifying its practical magnitude. A separate five-context
> experiment finds favorable precision at comparable measured cost for a
> coarse information target, without establishing full-token efficiency.
> Common-alternative and hidden-geometry controls limit general selection
> claims. These results identify branch resolution as an essential reporting
> choice when interpreting token interventions and provide an audited
> empirical account of numerical dependence in this model.

Proposed main-text sequence and existing exhibits:

| Paper section | Scientific purpose | Existing evidence to use |
| --- | --- | --- |
| Question and distinction | Conditional branch effect versus whole-decision dependence | One fixed-prefix illustration and the explicit estimands |
| Measurement design | q50, strict22, J, independent blocks, known decomposition and controls | Protocol and estimator tests, cited as existing tools |
| Main result: resolution | Same-draw coarse/full comparisons; small effect sizes | [Full-token resolution figure](../../result/contribution_sprint_20261204/figures_v2/full_token_resolution.png) |
| Characterization and limits | Heterogeneity, rarity, common-token failure, nulls and response laws | Historical tables plus the complete prospective0/9 result |
| Supporting measurement utility | Same coarse target, strong comparators and uncertainty | [Precision/cost figure](../../result/contribution_sprint_20261204/figures_v2/precision_cost_control.png) |
| Discussion and boundaries | Single checkpoint, adaptive references, no real-future utility, geometry stop | [Layer control figure](../../result/whitebox_layer_replay_20261204/review_v1/layer_replay_controls.png), with details in appendix |

Do not let a selected extreme-token showcase or the white-box search dominate
the main text. Include unfavorable controls in the relevant result section,
not only in an appendix. An additional-model/generalization claim is absent,
not silently satisfied by more positions, paths or layers from the same sources.

## Completion, tests and single next gate

The review selects a **recommended framing**, not a researcher decision or
an experimental approval. No scientific inference or numerical analysis was
run. The previous408-test result is historical and is not reported as rerun.
**11 documentation/export tests pass in4.71s** after the priority change;
this is the only test suite executed in this review. Their receipts, hash
checks, elapsed wall time and final Git status are
recorded under NEW. Canonical status/handoff/current task and the handout are
refreshed; the previous reports and sealed roots are preserved.

Branch `main`, pre-user-commit HEAD
`b279a89a577d913573ef6cbe9f4725da7c628ad3`;58 inherited dirty paths were backed
up before edits. NEW/`GIT_HANDOFF.md` gives exact final status, changed paths,
selective staging suggestions and a commit-message proposal. Codex does not
stage, commit or synchronize Git; new SHA unknown until the researcher commits.
Keep raw data/results, caches, backups and generated handout/ZIP untracked.

**Exactly one next bounded recommendation, proposed and not run:** prepare
the introduction and measurement section as a60-minute writing-only pass
using this scoped framing and existing evidence. Cost: zero model work, zero
new paths and zero scientific computations. Falsifier for proceeding with
this draft: a primary-source overlap or unsupported generality leaves no
defensible empirical distinction; then revise the claim before drafting
further. Approval gate: the researcher first adopts or revises the framing.
No additional experiment or inference is authorized by this review.
