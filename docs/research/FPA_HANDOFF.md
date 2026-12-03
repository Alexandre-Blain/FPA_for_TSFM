# Handoff — methodological sprint complete, 3 December 2026

**STOP for researcher review. No prospective campaign was launched.**
Start with the [scientific report](../reference/FPA_METHODOLOGICAL_SPRINT.md).
Its five findings distinguish actual results, hypotheses and limitations.
The [previous audit](../reference/FPA_BIAS_AND_CONCLUSION_AUDIT.md) and
[historical campaign](../reference/FPA_INCREMENTAL_VALUE_AND_EVENT_SAMPLING.md)
are preserved.

## What ran and what it establishes

SPRINT is result/methodological_sprint_20261203/; RUN remains
result/incremental_campaign_20261126T132759Z/.
New offline implementations investigate M1/M2/M3/M6/M7 and saved-position M4.
H1:320 IDs,153 train/51 validation/52 internal test/64 Weather OOD.
H2:29 complete windows,9/9/9/2 by London/Electricity/Weather/Traffic;
11 windows have ten repetitions,18 one. Independent references remain N2000.
Seven incomplete windows are preserved and excluded.

No robust practical A/B2 advantage is established. Equal-partition q50
weighting improves internal MASE ranking versus uniform groups
1.00047→0.71058, but raw natural SD already gives0.58010. The numerical task
feature improves a learned internal baseline0.88266→0.77112, worsens Weather
0.26844→0.34492, and its MASE subset scores lose against extra natural samples.
Positive normalization-specific and Weather Brier findings are reported, not
suppressed. Coefficient counts match in scalar ablations; effective df differs.

B1 E3 has tentative P1/P2 proportional RMSE ratios0.7746/0.8746 to their
recorded natural endpoints; dataset results conflict and CIs include zero.
All-four-event ratios remain unfavorable. New E3 adaptive replay ratio1.0663
is negative evidence for that allocation. The historical primary cost failure
is not replaced. E3 is late mean≤last context−0.5 context-IQR; B1 estimates
q50 probability, whereas B2 scores observed futures. Their distinction matters:
observed E3 counts are11/153 train,12/51 validation,23/52 internal,8/64 Weather.

The local white-box probe selected eight validation IDs by dataset/hash only.
It made120 deterministic post-token state queries, no new sampled trajectories,
and passed conditioning/capture parity. Total model-process wall66.790 s,
external ceiling300 s; the researcher's maximum was180 minutes. Choices equal
numerical jump on7/8; overhead0.940 s/window. This establishes feasibility,
not actual-runtime-matched selector utility or causal interpretability.

Main offline benchmark916.474 s wall/107.031 s CPU; review154.140/17.563 s;
weighting/control supplement140.099/20.234 s. No downloads, dependencies,
TSFM training, cloud or GPU. **346 offline tests pass in101.98 s**.
Historical log-Ridge predictions reproduce within8.51e−14; all128 new
allocation replays reconstruct from raw samples and costs.

## Evidence and limits

Each completed subdirectory has a hash-bound complete.json:
offline_v1/manifest.json; whitebox_v1/manifest.json plus parent plan/controller;
review_v1/summary.json and independent_checks.json;
weighting_v1/manifest.json; synthesis_v1/manifest.json.
The synthesis table covers all objectives; the report supplies reproduction
commands. Four inspected figures are in figures_v2/methodological_figures.pdf, with a
separate figures_v2/manifest.json; numerical tables remain unchanged.
Tests: pytest_final.log/json. Preservation/state: initial_state.json and
closure.json. CHATGPT_RESEARCH_HANDOUT.md is self-contained; the regenerated
ignored docs/chatgpt-handout.zip includes current documents and chosen tables.

Limits: previously seen outcomes; only four internal/H2 datasets; correlated
channels; fixed fitted-model/shared-pilot intervals; residual coarsening;
finite references; timing-based retrospective endpoints; unequal raw CRPS
budgets. No significance, equivalence, calibration or novelty claim is inferred.
Historical modules, outputs and the prior model-time overrun remain unchanged.

## Git and one next gate

Branch main; pre-user-commit HEAD2688cb4894bc0c7d9b16cce5aa97a351c1bb56dd.
The researcher committed the pre-existing audit after initial inspection at
f34ccd4…; remote read-only lookup still returned f34ccd4….
Codex made no Git writes. Exact git status, file reasons and proposed selective
staging commands are in [SPRINT/GIT_HANDOFF.md](../../result/methodological_sprint_20261203/GIT_HANDOFF.md). New modules/scripts/tests and
current documentation are worktree edits; no files are deleted. Keep result/,
data/, weights, .venv, generated handout and ZIP untracked. A new sprint commit
SHA is unknown until the researcher commits.

**One proposed next experiment, unexecuted:**12 new original IDs, three per
four datasets, fixed E3, P1/P2 proportional versus natural MC, four independent
repetitions and2×N1000 references. Estimated83 min before overhead; hard cap
120 model-process minutes and0.5 GB storage. Fail the practical promise if
cost-tolerance coverage<80%, or neither partition obtains≥10% RMSE improvement
with consistent direction in three datasets. Passing only motivates a larger
separately approved validation. Researcher approval is required before this pilot.
