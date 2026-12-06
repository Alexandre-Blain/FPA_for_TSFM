# Prospective full-token FPA replication —6 December2026

**Resolution: replicated in this panel. Efficiency: indeterminate.** These are separate decisions. The recommendation is to discuss **measurement/characterization of token-label resolution**; no researcher adoption, publication-ready novelty or new general efficient algorithm is implied.

The new reference panel has **20 previously unused original-series IDs** across four datasets. The benchmark reuses **16 of those IDs**, not 36 independent sources, with eight genuinely fresh repetitions per sampling plan. Five older source contexts are development/timing cases only. All claims concern pinned Chronos-T5-mini, q50, b0 and this deterministic local panel.

## 1. Resolution result and practical magnitude

The primary dataset-balanced mean loss `(B_full-B_G/A/R)/T` is **4.076%**, source-bootstrap95% interval **[1.591%, 7.096%]**, and fixed-panel conditional-MC interval **[3.999%, 4.156%]**. Mean full `B/T` is **4.255%**, with source interval [1.667%, 7.431%] and conditional-MC interval [4.168%, 4.347%]. A large fraction of a small B must not be presented as a dominant fraction of total uncertainty.

| Dataset | New sources | Full B/T | Loss/T | Source95% interval for loss/T | Conditional-MC95% interval |
| --- | ---: | ---: | ---: | --- | --- |
| electricity_hourly | 5 | 1.443% | 1.408% | [0.5883%, 2.2%] | [1.304%, 1.51%] |
| london_smart_meters | 5 | 1.6% | 1.55% | [0.2929%, 3.561%] | [1.402%, 1.688%] |
| traffic | 5 | 12.41% | 11.95% | [2.1%, 24.35%] | [11.73%, 12.17%] |
| weather | 5 | 1.563% | 1.399% | [0.9064%, 1.925%] | [1.265%, 1.54%] |

Heterogeneity is substantial: Traffic has a mean loss of 11.95% of total energy, versus approximately 1.4–1.55% in the other datasets. Removing Traffic leaves a positive mean loss of **1.453%**, source interval **[0.8764%, 2.191%]**; the overall 4.08% should not be read as a typical-series effect. The near-null cases remain in the table and main figure.

The two explicit G/A tokens carry a panel-mean **17.88%** of q50 mass. Their exact residual-mixture partition retains **4.2%** of panel-mean normalized B, with descriptive paired source interval **[2.507%, 5.582%]**. This high relative loss concerns a full dependence averaging **4.255%** of total dispersion; it is not a95.8% loss of marginal forecast uncertainty. A large residual and the known coarsening identity are alternative explanations to a new mechanism.

The fixed primary criterion requires both aggregate lower bounds above 0, a favorable mean in at least 3/4 datasets, and a positive point direction after every dataset deletion. Its actual decision is **replicated_in_this_panel**. All signed estimates remain: 0/20 full-B estimates are negative; 0/20 per-source full-B denominators are unresolved by their conditional interval. The table retains each denominator-status flag; the ratios remain estimates.

Exact residual mixtures **preserve the marginal numerical forecast distribution and its total energy dispersion**. What coarsening loses is the conditioning resolution of the association between token W and its continuation, not marginal forecast probability mass. In population, `B_full=B_coarse+sum_c q_c B_within_c`; for G/A/residual only the residual contributes. This established kernel/energy identity is not a new theorem.

The supplementary nested partitions are predeclared by explicit counts and retained mass. At the90% mass target, actual panel-mean explicit mass is 91.2% and the descriptive retention of panel-mean normalized dependence is 85.97%. This ratio is `mean(B_coarse/T)/mean(B_full/T)`, not the mean of unstable per-source ratios. Its displayed source-only intervals exclude a full conditional-MC treatment of every partition. The figure suppresses retention in favor of absolute loss/T if the aggregate denominator is unresolved. Every curve reuses **all exhaustive reference paths**; it does not demonstrate the cost of collecting fewer branches.

![Prospective full dependence and absolute resolution loss](../../result/replication_prospective_20261206/analysis_v1/resolution.png)

## 2. Full-target equal-time estimator benchmark

The prespecified candidate is one two-stage forced allocation. Its comparator is the **best of natural distance-IPW, pilot-centered kernel HT, inclusion-adjusted poststratification and simple uniform forced sampling**. The point comparator is natural_poststratified. The aggregate corrected-RMSE gain is **-7.053%**, descriptive95% interval **[-58.9%, 11.98%]**. The candidate is favorable against the best comparator in 0/4 datasets. Its frozen decision is **indeterminate**.

**No efficiency contribution is supported by this benchmark.** The observed candidate RMSE is higher than that of the strongest comparator, and the joint descriptive interval does not reach the required20% benefit. The frozen software label remains `indeterminate` because its promotion-validity condition requires a favorable direction against both separate references. Here that condition fails because the candidate is worse against each reference; this is not evidence that the references reverse the observed global ranking. This fixed label and its reason are retained rather than reclassified after seeing outcomes. It does not prove that every possible allocation would fail.

| Method | Naive RMSE against finite mean reference | Signed corrected MSE | Replicate variance | Estimated signed bias |
| --- | ---: | ---: | ---: | ---: |
| Natural distance IPW | 0.009404 | 8.83308e-05 | 9.66528e-05 | 0.00103029 |
| Natural centered HT | 0.00312834 | 9.68196e-06 | 9.68638e-06 | 0.000161744 |
| Natural corrected poststratification | 0.00285677 | 8.05659e-06 | 8.89233e-06 | -5.67934e-05 |
| Uniform forced | 0.00287411 | 8.15599e-06 | 7.99161e-06 | 3.1142e-05 |
| Two-stage forced | 0.00305576 | 9.23314e-06 | 9.49234e-06 | -7.97665e-05 |

These are errors in estimating **B_full**, in normalized energy units, rather than errors of time-series forecasts against observed futures. Uniform-forced versus the strongest natural comparator is separate, classical-baseline evidence: gain -0.615%, interval [-51.41%, 25.28%]. It does not replace the candidate's primary gate.

Every timed repetition has an independent charged pilot. Natural and uniform use32 natural timing paths; natural also uses that pilot to center its kernel. The two-stage method uses2 paths per positive-q token, estimates an influence-variance allocation, mixes25% uniform mass and retains at least 2 final paths/token/block. Its pilot is discarded from final estimation. Final counts are chosen **before final draws** from independent pilot costs and frozen historical factors, spending the largest complete paired32-path batches, cap512/block. There is no final-outcome or final-runtime stopping of the estimator.

The common **16-second target** is approximate because of batching and timing prediction. Actual counts and elapsed components are saved, including logits/encoder, pilot, allocation, generation, dequantization, validation, atomic raw publication, normalization and distances. Warm-model costs are augmented by equal amortization of measured production cold startup. Mean cost compliance is **100%**; candidate/best-comparator mean cost ratio is **0.992731**. The predefined band is [.8,1.25] on means and cost ratios in at least 80% of contexts. No exact16 s equality or hardware-independent advantage is claimed. Cost-matched-subset point gain is-7.053%; this is a descriptive sensitivity. A separate inter-result-wall sensitivity assigns journal/transitions to the next method, excluding intervals spanning worker shutdown/human debugging; failed compute and cold starts remain charged.

**Technical amendment, outcome-blind during collection.** The original worker completed every reference and the first benchmark context, then stopped when an immutable100-path pilot predicted too little time after rounding the minimum100 final paths/block up to 128. The dated `technical_coverage_amendment.json` preserves that pilot, all finalized data, seeds, weights, estimators, allocation proportions, min2/token/block and all scientific/cost gates. A separate hashed continuation permits the exact minimum2K with a partial batch only when it fits the **original upper cost band20 s**, without spending extra for precision. It never redraws a slow pilot. The original failed-call overhead is conservatively charged in addition to the pilot and new setup; extra cold startup is equally amortized. Final inventory: **3 minimum-coverage fallbacks, 0 technically unavailable method-runs, 0 partial case directories**. Only complete paired contexts enter the scientific benchmark; finalized partial objects remain in the physical-path inventory. This benchmark is prospectively collected **under a documented technical amendment**, not an unchanged execution of the original rounding guard. The independent20-source resolution reference is unaffected.

Independent within-block U-statistics R0/R1 use the two reference blocks. The signed correction `(estimate-R0)*(estimate-R1)` is unbiased for MSE under independence/unbiased references. Negative corrected estimates remain undefined as RMSE. Naive MSE against their mean differs by the shared `(R0-R1)^2/4`, so identical naive/corrected **point rankings are an algebraic identity, not independent validation**. Robustness uses each reference separately and the shared-reference uncertainty diagnostics. Separate-reference favorable direction: False; valid corrected-gain bootstrap fraction 100%.

| Uncertainty sensitivity | Candidate gain |95% interval | Positive corrected-denominator fraction |
| --- | ---: | --- | ---: |
| source_only | -7.053% | [-42.12%, 3.863%] | 100% |
| fixed_panel_MC_reference | -7.053% | [-34.51%, 7.179%] | 100% |
| joint_descriptive | -7.053% | [-58.9%, 11.98%] | 100% |
| reference_2SE_sensitivity | -7.053% | [-65.57%, 14.65%] | 100% |

Source resampling, actual-repetition resampling and independent-reference jackknife-normal sensitivities are explicitly separated. Natural estimators share raw draws and resampling indices; all methods share the same reference perturbation in each bootstrap draw. Joint intervals are descriptive, with no established degenerate-boundary coverage. Replicate variance is a reference-free secondary diagnostic and does not override an indeterminate RMSE gate.

This is a local desktop timing experiment, not an isolated-hardware performance claim. Some development/test work overlapped collection; all observed timings are retained, and the actual cost gate is applied without deleting slow repetitions. In particular, the handout path checks ran during collection and their timestamped receipt remains in the ledger. Timing variability and the technical amendment limit portability of an efficiency result.

![Full-target estimation error at the common time target](../../result/replication_prospective_20261206/analysis_v1/equal_time_error.png)

## 3. Numerical controls, nulls and influence

The secondary four-law intersection-union test rejects all of unchanged, persistent-J, historical-context AR1 and ridge AR(p) prescriptions in **20/20** contexts after the20-slot Holm correction. This is a result about four specified response prescriptions, not intrinsic nonlinearity or information beyond exact J. J almost identifies a numeric token at fixed prefix. Context fits use only historical values; unstable AR roots are recorded, not clipped. Fixed22 and full31 remaining suffixes are different estimands, both saved.

A residual-only raw-law test has **20/20** Holm rejections. It was added **after production freeze, outcome-blind during collection**, as the dated `secondary_residual_audit_addendum.json` records. It is a separate secondary family, never a rescue/replacement for the original primary gate or a study-wide FWER claim. The actual greedy N64 blocks are each split into two disjoint N32 halves for the same-token diagnostic; 2/20 unadjusted p-values are<=.05. These reused halves are not two invented N64 controls or additional sources.

| Removed dataset | Primary loss/T point estimate | Candidate corrected-RMSE gain |
| --- | ---: | ---: |
| electricity_hourly | 4.965% | -4.697% |
| london_smart_meters | 4.918% | -19.45% |
| traffic | 1.453% | -27.45% |
| weather | 4.968% | -18.15% |

All per-series values, negative estimates, per-dataset outcomes and leave-one-source descriptive sensitivities are retained. The historical common-alternative0/9, event-estimation B1 NO-GO and geometry/topology negative findings remain unchanged. Comparing their rejection counts with this full-support study cannot attribute differences solely to coarsening: target, test and Monte Carlo budget differ.

## Protocol, validation and resource evidence

Authorization: supplied replication prompt with only overall limit changed to 8 h. First verified start12:26:21 UTC; hard deadline20:26:21 UTC /21:26:21 Luxembourg. Retained ceilings:14,400 cumulative model-process seconds,5,400 offline computation seconds,2 GiB new results. Selection and prospective protocol froze at 2026-12-06T13:08:08.450617+00:00; source ID `edbaef10bfe2b955a0f178dcd2e9320f60e4da0ca2f21abc2458aa89b4013d86`. A worst-case tied-support/timing forecast reduced benchmark20 to 16 **before** prospective outcomes; the reference panel stayed20.

Local checkpoint `amazon/chronos-t5-mini`, revision `bd6a4fde8403b8469acd0abd52852b29dbe61c7b`; CPU float32,4 threads, C512/H32, b0. q50 uses the valid-value mask, T1, top-k50 retaining cutoff ties, top-p1. Exact q weights and raw float32 mass are retained separately from untruncated valid-softmax p_sel. Every positive-q token has two independent N64 reference blocks. Strict coordinates1..22 exclude the forced coordinate0; signed J is separately retained. Context IQR is the normalization, with original-energy-unit exports as well. Horizon steps have dataset-specific physical durations (London30 min, Electricity/Traffic1 h, Weather1D).

One context per unused original ID was selected by fixed context-QC/calendar/hash rules. Prior planned/queried IDs and context fingerprints were excluded;36,416 explicit historical RNG manifests were audited. New IDs mean new to these experiments, not necessarily unseen in Chronos pretraining. Source parquet containers include future portions, but selection accesses only chosen historical512-value slices and timestamp/length metadata; observed futures/sealed targets are not evaluation outcomes. Sensors/meters/weather channels may correlate; these are fixed-dataset panel summaries rather than population prevalence estimates.

**434 offline tests pass in 139.43 s** on the final suite recorded in `attempts/offline_full_suite_after_collection_20261206T161515361901Z.log`. Exact enumeration/simulation checks cover full-target natural estimators with absent strata, energy/coarsening identities, independent-reference correction, general two-sample IPW expectation/variance and negative estimates. Tiny random-T5 tracing checks the actual sampling logits at every postfork step, mixed/partial batches and cache isolation. Saved-output integration reproduces CSVs/PNGs and refuses insufficient-source promotion. No pretrained model is loaded by pytest.

The final suite reports two Windows directory-publication retry warnings; both recovered and all assertions passed. The handout tests also check current plot-image paths in both the combined Markdown and exported report copies. Export copies remain disposable and canonical sources are unchanged by the refresher.

Raw audit: 1362 finalized ensembles, **330,536 saved new paths** including development, of which **304,600 are prospective**. Token-to-value dequantizations are exact; 160 prospective cached/uncached conditioning comparisons pass within the stated tolerance, with exact q50 support. Maximum measured logit/q errors are 1.04904e-05/8.04663e-07; tolerances are combined logits atol1e-5/rtol1e-4 and q atol1e-6/rtol1e-4, not pure absolute bounds.

Actual cumulative model-process wall time is **11217.682 s (186.96 min)**, including imports/loading, failed historical timing attempt, references, pilots and production. Contained model-tree peak memory is **1.636 GiB**, not a per-estimator memory advantage. Completed offline jobs through this report account for 1770.406 s; final closure/export costs are separately in the closing ledger. Elapsed to report assembly is4.93 h at 2026-12-06T17:21:52.702702+00:00; the final root marker records the final UTC/elapsed. Failed/timeout attempts remain charged. The historical microbenchmark's unpersisted in-flight sampling has no exact attempted-path count; finalized paths were reused and never counted twice. No download, dependency change, training, cloud/GPU or Git write was performed.

## Novelty boundary

[Bigelow et al., Forking Paths](https://arxiv.org/html/2412.07961v1) already establish generated-token forking and conditional outcomes. [Forking Fast](https://arxiv.org/html/2608.19611v1) studies noise-aware categorical outcome dynamics and smoothing across positions. Our empirical target is full-q50 numerical token dependence and label-resolution loss at one fixed prefix; we do not claim new forking or reproduce its different target as an equal-estimand comparator.

[Da Veiga](https://arxiv.org/html/2101.05487v1), Definition2/Proposition1, places this quantity within established kernel distributional sensitivity: for the distance-induced kernel, B/2 is conditional kernel-mean variance and B/T is its normalized ratio. No independent-position ANOVA theorem is transferred to autoregressive tokens. [Etore–Jourdain](https://arxiv.org/html/0711.4514v2) and [Owen, Chapter9](https://artowen.su.domains/mc/Ch-var-is.pdf) provide classical allocation/inverse-weighting context; their guarantees are not a new optimality theorem for our quadratic statistic. The potentially close OpenReview forum/PDF/API remain inaccessible. This targeted audit does not clear novelty or support a first-method claim.

| Claim | Level |
| --- | --- |
| The exact measured resolution effects, costs and reference-noise diagnostics in this panel | observed |
| A defensible paper framing follows the two separate decisions above | suggested, researcher review required |
| Transfer to other checkpoints, policies, positions or source populations | hypothesis |
| Exact residual mixtures lose marginal forecast probability or total dispersion | refuted by the coarsening identity and offline control |
| Forecast accuracy/calibration gain, intrinsic nonlinear mechanism or new sensitivity theorem | not established |

## Artifacts and regeneration

R=`result/replication_prospective_20261206`. [Frozen protocol](../../result/replication_prospective_20261206/protocol.json),[source/inputs freeze](../../result/replication_prospective_20261206/production_freeze.json),[collection audit](../../result/replication_prospective_20261206/collection_complete.json),[sample index](../../result/replication_prospective_20261206/sample_manifest_index.csv),[analysis closure](../../result/replication_prospective_20261206/analysis_v1/complete.json),[per-source table](../../result/replication_prospective_20261206/analysis_v1/per_series.csv),[benchmark table](../../result/replication_prospective_20261206/analysis_v1/benchmark_global.csv). Full raw token/numeric paths, metadata/seeds, failed attempts and source snapshots remain in R; a source Git commit alone is not a data backup. Final resource/preservation/handout receipts and `R/complete.json` close the bounded mission.

One documented command regenerates tables and figures from finalized saved measurements plus the saved benchmark outputs; choose a NEW destination:

```powershell
.\.venv\Scripts\python.exe scripts/viz/analyze_chronos_replication.py --root result/replication_prospective_20261206 --measurements result/replication_prospective_20261206/measurements_v1 --output result/replication_prospective_20261206/analysis_new_replay
```

The actual reproduction destination and byte comparisons are in `R/reproduction_verification.json`. Raw reference measurements can additionally be recomputed offline with `measure_chronos_replication.py --root R --output R/new_measurements`; no new inference is implied by script availability. [Supplementary partition curves](../../result/replication_prospective_20261206/analysis_v1/partition_retention.pdf) are descriptive source-bootstrap plots, not sampling-efficiency evidence.

Branch **main**, pre-user-commit HEAD **2dfb05c6bde4ed7c3c86ed3be253b24241972765**. Exact working-tree status, path reasons and selective researcher-only staging suggestions are in [Git handoff](../../result/replication_prospective_20261206/GIT_HANDOFF.md). New commit SHA is unknown until the researcher commits; generated artifacts, raw data, checkpoints, ZIPs and handout copies stay untracked.

## Exactly one next bounded recommendation — not run

**45-minute researcher/supervisor review** of both scientific decisions and the novelty boundary,0 new model/analysis computation. Falsifier: primary-source overlap or an unsupported/generalized statement leaves no defensible empirical paper claim; revise the claim before further work. Researcher approval defines any subsequent writing/experiment. STOP; unused budget does not authorize expansion.
