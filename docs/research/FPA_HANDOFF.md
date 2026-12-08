# Handoff — completed SGA / real-risk sprint, 7 December 2026

[Full scientific report](../reference/FPA_SGA_RISK_NIGHT_20261207.md) and
[French supervisor note](../reference/FPA_SGA_RISK_BRIEF_20261207.md).

**Observed:** 64 new original-source IDs, four datasets ×16, zero technical
exclusions; development80 train/32 validation, fixed N60 forecast shared by
all methods, Chronos-T5-mini/q50/C512/H32/b0. Model/protocol and predictions
hash-locked before observed prospective futures. FPA r_q alone AURC0.896540
vs SGA0.977178: secondary predefined gain8.25%, conditional ICΔ
[−0.16621;−0.00222],3/4 datasets favorable, without simultaneous multiplicity
control. SGA reinforced35 graphs0.970231. Primary combo0.861999 versus
validation-selected passive0.935994: gain7.91%, CI[−0.16285;+0.01172],2/4
favorable: incremental benefit **not established**. SD alone0.856106;
conventional baseline0.861254, neither selected anew after test. Matched
FPA7/passive7 Δ−0.000986, CI[−0.005666;+0.002578]: intervention attribution
not established. No equal-time end-to-end control: efficiency not established.
Negative controls retained; no universal impossibility claim. Context niches
remain suggested/hypotheses, not validated specialization.

Model processes9008.918s (2.50h);230400 new trajectories. Test joint acquisition
3054.743s,64 windows, until atomic finalization. Per-method measured-component
reconstructions: SGA3.220s/60 paths, FPA17.926s/700, combo47.631s/1340,
passive plugin2.039s/60; these are not independently timed deployments.
Equal cost was not required for predictive success.

Confirmed scalar cancellation defect fixed in new estimator and historical
variance_components; regression added.320 historical windows/960 positions
audited, B change≤1.10e−14, historical AURC unchanged. Old outputs preserved.
Development acquisition v1 sources preserved; authoritative stable review v2
and stronger passive HT/CV amendment frozen before calibration/test. No
sampling-law or decoder-conditioning defect confirmed. First240s preparation
timeout and600s legacy audit timeout retained; later checkpointed audit passes.

**Validation:**567 offline tests pass273.73s,5 Windows publication-retry warnings.
13 overlapping handout tests pass3.50s after priority maintenance.14 historical
metric checks and4 author SGA fixtures reproduce;456 compact reproduction
checks,16 numerical refits, independent metrics/eight paired-bootstrap CIs,
max error1.06e−16. One failed test command used wrong path (zero tests), corrected.

Root result/sga_risk_night_20261207T182651Z/ contains authorized_prompt.md,
manifest.json and original versions, execution_versions.json, source snapshots,
inventory_receipt.json, cohorts/seed audit, finalized calibration/locked_predictions/
evaluation/compact_exports/reproduction, raw acquisitions locally, review_assets,
attempts, REPRODUCE.md, preservation_exit.json and time_ledger.json. Start
2026-12-07T18:26:51UTC; model5h/active2h30/charged-wall8h/closure30min/2GiB
ceilings respected per final ledger. User usage-limit instruction excludes only
1360.945s verified fully idle; all background work charged. Final closure
timestamp/units/bytes are in complete.json and delivery_verification.json.
Historical99772-file size/ns-mtime audit and checkpoint SHA checks preserved;
not a whole-byte rehash of all historical4GB. One checkpoint/policy/horizon,
fixed calendar anchor, correlated-channel risk and unknown pretraining exposure;
bootstrap conditions on fixed learned models/selection and fixed datasets.

**Git:** main, pre-user-commit HEAD
`e80c95655a51ba2646056ca51bbc0b43c8454f83`; clean entry/index. Codex edits only
the worktree, never stages/commits/pushes. Exact `git status --short`, every
changed/new path and reason, selective proposed staging commands and commit
message are in [GIT_HANDOFF](../../result/sga_risk_night_20261207T182651Z/GIT_HANDOFF.md).
New commit SHA unknown until researcher commits. Keep result/, raw datasets,
checkpoints, docs/chatgpt-handout/ and ZIPs ignored; review private material.
[Global reproducible ZIP](../../result/sga_risk_night_20261207T182651Z/GLOBAL_SGA_RISK_HANDOFF_20261207.zip),
[official handout ZIP](../chatgpt-handout.zip); hashes/CRC/source checks in
global_package_receipt.json and delivery_verification.json.

**Exactly one next bounded recommendation, NOT launched:**90min offline on
historical80/32 only, zero inference, compact FPA residual correction with
source crossfit and matched passive capacity. Falsifier: validation AURC gain
<5% or unfavorable majority of predefined source folds. Explicit new researcher
authorization required. STOP at delivery; no next campaign automatically.
