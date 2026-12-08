# Handoff — fast complete-dataset SGA validation, 8 December2026

[Full report](../reference/FPA_SGA_VALIDATION_20261208.md).
Researcher requested fast missing paper validation; operational60min cap
12:18:43–13:18:43UTC, model≤30min, science stop13:03:43UTC. No extension.

**Observed:** all5AustralianElectricity sources, C512/H48/N20, BF16CPU,
onebatch5, original Chronos2.2.2 tokenizer/point-pipeline/model and author
SGA generation/graph/estimator/NEAURC/bootstrap function bodies. Primaryseed
455555 NE1.476309 versus paper1.180±.591source-std; sensitivities455556/7
1.439834/1.167142. Same worse-than-random direction; primary predefined
|NEdifference|≤.10 criterion FAILS (.296309). Do not select thirdseed to call
success. Five source-series across three seeds are not15independent series.
No exact original-environment or full published-benchmark reproduction claim.

Original/local tokens/masks/scales and numeric decode match exactly on the
5contexts/300uncertainty trajectories. Independent12metricrows,15graphs,
14400entropies reproduce to rounding.32targeted offline tests pass;
8newartifact-contained source/atomicity checks,11existing SGA,13handout.
Prior full suite578 remains historical and was not rerun. Actual original
GluonTS finite-data stats are used, with source-bootstrap degenerateNE=0
and trimming0.05–0.95 preserved. Full processedBF16 logits stored losslessly
asfloat32; unprocessed logits/activations not captured. EOS support exists
at some positions but no special token emitted; native/q50 global-law parity
not claimed. Both author passes actually executed, their tokens coincide.

600generation-compute paths include coupled repeated pools, not600independent
draws. First attempt wrote200paths but failed cross-parent atomic publication;
raw complete snapshot recovered by copying/checking allSHA, no redraw.
Corrected resume adds only400paths. A regression now checks actual seed
workspace publication and byte-preserving resume. Versionsv1/v2, analysisv3
and finalsource snapshot preserved. All attempts kept; total process/wall
times and bytes are in final ledger and complete.json.

**Suggested:** sampling contributes to variability on this tiny panel.
**Hypothesis only:** author result selection. Preprint status is not evidence,
and the paper publishes this dataset's failure against random. No accusation
or best-seed selection follows. Paper absoluteMASE unavailable; reported
relative errors do not establish original forecast-quality parity. Remaining
differences: CPU/current Torch+Transformers, original data/weight revisions
unknown, config/DTW/serialization adapters and partial GluonTSstats execution.
No package installed, weight/dataset downloaded, training/cloud or Git write.

Traffic861H24 NE1.695 versus published.706 remains unresolved. Old FPA gain
is local-protocol evidence, not superiority over a replicated published SGA.
Prior raw data and scientific reports preserved; all5IDs registered as
exposed in cohort.json. New root result/sga_validation_20261208T121843Z/
contains mission/cohort/references/versions, raw finalized collection, target
lock/evaluation, independent review, tests, attempts, REPRODUCE and receipts.
[Global handout](../chatgpt-handout.zip). Compact ZIP excludes raw model/data.

**Git:** main, pre-user-commit HEAD
23759535e477a993ea1773ad7d0142bd85e17fe7.18dirty/new paths inherited;
index untouched. Exact current status, per-path reasons, inherited versus
new changes and selective commands in [GIT_HANDOFF](../../result/sga_validation_20261208T121843Z/GIT_HANDOFF.md).
No staging/commit/push; future commitSHA unknown until researcher commits.
Keep result/, raw datasets, checkpoints, weights and generated handout/ZIPs
ignored. Earlier global package and canonical audit report remain intact.

**Exactly one next bounded recommendation, NOT launched:**45min complete
FRED-MD replication, model≤15min after measured feasibility. Freeze two seeds
and descriptive |primaryNE−.380|≤.10 before results; larger discrepancy or
wrong direction falsifies proximity. Requires explicit new approval including
the absent dataset's download. No automatic follow-up. STOP at delivery.
