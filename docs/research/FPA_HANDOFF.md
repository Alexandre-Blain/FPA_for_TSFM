# Global audited handoff - 7 December2026; STOP for review

[All pending changes](../reference/FPA_GLOBAL_AUDITED_HANDOFF_20261207.md),
[full audit](../reference/FPA_RESULTS_AUDIT_20261207.md),
[French brief](../reference/FPA_RESULTS_AUDIT_BRIEF_20261207.md),
[power](../reference/FPA_SHAPE_POWER_SIZING_20261207.md),
[translation/shape](../reference/FPA_TRANSLATION_SHAPE_20261207.md).

User authorized45min audit. Start15:37:39UTC, deadline16:22:39UTC, final10min
reserve. Zero Chronos inference, new Monte Carlo campaign, dependencies or
Git writes. Seed replays reuse previously executed draws. Historical reports
and finalized outputs preserved; entry sources/previous ZIP saved separately.

**Observed: confirmed numerical defect fixed.** Gram cancellation loses
small distances for near vectors far from the origin. Ambiguous pairs now
use bounded direct differences; two regressions added. All640 real matrices
recomputed: maximum change2.88410e-9, maximum source raw B/T change5.623e-13.
All334 decisions against fixed historical thresholds unchanged. Published
conclusions stable at displayed precision. No Chronos decoder bug established.

**Observed: estimand and calibration limits.** AtN128, learned-centering term
is56-146x population energy of the Gaussian covariance alternatives tested.
Crossfit does not provide exact population centers; this is not another bug.
Known-law power concerns two specified models, not uniform composite-null or
real Chronos power. With199 calibration draws, conditional individual-null
risk follows Beta(5,195), mean2.5%, central95% range[0.82;5.07]%. London6/99
does not automatically contradict the rank theorem. No threshold retuning
or real Chronos null-validity guarantee.

**Previous results retained:** P12 centered/rawT1.948% below empirical
2.173/2.235% thresholds, shape **indeterminate**, not absent. Raw U K9
retention top/quantile/DP21.64/86.45/94.81%. Power sizing5352 known-model
experiments, six cells N32/64/128; N128 energy at most48.48/24.24% across
two contexts. **Observed specialization:** scale0.50 variance100/96.97% atN64.
Real transfer remains **hypothesis**. Covariance/tail avenues remain open.
No forecast or equal-cost efficiency improvement demonstrated.

**Validation:545 offline tests pass156.33s**, no warnings.29 targeted
kernel/math tests2.06s;13 handout tests3.92s, overlapping executions.
Historical-source replay2312 pass,max1.78e-15. Corrected-source replay
31/2312 exceed unchanged strict tolerance,max3.39e-10, preserved as
divergences. Corrected power replay1152 pass,max9.95e-17. All historical
null draws have NOT been recalibrated.

Root: result/results_audit_20261207T153739Z/.

- Active: active_audit.json, saved_result_checks_v3/, gaussian_expectations/,
  calibration_risk/;640 matrices,80 literal subsets,320 scores,378 power rows.
- Replays: historical_kernel_replay/,translation_seed_replay/,power_seed_replay/;
  failed attempts and strict divergences preserved, not labeled passing.
- Reproduction/resources: REPRODUCE.md,attempts/,sprint_plan.json,
  time_ledger.json,preservation_exit_receipt.json,delivery_verification.json,
  complete.json record actual final UTC, counts, costs and limits.
- Global: GIT_HANDOFF.md,pending_files.csv,patch,source_delivery/,
  GLOBAL_UNPUSHED_HANDOFF.zip. Official docs/chatgpt-handout.zip includes
  all three iterations and704 previous matrices, no raw trajectories/models.

Document freeze16:03UTC, about25.4min elapsed; actual closure in final receipts.
No usage-limit downtime this audit.98977 historical files checked by size/ns
mtime; entry sources by SHA256, not a whole-byte rehash of all raw data.

Git **main**, pre-user-commit HEAD
**5612efb6812bdd9ccceeb375cd356e75d828f05e**. Entry31 inherited dirty paths;
exit37 paths,11 tracked modifications/26 new files,no deletions. Exact status,
every reason/provenance and selective staging proposals in GIT_HANDOFF.md.
Index unchanged; no Git writes. New SHA unknown until researcher commits.
Keep results,datasets,checkpoints,environments,ZIPs and generated handout
copies ignored. A source commit is not a scientific data backup.

**Exactly one unlaunched recommendation:**30min abstract/Paper1 outline,
zero models/experiments. Falsifier:central argument requires absence of shape
or real-law validation from Gaussian-only success. Explicit researcher
approval before this step; no collection or next campaign auto-launched.
