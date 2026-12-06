# From token forks to numerical trajectory information

Research sprint, 4 December 2026. **Suggested central contribution: probability-weighted numerical information and its loss under branch coarsening.** The evidence supports a bounded empirical measurement paper on pinned Chronos-T5-mini. A general efficiency result, forecasting improvement and a new neural mechanism remain unestablished. STOP for researcher review after the completed grid and explicitly logged resolution extension.

> In these Chronos-T5-mini experiments, numerical dependence is distributed across the generated-token support. Testing one likely alternative and measuring an aggregated residual can miss that dependence. Probability weighting, controlled branch resolution and independent Monte Carlo blocks distinguish the quantities being measured.

This is the proposed paper narrative, **suggested**, not a universal TSFM claim. Start with the [French meeting brief](FPA_CONTRIBUTION_SUPERVISOR_BRIEF_20261204.md), [main figure](../../result/contribution_sprint_20261204/figures_v2/full_token_resolution.png) and [closed execution packet](../../result/contribution_sprint_20261204/EXECUTION_HANDOUT.md). The [earlier B1 NO-GO](FPA_DECISIVE_B1_SPRINT.md) and [temporal report](FPA_TEMPORAL_PROPAGATION_SPRINT.md) are preserved.

## Scope, evidence and estimand

`NEW=result/contribution_sprint_20261204/`; `OLD=result/incremental_campaign_20261126T132759Z/`. The researcher authorized seven to eight hours of pertinent experiments. The implementation conservatively froze a 17:10 UTC deadline, 7,200 cumulative local model-process seconds, 10,800 supervised offline seconds and 0.1 GiB of new artifacts. The exact request, original grid, pre-outcome pedestrian-supply revision, all later addenda, execution sources and failed attempts remain in NEW. Allocation details and adaptive additions are implementation choices under that authorization, not invented researcher decisions.

Model: original `amazon/chronos-t5-mini`, revision `bd6a4fde8403b8469acd0abd52852b29dbe61c7b`, CPU float32, four Torch threads, batch32, C512/H32. The cached model files and local source datasets are checksum-verified; no downloads, installation, training, cloud/GPU or new checkpoint. The effective law is **q50**: valid numeric-token mask, temperature1, top-k50 including cutoff ties, top-p1. Untruncated valid-softmax `p_sel` is stored separately and never used as a q50 mixture weight.

Historical analysis covers all 320 finalized H1 original-series identities and their 13,600 ensembles/386,560 paths. New work has33 deterministic candidate-context queries, nine new-source pilot cases, four fixed historical contexts with fresh paths, and five of the nine new contexts reused for precision and full-support measurements. These are **13 distinct collected original-series identities**, not23 independent sources. The958 new ensemble objects contain **43,360 stochastic paths**. Each object retains raw int64 tokens, numeric paths, conditioning, seeds, policy, runtime and hashes. Logits and activations were not captured.

For fixed context and greedy prefix, let q-weighted token strata have continuation laws P_i. The forced coordinate is excluded. On strict relative22, use rho(x,y)=RMS(x-y)/context-IQR and define

```text
B = sum_ij wi wj E rho(X_i,X_j') - sum_i wi E rho(X_i,X_i')
  = sum_i<j wi wj ED(P_i,P_j).
```

This established energy/kernel quantity is twice the expected energy-score gain from revealing the stratum **under the model's own mixture law**. It is not measured skill against real future observations, Shannon mutual information or a fraction of forecast-error variance. B/total-energy is a distinct, descriptive dispersion ratio.

Use independent model-draw blocks: M_ij averages distances from block0 stratum i to block1 stratum j, and B-hat=w'Mw-w'diag(M). Negative estimates are retained. The same cross-block construction measures conditional-mean variation in squared numerical units, kept separate from energy units. Grouping residual tokens gives a population lower bound: B_full=B_coarse+q_R B_inside_R. Equal per-token sample allocations must still use exact q weights.

The four numerical prescriptions are unchanged continuations, persistent J, J*phi^lag and a context-only AR(p) impulse. J is the actual dequantized forced-value jump; residual paths use their individual J. phi is historical lag1 correlation. AR order=min(48,max(2,documented seasonal lag)), ridge=.001 on standardized historical lag designs, intercept unpenalized. No future or alternative outcome fits that baseline. Unstable fitted roots are recorded, not clipped:24/320 b0 fits have radius>=1. These prescriptions are controls, not an exhaustive class of numerical explanations.

For a fixed context, J almost identifies the token. We therefore claim no additional information after conditioning on exact J. Rejecting these four propagation prescriptions does not establish intrinsic nonlinearity, semantic branches or a neural causal explanation.

## Finding1 — Full-support numerical dependence survives the four controls

**Observed, adaptive five-context reference.** All positive-q50 tokens were forced at b0, each with two independent N32 blocks:50 tokens/context and 16,000 new paths. These are exactly the five contexts fixed earlier for precision, with no selection based on their outcomes. This extension was logged after the coarse identification boundary became clear, before collecting these additional paths; it is not retrospectively presented as the initial plan.

Whole block1 paths are permuted among fixed-count labels, conditioning on block0 witness geometry. Each of four transformed-law equality tests is valid under its exchangeability null; the maximum p implements the four-law intersection-union test. Holm5 applies to this bounded adaptive family, not the entire research history. All five reject. Numerical dependence also remains among the residual tokens themselves.

| Dataset / source | Raw full B / total energy | Full four-law Holm p | Residual raw Holm p | Same-draw G/A/residual B / full B |
| --- | ---: | ---: | ---: | ---: |
| London T002551 | 0.79% | .00760 | .00025 | .363 |
| Electricity T000240 | 1.61% | .00025 | .00025 | .028 |
| Weather T002848 | 3.80% | .02140 | .00025 | .632 |
| Pedestrian T000045 | 0.26% | .01530 | .00170 | -.072 |
| Traffic T000795 | 1.79% | .00760 | .00025 | -.042 |

The negative coarse estimates are Monte Carlo uncertainty, not negative population information. The modest full ratios qualify practical importance. These five deliberately bounded references cannot establish prevalence across series or models. The full-support test uses substantially more paths and a different contrast than the common-alternative pilot below; their rejection counts cannot isolate coarsening as the sole explanation.

Evidence: [full measurements](../../result/contribution_sprint_20261204/full_token_review/measurements.csv), [tests](../../result/contribution_sprint_20261204/full_token_review/tests.csv), [conditional-MC intervals](../../result/contribution_sprint_20261204/full_token_review/conditional_MC_intervals.csv), [two disjoint original-path halves](../../result/contribution_sprint_20261204/full_token_review/disjoint_halves.csv). The499-replicate whole-path bootstrap is descriptive; coverage at degenerate estimator boundaries is not established and its intervals do not replace the label tests.

## Finding2 — Coarsening is a substantive identification limit

**Observed for the specified partitions.** In historical b0 data, the six-stratum partition (greedy, three probability-ranked alternatives, deliberate numerical extreme, residual) gives an aggregate raw B/total-energy estimate of2.284%. This is a lower endpoint. The corresponding population upper-endpoint plug-in is56.863%; the endpoints are **not confidence limits**. Median residual mass is77.123%. Reporting2.284% as total first-token importance would be wrong.

Full-token estimators using the historical residual N20/N20 labels are unstable: aggregate raw HT estimates change from.0121 to.0214 under fixed-zero versus independent-pilot kernel centering;159/320 and108/320 full estimates are negative. Both target the same full information. This is an estimator-resolution warning, not permission to choose the favorable anchor.

The direct five-context reference resolves the gap locally. Its exact same-draw coarse reconstruction retains only about3% of full B for Electricity and remains unresolved near zero for Pedestrian/Traffic. A post-reference sensitivity grid, with all cases retained, coarsens the exhaustive singleton matrix at0/1/2/4/8/16/32/full highest-q tokens. For Electricity,16 explicit tokens cover87.1% probability mass but retain an estimated59.3% information; for Traffic,72.4% mass retains32.5%. These are noisy descriptive examples, not validated screening thresholds. The reference curves use all forced paths; they do **not** show the cost or precision of collecting only those coarser partitions.

Evidence: [historical identification boundary](../../result/contribution_sprint_20261204/coarsening_boundary/summary_by_dataset.csv), [all-source diagnostics](../../result/contribution_sprint_20261204/coarsening_boundary/full_token_boundary.csv), [partition curves](../../result/contribution_sprint_20261204/partition_resolution/curves.csv). The optional historical extreme-role flag agrees with the prior policy audit in every actual row; its defensive short-support source correction changes no primary result.

## Finding3 — FPA measures the coarse target more precisely in a small fresh-draw pilot

**Observed; general utility suggested.** Five fixed contexts, eight genuinely fresh model-draw repetitions each. FPA forces G/A/residual, each 2xN32:192 paths/repetition. Natural sampling uses2xN96:192 paths. Both estimate the **same three-stratum B**, not the full-token B above. Outcomes, q weights, model, batch32 and strict22 are shared. Alternating method order limits timing drift; actual runtimes are recorded, including setup and estimator costs.

The primary natural HT estimator uses a fixed context-last zero-anchor distance kernel, retaining random-mass terms and empty strata. An independent N200 natural pilot supplies a stronger centered-kernel comparator, with its entire generation/setup cost charged. Inclusion-adjusted natural poststratification is a further conservative comparator added after collection but before inspecting precision estimates: conditional means divide by observed stratum count and inclusion probability 1-(1-q_i)^N. Independent block products remain unbiased; missing strata are not dropped. Exact finite-enumeration tests verify the identities. All comparator additions and timing are explicit in the addenda.

| Dataset | FPA / poststratified-MC variance | Descriptive95% interval | Measured cost ratio |
| --- | ---: | ---: | ---: |
| London | .052 | [.031,.153] | .962 |
| Electricity | .221 | [.026,1.149] | .946 |
| Weather | .673 | [.077,3.435] | .923 |
| Pedestrian | .062 | [.022,.248] | .999 |
| Traffic | .059 | [.006,.728] | .951 |

All five observed ratios beat the predefined20% variance-reduction target. The original, pilot-centered and poststratified sensitivity gates pass on point estimates. Intervals still include no gain in two contexts; eight repetitions are insufficient for a broad performance claim. The pilot-centered Weather cost ratio is.7997, just outside the frozen [.8,1.25] band; that comparison has4/5 matched contexts, not5/5. No tolerance was adjusted.

This demonstrates a promising **coarse numerical-information estimation task**. It does not show efficiency for full-token information, real forecasting RMSE, calibration, event estimation or scenario discovery. Estimating a low-resolution lower bound accurately may miss much of the scientific target; Findings1–2 are essential qualifications. Source-specific CPU contention affects timing, and amortized setup is explicit.

Evidence: [fresh repetitions](../../result/contribution_sprint_20261204/precision_review/independent_repetitions.csv), [all comparator costs](../../result/contribution_sprint_20261204/precision_review/by_context.csv), [strong-comparator intervals](../../result/contribution_sprint_20261204/uncertainty_supplement/variance_ratio_intervals.csv), [figure](../../result/contribution_sprint_20261204/figures_v2/precision_cost_control.png). The earlier B1 event-estimation NO-GO remains intact: the estimand and experiment here are different.

## Finding4 — Common-token and temporal effects remain heterogeneous

**Observed negative prospective pilot.** Thirty-three unseen-ID context candidates were frozen by historical-context QC and hash order. Only one unused pedestrian series was available, so the planned ten-case family has nine completed cases and one p=1 slot. Choose the highest-q non-greedy b0 token with q>=.05, before any sampled continuation outcomes. G/A/null/residual each 2xN50 and natural2xN200 produce7,200 paths. Pooled N100 A/G comparisons use19,999 whole-path permutations, the three-law ED IUT and Holm10. Result: **0/9 primary rejections**; no common-alternative expansion ran. This fails the predefined>=3/10 across>=2 datasets continuation gate, not an equivalence test.

In the old inspected cohort,278/320 sources have a probability-ranked q>=.05 candidate. Block0 max-min3 selection, followed by block1 conditional-witness IUT/Holm320 with unavailable cases p=1, retains four: Electricity T000292/T000267, Weather T000951 and Traffic T000267. This is exploratory old-cohort characterization, with a different selector/test/budget from the prospective pilot. Historical weighted four-law families retain17/320 at b0,11 at b4 and10 at b9, separately corrected. Same-token raw p<=.05 counts are19/320,19/320,13/320; these are dependent-position diagnostics, not a population calibration test.

**Fresh-path replication, selected old contexts.** Four fixed cases receive4,800 new paths: every allowed nearby token and the named alternative, each 2xN100, with two actual null replicas. All four named cases reject the four laws under conditional block1 tests/Holm4. This includes Weather T000751, previously non-rejected against persistence at N20: the old non-rejection was not evidence of equality. All four fresh same-token controls have p>.20. These selected cases cannot establish prevalence.

Electricity T000292 (q=.0544, J/IQR=-.1501) reproduces a substantial early negative response and recovery. The rare T000187 reversal has pooled late15..22 mean -.0384, descriptive interval[-.0643,-.0148], but its separate validation block interval[-.0377,.0205] includes zero. A robust phase-transition claim remains unsupported. Leave-one-alternative-out response kernels preserve shared-reference uncertainty; all named predictions with available kernels extrapolate beyond their training jump range. Traffic T000780 has no other frozen-grid q-supported alternative and its kernel is unavailable, rather than filled with invented neighbors. Some pointwise kernel residuals remain; none proves intrinsic nonlinearity.

Fixed ridge1, training-only scaling and whole-dataset holdout do not make local entropy/probability augmentation consistently useful: improvement appears in only 2–3/5 datasets depending on law/normalization. This predicts a noisy model-law quantity, not actual forecasting error; failure of this restricted ridge does not prove that all local descriptors are insufficient.

Evidence: [prospective tests](../../result/contribution_sprint_20261204/prospective_review/tests.csv), [historical common candidates](../../result/contribution_sprint_20261204/characterization/historical_common_tests.csv), [fresh named cases](../../result/contribution_sprint_20261204/replication_review/named_cases.csv), [regional uncertainty](../../result/contribution_sprint_20261204/uncertainty_supplement/regional_means.csv), [descriptor transfer](../../result/contribution_sprint_20261204/characterization/descriptor_transfer.csv).

## Novelty and claim boundary

The statistical identities are prior art: [Rizzo–Székely DISCO](https://arxiv.org/abs/1011.2288), [distance/kernel equivalence](https://arxiv.org/abs/1207.6076) and [Gneiting–Raftery energy scores, section4.3](https://sites.stat.washington.edu/people/raftery/Research/PDF/Gneiting2007jasa.pdf). [Bigelow et al.](https://arxiv.org/abs/2412.07961) establish token forking in text. TSFM interpretation already includes [representation probing](https://arxiv.org/abs/2511.15324), [Chronos feature ablations](https://arxiv.org/abs/2603.10071) and [dynamical-parameter interventions](https://arxiv.org/abs/2609.34316). These sources do not justify calling energy decomposition, interventions or temporal-response analysis new.

The candidate contribution is the operational numerical estimand, probability-policy accounting, independent-draw measurement, quantified coarsening failure and controlled empirical characterization. A potentially close [OpenReview submission](https://openreview.net/forum?id=cnC9lw94Q2) requires primary-text verification: its forum/PDF were blocked by a browser challenge, and aggregator text is not treated as verified technical evidence. This targeted audit is not a systematic novelty review. No “first” claim is supported.

| Claim | Level |
| --- | --- |
| Full-support and selected-candidate/coarse measurements answer different questions; missed residual dependence occurs in these five contexts | observed |
| Probability-weighted numerical information plus controlled resolution is the strongest current paper narrative | suggested |
| Coarse estimation can be more precise at comparable measured cost in the five-context pilot | observed; transfer suggested |
| Full-support measurement has the same efficiency advantage on fresh source cohorts | hypothesis |
| Generic common-token turning points, intrinsic nonlinearity, forecasting/calibration gains | unsupported |
| The planned common-token continuation criterion is met; coarse2.284% equals total first-token importance | refuted for these specific claims |

## Validation, resources and artifacts

**392 offline tests pass in117.94 s**,18 more than the preceding completed suite. Tests include literal relabeling parity with unequal group counts, negative estimates, exact HT/poststratification unbiasedness with missing strata, kernel anchoring, coarsening identities and mixed-residual jumps. One expected Windows replacement-retry warning occurred. No test downloads or pretrained inference.

Actual model-process time is **1,562.67 s (26.04 min)**, including query/setup, collection and the adaptive full-support reference. Supervised offline work is about 30 min including failed attempts; the [final ledger](../../result/contribution_sprint_20261204/computation_ledger.json) records exact receipts and a separate conservative300 s maintenance reserve. This is not a seven-hour inference run: seven hours was the ceiling, and completed gates determine stopping. Final wall timestamps and conservative artifact accounting are in the closed packet.

The [preservation audit](../../result/contribution_sprint_20261204/preservation.json) checks78,685 prior data/result artifacts by size/mtime, scientific-source SHA hashes, dataset SHA hashes, every new raw token/value dequantization, all 958 new RNG identities against each other and13,600 historical H1 identities, and atomic completion. Distinct seeds are an audit, not a proof of independence. Historical scientific reports/code remain unchanged. Parquet source rows are loaded, but only512 historical values plus timestamp/length metadata are consumed; no observed future values or sealed forecasting targets are used.

Failed preparation/test/review attempts remain charged and preserved. The characterization retry reproduces its three completed scientific tables byte-for-byte. The first preservation attempt used an unnecessarily tight raw-float32-softmax sum check; the corrected audit records actual error and a dimensional float32 rounding bound without altering p_sel, q50 weights or statistical thresholds. First figure versions remain; `figures_v2/` adds the stronger-comparator uncertainty display.

Entry branch **main**, pre-user-commit HEAD `b279a89a577d913573ef6cbe9f4725da7c628ad3`. Researcher-only Git ownership is preserved. Exact final status, changed/new paths, dependency warnings and selective staging suggestions are in [GIT_HANDOFF](../../result/contribution_sprint_20261204/GIT_HANDOFF.md). No new SHA exists until the researcher commits. Keep result/data/model caches and generated handout copies untracked.

## Exactly one next bounded recommendation — not run

Validate **full-support measurement at matched cost on12 fresh original-series IDs**, three each from London/Electricity/Weather/Traffic; no unused pedestrian ID supply is assumed. Freeze historical-context QC/hash order, exclude all previously queried/selected IDs, and impose no q>=.05 eligibility filter. At b0/H32, collect every positive-q50 token 2xN32 and natural2xN(32*support-size), expected76,800 total paths at support50. Eight disjoint original-path partitions provide repeated estimates; this is partitioning actual independent model draws, not bootstrap-generated replication. Record amortized batch32 generation/setup/estimator costs and retain strong natural HT/poststratified controls. Also report full versus fixed90%-mass partition resolution without selecting a threshold from the new outcomes.

Ceilings: **90 min local pinned-model process,45 min offline,0.2 GiB**, no downloads/new model/training. Falsifier: fewer than 8/12 sources show at least20% variance reduction against the strong natural comparator at cost ratio[.8,1.25], or estimator-resolution controls fail; then do not promote an efficiency contribution. This is a proposal requiring researcher approval. Stop here, as required by the workspace's end-of-iteration review gate.
