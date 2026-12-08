<!-- SGA_VALIDATION_20261208 -->
## Complete-dataset original-source validation

32targeted offline tests pass in10.20s (JUnit suite8.91s):8in the finalized run's
test_original_pipeline.py,11existing SGA unit tests and13handout tests.
The8source-reference tests require the archived source text in that run,
never downloaded weights or network calls. They check tokenizer/decode over
all4096IDs, missing/zero contexts, known entropy, seed offsets, original
decoder-start/min-length behavior, masked MASE, degenerate losses and atomic
seed publication/resume. These tests are separate from the prior578-test full
suite, which was not rerun here. [Report](../docs/reference/FPA_SGA_VALIDATION_20261208.md).

<!-- SGA_PAPER_AUDIT_20261208 -->
## SGA publication audit validation — 8 December 2026

578offline tests pass143.76s,1Windows atomic-publication retry warning;
13overlapping handout tests subsequently pass5.07s. New test_sga_audit.py
covers literal trapezoid/discrete rank weights, oracle/random normalization,
ties, seeded permutations/bootstrap and invalid inputs. test_sga_bridge.py
covers decoder-start alignment, native/strict EOS gate, authentic entropy,
seeding, missing targets and atomic pilot reuse/cost accounting with fake
models only. No pretrained downloads or model inference in pytest.
Actual3840path replay and861source generation are separate run artifacts.
[Report](../docs/reference/FPA_SGA_PAPER_AUDIT_20261208.md).

## SGA / real-risk benchmark validation — 7 December 2026

567 offline tests passed in273.73s,5 Windows atomic-directory retry warnings.
New task-risk unit/review/integration checks cover exact task losses, signed
cross-block variance, stable large-offset arithmetic, passive missing-stratum
HT/CV, raw-risk train-only calibration, target-column invariance, tied curves,
cost sharing and immutable prediction hashes. The historical methodological
variance fix has its own regression.13 handout tests separately pass3.50s
after document-priority maintenance; these overlap, not580 distinct tests.
456 actual compact-result checks reproduce16 models and all predefined CIs;
this is an artifact replay, separate from the offline test count.
[Full report](../docs/reference/FPA_SGA_RISK_NIGHT_20261207.md).

## Result audit validation -7 December2026

545 offline tests passed156.33s,no warnings. New Gaussian math checks and
Gram cancellation regressions cover duplicates/large offsets.29 targeted
kernel/math passed2.06s;13 handout tests passed3.92s (overlapping suites).
Historical-source replay2312 pass; corrected-source31/2312 strict divergences
retained; power1152 pass. No full-null recalibration claimed.
[Audit](../docs/reference/FPA_RESULTS_AUDIT_20261207.md).

Latest power-sizing validation: **538 offline tests pass in 194.97s**, without warnings. Six new mathematical checks and one integration check cover known covariance/margins, t5 moments, exact crossfit parity, seed separation, finite-MC rank/Bonferroni boundaries, quantile uncertainty and complete-only replay. After secondary-table export, **7 targeted tests pass in 7.59s**; after handout-priority maintenance, **13 handout tests pass in 4.79s**. The full suite precedes the secondary-table-only extension; repeated runs are not additional independent tests. [Report](../docs/reference/FPA_SHAPE_POWER_SIZING_20261207.md).

Latest translation/shape validation: **531 offline tests pass in 82.56s**, without warnings. `chronos_fpa/unit/test_translation_shape.py` and `chronos_fpa/integration/test_translation_shape_pipeline.py` cover literal U/cross estimators, self-pairs, transforms, exact mixtures, train/evaluation separation, out-of-series prediction, known-law controls, degenerate inputs, raw-weight precision and residual full/group noise eligibility. No model download or inference. After documentation-priority maintenance, **13 handout tests pass separately in 6.30s**; receipts in the [report](../docs/reference/FPA_TRANSLATION_SHAPE_20261207.md). Earlier counts below remain historical.

One subsequently added standalone boundary-export regression also passes;this is reported separately from the503-test full-suite run.

Latest night-specialization validation:503 offline tests pass in201.34s. Exact numerical/energy DP,coarsening factors,U-stratum covariance,shared-reference correction,mixture/partial-batch/resume and safe matrix export are covered. [Report](../docs/reference/FPA_NIGHT_SPECIALIZATION_20261206.md). Earlier counts below are historical.

Latest completed prospective-replication validation:434 offline tests pass in139.43s. `test_replication.py`,`test_replication_review.py`,`test_replication_variance.py`,`test_replication_coverage.py` and `integration/test_replication_pipeline.py` cover full-target rare/missing strata,exact IPW variance,energy/coarsening marginal invariance,actual mixed-batch sampling-logit parity,resume,independent reference scopes,shared-reference bootstrap,coverage admission and saved-output regeneration. No pretrained model/network in pytest. [Report](../docs/reference/FPA_PROSPECTIVE_REPLICATION_20261206.md).

# Test Layout

The final bounded layer replay adds5 offline checks in
`chronos_fpa/unit/test_layer_geometry.py`: observational hooks on a tiny random
T5, full-sequence shape/parity, cleanup on failure, source-weight invariance,
full-pool ridge parity, training-only scaling and rejection of parity failures.
No pretrained checkpoint is loaded. **408 tests pass in80.95s** in the existing
environment. Handout-specific tests are rerun after export-priority maintenance.
Actual receipts and limits: [current report](../docs/reference/FPA_LAYER_REPLAY_SPRINT.md).

The saved-state geometry/topology phase adds11 mathematical checks in
`chronos_fpa/unit/test_whitebox_topology.py`: known square/line barcodes,
GF(2)/Kruskal parity, tied/duplicate points, invariances, bounded cloud size,
q50 cutoff ties, degenerate numeric output bins, training-only probes and a
layer-product metric invariant to independent layer coordinate changes.
All are offline; no pretrained checkpoint is loaded. Final suite receipt
and actual test counts are in the [current report](../docs/reference/FPA_WHITEBOX_TOPOLOGY_SPRINT.md).

The completed4 December numerical-information sprint adds18 mathematical checks in `test_consequence_information.py`, `test_contribution_precision.py`, and `test_full_token_information.py`: independent-block energy identities, literal whole-path relabeling, negative estimates, exact HT/poststratified unbiasedness including missing strata, kernel anchors, full/coarse mixtures and mixed-token jumps. **392 tests pass in117.94s**, offline in the existing environment; one expected Windows replacement-retry warning. No SciPy dependency added. [Report](../docs/reference/FPA_CENTRAL_CONTRIBUTION_SPRINT.md). The December3 count below is historical.


The December3 temporal-propagation sprint adds16 checks in
`chronos_fpa/unit/test_temporal_propagation.py`: strict post-fork supports,
signed dequantized jump, persistence/AR1 indexing and negative phi, matched
N20 groups, shared-reference bootstrap cancellation, null/reversal/delayed
synthetic cases, cached whole-path permutation parity, rescaling, block0-only
selection and IUT/Holm families. The completed suite passes **374 tests**
in116.94 seconds, offline with the existing environment. No SciPy installation
is needed; rank correlations use average ranks followed by Pearson correlation.
See [the report](../docs/reference/FPA_TEMPORAL_PROPAGATION_SPRINT.md).

`pytest.ini` limits default discovery to `tests/chronos_fpa`, the offline tests
for the active Chronos research workflow.

- `chronos_fpa/unit/`: deterministic mathematical, windowing, decoding, and
  analysis checks. Probability-threshold tests retain their original assertions.
- `chronos_fpa/regression/`: identifier preservation and grouped plotting bugs,
  checked through data and actual Matplotlib artist coordinates, not screenshots.
- `chronos_fpa/integration/`: local checkpoint and pipeline contracts, using fake
  decoding rather than pretrained models.
- `chronos_fpa/fixtures/`: small checked-in reference cases maintained alongside
  the corresponding tests; generated benchmark outputs are not test inputs.

## Run

From the repository root, using the development environment:

```powershell
uv sync --group dev
.venv/Scripts/python.exe -m pytest
.venv/Scripts/python.exe -m pytest tests/chronos_fpa/unit
.venv/Scripts/python.exe -m pytest tests/chronos_fpa/regression
```

On other platforms use the environment's `python -m pytest` equivalent.

## Design Rationale

Application tests import plain modules, not newly introduced Python packages.
`chronos_fpa/conftest.py` imports `code/chronos_fpa/bootstrap.py`, which configures
`core`, `data`, `metrics`, `runtime`, `pipeline`, `analysis`, and `visualization`.
It also adds `scripts/viz` and `scripts/runs` for script-level contracts. No
editable install, `src` path change, or production import shim is needed.

The conftest sets Hugging Face offline flags before test-module imports, uses the
headless Agg backend, and automatically rejects socket connections in tests.
No model weights, inference service, network, or external dataset is required.
Small fake models exercise decoder control flow only, not forecast quality.
The session limits Torch CPU operations to one thread for small test doubles and
restores the previous thread count on teardown.

Formula tests use hand-calculated arrays and literal expected results. In
particular, normalized composite scores divide dimensional shifts by their
scale while leaving dimensionless amplification and shape terms unchanged;
dividing the already-combined raw score is intentionally a different diagnostic.
Window tests pin exact-fit and adaptive boundaries. Plot regressions preserve
text identifiers (including numeric-looking strings) and inspect per-dataset
coordinates so accidental grouping or index alignment errors cannot pass merely
because a PNG was written. Floating-point assertions use explicit approximate
comparisons; undefined ratios remain NaN rather than receiving invented zeros.
Peak timing requires a unique absolute maximum: exact ties, including flat laws,
have NaN timing coordinates and `peak_timing_ambiguous=True`. Ties do not change
scalar shift magnitudes or forking scores; nearly equal but distinct peaks remain
uniquely timed.

## API Contracts

The decisive B1 sprint adds `test_b1_mechanism.py`:12 tests cover exact binomial
enumeration of unbiased within/between/total variance, signed negative estimates,
equal-cost/overhead examples, Cauchy optimal allocation, shared-reference error
covariance and literal/inverted exact binomial boundary intervals. No SciPy or
new dependency is needed. The completed final suite passes358 tests; the B1
scientific diagnostic itself is offline and separate from pytest.

The December 3 methodological sprint adds `test_methodological.py`,
`test_methodological_features.py` and `test_methodological_probe.py`. Exact
enumeration verifies cross-block variance bias; literal examples protect raw
versus log Ridge, recentering after training-only clipping, both AURC
normalizations, empirical weighted CRPS, complete-batch budget accounting,
strict full-suffix indexing, equal-N null inputs, pure fixed-partition
probability weighting and target-free validation-cohort selection. All these
tests are offline. The separate eight-window local-state probe is an actual
bounded model process, never part of pytest; it samples no new trajectories.

La campagne H1/H2 ajoute `test_incremental_math.py`, `test_incremental_sampling.py`,
`test_incremental_protocol.py`, `test_incremental_risk.py` et
`integration/test_incremental_analysis.py`. Ils vérifient la partition exhaustive,
les moyennes et variances sur des espaces de Bernoulli énumérés exactement,
la décomposition de variance avec résidu, les véritables conditionnements par
chemin, les coûts/pilotes, IS sans clipping de l'estimation et reprise sans
nouveaux tirages. Remplacer les cibles test ne doit changer aucun modèle ajusté.
Une collection H2 factice est auditée depuis ses chemins bruts; les exports
scientifiques sont testés avec données synthétiques. Aucun de ces tests ne
charge des poids préentraînés. L'audit des vrais artefacts se fait séparément
avec `scripts/viz/audit_chronos_incremental.py`.

La suite finale du27 novembre passe320 tests. Le contrôle
`test_incremental_audit_resources.py` conserve l'échec d'un dépassement de temps,
même si l'audit brut réussit. La régression graphique couvre les bornes Wilson
à zéro/tous succès : seules les longueurs d'arrondi du tracé sont corrigées;
un intervalle substantiellement incompatible avec son centre reste une erreur.
Le finaliseur versionné vérifie aussi l'identité SHA256 des29 tables originales.

L'audit du3 décembre ajoute `unit/test_incremental_rng_audit.py` : deux seeds
64 bits distincts peuvent produire les mêmes tirages multinomiaux CPU quand
leurs32 bits bas coïncident. La garde rejette ces alias; l'inventaire réel ne
trouve aucune collision sur30 225 objets. Des scopes distincts ne prouvent pas
l'indépendance statistique. Les résultats scientifiques gelés restent inchangés.

L'itération exploratoire ajoute `test_discovery.py`,
`test_discovery_validation.py`, `test_discovery_finalization.py` et
`test_discovery_collections.py` : événements absolus, partition probabiliste,
SGA analytique, caps, partage des références, préfixes H64, tests binaires et
frontière temporelle. `test_chatgpt_handout.py` vérifie aussi les verrous
transitoires de publication Windows et la conservation après échec permanent.
L'audit offline des vrais objets est séparé dans
`scripts/viz/finalize_chronos_discovery.py`; aucune inférence supplémentaire.

The first extended batch adds direct distributional-baseline tests (including
late-support AR1 indexing and equally distant but different distributions),
future-invariant cohort selection with legacy exclusions, predeclared independent
RNG blocks, explicit N20-direct mode and complete-block reuse. Analysis pooling
tests distinguish pooling empirical laws from averaging distances. No pretrained
model is used by these tests; the historical N60-direct default remains covered.

The offline scientific review adds `unit/test_offline_precision.py`: fast ED-V
parity with the protocol, separate negative ED-U, whole-path bootstrap, exact
q50/residual-weighted scalar W1, disjoint N30 draw identities, pooling guards,
shared-reference event algebra, known-law between-variance bias, and plus-one
permutation/Holm checks. These use synthetic arrays only.

The local six-series pilot adds context-only selection/future-invariance,
invalid-IQR rejection, deterministic representative/diversity strata, ten-cell
planning, zero-event uncertainty and independently known reuse-covariance tests.
Integration tests interleave two windows with the same tokens/seed, interrupt
and resume one, reject foreign objects, exercise cap8/84% residual and validate
complete-cell estimands/checksums without any pretrained model. Handout tests
also cover explicit scientific attachments and exclude automatic archives.

Prompt 2 adds offline q50 coverage/residual, full-prefix cache parity/isolation,
fixed22 and fixed-window outcome tests using a tiny randomly initialized T5.
No pretrained weights are loaded by pytest. Ensemble/fork publication tests
cover interruption, checksum rejection, complete-only snapshots and reuse.
Native Windows Job Object tests exercise resource accounting and termination
of a redirector/child process tree without Chronos. Handout tests preserve
canonical documents and refuse unexpected files or path traversal.
They also check transitive linked-document inclusion, standalone section links,
duplicate headings, code examples left unchanged and preservation of the old
export when a canonical link is broken.

Paper 1 adds `unit/test_distances.py` and decoder/pipeline tests: exact empirical
W1 (including unequal sample sizes), RMS-ground Energy V-statistic, independent
same-token streams, strict post-fork slicing, last-token/invalid-IQR cases,
NPZ round-trips and archive integrity, resume equivalence and JSON options.
These tests remain offline and use synthetic models, not cached weights.

The controlled-pilot tests additionally freeze the approved 14-group/3,000-path
budget, exact source-window selection and preservation of textual IDs. Offline
pilot-analysis checks use independently known constant-shift W1/ED values,
zero-control handling, first-20-within-50 slicing, and duplicate-free example
selection even for a partial run. They never launch the pretrained pilot.
Reduced-execution tests reject scientific overrides/unknown or duplicate groups,
freeze the seven-group scope, and exercise interruption -> reduced resume ->
analysis. They verify that the completed ensemble is not regenerated, the base
config and initial analysis remain unchanged, and subsequent resumes reuse the
saved subset without loading a model when already complete.

Phase 3 Deliverable A adds `unit/test_phase3_controls.py`: whole-path permutation
statistics checked against hand-calculated and existing W1/ED answers, plus-one
p-values with ties, Holm adjustment, paired-reference subsampling, signed
alternative/temporal contrasts, OLS/endpoint descriptors, Wilson boundaries and
multi-fork file processing without changing its sources. These are offline
statistical checks, not pretrained inference or an automatic morphology detector.

- `chronos_analysis`: `analyze_chronos_token_branches`,
  `analyze_chronos_named_branches`, `summarize_chronos_branches`, and
  `summarize_chronos_named_branches` retain their existing dictionary/DataFrame APIs.
- `chronos_data`: `SeriesRecord`, `WindowRecord`, and `iter_sliding_windows` retain
  the signatures extracted from `chronos_benchmark_scan`.
- `chronos_scales`: `compute_base_forecast_quality`,
  `_attach_normalized_branch_scores`, `_attach_temporal_forking_scores`, and
  `resolve_score_column` retain the extracted signatures. Score selection defaults
  to context IQR and rejects missing or entirely undefined defaults; other scales
  require explicit selection. Tests address helpers at their new module boundary,
  not through the pipeline.
- `chronos_scan_visualization`: `_prepare_summary_df` must preserve identity
  columns while coercing metric columns. Grouped plots must retain each window's
  series identity and pair coordinates from the same rows.

Regression tests assert the desired behavior without xfail markers. A failure
should be reported to the production owner, not hidden by changing the oracle
or making unrelated production edits from this test-only task.
