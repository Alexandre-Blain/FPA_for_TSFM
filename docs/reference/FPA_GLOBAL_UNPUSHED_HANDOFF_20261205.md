# Global handoff of work absent from GitHub — 5 December 2026

**Local `main` and live GitHub `main` both point to
`b279a89a577d913573ef6cbe9f4725da7c628ad3`. There are no unpublished local
commits. The outstanding source work is uncommitted.** At entry:60 dirty
paths, comprising10 modified tracked files and50 new files, with an empty
staging index. This handoff adds one canonical report, giving **61 final
dirty paths:10 modified and51 new**, no deletions. No staging, commit, push,
fetch, branch change or remote-tracking ref update was performed.

This report covers all six pending research iterations, their code/tests/docs,
local-only evidence, negative findings, proposed framing and Git review order.
It supersedes the last-iteration-only handoff as the global navigation entry.
The earlier scientific reports and sealed output directories remain unchanged.

## Start here and portable review files

NEW=`result/global_unpushed_handoff_20261205/`.

| File | Purpose |
| --- | --- |
| NEW/`GLOBAL_UNPUSHED_HANDOFF.zip` | All61 final changed/new source files, exact SHA256 inventory, tracked-file patch, Git status, selected historical manifests and a copy of the refreshed ChatGPT review ZIP |
| NEW/`FILES_AND_STAGING.md` | Every pending path with status, iteration, reason and dependency-aware selective `git add` suggestions; commands are not executed |
| NEW/`final_status_short.txt`, `final_tracked_changes.patch` | Exact final working-tree status and tracked diff against the verified base HEAD |
| NEW/`pending_files.csv` | All61 source paths with bytes, hashes, role, iteration and tracking state |
| NEW/`ignored_files_inventory.csv.gz` | Entry inventory of109,778 ignored files by path, bytes, modification time and bucket; metadata only |
| NEW/`result_roots_inventory.json`, `stage_manifest_index.json` | All26 pre-existing result roots and the required closure/manifest paths for the six pending iterations |
| NEW/`verification.json`, `complete.json` | Actual preservation/hash/export/test results, runtime and atomic completion of this handoff |
| [Refreshed ChatGPT handout](../chatgpt-handout/CHATGPT_HANDOUT.md), [ZIP](../chatgpt-handout.zip) | Readable scientific context and selected review tables/figures; source-code snapshots are in the global ZIP above |

The source packet carries full final file contents, not merely a description
of edits. A researcher can compare it against the named base checkout and
the included patch. Review its manifest before copying files into another
dirty checkout; no automatic restore or Git mutation script is supplied.
The packet has a finite inventory. Unlisted raw data, arrays, checkpoints,
environment contents and credentials are not included.

## Git provenance and exact meaning of “not pushed”

Repository: `Alexandre-Blain/FPA_for_TSFM`; current branch: `main`; configured
upstream: `refs/remotes/origin/main`. Local HEAD, cached upstream and live
GitHub branch SHA all agree. The live main GET was checked at
**18:44:12UTC /19:44:12 Luxembourg on5 December2026**; the live branch list
at18:46:02UTC also contains only `main`. Local branch refs also contain only
`main`. `git log --branches --not --remotes` returns no commits. The connected
GitHub check used GET requests only; its sanitized receipt is
NEW/`remote_verification.json`.

Thus there is no separate ahead-of-remote commit series to push. All pending
source changes require researcher review and commits first. A locally
finalized experiment or `complete.json` does not mean that its data or source
was committed. The **pre-user-commit HEAD** remains the SHA above; any new
commit SHA is unknown until the researcher creates it.

Read-only inspection used `status`, `diff`, `log`, `rev-parse`, `show` and
`ls-files`; local ref/config files were read only to identify branches and
the GitHub repository. Secret values were not requested or packaged.

## The six uncommitted research iterations

Counts below describe distinct pending source files in each group. Shared
navigation and export-maintenance files are listed separately. Scientific
counts are per experiment; **do not sum overlapping sources, reused paths
or repeated Monte Carlo blocks as independent replication**.

| Iteration | New files at entry | Actual evidence and decision | Scientific report |
| --- | ---: | --- | --- |
| B1 event-cost audit,3 December | 6 |29 finalized H2 windows; recorded-cost mechanism does not support a multi-dataset10% RMSE benefit; prospective pilot NO-GO;0 new model seconds/paths | [B1 report](FPA_DECISIVE_B1_SPRINT.md), [French brief](FPA_SUPERVISOR_BRIEF_20261203.md) |
| Temporal propagation,3 December | 8 |320 original-series H1 windows;107/320 selected choices reject three numerical response laws by ED; effects heavily concentrated in rare/extreme candidates;0 new paths | [Temporal report](FPA_TEMPORAL_PROPAGATION_SPRINT.md), [French brief](FPA_TEMPORAL_SUPERVISOR_BRIEF_20261203.md) |
| Numerical information/coarsening,4 December | 18 |43,360 new paths/958 ensembles; prospective common-alternative pilot0/9, expansion stopped; adaptive full-support reference5/5 rejects four laws; coarse precision promising but full-token efficiency unestablished | [Contribution report](FPA_CENTRAL_CONTRIBUTION_SPRINT.md), [French brief](FPA_CONTRIBUTION_SUPERVISOR_BRIEF_20261204.md) |
| Saved-state geometry/topology,4 December | 8 | Eight inspected sources,24 five-candidate clouds,96 labeled alternatives; H0=MST, no usable H1, failed primary prediction improvement;0 new inference | [Saved-state report](FPA_WHITEBOX_TOPOLOGY_SPRINT.md), [French brief](FPA_WHITEBOX_TOPOLOGY_BRIEF_20261204.md) |
| Final layer replay,4 December | 8 | Same eight sources/120 deterministic queries; four decoder blocks plus final normalized states;888 parity checks pass; rare-candidate controls defeat a general improvement claim; decision C | [Layer report](FPA_LAYER_REPLAY_SPRINT.md), [French brief](FPA_LAYER_REPLAY_BRIEF_20261204.md) |
| Paper-framing review,5 December | 2 | Writing recommendation: empirical numerical token dependence and branch-resolution loss; title/abstract/claim matrix/outline prepared; no new scientific computation | [Framing review](FPA_PAPER_FRAMING_REVIEW_20261205.md), [French brief](FPA_PAPER_FRAMING_BRIEF_20261205.md) |

### B1: preserve both the favorable retrospective value and failed mechanism

The audit reads29 complete H2 windows and preserves seven incomplete windows.
It checks16,310 ensembles/438,984 saved H32 paths. The selected E3 first-token
partition has corrected between/total event variance .1381%, with ideal equal-
path RMSE ratio .99931; measured-cost diagnostics are unfavorable. The prior
retrospective E3 RMSE ratio .774557 is retained, not erased by the NO-GO.
Neither a favorable selected realization nor an oracle allocation formula
establishes a reproducible efficient method. Scope is these partitions/events/
costs, not a proof against every FPA strategy.

Evidence root: `result/decisive_b1_20261203/`. Its legacy top-level closure is
**`closure.json` (`complete_NO_GO`)**, with atomically finalized
`offline_v2/complete.json` and `review_v2/complete.json`. There is no top-level
`complete.json` in this older layout; that absence is not a failed experiment.
`model_budget_ledger.json` records0 model seconds. Failed `.pending` outputs
are preserved provenance and excluded from scientific reductions.

### Temporal propagation: consequential conditional effects, limited natural importance

The320 H1 identities supply13,600 ensembles/386,560 existing paths. ED finds
107 selected block-separated rejections, W1 finds102,96 overlap.94/107 ED
choices have q50<.01;101/107 are deliberately extreme candidates and six are
probability-ranked alternatives. The exploratory late15…22 analysis retains24
ED rejections. These are inspected-cohort characterizations, not prospective
prevalence estimates or general common-token behavior. One shared N20
same-token null per prefix is not duplicated into independent controls.

Evidence root: `result/temporal_propagation_20261203/`; root `complete.json`,
`closure.json`, `computation_ledger.json`, finalized `h1_v1/`, `review_v3/`,
`late8/` and later completed diagnostic/figure directories identify actual
outputs. Selected examples, validation failures and near-null branches remain.

### Numerical information: separate branch effects, whole-decision dependence and resolution

The December4 collection has nine new-source pilot cases and fresh paths in
four selected old cases:13 distinct collected identities. Five precision/
full-support contexts are reused from the nine, not ten further independent
sources. The common-alternative pilot's0/9 corrected rejections fails its
continuation gate; it was not expanded to chase significance.

The adaptive full-support extension forces every positive-q50 token in those
five fixed contexts,50 actual tokens each,2×N32/token. All five reject the
four specified numerical response laws within that bounded Holm family.
Raw full dependence is only .26–3.80% of energy dispersion. Same-draw
greedy/likely-alternative/residual retention estimates are .363/.028/.632/
−.072/−.042 for London/Electricity/Weather/Pedestrian/Traffic. Negative finite
estimates are retained as Monte Carlo uncertainty. Different rejection counts
in the common-token and full-support experiments do not isolate coarsening:
their tests, budgets and contrasts differ.

Five contexts/eight fresh repetitions show favorable coarse-information
variance ratios against strong natural comparators at comparable measured
cost. Two descriptive ranges include no gain; a pilot-centered Weather cost
ratio .7997 misses the frozen tolerance. This is a declared **coarse target**.
Neither its precision result nor curves reconstructed from exhaustive draws
demonstrates efficient full-token collection. Historical coarse2.284% is a
lower endpoint, not total first-token importance or a confidence bound.

Evidence root: `result/contribution_sprint_20261204/`; root `complete.json`
binds3,040 files. `full_token_review/`, `precision_review/`,
`coarsening_boundary/`, `partition_resolution/` and `uncertainty_supplement/`
carry distinct finalized estimands/addenda. Model-process time1,562.6678s;
its actual receipts include failed attempts and the adaptive extension.

### White-box results: technical feasibility succeeds; scientific improvement gate fails

The saved-state phase reuses final-layer captures from
`result/methodological_sprint_20261203/whitebox_v1/`. Normalized retrieval has
favorable secondary results, but gains are fragile under stronger numerical
controls and one rare deliberate extreme. H0 finite persistence is MST
geometry; no H1 variation supports a predictor in these small clouds.

The separately authorized layer replay captures all four decoder blocks and
final post-stack normalization at width384. Full-history cached/uncached,
hook-on/off, old-state/logit and exact q50-support checks pass. The largest
absolute parity error .000152588 passes the **combined** atol/rtol3e-5 rule;
it is not below a pure absolute3e-5 threshold. One shared encoder/source is
verified. The15.8094s model process generates zero stochastic trajectories.

No G2 layer meets the frozen10% RMSE gain in3/4 held-out datasets. Favorable
full-pool block0 dataset retrieval disappears after excluding the influential
Electricity T000273/b0/token4095. The72-candidate pool without deliberate
extremes favors simpler numerical controls overall. Decision C means stop
this branch for now; it does not prove a universal geometry-null or causal
quantization mechanism. Consequence labels remain noisy N20 estimates.

Evidence roots: `result/whitebox_topology_20261204/` and
`result/whitebox_layer_replay_20261204/`, each with root `complete.json`.
The replay's `pre_model_freeze.json`, `MODEL_WORK_CLOSED.json`, `capture/`,
`analysis_v1/`, `review_v1/` and `noise_control_review/` preserve the grid,
states, parity, exclusions, null controls, all fits and all comparisons.
Storage-monitor and interruption addenda retain failures without increasing
the researcher-specified300s model/600s offline budgets.

## Current scientific position and pending decision

**Observed:** same-draw coarse/full comparisons expose resolution loss;
coarse measurement has bounded favorable precision evidence; common-token
continuation and geometry gates fail; H0=MST in this construction.
**Suggested:** an empirical measurement/characterization paper about numerical
token dependence and information lost under branch aggregation.
**Hypothesis:** transferable full-token efficiency on new source cohorts.
**Refuted for the specific claims:** the common-token continuation criterion
was met; coarse2.284% equals full first-token importance; matched H0 descriptors
supply information independent of MST. No universal equality is inferred from
non-rejection, and no global FPA impossibility is claimed.

The recommended framing has not been adopted by the researcher. Energy/kernel
decomposition and distributional sensitivity indices are established tools;
novelty must come from the scoped operational question and empirical evidence.
The December5 review records prior art and one inaccessible potentially close
OpenReview source. Publication novelty, full-token efficiency, forecasting/
calibration gains, real-world causation and a general selector remain open.
No additional inference is authorized. Earlier report recommendations are
historical proposals, not automatic run permissions.

## Implementation and review order

The50 new entry files comprise **seven analysis modules, four run scripts,
20 visualization/analysis scripts, seven test files and12 reports/briefs**.
The10 modified tracked files are nine navigation/workflow/test documents and
the handout refresher. The refresher's functional change is only report
priority; no installable package or dependency/lockfile change is introduced.
All scripts keep the existing plain-module `bootstrap.py` architecture.

Review dependency groups in order: B1 and temporal math/tools/tests/reports;
then numerical-information modules, bounded controllers and collectors;
then saved-state topology; then layer capture/probes; finally cumulative
documentation, framing and export priority. Contribution/full-token and layer
scripts import helpers from earlier groups, including the inherited
white-box geometry and fixed-probe helpers. Do not isolate a thin new script
from its required untracked modules or evidence report.

NEW/`FILES_AND_STAGING.md` lists every final path and **explicit selective
commands** for each group. For the10 modified tracked files, use selective
hunk review because they combine several iterations. Proposed review/commit
messages are suggestions for the researcher, not commits created by Codex.
Only the researcher runs staging, commit or push operations. Never default
to `git add -A` or force-add result/data/checkpoint/ZIP outputs.

## Validation and known repository caveats

Historical full-suite progression on the exact research implementation is
346 tests at the already-committed methodological baseline, then358 B1,
374 temporal,392 contribution,403 topology and **408 layer-replay tests**.
The seven new test files add62 checks relative to that baseline. Latest full
suite:408 passed in80.95s on4 December. The5 December framing task ran only
11 export-maintenance tests,4.71s. This handoff changes documentation/report
priority and reruns the relevant maintenance tests; its actual receipt is
NEW/`maintenance_tests.json`. **The408-test suite is not rerun or relabeled
as a new scientific validation in this handoff.** Hash checks verify that
pending scientific implementation/tests and historical reports are preserved.

Offline tests use no downloads or pretrained model inference. Historical
handled Windows publication retries and failed analysis/test attempts remain
in their original logs. `git diff --check` reports one inherited single-space
line at `FPA_DECISIONS.md:329`, also present in entry backups, plus a line-ending
normalization notice. This handoff retains append-only decision provenance;
it does not silently rewrite the old line.

## Local-only ignored evidence and reproducibility

The entry ignored-file inventory contains109,778 files. Decimal byte totals
below describe actual inventory entries and exclude this newly created
handoff directory. They are storage bookkeeping, not scientific sample sizes.

| Ignored bucket | Files | Bytes | Transfer role |
| --- | ---: | ---: | --- |
| `result/` | 82,189 | 2,469,853,493 | Raw runs, completed reductions, partial failures, manifests, backups and figures; preserve separately |
| `data/` | 14 | 867,704,608 | Local source datasets required for reproduction; remain outside Git |
| `.venv/` | 27,333 | 857,294,000 | Local environment; rebuild from the reviewed tracked environment definition when separately authorized |
| `docs/` generated ignored files | 106 | 9,063,796 | Entry handout/ZIP snapshot; regenerated by this task |
| `presentations/` | 12 | 4,311,853 | Local generated presentations; inventoried, not source-packet contents |

The inventory also includes ignored Python caches and the pre-existing manual
workflow ZIP. Metadata records paths/bytes/mtime; their contents are not bulk
copied. Cached weights can live **outside this workspace** in the local
Hugging Face cache and are not covered by the repository inventory. The
pinned revision and model-cache manifests identify required files/hashes;
transfer/availability must be checked on the destination machine.

For scientific reproduction, retain the original
`result/incremental_campaign_20261126T132759Z/` H1/H2 raw checkpoints,
`result/methodological_sprint_20261203/whitebox_v1/` saved states, all six
new result roots above, local source datasets and pinned model availability.
The methodological source/report is already in the base HEAD; its ignored
capture artifacts remain a local prerequisite. Source commits alone do not
move ignored evidence or make a fresh Git clone reproducible. Other old
result roots and archives are inventoried and preserved, not reinterpreted
as current execution instructions.

## Exactly one next bounded recommendation — not executed

A30-minute **researcher review of the global source bundle and selective
staging groups**, zero model work or new scientific analysis. Falsifier for
staging a group: missing dependencies, unexplained hash/status differences,
unsupported scientific wording or private/raw artifacts in the chosen set;
resolve those before committing. Approval gate: the researcher chooses the
files/hunks and performs all Git writes, then shares the resulting SHA for
read-only verification. This handoff authorizes no experiment or inference.
