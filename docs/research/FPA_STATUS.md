# Project status — 3 December 2026

**Methodological sprint completed; STOP for researcher review.**
Read the [new report](../reference/FPA_METHODOLOGICAL_SPRINT.md) and
[handoff](FPA_HANDOFF.md). The [bias audit](../reference/FPA_BIAS_AND_CONCLUSION_AUDIT.md)
and [original H1/H2 report](../reference/FPA_INCREMENTAL_VALUE_AND_EVENT_SAMPLING.md)
remain unchanged historical evidence.

New artifacts: result/methodological_sprint_20261203/.
Offline analysis reads only atomically finalized original checkpoints:
320 H1 windows (153 train/51 validation/52 internal test/64 Weather OOD),
29 H2 windows (9 London/9 Electricity/9 Weather/2 Traffic), independent N2000
references; seven incomplete H2 windows remain preserved and excluded.
No historical trajectory, table or scientific source module was overwritten.

**Observed:** measurement corrections and raw-loss, equal-feature-count
risk models do not establish robust practical A gains. Identical b0 groups
with q50 versus uniform aggregation improve internal MASE NEAURC
1.00047→0.71058, but not robustly Weather. Natural SD alone gives0.58010
internally. The numerical task feature improves a learned internal baseline
0.88266→0.77112, worsens Weather0.26844→0.34492, and loses the MASE point
comparison against extra natural sampling on the fixed subset. Positive
MAE/IQR and Weather Brier secondary results are retained in the full report.

**Observed/suggested:** the retrospective H2 endpoint diagnostic attains
high cost-tolerance coverage, without replacing the failed historical primary.
All-four-event RMSE ratios remain unfavorable. E3 alone gives P1/P2
proportional RMSE ratios0.7746/0.8746; intervals include zero and dataset
results conflict. The new pilot-guided E3 replay has ratio1.0663. No broad
B1 superiority or B2 calibration improvement is established. E3 prevalence
is11/153 train versus23/52 internal test: chronology/domain shift matters.

M4 is simulated only at saved b0/4/9. M5 local-state feasibility passed on
eight context/ID-selected validation windows:120 candidate/reference queries,
zero new trajectories,66.790 s total model-process wall under an external
300-second Windows Job Object limit. It agrees with the numerical-jump choice
on7/8 windows and adds0.940 s/window; actual-budget-matched utility remains
unvalidated. No model/data downloads, dependency additions, TSFM training or GPU.

Execution evidence: offline_v1/manifest.json (916.474 s wall/107.031 s CPU),
review_v1/manifest and summary (154.140 s/17.563 s CPU),
weighting_v1/manifest.json (140.099 s/20.234 s CPU), synthesis_v1/,
whitebox_v1_plan.json and whitebox_v1_controller.json, pytest_final.json.
Historical predictions reproduce within8.51e−14;128 raw allocation replays
reconstruct. **346 offline tests pass in101.98 s**, including24 new tests.
Figures and all objective/dataset tables are finalized under the new root.

**Limits:** previously examined test data; four internal/H2 dataset blocks;
correlated channels; fixed fitted models/shared pilots; finite references;
retrospective timing endpoints; residual coarsening; unequal effective degrees
of freedom despite equal feature counts; raw-distribution CRPS budgets differ.
No confirmatory p-value, equivalence or novelty claim. Strong passive controls
and negative/contradictory results are reported.

One next recommendation, **proposed and unexecuted**: paired B1 E3 pilot on12
new original IDs, P1/P2 proportional and natural MC, four repetitions and N2000
references. Proposed2 h hard model-process cap/0.5 GB; fail if cost tolerance
coverage<80%, or no≥10% RMSE benefit with consistent direction in three datasets.
Researcher approval is required before that prospective pilot.

Branch main; pre-researcher-commit HEAD for the new work:
2688cb4894bc0c7d9b16cce5aa97a351c1bb56dd. The researcher committed the prior
local audit during initial inspection; no Git writes were performed by Codex.
Exact changed paths, preservation and selective staging proposals are in the
new root's GIT_HANDOFF.md and closure.json. No new sprint commit SHA exists
until the researcher chooses to commit. Data/results/checkpoints/handout remain
ignored local artifacts. The previous status/handoff/task are preserved in
provenance_before_document_refresh/. Regenerate the disposable handout after
canonical documentation changes.
