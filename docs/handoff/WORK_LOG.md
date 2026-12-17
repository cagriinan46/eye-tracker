# Permanent project work log

Timezone default: **Europe/Istanbul (UTC+03:00)**. Participants: Çağrı İnan Çamlı,
Muhammet Fatih Erdemir, Codex, Claude Opus/Claude Code and ChatGPT.

## Append-only policy

Append a dated entry for every meaningful approved task, attempted task,
failure, success, human decision and publication/merge-state correction. An
experiment failure deserves the same evidence as a success. Never silently
convert FAILURE into SUCCESS or pending into merged. Append a correction with
the original entry reference, new evidence, date and explanation. Update the
compact [CURRENT_STATE](CURRENT_STATE.md) dashboard separately.

Record what actually happened, including unsuccessful attempts and unrun checks.
Do not invent measurements or retroactive task diaries. Link detailed RESULTS
and PRs, keep participant raw data out of this log, and distinguish observed
metrics from hypotheses. If commit/PR identity is not known until publication,
append a publication entry afterward. A record may identify the artifact commit
it describes; the commit that adds the record is recoverable from Git history.
On subsequent sessions verify live PR state and append any merge/close correction.

## Entry template for subsequent tasks

```text
Date/time and timezone:
Human owner / approval (who, exact scope, evidence):
AI agent:
Task / approved issue or explicit exception:
Starting branch and full commit SHA:
Goal / out-of-scope boundaries:
Acceptance criteria:
Files changed:
Exact implementation or documentation summary:
Significant technical decisions and evidence:
Commands actually executed / checks not run and why:
Test counts and pass/fail outcomes / actual GitHub CI link and status:
Empirical measurements, units, dataset/protocol provenance (if applicable):
Unsuccessful attempts and error evidence:
Risks, limitations, unresolved decisions:
Artifact commit SHA / pushed branch:
PR number/link / verified status and verification time:
Production behavior changed? What exactly?:
Next proposed task (proposal, not authorization):
```

## 2026-10-08 — verified baseline and documentation handoff in progress

**Human owner:** Çağrı İnan Çamlı; incoming supervisor: Muhammet Fatih Erdemir.
**Agent:** Codex. **Authorization:** explicit documentation-only handoff request;
no issue required for this bounded task. No recovery, feature work, experiment,
participant evaluation or merge authorized.

**Starting state:** branch
`experiment/gaze-representation-holdout-evaluation` at
`b0cb40dbb727eacc0091d5324285200e57dc6490`; clean tracked/untracked working tree,
one worktree, ignored local data present. Inspected branches, worktrees,
uncommitted work, open PRs/issues and merged PRs. Switched to main and pulled;
synchronized main was `d175b4ce37eb11ede33ff75342af9b36ddd83d75`. Created
`docs/claude-project-handoff` from it. No branch deleted; active B2 branch retained.
PR #71 was not modified.

**Goal / acceptance criteria:** a fresh Claude conversation understands the
entire 28-week assistive project, actual implementation and historical evidence,
consumed-holdout failure, local-data transfer, approval boundaries and append-only
task logging. Scope is root CLAUDE plus five handoff documents and a narrow
historical-status correction. No production, evaluator, workflow, freeze or
raw-data changes. Publish a separate documentation PR without merging.

**Verified historical baseline, not reconstructed task entries:**

| Evidence | Verified status / meaning |
| --- | --- |
| [PR69](https://github.com/cagriinan46/eye-tracker/pull/69) | Merged 2026-10-07T12:56:59Z; Stage A raw-geometry instrumentation |
| [PR70](https://github.com/cagriinan46/eye-tracker/pull/70) | Merged 2026-10-07T17:54:37Z by squash; original freeze `c4ad261b63fcce3b3998ce8335f8d81fa2118b32`, merged main d175b4c; complete trees matched by Git diff |
| [PR71](https://github.com/cagriinan46/eye-tracker/pull/71) | OPEN, DRAFT, UNMERGED, latest verified head b0cb40d; Stage B2 incomplete |
| B2 sealed evaluator | `14843fd0e43f4e7f7e661b74498c32414452d84d`, before outcome computation |
| B2 aborted report | `58a8b860a164fd67c2174978004e22221d5a17d3`; aggregate computation returned in memory, then JSON serialization failed on NumPy boolean; lost numerical outcomes |
| Original one-shot attempt | geometry-2 consumed; no R1/R2 PROMISING/FAIL decision exists; no subsequent scientific tuning/retry documented |
| Original local marker | `.venv/stage-b2-one-shot-evaluation.json`, read-only provenance inspection confirmed `status: started`, sealed evaluator/freeze/input identities |
| Historical CI FAILURE | [Run37772361172](https://github.com/cagriinan46/eye-tracker/actions/runs/37772361172): 444 passed / 1 failed; `test_freeze_source_identity_without_participant_files` could not read original Git object in checkout |
| Subsequent CI correction / SUCCESS | Fix `b0cb40dbb727eacc0091d5324285200e57dc6490` fetches/verifies original PR70 head; [run37774315728](https://github.com/cagriinan46/eye-tracker/actions/runs/37774315728) completed successfully, 445 passed. This resolves CI, not B2 serialization or scientific results |

**Documentation summary / files:** `CLAUDE.md`; `docs/handoff/PROJECT_CONTEXT.md`,
`CURRENT_STATE.md`, `WORK_LOG.md`, `DATA_INVENTORY.md`, `STAGE_B2_RECOVERY.md`;
`docs/PROJECT_STATUS.md` dated dashboard pointer/historical clarification only.
Context covers approved phases 0–11, software and mandatory safe chair, macOS /
Windows boundaries, production source modules, historical negative results and
latest freeze/failure. Human governance remains authoritative. No other scope
or architecture decision made.

**Evidence inspected:** governing documentation/ADRs; source/test/workflow file
inventory and production modules; experiment README/RESULTS/preregistration;
PR69/70/71, recent merged history, PR43's separate Fatih report; actual successful
CI run and workflow patch. Baseline GitHub inventory had only PR71 open and no
open non-PR issues. Existing README placeholder noted, not changed.

**Local provenance check:** 57 relevant JSON/CSV/model/provenance assets inventoried
using metadata and opaque SHA-256 hashing; no capture JSON/CSV parsed and no
outcome computed. Both geometry hashes/sizes matched documented identities.
Marker SHA-256 matched
`763a89a38347a7cdea895c6fa6b843aa63d05d441fecd38d45fc67537e467660`, 445 bytes.
Fatih calibration file was absent on this Mac; all Fatih-machine availability
is UNVERIFIED. See DATA_INVENTORY for exact identities and private transfer plan.
No private asset was copied, changed or committed.

**Checks:** Git status/worktrees/branches, synchronized main and whole-tree freeze
comparison completed; GitHub merge/draft/head/CI statuses checked. Documentation
link/scope verification, Ruff/pytest/diff results and publication identities will
be appended after execution, rather than claimed in advance.

**Failures / limitations:** the historic B2 serialization failure and historic
CI failure are preserved above; only CI recovered. Lost outcomes cannot support
scientific success/failure. Current handoff cannot authorize another attempt.
Targeting/vertical transfer, cross-user behavior, delivered interaction features,
telemetry and hardware remain unresolved. Transfer has not occurred.

**Human decision outstanding / next proposed task:** decide whether to retain
inconclusive B2 or authorize a bounded synthetic-tested, audited deterministic
recovery. Claude may propose; Fatih/Çağrı authorize. Wider/denser calibration is
a separately unapproved future idea. No next task started. Artifact commit and
handoff PR publication are pending this entry; append actual identities later.

## 2026-10-08 15:28 +03:00 — handoff validation completed before publication

Same human authorization/agent/task as the baseline entry. The existing root
CLAUDE.md was replaced with the concise navigation/lifecycle entry point; five
handoff documents were created and PROJECT_STATUS narrowly dated/corrected.
AGENTS and governing documents remain unchanged.

Actually executed checks:

- `.venv/bin/ruff check .`: PASS.
- `.venv/bin/ruff format --check .`: PASS, 219 files already formatted.
- `PYTHONPATH=.venv/stage-b1-audit .venv/bin/python -m pytest`: **422 passed,
  0 failed**, 2.24 s. An existing read-only audit hook prevented opening either
  real geometry capture. These are main-derived tests, distinct from PR71's
  successful 445-test CI; no B2 evaluator ran.
- Local Markdown existence check: **166 links, zero missing**; required dashboard
  opening heading and seven-file documentation scope verified.
- `git diff --check`: PASS; protected production/experiment/test/workflow and
  governance paths compared to main with no differences.
- Complete document/change review and independent read-only review: no actionable
  findings. No review access to participant assets.
- Original marker rehashed after checks: still 445 bytes and identical original
  SHA-256. Neither B2 rerun nor any new scientific metric produced.

No task failure or implementation change occurred. Current limitation remains
the unapproved B2 recovery decision and unverified transfer/data availability.
Commit/push/PR publication metadata will be appended after those actions; no
handoff GitHub CI result claimed before a run exists. No next task authorized.

## 2026-10-08 15:30 +03:00 — handoff published; human review pending

Continuation of the same approved documentation task, Çağrı/Codex. Artifact
commit **`203210adc2daa20173845607f84f2928ffe10fcc`** committed all seven intended
documentation files with message `docs: establish Claude handoff and persistent
project history`, then pushed `docs/claude-project-handoff`. Working tree was
clean after push. Opened [PR #72](https://github.com/cagriinan46/eye-tracker/pull/72)
against main; verified OPEN, non-draft, UNMERGED. This publication entry and the
dashboard link are subsequent documentation-only changes; their commit identity
is available in Git history. No merge requested or performed.

The GitHub connector's create-PR request returned 403 (`Resource not accessible
by integration`). The same authorized PR creation succeeded through GitHub's
API using existing repository access; no credentials were printed, stored in
documentation, or changed. This was a publication access failure/recovery,
not a scientific evaluation recovery.

Reverified PR71 remained OPEN/DRAFT/UNMERGED at the unchanged b0cb40d head.
Main/freeze/evaluator/production were not altered; B2 was not rerun. No local
data transfer or new experiment occurred. Local validation results are in the
preceding entry. At 15:30, [handoff CI run37777293463](https://github.com/cagriinan46/eye-tracker/actions/runs/37777293463)
was in progress on the initial artifact 203210a; no success claimed at that time.
The independent PR71 run remains verified successful 445 tests. Inspect GitHub
Actions for the latest handoff head rather than assuming an earlier run covers
a later commit.

Outstanding decision and proposed next task are unchanged: humans decide whether
to authorize audited B2 recovery, or retain incomplete/inconclusive status.
Fatih first reads CLAUDE and its ordered context, verifies code/private assets,
and proposes a bounded task for explicit approval. No new approval was granted.

## 2026-10-08 15:33 +03:00 — publication retry and CI status correction

Same documentation task/authorization. The publication-record commit
`85195e78154e96070cc4664c142102803a8cb43f` initially failed to push because the
Mac could not resolve `github.com`; repeated normal pushes and a read-only
remote-ref query failed for the same reason. No Git history/data was reset.
Verified a current DNS answer and reachable HTTPS with normal TLS validation;
a **command-scoped** `http.curloptResolve` override then pushed the commit
successfully. No persistent Git/DNS/network settings were changed. This is a
publication infrastructure incident, not permission for B2 recovery.

Correction to the 15:30 pending-CI observation: [run37777293463](https://github.com/cagriinan46/eye-tracker/actions/runs/37777293463)
subsequently completed **SUCCESS** on artifact
`203210adc2daa20173845607f84f2928ffe10fcc`. Later publication-log commits trigger
their own runs; consult the latest PR72 head/Actions for their status. Earlier
CI success is never substituted for a later-head check.

Read-only remote refs still matched main d175b4c, original PR70 head c4ad261,
and preserved active B2 branch b0cb40d. PR71 remains open/draft/unmerged; no
scientific computation or production change occurred. This appended incident
record is the only additional file change; diff/link/scope checks remain required
before its commit. Handoff awaits human review, and the next task still awaits
human approval.

## 2026-10-08 15:48 +03:00 — correction: handoff PR #72 merged

Correction to the 15:30 and 15:33 entries, which recorded PR #72 as open and
unmerged. Verified live through GitHub by Claude Code for Fatih:
[PR #72](https://github.com/cagriinan46/eye-tracker/pull/72) **MERGED** at
2026-10-08T12:36:37Z (15:36 +03:00) by Çağrı (`cagriinan46`), head
`618a9f0cc71aa35427ea09d1a5c4a64fe1864ebb`, squash commit on main
`a703de9d7a4a93f1c37c3e7570ae1e7da1ece8eb`. `git diff 618a9f0 a703de9` returned
no difference, so main holds exactly the reviewed handoff content.
[Main push CI run37778099516](https://github.com/cagriinan46/eye-tracker/actions/runs/37778099516)
completed SUCCESS. Branch `docs/claude-project-handoff` still exists locally and
on origin; it was not deleted in this session.

PR #71 rechecked at the same time: OPEN, DRAFT, UNMERGED, head unchanged at
`b0cb40dbb727eacc0091d5324285200e57dc6490`; its CI check remains pass. No open
issues. Old local experiment branches whose remotes are gone were not deleted.

## 2026-10-08 15:48 +03:00 — Fatih's local environment and data identity check

**Human owner / approval:** Muhammet Fatih Erdemir, explicit chat request on
2026-10-08: read the handoff, verify GitHub, create a separate Python 3.12
environment named `.venv-fatih` without touching `.venv`, ignore it locally,
install dependencies, run tests and Ruff, record the work, then propose (not
start) the next task. Explicitly excluded: re-evaluating geometry-1/2 and any
B2 recovery. Treated as a bounded documentation/environment exception; no issue.
**Agent:** Claude Code (Claude Opus 5.5). **Start:** main
`a703de9d7a4a93f1c37c3e7570ae1e7da1ece8eb`, clean; branch
`docs/fatih-local-environment` created from it for this log only.

**Environment:** Fatih's Mac (macOS 26 / Darwin 25.6.0, Apple Silicon). The
existing `.venv` is a transferred copy whose `pyvenv.cfg` points at Çağrı's
`/opt/homebrew` Python, which does not exist on this Mac, so it is not usable as
an interpreter here; it was used only as a configuration reference (`pyvenv.cfg`
read) and kept as the private data store. New `.venv-fatih` was created with
`~/.local/bin/python3.12 -m venv .venv-fatih` (uv-managed CPython 3.12.13,
matching `.venv`'s 3.12.13). It is ignored via `.git/info/exclude` only
(`.venv-fatih/`), so no tracked ignore file changed. Installed: pip 26.2.1;
`pip install -r requirements-dev.txt` → pytest 9.1.1, ruff 0.16.10, numpy 2.5.3;
then `pip install --group vision` from pyproject → mediapipe 0.10.35,
opencv-contrib-python 5.0.0.93 (+ transitive packages). `pip check`: no broken
requirements. Imports of mediapipe/cv2/numpy succeeded. Requirements are not
locked (ADR-004), so other machines may resolve newer unpinned dev packages.

**Checks actually executed in `.venv-fatih`:**

- `.venv-fatih/bin/ruff check .`: PASS ("All checks passed!").
- `.venv-fatih/bin/ruff format --check .`: PASS, 219 files already formatted.
- `.venv-fatih/bin/python -m pytest -q -p no:cacheprovider`: **422 passed,
  0 failed**, once with dev requirements only (CI scope, 2.09 s) and again after
  the vision group (1.53 s). Both runs used a scratch `sitecustomize` audit hook
  (outside the repo) that raises on any file open under this repo's `.venv/`;
  a probe confirmed the hook was active. No test was blocked. The count matches
  the 422 main-derived tests recorded at 15:28; PR #71's 445 includes its
  unmerged B2 tests and was not rerun here.

**Data identity (no parsing):** every one of the 57 DATA_INVENTORY manifest
entries is present under `.venv/` on Fatih's Mac and matches its recorded byte
size and SHA-256 (57 ok / 0 mismatch / 0 missing), including both geometry
captures, the detector model and the original one-shot marker
(`763a89a3…7467660`, 445 bytes). Only `shasum`/`stat` were used; no capture JSON
or CSV was decoded. `.venv/real-calibration-fatih.json` remains **absent** on
this Mac too. A metadata fingerprint (size/mtime/path of all 5,959 files in
`.venv/`) was identical before and after the work: `.venv` was not modified.

**Not done:** no B2 repair/recovery/rerun, no geometry-1/2 evaluation, no camera
run, no production/experiment/test change, no branch deletion, no merge.
Production behavior unchanged. Next task is proposed to Fatih in chat and awaits
explicit approval; this entry is not that approval. Commit/PR metadata will be
appended after publication.

## 2026-10-08 15:55 +03:00 — Fatih environment record published; review pending

Same task/authorization as the 15:48 environment entry. Artifact commit
**`802d9c64e3f22ccf1ff25ca2e5165e7d4cf5a25c`** (`docs: record Fatih local
environment and PR #72 merge`) changed only CURRENT_STATE and WORK_LOG; pushed
`docs/fatih-local-environment` and opened
[PR #73](https://github.com/cagriinan46/eye-tracker/pull/73), verified OPEN,
non-draft, UNMERGED. [CI run37779593684](https://github.com/cagriinan46/eye-tracker/actions/runs/37779593684)
on 802d9c6 completed **SUCCESS**. This publication entry is a later commit with
its own CI run; check the latest PR #73 head. No merge requested or performed by
the agent; Fatih reviews and merges. Next task still awaits Fatih's approval.

## 2026-10-08 16:05 +03:00 — correction: PR #73 merged

Correction to the 15:55 entry (PR #73 OPEN/UNMERGED, review pending). Verified
through GitHub: [PR #73](https://github.com/cagriinan46/eye-tracker/pull/73)
**MERGED** at 2026-10-08T12:55:11Z (15:55 +03:00) by Fatih (`MFatihErdemir`) as
squash commit `b8aee60179a543fa0a3b55f9529a601c7ba7f0af`; `git diff` against the
PR head `3db235d` showed no difference. The agent did not merge it. Branch
`docs/fatih-local-environment` was not deleted in this session.

## 2026-10-08 16:05 +03:00 — Fatih production-path calibration validation, session 1

**Human owner / approval:** Muhammet Fatih Erdemir, explicit chat approval on
2026-10-08 for one session of the existing 9-calibration + 16-validation
protocol with himself as participant; use only `.venv-fatih`; save the result
only to a new, unique Fatih-owned JSON inside `.venv/` without overwriting
anything; do not delete/modify Çağrı's `.venv` contents, models, captures or
the B2 marker; do not rerun or repair B2. This is the new participant capture
authorization required by CLAUDE.md. **Agent:** Claude Code (Claude Opus 5.5).
**Start:** main `b8aee60179a543fa0a3b55f9529a601c7ba7f0af`, clean; log branch
`docs/fatih-real-calibration-validation`. No code changed.

**Pre-checks:** `system_profiler SPCameraDataType` listed one camera, the
built-in "MacBook Pro Kamerası". An OpenCV AVFoundation probe (frames read in
memory, never saved) opened index 0 at 1920×1080; indices 1 and 2 were out of
bounds. So **index 0** is the built-in camera on Fatih's Mac (Çağrı's setup used
1). Model `.venv/models/face_landmarker.task` 3,758,596 bytes, SHA-256
`64184e22…bc9ff`, matching DATA_INVENTORY. Output path confirmed absent first.

**Command (15:59:30–16:00:23 +03:00, exit 0):**
`PYTHONPATH=src .venv-fatih/bin/python -m validation.real_calibration
--camera-index 0 --model .venv/models/face_landmarker.task --output
.venv/real-calibration-fatih-20261008.json`. Output written with exclusive
create: 16,969 bytes, SHA-256
`3552acbcc6ad48ac595fdd53a8aa13aed60d653d74a88ae3b853d894f297365b`; local and
Git-ignored, not committed. A size/mtime fingerprint of all 3,694 other
non-cache `.venv/` files was identical before and after; marker SHA unchanged
(`763a89a3…7467660`). Stderr held only MediaPipe/TFLite init messages; no
`portable_clearcut_uploader` line appeared in this run (not proof of no
telemetry).

**Collection:** seed 42; 9 calibration + 16 held-out presentations; 50.57 s;
1,511 camera reads, 0 failed, 0 no-face observations (≈29.9 reads/s); 901
sampling attempts, 901 usable (34–37 per presentation), 0 unavailable.
`window_image_area` was reported as **1200×700**, which equals the harness's
initial canvas, so fullscreen may not have been applied when it was measured.
Pixel-equivalent errors below are in that 1200×700 image area, not monitor
pixels; normalized coordinates are unaffected. Whether the window looked full
screen is still to be confirmed by Fatih.

**Results (normalized screen units; Fatih only, not pooled):**

| Metric | Calibration fit (9) | Held-out (16) |
| --- | --- | --- |
| x MAE / median / p95 | 0.0332 / 0.0252 / 0.0723 | **0.0481** / 0.0371 / 0.1132 |
| y MAE / median / p95 | 0.1748 / 0.1566 / 0.3057 | **0.2487** / 0.2386 / 0.5234 |
| 2D error mean / median | 0.1818 / 0.1586 | 0.2591 / 0.2425 |
| Signed bias x / y | ≈0 / ≈0 (OLS) | −0.0364 / **+0.2477** |
| Ordering x / y | 27/27 / **19/27** | **21/21** / **7/21** |
| Pixel-equivalent mean (1200×700 area) | 134.1 | 191.5 |

**Interpretation (descriptive, one session):** the production pipeline works end
to end on Fatih's Mac (camera, model, 100% availability). Horizontal mapping is
good and comparable to Çağrı's PR #43 run (x MAE 0.0519, 21/21). Vertical
mapping carries **no usable information on held-out targets**: mean predicted y
was ≈0.76 for the 0.35 targets, ≈0.79 for 0.50 and ≈0.70 for 0.65 (ordering
7/21), and all predictions shifted
downward by ≈+0.25. The vertical failure is already in the calibration fit:
predicted-y row means were ≈0.35 / 0.58 / 0.57 for the 0.2 / 0.5 / 0.8 rows, so
the middle and bottom rows were not separated, and within rows y varied with
column (top row 0.25 → 0.29 → 0.51). This repeats Fatih's 2026-09-25 PR #43
finding (y ordering 4/21) in a different form: the earlier output was flat near
0.50–0.52, this one is spread out but biased and unordered. Possible
contributors (lid occlusion when looking down, head pose, feature shift between
calibration and validation, glasses) are **hypotheses only**; the report holds
no feature values, so feature gain/drift cannot be separated from this file
without new analysis.

**Not done:** no B2 action, no geometry-1/2 access, no Çağrı-data comparison
beyond published numbers, no tuning, no code change, no second session.
Production behavior unchanged. Next options are proposed to Fatih in chat and
await approval.

## 2026-10-08 16:10 +03:00 — validation record published; review pending

Same task/approval as the 16:05 validation entry. Artifact commit
**`51cbe9503ab36bb82bcb1d8f243a75106953c526`** changed only CURRENT_STATE and
WORK_LOG; pushed `docs/fatih-real-calibration-validation` and opened
[PR #74](https://github.com/cagriinan46/eye-tracker/pull/74), verified OPEN,
non-draft, UNMERGED. [CI run37781221911](https://github.com/cagriinan46/eye-tracker/actions/runs/37781221911)
on 51cbe95 completed **SUCCESS**. This entry is a later commit with its own CI
run. No merge by the agent; Fatih reviews and merges. Open question for Fatih:
did the target window actually cover the full screen (reported 1200×700)?

## 2026-10-08 16:30 +03:00 — correction: PR #74 merged; human priority decision

Correction to the 16:10 entry (PR #74 OPEN/UNMERGED): verified through GitHub,
[PR #74](https://github.com/cagriinan46/eye-tracker/pull/74) **MERGED** at
2026-10-08T13:06:32Z (16:06 +03:00) by Fatih (`MFatihErdemir`) as squash commit
`ea5bd9ee908062148ce7be534847dd7f82d51c03`; no tree difference from its head.
Fatih has not yet answered whether the 16:00 validation window looked full screen.

**Human decision (Fatih, chat, 2026-10-08):** the main goal is eye control, so
the vertical axis is completed **before** Phase 2 or other subsystems. Fatih
accepted Claude's proposed measurable exit criteria and timebox ("dediklerini
yapalım"): held-out y MAE ≤ 0.08, y ordering ≥ 19/21 and |y bias| ≤ 0.05 for
both developers in at least two sessions each, coarse 3×3 targeting ≥ 80%,
timeboxed to 1–2 weeks followed by a team review. This is within Phase 1 of the
roadmap, not a scope change; Çağrı may revise it on return. B2 recovery remains
a joint decision for when Çağrı returns.

## 2026-10-08 16:30 +03:00 — Issue #75 vertical diagnosis preregistered

**Approval:** Fatih approved task V1 in chat ("dediklerini yapalım dikey eksen
için iyi olacaksa"): diagnose Fatih's vertical failure as signal inadequacy vs
drift before any fix; two new Fatih sessions with new unique outputs in `.venv/`.
**Agent:** Claude Code (Claude Opus 5.5). **Issue:**
[#75](https://github.com/cagriinan46/eye-tracker/issues/75). **Start:** main
`ea5bd9ee908062148ce7be534847dd7f82d51c03`, branch
`experiment/75-vertical-signal-drift-diagnosis`.

**Scope change during planning:** the approved plan proposed adding feature
logging to `validation/real_calibration.py`. Inspection found the merged Issue
#44 collector `experiments.vertical_collapse_diagnostics.run` already records
per-frame binocular/left/right features, eye opening, head-center proxy and
mapping coefficients under the same protocol, and its README anticipated a
Fatih run. It is reused unchanged, so **no harness or production code changes**.
The 1200×700 window-measurement question is therefore not fixed here; it affects
pixel-equivalent metrics only.

**Preregistration (committed and pushed before any session):**
[README](../../experiments/vertical_signal_drift_diagnosis/README.md) and
`experiments/vertical_signal_drift_diagnosis/analysis.py` freeze the rule:
SIGNAL if calibration R² < 0.80 or same-column ordering < 8/9; else INSTABILITY
if held-out feature ordering < 17/21; else DRIFT if |shift_y| > 0.10; else
NOT_REPRODUCED; overall only if A and B agree, otherwise MIXED. Thresholds were
chosen after seeing the 16:00 prediction-level summary but before any Fatih
feature data. 13 synthetic tests cover each category, sign handling, missing
samples, combination and CLI. Session results will be appended after collection.

## 2026-10-08 16:45 +03:00 — Issue #75: full-screen target defect found and fixed before sessions

Time note for the preceding two entries: they were headed 16:30, but their
commit `6b43f0f` was actually made and pushed at about **16:19 +03:00**.

**Finding:** Fatih reported that the 16:00 validation targets appeared in the
middle of the screen, not full screen. A probe (no camera) showed OpenCV on this
Mac sets the window full screen (property 1.0) but displays the 1200×700 canvas
centered at its own size; `getWindowImageRect` stayed 1200×700. Finder reports a
1512×982-point desktop (3024×1964 Retina). Targets therefore spanned about 43%
of the screen height instead of 60%. A 1512×982 canvas measured exactly
1512×982 and Fatih visually confirmed the red test border was at the screen
edges. **Every historical report found in the repository (Experiment 006,
drift, collapse, sensitivity, position, fixed-center) records 1200×700**, so
earlier vertical studies may also have used a reduced on-screen span; whether
Çağrı's display showed the same effect is unverified and should be checked
with him. This is a protocol observation, not a re-analysis of old data.

**Fix (approved by Fatih: "evet tam ekrandı, düzeltmeyi uygula"):** shared
`open_target_window` and `parse_screen_size` in `validation/real_calibration.py`;
opt-in `--screen-size WIDTHxHEIGHT` on the validation harness and on the Issue
#44 collector. With it, the canvas is drawn at display size after a 1.5 s
full-screen settle, and the run fails if the measured area differs. Without it,
behavior is byte-for-byte the historical sequence. Reports add
`requested_screen_size`. Validation README documents the option. A real-display
smoke call returned (1512, 982). The Issue #75 README records this as a protocol
amendment made before any data; rule and thresholds unchanged.

**Checks:** `.venv-fatih/bin/ruff check .` PASS; `ruff format --check .` PASS
(223 files); `pytest` **440 passed** (5 new window/CLI tests + 13 analysis tests
over the 422 main baseline); `git diff --check` PASS.

## 2026-10-08 16:30 +03:00 — Issue #75 sessions completed: Fatih vertical failure is SIGNAL

Time note: the previous entry was headed 16:45, but its commit `893f1b9` was
made and pushed at **16:25 +03:00**. Header times from here on come from the
system clock at writing time.

Same approval/task as the Issue #75 entries. Both sessions ran with
`--screen-size 1512x982`, camera index 0, `.venv-fatih` only:

- Session A 16:26:14–16:27:08, exit 0; 1,502 reads, 0 failed, 0 no-face,
  891/891 usable; `.venv/vertical-collapse-fatih-A.json` 781,140 B, SHA-256
  `690e03fbb9bef4f03d636a659cddb60473c1a5f1e988a35f7e1fbbd89303ab10`.
- Fatih stood up and reseated (results were not shown to him in between).
- Session B 16:27:54–16:28:48, exit 0; 1,508 reads, 0 failed, 0 no-face,
  893/893 usable; `.venv/vertical-collapse-fatih-B.json` 783,794 B, SHA-256
  `97c4b870be240778e1a83ab35aa08889dcbe1aa51f9744ce0b996b15e3873eda`.
- Both reports record a measured 1512×982 target image area. Outputs are
  Git-ignored and not committed. All 3,695 pre-existing non-cache `.venv/`
  files unchanged by size/mtime; B2 marker SHA unchanged.

**Preregistered result** (`python -m experiments.vertical_signal_drift_diagnosis.analysis`):
**A = SIGNAL, B = SIGNAL, overall SIGNAL.** Production vertical feature:
calibration R² 0.238 / 0.205, column ordering 7/9 / 6/9, fitted direction
reversed between sessions (β −0.00875 / +0.00427), held-out feature ordering
6/21 / 14/21. Held-out predictions: y MAE 0.213 / 0.203, y ordering 6/21 / 14/21,
y bias +0.185 / −0.131; x MAE 0.066 / 0.058 with 21/21. Full-screen targets did
not rescue the production vertical estimate.

**Descriptive:** binocular eye opening vs target y had calibration R² 0.970 /
0.901 with 9/9 column ordering in both sessions (slope −0.089 / −0.070).
**Exploratory, not preregistered:** eye opening ordered held-out targets 18/21
and 21/21, but a calibration-only inverse line gave y MAE 0.209 / 0.146 with
bias −0.194 / −0.108 (eyes more open during validation). Full tables and limits:
[RESULTS](../../experiments/vertical_signal_drift_diagnosis/RESULTS.md).

**Interpretation:** for Fatih the current iris-vs-corner vertical feature lacks
usable vertical signal; recentering/filtering it is unlikely to help. Eye
opening is a promising but shifting candidate. One participant, one day. No
production change; no B2 action; no Çağrı data. Next options are proposed to
Fatih and await approval.

## 2026-10-08 16:31 +03:00 — Issue #75 published; review pending

Artifact commit **`afc7f7c262d5920388f0d154777c81bd532f3bb8`** on
`experiment/75-vertical-signal-drift-diagnosis` (after `6b43f0f` preregistration
and `893f1b9` full-screen fix). Opened [PR #76](https://github.com/cagriinan46/eye-tracker/pull/76)
(Closes #75), verified OPEN, non-draft, UNMERGED. [CI run37784938372](https://github.com/cagriinan46/eye-tracker/actions/runs/37784938372)
on afc7f7c completed **SUCCESS**. This entry is a later commit with its own CI
run. No merge by the agent; Fatih reviews and merges. Next task awaits approval.

## 2026-10-08 21:51 +03:00 — correction: PR #76 merged; Issue #77 V2 preregistered

**Correction** to the PR #76 publication entry (OPEN/UNMERGED): verified through
GitHub, [PR #76](https://github.com/cagriinan46/eye-tracker/pull/76) **MERGED** at
2026-10-08T14:13:09Z (17:13 +03:00) by Fatih (`MFatihErdemir`) as squash commit
`9b97e9d44ca675c408e38049f080af9af0009728`; no tree difference from its head;
Issue #75 CLOSED.

**Approval:** after Claude outlined options for better vertical results, Fatih
approved V2 in chat ("onaylıyorum, V2'yi başlat"): compare vertical signals in
one protocol, experiment-only capture of blendshapes and head pose, full-screen
5×5 calibration with repeated checkpoints, preregistered candidates and rule,
two Fatih sessions. **Agent:** Claude Code (Claude Opus 5.5). **Issue:**
[#77](https://github.com/cagriinan46/eye-tracker/issues/77). **Start:** main
`9b97e9d`, branch `experiment/77-vertical-signal-comparison`.

**Implementation (experiment-only):** `experiments/vertical_signal_comparison/`
with `protocol.py` (50 presentations: 3 checkpoint blocks, shuffled 5×5
calibration at 0.1–0.9, shuffled 4×4 validation at 0.2–0.8, seed 77),
`capture.py` (`SignalExtractor` subclass of the production adapter requesting
blendshapes and the transformation matrix; production adapter unchanged),
`run.py` (requires `--screen-size`, refuses overwrite, serializes with
`allow_nan=False` before opening the output file), `analysis.py` and README
preregistration. Candidates R0, OPEN, OPEN_Q, BLEND, COMBO; pass per session =
y MAE ≤ 0.08, ordering ≥ 19/21 of 96 pairs, |bias| ≤ 0.05; winner must pass
both sessions. Blink frames (eyeBlink > 0.5) excluded from all candidates.

**Pre-data hardware smoke (no data saved):** a first 60-frame probe right after
opening the camera gave 0/60 usable frames (camera warm-up); after discarding
30 warm-up reads, both the production adapter and `SignalExtractor` gave 60/60
usable, and a 90-frame check found every blendshape/pose field in 90/90 frames.
Median detector call 6.81 ms extended vs 6.70 ms production.

**Checks:** `ruff check .` PASS; `ruff format --check .` PASS (230 files);
`pytest` **454 passed** (14 new). One intermediate test failure (R0 vs
production fitter compared slopes near zero with a relative tolerance) was a
fixture problem and fixed by giving the synthetic feature a real y slope.
Sessions follow after this commit is pushed.

## 2026-10-08 21:59 +03:00 — Issue #77 sessions: no winner; eye-opening finding corrected

Small correction to the previous entry: `ruff format --check .` reported 231
files at the preregistration commit `e4cd8dc` (230 was the count before the
README was added). Preregistration pushed at 21:51 +03:00.

**Sessions** (`--screen-size 1512x982`, camera 0, `.venv-fatih`):
A 21:53:15–21:55:00, B 21:56:01–21:57:46 after reseating; both exit 0, 50
presentations, 0 failed reads, 0 no-face; usable 1,790 / 1,781, common frames
after blink exclusion 1,786 / 1,781. Files `.venv/vertical-signals-fatih-A.json`
(2,162,026 B, SHA-256 `e3b0127d2f8e920d3ec48c756e5d09139e05b5018bb2d5b10326d8b0f3ace25a`)
and `-B.json` (2,150,241 B, `06b550bcc746ef472ef03ca7b331b3a642bf11daab9d4757055f91aa81a03bfd`),
Git-ignored. All 3,697 pre-existing non-cache `.venv/` files unchanged; B2 marker
unchanged. Detector median 5.63 / 5.73 ms.

**Telemetry observation:** both runs' stderr contained MediaPipe
`portable_clearcut_uploader` "Failed to send to clearcut: FAILED_PRECONDITION"
lines (2 lines each). Earlier runs today with production options showed none.
The open telemetry question in PROJECT_CONTEXT remains unresolved; this is a
recorded observation, not an investigation.

**Preregistered result: no winner.** Mean y MAE ranking COMBO 0.100, R0 0.138,
OPEN_Q 0.150, OPEN 0.150, BLEND 0.255; none passed both sessions. COMBO: A y MAE
0.092, ordering 95/96, bias +0.031 (failed MAE only); B 0.109, 83/96, −0.007.
R0 calibration R² 0.707 / 0.771 (vs 0.24 / 0.21 in #75). x MAE 0.046 / 0.062,
96/96. Checkpoint repeats varied widely (mean |block3−block1| R0 0.105 / 0.163,
OPEN ≈0.5). Exploratory single-checkpoint recentering made R0/COMBO worse.

**Correction of an earlier interpretation (mine):** the 16:30 #75 entry and
RESULTS called eye opening "promising". #75 calibration was row-major, so time
trend and row were confounded; with shuffled calibration, eye opening drifted
≈0.5 screen-y and was not better than R0. A dated correction note was appended
to the #75 RESULTS without altering its original text.
Full tables: [RESULTS](../../experiments/vertical_signal_comparison/RESULTS.md).
No production change, no B2 action. Next options await Fatih's approval.

## 2026-10-08 22:00 +03:00 — Issue #77 published; review pending

Artifact commit **`9f78bc004cd382cd31e8d5cccdf9382648818439`** on
`experiment/77-vertical-signal-comparison` (after preregistration `e4cd8dc`).
Opened [PR #78](https://github.com/cagriinan46/eye-tracker/pull/78) (Closes #77),
verified OPEN, non-draft, UNMERGED. [CI run37828546276](https://github.com/cagriinan46/eye-tracker/actions/runs/37828546276)
on 9f78bc0 completed **SUCCESS**. Branch diff: 11 files, no `src/` change. This
entry is a later commit with its own CI run. No merge by the agent; Fatih
reviews and merges. Next task awaits approval.

## 2026-10-08 22:12 +03:00 — correction: PR #78 merged; Issue #79 appearance-model options

**Correction** to the PR #78 publication entry (OPEN/UNMERGED): verified,
[PR #78](https://github.com/cagriinan46/eye-tracker/pull/78) **MERGED** at
2026-10-08T19:08:12Z (22:08 +03:00) by Fatih as `5449f91921a734ca77b241d7a8fae2865dec422f`;
Issue #77 CLOSED.

**Approval:** Fatih chose option A in chat ("A ya başlayalım o zaman"): a decision
document on appearance-based gaze models, no code. **Agent:** Claude Code
(Claude Opus 5.5). **Issue:** [#79](https://github.com/cagriinan46/eye-tracker/issues/79).
**Start:** main `5449f91`, branch `docs/79-appearance-gaze-options`.

**Work:** web research (search results, the L2CS-Net arXiv abstract, the
ETH-XGaze, L2CS-Net, FAZE and UniGaze GitHub pages) and a new
[docs/research/appearance-gaze-options.md](../research/appearance-gaze-options.md).
Nothing downloaded or installed. Unsuccessful: the Noldus white paper PDF could
not be read on this Mac (no pdftotext/pdftoppm), so its figures are marked as
search-summary, vendor-reported values. The FAZE and UniGaze code license files
were not read.

**Findings:** Fatih's display is about 30.2 × 19.6 cm; the 0.08 y MAE criterion is
1.57 cm (≈1.6° at an assumed, unmeasured 55 cm). COMBO's 0.092 / 0.109 is
1.8 / 2.1 cm. Calibrated webcam systems in the literature report about 2 cm or
2°, and appearance models report 3–4° on benchmarks, so a large vertical gain
from an appearance model is not supported by published numbers. All candidate
weights are non-commercial or trained on non-commercial datasets.

**Human decisions requested:** licensing of non-commercial weights for the
prototype; a bounded L2CS-Net/ONNX spike with stop rule (option 1); designing
for coarse vertical (option 2); revisiting the 0.08 exit criterion (option 3);
running the Issue #77 protocol with Çağrı (option 4). No production change.

## 2026-10-08 22:13 +03:00 — Issue #79 published; review pending

Artifact commit **`9ad27cafb29167249d945ecdfb1c1af3c92e2ea4`** on
`docs/79-appearance-gaze-options`. Opened [PR #80](https://github.com/cagriinan46/eye-tracker/pull/80)
(Closes #79), verified OPEN, non-draft, UNMERGED. [CI run37830213613](https://github.com/cagriinan46/eye-tracker/actions/runs/37830213613)
on 9ad27ca completed **SUCCESS**. This entry is a later commit with its own CI
run. No merge by the agent; Fatih reviews and merges. The listed human
decisions are pending; no follow-up task started.

## 2026-10-08 22:42 +03:00 — correction: PR #80 merged; Issue #81 coarse zone targeting preregistered

**Correction** to the PR #80 publication entry (OPEN/UNMERGED): verified,
[PR #80](https://github.com/cagriinan46/eye-tracker/pull/80) **MERGED** at
2026-10-08T19:18:07Z (22:18 +03:00) by Fatih as `9e55af69691d3dc1463aec34bfa5aba83fff4029`.

**Approval:** Fatih chose option 3 of the Issue #79 list in chat ("3 numarayı bir
deneyelim ama eski haline de dönebilelim"): try coarse-vertical interaction design,
reversibly. **Rollback point: main `9e55af69691d3dc1463aec34bfa5aba83fff4029`.**
All work is experiment-only (`experiments/coarse_vertical_targeting/` and its
tests); `src/` is untouched; revert by not merging or `git revert` of the squash.
**Agent:** Claude Code (Claude Opus 5.5). **Issue:**
[#81](https://github.com/cagriinan46/eye-tracker/issues/81). **Branch:**
`experiment/81-coarse-vertical-targeting`.

**Design (preregistered in the README before data):** shuffled 5×5 calibration,
live COMBO y and production-style x mapping, screen-filling 3×3 (each cell ×2) and
4×4 (each ×1) grids, 34 trials, mirrored-cell cue 0.75 s, 7-frame/0.5 s median
smoothing, 1.0 s dwell on any cell selects it (wrong cells count as wrong
selections), 5.0 s timeout, shaded current-cell feedback. Pass per layout and
session: success ≥ 80% and wrong ≤ 10%; a layout passes only if A and B pass.
Session A 3×3 first, B 4×4 first.

**Checks:** 12 new tests (schedule, mapping, blink exclusion, smoother, clamping,
dwell, pass rule, schedule validation, CLI). One fixture initially made the
COMBO design rank-deficient (features were linear combinations of each other);
fixed in the fixture, not the code. `draw_grid` rendered offscreen with real
OpenCV for both layouts and all states. Full-suite results are in the commit
check below. Sessions follow after push.

## 2026-10-08 22:53 +03:00 — Issue #81 sessions: coarse zone targeting FAILED

Preregistration `e3d5237` pushed at 22:42 +03:00; full suite at that commit:
`ruff check` PASS, `ruff format --check` PASS (240 files), `pytest` **466 passed**.

**Sessions** (`--screen-size 1512x982`, camera 0, `.venv-fatih`): A 22:43:35–22:47:00,
B 22:47:54–22:51:42 after reseating; both exit 0, 25/25 calibration, 34/34
trials; reads 5,478 / 6,170, 0 failed, no-face 0 / 15. Files
`.venv/coarse-vertical-fatih-A.json` (1,054,424 B, SHA-256
`f5a4647aee03062b42c2ed51f10923c01e865f1468cb7a14cca1ae6e13024b62`) and `-B.json`
(1,271,168 B, `0c8b410270c1cba71fd524aa54a1c497d4945979b196015881de1306cccd8bc1`),
Git-ignored. All 3,699 pre-existing non-cache `.venv/` files unchanged; B2 marker
unchanged. Six MediaPipe clearcut "Failed to send" lines per run.

**Preregistered result: both layouts FAIL.** 3×3 success 22% / 44%, wrong 61% /
22%; 4×4 success 6% / 19%, wrong 75% / 31% (A / B). The 3×3 ≥ 80% exit criterion
is not met. Wrong selections were mostly one row above the target.

**Exploratory:** live estimates were biased on both axes (median y −0.19 / −0.16,
x +0.24 / +0.10), unlike Issue #77's open-loop x MAE ≈0.05; x bias grew within
trials. An open-loop constant-offset simulation from the first six trials did
not help. Possible causes (posture change, grid brightness affecting eye
opening, feedback capture) cannot be separated: frames did not log head or
eye-opening values. Details: [results record](../research/coarse-zone-targeting-results.md).

**Rollback:** no production change; rollback point main `9e55af6` unchanged.
Whether to keep this experiment and its negative result on main (recommended,
as evidence) or close the PR unmerged is Fatih's choice. Next options await
approval.

## 2026-10-08 22:54 +03:00 — Issue #81 published; review pending

Artifact commit **`d827637822c9a5655cdc2c4f55c2b4527b591770`** on
`experiment/81-coarse-vertical-targeting`. Opened [PR #82](https://github.com/cagriinan46/eye-tracker/pull/82)
(Closes #81), verified OPEN, non-draft, UNMERGED. [CI run37835375529](https://github.com/cagriinan46/eye-tracker/actions/runs/37835375529)
on d827637 completed **SUCCESS**. Branch diff 10 files, no `src/` change. This
entry is a later commit with its own CI run. No merge by the agent; Fatih decides
whether to merge (keep the negative result) or close (exact rollback to 9e55af6).

## 2026-10-08 23:05 +03:00 — Issue #81: code not merged by decision; results-only record; mirror observation

The four preceding Issue #81 entries were written on the experiment branch and
are carried to main unchanged except that the RESULTS link now points to the
results-only record below.

**Human decision (Fatih, chat):** "işe yaramadıgı için kodun degişmesine bence
gerek yok": because the experiment did not work, its code is **not merged**.
Only results and logs go to main. Claude closes
[PR #82](https://github.com/cagriinan46/eye-tracker/pull/82) unmerged and keeps
branch `experiment/81-coarse-vertical-targeting` (tip `62dc8f9`) as a
reference. Main stays at rollback point `9e55af6` plus this documentation.
Clarification given to Fatih: the branch and PR had already been pushed to
GitHub before this decision. Raw session data (`.venv/coarse-vertical-fatih-*.json`)
are Git-ignored and were never uploaded; GitHub holds only summary numbers.

**Participant observation (Fatih):** during the test, moving the eyes right
moved the feedback left and vice versa, "as if a mirror mode were on". Checked
against data: no code mirror. The live x mapping slope (−11.1 / −8.0) has the
same sign as Issue #77 (96/96 horizontal ordering), the camera image is never
flipped, and median estimated x increased with target column except in A's 4×4
block (rightmost column 0.47). Hypothesis, unproven: the features are
eye-in-head; turning the head toward the target or the shaded feedback while
fixating moves the eyes the opposite way inside the head, so the estimate moves
opposite to the head turn. Head pose was not logged during trials (design
gap). New record:
[coarse-zone-targeting-results.md](../research/coarse-zone-targeting-results.md).
No production change. Next direction awaits Fatih/Çağrı.

## 2026-10-08 23:06 +03:00 — Issue #81 results-only record published; PR #82 closed

Artifact commit **`e726a79d8576d987403f77b96f4d1884aa453afa`** on
`docs/81-coarse-targeting-results` (3 documentation files). Opened
[PR #83](https://github.com/cagriinan46/eye-tracker/pull/83) (Closes #81), verified
OPEN, non-draft, UNMERGED; [CI run37836876885](https://github.com/cagriinan46/eye-tracker/actions/runs/37836876885)
on e726a79 completed **SUCCESS**. [PR #82](https://github.com/cagriinan46/eye-tracker/pull/82)
**CLOSED unmerged** with an explanatory comment, per Fatih's decision; its branch
was not deleted. This entry is a later commit with its own CI run. No merge by
the agent; Fatih reviews and merges PR #83.

## 2026-10-08 23:37 +03:00 — correction: PR #83 merged; Issue #84 head-assisted pointing preregistered

**Correction** to the PR #83 publication entry (OPEN/UNMERGED): verified,
[PR #83](https://github.com/cagriinan46/eye-tracker/pull/83) **MERGED** at
2026-10-08T20:11:33Z (23:11 +03:00) by Fatih as `2f73004fe5a1aab71da32049d13cf08eb24c4d29`;
Issue #81 CLOSED.

**Approval:** Fatih in chat: "dikey ekseni baş hareketine baglı yapsak o nasıl olur
bunu da bir deneme gibi yapalım". Claude stated upfront that pushing the branch
puts the code on GitHub but not on main, and that failed code will not be
merged (Fatih's preference). **Rollback point: main `2f73004`.** **Agent:** Claude
Code (Claude Opus 5.5). **Issue:** [#84](https://github.com/cagriinan46/eye-tracker/issues/84).
**Branch:** `experiment/84-head-vertical-targeting`.

**Design (preregistered in the experiment README):** 15-presentation calibration
in blocks eye_x (head still), head_y and head_x ("point your nose"); 1-D OLS
lines; conditions HYBRID (eye horizontal + head pitch) and HEAD (head yaw + head
pitch); Issue #81 zone mechanics (3×3 then 4×4 per condition, 50 trials, 1.0 s
dwell on any cell, 5.0 s timeout, 7-frame/0.5 s median). Per-frame head pose, eye
features, opening and blink are now logged. Pass per condition × layout: success
≥ 80% and wrong ≤ 10% in both sessions.

**Checks so far:** 9 new tests pass; drawings rendered offscreen with real
OpenCV. Full-suite results follow in the commit check. Sessions after push.

## 2026-10-08 23:49 +03:00 — Issue #84 sessions: head pointing PASSES; hybrid fails

Preregistration `06bfbc2` pushed at 23:37 +03:00; full suite at that commit:
`ruff check` PASS, `ruff format --check` PASS (241 files), `pytest` **463 passed**.

**Sessions** (`--screen-size 1512x982`, camera 0, `.venv-fatih`): A 23:39:24–23:43:28,
B 23:44:46–23:48:40 after reseating; both exit 0, 50/50 trials; reads 6,369 / 6,087,
0 failed, no-face 18 / 114. Files `.venv/head-vertical-fatih-A.json` (3,509,097 B,
SHA-256 `b155e116942eb2adc3ecb8110241cbf6738bb8c40aa6a3916b998cea513d3aba`) and
`-B.json` (3,280,546 B, `ed54e2e36f3e6b0bb4aad879a1721934a89d20822063a7a26a25f90d7cd2529e`),
Git-ignored. All 3,701 pre-existing non-cache `.venv/` files unchanged; B2 marker
unchanged. MediaPipe clearcut "Failed to send" lines: 8 / 6.

**Preregistered result:** **HEAD passes both layouts in both sessions** (3×3 100% /
100%, 4×4 100% / 94%, one wrong selection, no timeouts; median success time
≈2.0–2.5 s including 1.0 s dwell). **HYBRID fails** (3×3 56% / 67%, 4×4 56% / 50%);
its errors were mostly wrong columns, i.e. eye-based horizontal failed while head
pitch carried the vertical. The accepted "coarse 3×3 ≥ 80%" criterion is met by
head pointing, not by eye gaze.

**Exploratory:** calibration head pitch spanned about 40–53° top to bottom (vs
≈20° physically expected at an assumed 55 cm; cause unmeasured); yaw about 30–40°.
During the "head still" eye block, yaw still drifted ≈4°, consistent with the
Issue #81 mirror/head-rotation hypothesis. Within-target head-angle SD was
0.6–1.2°. [RESULTS](../../experiments/head_vertical_targeting/RESULTS.md).

**Human decisions:** (1) whether head pointing becomes the primary pointer (scope
and architecture; Fatih and Çağrı); (2) merge this working experiment code or
keep results only (Fatih's rule). Comfort/fatigue not measured; Fatih asked to
report comfort. No production change.

## 2026-10-08 23:50 +03:00 — Issue #84 published; review pending

Artifact commit **`84e2a3ac06a640665e69f266a072452013891027`** on
`experiment/84-head-vertical-targeting`. Opened [PR #85](https://github.com/cagriinan46/eye-tracker/pull/85)
(Closes #84), verified OPEN, non-draft, UNMERGED; [CI run37842402970](https://github.com/cagriinan46/eye-tracker/actions/runs/37842402970)
on 84e2a3a completed **SUCCESS**. No `src/` change. This entry is a later commit
with its own CI run. No merge by the agent; Fatih decides between merging the
working experiment code and a results-only record.

## 2026-10-09 15:38 +03:00 — correction: PR #85 merged; Issue #86 iPhone ARKit signal checks recorded

**Correction** to the PR #85 publication entry (OPEN/UNMERGED): verified,
[PR #85](https://github.com/cagriinan46/eye-tracker/pull/85) **MERGED** at
2026-10-08T21:00:03Z (2026-10-09 00:00 +03:00) as `fe7d4a7aec0d8b7913a0e84140cb12ce678cacc8`;
Issue #84 CLOSED. Merged by Fatih's decision (working experiment code kept).

**Request (Fatih, chat):** try iPhone TrueDepth/ARKit derived numbers (no
images) as an alternative vertical gaze source; Stage 1 discovery, Stage 2
signal validation, Stage 3 `GazeSource` design only if Stage 2 is positive;
`.venv-fatih` only; no own iOS app. **Agent:** Claude Code (Claude Opus 5.5).
**Start:** main `fe7d4a7`, clean.

**Stage 1 (discovery):** web research and the open-source PyLiveLinkFace
decoder established the Live Link Face UDP 11111 format; iFacialMocap's
protocol page was read. Neither app provides `lookAtPoint` or 4×4 eye
transforms. A stdlib listener in the Claude session scratch directory (not in
the repository) was tested with synthetic packets, then with Fatih's iPhone over
his personal hotspot. Nothing was written under `.venv/`; no images or video.

**Sanity checks (Fatih in chat approved each attempt):** five runs between
14:57 and 15:31 +03:00. Run 1 free looking (Fatih had not performed the
direction looks); runs 2–3 silent on-screen dots with the phone in portrait,
**invalid vertically** because the phone covered the lower screen (Fatih's
report); run 4 **no data** because the Mac had joined another network
(172.20.34.163) and packets went to the old address; run 5 landscape, all dots
visible, 4,993 face packets, valid. Claude's early readings from runs 1–2
("lookUp barely responds", "no vertical separation") were premature and were
retracted in chat.

**Result (run 5, exploratory, not preregistered):** eye pitch separated
**down** from center in both cycles (+0.024 / +0.033 rad) but **up** only in
cycle 2; `eyeLookUp` stayed 0 throughout; top–bottom range 1.6°–4.3° vs ≈20°
physical; horizontal left/right ordering correct, ≈7° vs ≈30°. Conclusion: **no
meaningfully better vertical signal than the webcam**; Stages 2 and 3 not
started. Details, packet layout, limitations and five alternatives:
[iphone-arkit-signal-check.md](../research/iphone-arkit-signal-check.md).

**Approval for this record:** Fatih in chat, "a yı yapalım" (results-only
documentation). [Issue #86](https://github.com/cagriinan46/eye-tracker/issues/86),
branch `docs/86-iphone-arkit-signal-check`. Unresolved: source of the "y MAE
0.175" figure in the request; the next direction (head pointing decision with
Çağrı, Continuity Camera placement test, or other) awaits Fatih. No production
change.

## 2026-10-09 15:38 +03:00 — Issue #86 published; review pending

Artifact commit **`4767be84841b4480145ccbc5a1175087f3abccf9`** on
`docs/86-iphone-arkit-signal-check` (3 documentation files). Checks at that
commit with `.venv-fatih`: `ruff check` PASS, `ruff format --check` PASS (243
files), `pytest` **463 passed**, `git diff --check` clean. Opened
[PR #87](https://github.com/cagriinan46/eye-tracker/pull/87) (Closes #86), verified
OPEN, non-draft, UNMERGED; [CI run37931350933](https://github.com/cagriinan46/eye-tracker/actions/runs/37931350933)
on 4767be8 completed **SUCCESS**. This entry is a later commit with its own CI
run. No merge by the agent; Fatih reviews and merges.

## 2026-10-13 12:15 +03:00 — correction: PR #87 merged; Issue #88 camera placement preregistered

**Correction** to the PR #87 publication entry (OPEN/UNMERGED): verified,
[PR #87](https://github.com/cagriinan46/eye-tracker/pull/87) **MERGED** at
2026-10-09T12:44:00Z (15:44 +03:00) by Fatih as `e15e793d239d92e0b7282474c0ec3c213bd032ae`;
merged content identical to branch `docs/86-iphone-arkit-signal-check` (branch
not deleted). No other main change or open PR besides #71 at 2026-10-13 12:14.

**Approval:** Fatih chose option 2 of the Issue #86 alternatives ("2 yi
deneyelim") and approved the four proposal points ("1–4 tamam"): merge #87
first, a fresh official model copy, `validation/results/` output, and the
decision rule. **Agent:** Claude Code (Claude Opus 5.5). **Issue:**
[#88](https://github.com/cagriinan46/eye-tracker/issues/88). **Branch:**
`experiment/88-camera-placement-vertical` from main `e15e793`.

**Setup:** official MediaPipe `face_landmarker.task` downloaded to
`.venv-fatih/models/` (3,758,596 B, SHA-256 `64184e22…6544e0bc9ff`, identical to
DATA_INVENTORY); `.venv/` not read. `run.py` of Issue #77 now also accepts the
new Git-ignored `validation/results/` (test extended); frozen analysis
untouched.

**Design (preregistered in the
[experiment README](../../experiments/camera_placement_vertical/README.md)):**
Issue #77 protocol unchanged; sessions built-in A → iPhone (Continuity Camera,
rear, below screen) A → iPhone B → built-in B. "iPhone placement better" if all
four sessions are valid and the best iPhone candidate's mean y MAE is at least
0.02 below the best built-in one; "vertical solved" if the iPhone pair has a
#77 winner. Otherwise negative; invalid sessions make it inconclusive.

## 2026-10-13 12:35 +03:00 — Issue #88 sessions: iPhone below screen better, vertical not solved

Preregistration `b518be7` committed at 12:15:25 +03:00 and pushed before session 1; full suite at that commit:
`ruff check` PASS, `ruff format --check` PASS (244 files), `pytest` **463 passed**.

**Setup:** wireless Continuity Camera did not appear while the iPhone shared
its connection (Personal Hotspot); the USB cable worked. A no-save brightness
test (cover the iPhone lens) established **OpenCV index 0 = built-in, 1 =
iPhone**, the opposite of Swift's AVFoundation device list. Video effects off
was requested but not explicitly confirmed by Fatih.

**Sessions** (`--screen-size 1512x982`, `.venv-fatih`, model `.venv-fatih/models/`,
reseat between, results hidden until all four ended): built-in A 12:24:04–12:25:48,
iPhone A 12:26:12–12:27:57, iPhone B 12:30:05–12:31:50, built-in B 12:32:19–12:34:03;
all exit 0, 50/50 presentations, 25/25 calibration and 16/16 validation, all
valid. Git-ignored files in `validation/results/`:
`camera-placement-fatih-builtin-A.json` (2,160,959 B, SHA-256
`b44173fc6371e73a4ccbacce0cc39a31f26af0a27061983b0bfd5c50c3a46ab2`),
`-iphone-A.json` (2,182,613 B, `92182600c3bea7f1b54e18677d9bfdd18c988be6c6263cef7c2667823da1761b`),
`-iphone-B.json` (2,172,047 B, `1908bf67fe01d8f625b3a9e60a08e1aa82902a8b44b770daa7c66d261301b4cf`),
`-builtin-B.json` (2,166,134 B, `8ac448de4d3a3d49a7fc24f99301f43a1ea4eedff95cc88019c789ee491fe228`).
`.venv/` was neither read nor written. One MediaPipe clearcut "Failed to send"
line per run.

**Preregistered result:** best candidate COMBO for both cameras; mean y MAE
**0.077 iPhone vs 0.103 built-in** → **"iPhone placement better": YES** (margin
0.025 vs required 0.020). **"Vertical solved": NO** — COMBO passed iPhone A
(y MAE 0.071, bias −0.045, ordering 96/96; first single-session pass for Fatih)
but failed iPhone B on y MAE (0.084). No #77 winner for either camera.

**Exploratory:** eye opening degraded from below (OPEN R² 0.47 / 0.32);
checkpoint drift was not smaller with the iPhone (top −0.21 / −0.38). x MAE
unchanged (≈0.03–0.05). Position and sensor are confounded. Details:
[RESULTS](../../experiments/camera_placement_vertical/RESULTS.md).

**Human decisions:** whether to pursue a low/external camera (Çağrı session,
cable/stand practicality, scope), versus head pointing (#84); whether to merge
this branch's small `run.py` output-path change or keep results only. No
production change.

## 2026-10-13 12:36 +03:00 — Issue #88 published; review pending

Artifact commit **`356abc8467b2ead80e3ae5f8aac2bd749b4dd0cc`** on
`experiment/88-camera-placement-vertical` (after preregistration `b518be7`).
Opened [PR #89](https://github.com/cagriinan46/eye-tracker/pull/89) (Closes #88),
verified OPEN, non-draft, UNMERGED; [CI run38377468674](https://github.com/cagriinan46/eye-tracker/actions/runs/38377468674)
on 356abc8 completed **SUCCESS**. No `src/` change. This entry is a later commit
with its own CI run. No merge by the agent; Fatih decides between merging (with
the small `run.py` output-path change) and a results-only record.

## 2026-10-13 13:47 +03:00 — PR #89 merged; Issue #90 dual-camera preregistration

**Correction to pending state:** PR #89 (Issue #88) was **merged by Fatih** at
2026-10-13 09:40:54Z as `f042500bf272588c3f401e60e68856aefb517870`; its tree is
identical to reviewed head `cfc086f`. Main synchronized.

**Issue #90** (approved in chat, "çift kamerayla deneyelim"; preregistration
approved by Fatih, "hazır"): built-in camera (top) and iPhone Continuity Camera
(bottom, USB, #88 stand) recorded **simultaneously** with the frozen #77
protocol; tests whether fusing both cameras beats the best single camera.
Branch `experiment/90-dual-camera-vertical`. New experiment-only collector and
analysis in `experiments/dual_camera_vertical/` (two MediaPipe instances, rows
tagged per camera, derived numbers only); frozen #77 code unchanged. Decision
rule in the [README](../../experiments/dual_camera_vertical/README.md): primary
`LATE` (mean of the two cameras' COMBO predictions) better if its mean y MAE ≤
best of ten single-camera methods − 0.01; secondary `SPLIT`; "vertical solved"
if `LATE` or `SPLIT` passes both sessions; placement replication with the #88
0.02 rule. Checks before commit: `ruff check` PASS, `ruff format --check` PASS
(250 files), `pytest` **472 passed**, `git diff --check` clean.

**No-save smoke test** (scratchpad script, nothing written): lens cover dropped
index 1 brightness 149.4 → 127.8 and left index 0 at 126.3 → 127.7, so
**index 0 = built-in (top), 1 = iPhone (bottom)**. Both 1920×1080, no failed
reads; 295 loops in 22.1 s = **13.3 loops/s per camera** (vs ≈30 fps single
camera in #88), inter-camera frame gap median 16.8 ms, max 52.7 ms; face found
295/295 (top) and 277/295 (bottom, includes the covered phase); detector median
7.9 / 6.9 ms.

## 2026-10-13 13:55 +03:00 — Issue #90 sessions: LATE fusion passes both sessions

Preregistration `4be1081` (log-time correction `840e640`) pushed before session A.
Sessions (`fatih-dual`, top index 0 built-in, bottom index 1 iPhone, 1512x982,
`.venv-fatih`, reseat between, results not inspected until both ended):
A 13:49:30–13:51:16 (895 loops), B 13:52:28–13:54:14 (726 loops); both exit 0,
50/50 presentations, 50/50 common presentations, no failed reads or missing
faces; both valid. Git-ignored files: `validation/results/dual-camera-fatih-A.json`
(2,239,146 B, SHA-256 `e79a5bd935da37d891b0d110c46f2527a47b775d6d6b7e44f29929a0de809395`),
`-B.json` (1,818,053 B, `00243f5f143ef1be8cf568b87c32b6f06a6be100995a6b65b83b9f24069ed169`).
`.venv/` neither read nor written.

**Preregistered result:** `LATE` (mean of top and bottom COMBO predictions)
y MAE **0.054 / 0.057**, bias −0.039 / +0.018, ordering 96 / 94 of 96 →
**passes both sessions; vertical solved by fusion: YES**. Primary "fusion
better": **YES**, 0.056 ≤ best single (BOTTOM:BLEND 0.068) − 0.01 (margin 0.012,
0.002 above the rule). Secondary SPLIT 0.069: NO. Placement replication
(bottom best 0.068 vs top best TOP:COMBO 0.083, rule 0.02): **NO**. No
single-camera method passed both sessions.

**Exploratory / limits:** gain is largely bias cancellation between cameras
(COMBO biases A −0.005 / −0.072, B +0.086 / −0.050); LATE checkpoints drift
downward +0.03…+0.16 within ≈100 s; per-camera rate ≈13 fps; one person, one
day, ≈1.1 cm mean error on this display. Product use needs an iPhone + cable +
stand and a multi-camera Vision layer: human decision. Details:
[RESULTS](../../experiments/dual_camera_vertical/RESULTS.md).

## 2026-10-13 13:56 +03:00 — Issue #90 published; review pending

Results commit **`f43aed2dc4ea953871247de1d0e38396df805aa4`** on
`experiment/90-dual-camera-vertical`. Opened
[PR #91](https://github.com/cagriinan46/eye-tracker/pull/91) (Closes #90),
verified OPEN, non-draft, UNMERGED; [CI run 38386687457](https://github.com/cagriinan46/eye-tracker/actions/runs/38386687457)
on f43aed2 completed **SUCCESS**. This entry is a later commit with its own CI
run. No merge by the agent; Fatih decides.

## 2026-10-13 14:35 +03:00 — PR #91 merged; Issue #92 eye-sphere preregistration

**Correction to pending state:** PR #91 (Issue #90) was **merged by Fatih** at
2026-10-13 11:00:52Z as `9926105d8615481b71562ac3abba3d556c554575`; tree identical
to reviewed head `0d49a1d`. Main synchronized. Verified-merged inactive branches
`experiment/88-camera-placement-vertical` and `experiment/90-dual-camera-vertical`
deleted locally and on origin; other branches untouched.

**Human decision (Fatih, chat, 2026-10-13):** eye (gaze) control is the
priority; head pointing (#84) and other directions are secondary. The iPhone is
too costly as a camera; a standard webcam (Logitech Brio 100 or similar) is to
be bought for the low/dual-camera setup. Çağrı may revise on return.

**Issue #92** (approved in chat, "webcami almadan şimdiki laptop kameram ile
bunu bir deneyelim"; preregistration approved, "hazır"): port of the 3D
eye-sphere gaze feature from Jason Orlosky's MIT prototype
(JEOresearch/EyeTracker `Webcam3DTracker/MonitorTracking.py`) to the frozen #77
protocol on the built-in camera. Branch `experiment/92-sphere-gaze-vertical`.
New `experiments/sphere_gaze_vertical/` (extractor adds nose-PCA head-frame
rotation, nose scale and scale-normalized local iris coordinates per frame;
analysis locks eyeball centres at the first `K-center` checkpoint, radius 20 px
× width/640). The #77 collector `run()` gained optional `signal_extractor` and
`experiment` parameters (defaults unchanged). Decision rule in the
[README](https://github.com/cagriinan46/eye-tracker/blob/experiment/92-sphere-gaze-vertical/experiments/sphere_gaze_vertical/README.md) (experiment branch, not merged): primary SPHERE ≤ R0 −
0.02; secondary SPHERE_COMBO ≤ COMBO − 0.01; solved if either passes both
sessions. Checks before commit: `ruff check` PASS, `ruff format --check` PASS
(257 files), `pytest` **483 passed**, `git diff --check` clean.

**No-save smoke test** (scratchpad, nothing written; index 0, 1920×1080, 29.7 fps;
"Fatih Kamerası" still listed by macOS, index 0 = built-in per today's #90
cover test): sphere pitch median center −0.04° / −0.24°, top +1.31° / +2.52°,
bottom −3.43° / −3.69° (lock 90 frames); production vertical −0.057 / −0.064 /
−0.040 (center/top/bottom, first cycle). The feature responds in the expected
direction with a ≈5–6° top–bottom range.

## 2026-10-13 14:43 +03:00 — Issue #92 sessions: eye-sphere feature negative

Preregistration `ae48969` pushed before session A. Sessions (`fatih-sphere`,
index 0 built-in, 1512x982, `.venv-fatih`, reseat between, results not inspected
until both ended): A 14:37:44–14:39:28, B 14:40:01–14:41:45; both exit 0, 50/50
presentations, 1,775 / 1,779 rows all usable with eye-sphere numbers, no missing
faces; both valid; lock at presentation 2 (33 / 35 frames). Git-ignored files:
`validation/results/sphere-gaze-fatih-A.json` (3,346,654 B, SHA-256
`ef92422143aa95b930f57c3327cf558bf89e1653c0c97f0d669512e063768b1d`), `-B.json`
(3,355,877 B, `ec2d7f465bcc0445e628f3e84de9c284b40b7e743b6abe6fbe1e0342f521c6d5`).
`.venv/` neither read nor written. Between the smoke test and session A, Fatih
removed an accidental "h" typed into `tests/gaze/test_calibration_aggregation.py`
(never committed; tree clean before session A).

**Preregistered result: negative.** Mean y MAE SPHERE **0.140** vs R0 0.129
(primary: NO), SPHERE_COMBO 0.139 vs COMBO 0.123 (secondary: NO); no sphere
candidate passed any session (solved: NO). SPHERE calibration R² 0.66 / 0.29.
Only R0 passed one session (A 0.059). Session B had a large within-session
shift for all methods (R0 centre checkpoint 0.46 / 0.11 / 0.33); built-in COMBO
was worse than in #88/#90. Prototype's own ±5° mapping (descriptive): 0.261 /
0.076. Code not merged (Fatih's rule); kept on the experiment branch.

## 2026-10-13 14:43 +03:00 — Issue #92 results-only record

Code and full results remain on `experiment/92-sphere-gaze-vertical` (head
`a7ce540`, pushed; preregistration `ae48969`, results `6aa14ac`), **not merged**
and no code PR opened (Fatih's rule for failed experiments). This branch
`docs/92-sphere-gaze-results` carries only the
[results record](../research/sphere-gaze-vertical-results.md), this log and
CURRENT_STATE. The #77 collector's optional `signal_extractor`/`experiment`
parameters exist only on the experiment branch.

## 2026-10-13 14:44 +03:00 — Issue #92 record published; review pending

Docs commit **`c61e1924302d0d08ffc48788c1118d7147272776`** on
`docs/92-sphere-gaze-results`. Opened
[PR #93](https://github.com/cagriinan46/eye-tracker/pull/93) (Closes #92), verified
OPEN, non-draft, UNMERGED; [CI run 38392227636](https://github.com/cagriinan46/eye-tracker/actions/runs/38392227636)
on c61e192 completed **SUCCESS**. This entry is a later commit with its own CI
run. No merge by the agent; Fatih decides.

## 2026-10-31 13:53 +03:00 — Issue #143: desktop cursor glide, dwell gap hold, planner task wording

Approved by Fatih in chat ("bugün yalnızca şu üç değişikliği yap"); scope limited
to the desktop demo. Branch `feature/desktop-cursor-dwell-instructions` from
synchronized main `db3fe9a`. Calibration, UniGaze/MGaze, HeuristicFilter,
experiment data, other UI features, architecture and dependencies unchanged.

**Observations before changes:** the macOS cursor timer runs at 60 Hz but warped
straight to each new estimate (about 8 FPS for UniGaze), so it moved in jumps.
Any missing measurement (blink/eye-gap gate, lost face, late frame) reset the
whole 1.2 s dwell. All 12 tasks used the generic “X” öğesini seç wording.

1. **Cursor:** new display-only `PointerSmoother` (`src/eye_tracker/actions/window_pointer.py`)
   used by `MacOSWindowPointer`. Exponential glide toward the latest estimate,
   time constant ≈30 ms for moves ≥80 logical px up to 100 ms for small jitter;
   no overshoot/extrapolation, no movement without a valid gated sample, snap
   after a 150 ms gap, reset on viewport change. Dwell still uses the raw point.
2. **Dwell:** `RegionDwell.missing()` holds progress for at most 0.5 s after the
   last in-region observation; the gap is subtracted from observed time, so it
   can only delay a selection. Outside/other-region points, longer gaps, pause
   and layout changes still reset. Records add `dwell_max_interruption_seconds`
   and protocol suffix `12-web-control-trials-v2`. The 0.5 s value is a design
   choice (typical blink plus one ≈8 FPS frame), not a measured optimum.
3. **Wording:** `WEB_INSTRUCTIONS` (12 location-specific Turkish sentences, ≤70
   characters) in `protocol.py`, sent in the snapshot and shown by `app.js`.
   Headless Chrome render at 960×640 and 1280×800: every instruction stays on one
   line and target layout is identical to the old wording (an earlier, longer
   draft wrapped to two lines at 960 px and pushed targets to 0.995 of viewport
   height, so it was shortened).

**Local assets:** none of the UniGaze kit, GazeFollower Python/support
directory, or camera intrinsics JSON exist on Fatih's Mac (`validation/results/unigaze-preflight-kit-20261029/…`,
`~/.virtualenvs/eye-tracker-gazefollower-20261019*`, `validation/results/phone-intrinsics-cdaef08c1c6a/completion.json`);
`.venv-fatih` has no pywebview. **No camera, model or native-window run was
performed**; cursor feel and selection accuracy remain unmeasured.

**Checks (`.venv-fatih`):** `pytest tests/desktop_demo tests/test_pointer_control.py tests/test_package_imports.py`
**76 passed** (60 desktop-demo tests before the change); `ruff check .` PASS;
`ruff format --check .` PASS (354 files); `git diff --check` clean; `node --check`
on `app.js` OK. One existing test expectation changed by design (a 0.1 s gaze
loss no longer zeroes dwell progress). Full suite not run (user asked for
relevant checks only).

## 2026-10-31 13:58 +03:00 — Issue #143 published; review pending

Commit **`9a78b7076d7fc2b029c24e7d5e233db6f36467a7`** on
`feature/desktop-cursor-dwell-instructions`. Opened
[PR #144](https://github.com/cagriinan46/eye-tracker/pull/144) (Closes #143), verified
OPEN, non-draft, UNMERGED; [CI run 41194636172](https://github.com/cagriinan46/eye-tracker/actions/runs/41194636172)
on 9a78b70 completed **SUCCESS**. This entry is a later commit with its own CI
run. No merge by the agent; Fatih decides.

## 2026-10-31 14:10 +03:00 — correction: PR #144 branch commits reworded at Fatih's request

Fatih asked that commits and the PR description must not show Claude as co-author
or contributor. The "Generated with Claude Code" line was removed from the PR #144
description. With Fatih's explicit approval ("full silip"), the two unmerged task-branch
commits were reworded to drop their `Co-Authored-By: Claude` trailer and pushed with
`--force-with-lease` to `feature/desktop-cursor-dwell-instructions` only: `9a78b70`
→ `674667e`, `8b1a352` → `9b8f76f`. Trees are identical (code unchanged); the
SHAs cited in the two entries above refer to the pre-reword commits. `main`
untouched; PR still OPEN and UNMERGED; Fatih merges.

## 2026-10-31 21:05 +03:00 — correction: PR #144 merged

Verified at the start of Issue #145: [PR #144](https://github.com/cagriinan46/eye-tracker/pull/144)
is **MERGED** (2026-10-31T11:15:56Z, squash commit `8528974feed059c3234c601b5181fb172f9380c0`
on main; main CI run on 8528974 SUCCESS). The entries above recorded it as pending.
Local branch `feature/desktop-cursor-dwell-instructions` was not deleted by this task.

## 2026-10-31 21:05 +03:00 — Issue #145: opt-in performance diagnostics for the desktop demo lag

Task text pasted into the session by Fatih (measurement only; branch, commit, push
and PR requested; no merge). Issue [#145](https://github.com/cagriinan46/eye-tracker/issues/145),
branch `feature/145-desktop-perf-diagnostics` from synchronized main `8528974`.

**Reported (not measured here):** after the first calibration the web-test cursor
was smooth and accurate for 2–3 s, then jerky and late; after a second calibration
it lagged from the start. Sessions: 388 tracking / 446 processing_delayed (46.5 %
on time); 984 / 273 / 4 no_gaze (78.0 %); 673 / 686 (49.4 %); 606 / 627 (49.0 %);
almost all measurements `valid`; `latest_filter_history_ms` ≈778–821 ms.

**Code reading (no conclusion):** per processed frame the UniGaze worker runs, in
series, frame copy + undistortion + SHA-256 hashes, a ≈1.8 MB IPC round trip to
the vision worker (MGaze face/gaze + MediaPipe landmarks + diagnostics), then the
UniGaze branch (face detector + FAN landmarks, normalization, B16 forward on MPS
or CPU), mapping and HeuristicFilter. The GUI marks a valid estimate delayed when
receipt minus capture time exceeds 300 ms. `latest_filter_history_ms` is the time
from the capture three processed frames earlier; ≈800 ms is consistent with about
3–4 processed frames per second in those sessions versus 8.08 FPS measured in
PR #142 — an inference from the definition, not a measurement of cause.

**Change:** new `experiments/desktop_demo/perf.py` (`PerfRecorder`), enabled only by
`python -m experiments.desktop_demo --perf-diagnostics`. For each calibration /
check / demo segment it summarizes `first_3s` and `next_15s` (frames, processed FPS,
status counts and on-time %, eligibility, camera FPS / skipped frames, cursor poll /
lock-busy / fresh-estimate rates, CPU % of the three processes, worker peak RSS,
median/p90/max of frame age and per-stage times). Timing hooks: `runtime.py`
(request, lock wait, lock-held time, filter reset, pointer polls), `unigaze_model.py`
(`timing` request flag, `last_timing`), `desktop_worker.py` (wait, start age,
worker time, CPU, RSS), `paired.py` (`last_timing` side channel; rows unchanged),
`vision_worker.py` (cumulative CPU seconds, popped before the row), `adapter.py`
(detector / normalization / forward wall times; inference unchanged). Output is
one `[perf]` line per window and `validation/results/desktop-perf-*.json`
(≈4 KB per segment, ≤40 segments); no frames, crops, gaze points or per-frame rows.
Models, weights, calibration, 300 ms gate, dwell, PointerSmoother, UI and
dependencies unchanged. Synthetic overhead: ≈1 µs per frame record, ≈4 ms per
window summary with 2,000 frames.

**Checks (`.venv-fatih`):** `ruff check .` PASS; `ruff format --check .` PASS (356
files); `pytest` **898 passed, 16 failed**; the same 16 fail on a clean main
worktree (889 passed, 16 failed: `ModuleNotFoundError: sklearn` in
`tests/gaze/test_svr_calibration.py` and `tests/test_live_svr_demo.py`, an
environment gap; main CI is green); `tests/desktop_demo` 81 passed (9 new);
`git diff --check` clean. **No camera, model or native-window run**: UniGaze kit
and GazeFollower environments are absent on Fatih's Mac, so no real timing exists.

**Next (needs the user's run):** run command and what to share are in
`experiments/desktop_demo/README.md` ("Performance diagnostics"). Any optimization
is a separate task chosen from the measured bottleneck.

## 2026-10-31 21:15 +03:00 — Issue #145 published; review pending

Commit **`bb8a16fc9efacdb9f5ec16d39627b1c0e00af071`** on
`feature/145-desktop-perf-diagnostics`. Opened
[PR #146](https://github.com/cagriinan46/eye-tracker/pull/146) (Closes #145), verified
OPEN, non-draft, UNMERGED; [CI run 41227731035](https://github.com/cagriinan46/eye-tracker/actions/runs/41227731035)
on bb8a16f completed **SUCCESS**. This entry is a later commit with its own CI
run. No merge by the agent; Fatih decides. No real-model measurement yet.

## 2026-11-04 18:50 +03:00 — Desktop gaze magnet; environments restored on Fatih's Mac

**Request:** Fatih asked for a ring around the cursor that gradually pulls toward
nearby buttons, tuned by trying it. No GitHub issue; explicit human request.

**Change:** new `src/eye_tracker/intent/region_magnet.py` (`RegionMagnet`), used by
`experiments/desktop_demo/protocol.py`. Pull decisions use unassisted gaze; the 1.2 s
dwell starts after the 0.8 s pull settles; ring radius 35 px (tried 70, then 45, which
Fatih found too large and too quick to select). A 0.6 s dwell was also tried and
reverted. Protocol suffix is now `12-web-control-trials-v3-magnet`; records add
magnet settings and per-trial `mean_error_px`/`error_samples`, not shown in the UI.
Model, weights, calibration, freshness gates and the `RegionDwell` default are unchanged.

**Local setup:** the transferred virtual environments point at `/Users/cagri` and do
not run here. Clean environments with the transferred versions were created outside the
repository; repository assets were reused. The built-in camera's name
("MacBook Pro Kamerası") is not matched by `select_macbook_camera`, so runs passed
`--camera-index 0`. **Fatih's camera intrinsics were not measured**; trial runs used
`phone-intrinsics-cdaef08c1c6a` by Fatih's explicit choice to try the UI, so those
results do not establish accuracy on this camera.

**Observed before the magnet (four completed 12-task runs, other camera's intrinsics):**
3-4/12 correct, 7-8 timeouts, about 11 processed FPS, five-point check mean 36 px and
93 px depending on calibration. Magnet sessions were tried and judged by feel only;
their records were not analyzed. MediaPipe's native code logged failed Clearcut upload
attempts (42 in one run, `FAILED_PRECONDITION`); payload unknown, not investigated.

**Checks:** see the pull request. Human selection accuracy with the magnet is unmeasured.

## 2026-11-04 — Blink stabilization for the desktop demo cursor

**Request:** Fatih reported the cursor teleporting when blinking and asked for smoother
motion. **Cause, from reading the code (not measured during a real blink):** missing
gaze made `PointerSmoother` snap after 150 ms, and frames around a blink can pass validity
checks yet point far away; `StreamFilter` also resets on missing input.

**Change:** new `src/eye_tracker/intent/gaze_stabilizer.py` holds a jump over 120 px until
the next sample lands within 80 px, before the magnet and dwell. `PointerSmoother` glides
after gaps up to 0.6 s, with its fast time constant raised from 30 ms to 60 ms. The ring
stays through gaps up to 0.5 s. Model, HeuristicFilter and calibration are unchanged.

**Result:** Fatih tried it and said it was good ("güzel"). That is one subjective report;
blink behavior has synthetic tests only and its records were not analyzed.

## 2026-11-13 17:50 +03:00 — correction: PR #147 merged

Verified at session start: [PR #147](https://github.com/cagriinan46/eye-tracker/pull/147)
is **MERGED** (2026-11-04T17:43:37Z, squash commit `c9b9ca48bb3ef0fb740c6e27be7fbd3d5137d1c9`,
merged by Fatih). `git diff origin/main feature/desktop-gaze-magnet` is empty, so the
magnet and the blink stabilization are both on main. The two entries above recorded it as
pending. The local and remote `feature/desktop-gaze-magnet` branches were not deleted.

## 2026-11-13 18:15 +03:00 — Mapping shadow comparison: no candidate adopted (parked, unpushed)

**Request:** Fatih asked whether gaze-point accuracy could be improved and approved a
bounded attempt, with the condition that nothing changes if it does not help.

**First plan, not carried out:** measure Fatih's own camera intrinsics (the demo uses
`phone-intrinsics-cdaef08c1c6a`, another camera's). A checkerboard tool was written
(`experiments/camera_intrinsics/`, 7 synthetic tests; on the recorded corner file of that
other camera it gave fx 524.3 vs the recorded 527.2 and validation RMS 0.150 vs 0.147 px).
Fatih did not want to show a pattern on a phone, so **no measurement was taken**.

**Second plan:** in the same session and on the same frames, compare the live standardized
Ridge mapping with two shadow candidates fitted on the same 13×20 calibration samples:
per-target trimming (keep the 70 % of samples nearest the target's median) and quadratic
terms. Rule fixed before the runs: adopt a candidate only if it is better in at least 3 of
4 sessions and lowers mean error by at least 15 %. Live behavior was unchanged.

**Result (Fatih, built-in camera, other camera's intrinsics, window 1512×949 logical px;
mean unfiltered error over the five check points):**

| Session | Live linear | Trimmed linear | Quadratic | Live filtered |
| --- | --- | --- | --- | --- |
| `desktop-gaze-…c0d390a2` | 35.4 px | 34.8 px | 33.3 px | 27.6 px |
| `desktop-gaze-…7eabcc07` | 49.2 px | 49.2 px | 45.9 px | 34.9 px |

The quadratic candidate was 6 % and 7 % better on the session mean and worse on two of
five points in the first session. Fatih stopped after two of the four planned sessions and
moved to other work, so the rule was **not evaluated as planned**; on the two sessions no
candidate comes near 15 %. No candidate was adopted and nothing was merged. Fatih also
asked about reaching under 10 px; at an assumed 55 cm that is about 0.2°, below published
accuracy of dedicated eye trackers, and was recorded as not a realistic gaze-only target.

**State:** both pieces are one local commit `6addf3d` on `feature/camera-intrinsics-baseline`,
not pushed, no PR. An earlier claim in the session that ruff had passed was wrong: the
`.venv-fatih` ruff binary is killed at start on this Mac (exit 137); checks were rerun with
the ruff in `~/.virtualenvs/eye-tracker-gazefollower-20261019`.

## 2026-11-13 18:40 +03:00 — Gaze keyboard, word suggestions and dark theme

**Request:** Fatih asked for an on-screen keyboard suited to gaze control with word
suggestions, then for: Q/W/X on a second page, a normal keyboard look, the suggestion
switch in Settings rather than on the keyboard, a keyboard that covers only part of the
screen, and a dark theme. No GitHub issue; explicit human request. Word prediction is
FR-021 (Graduation Project II, optional); Fatih explicitly asked for it now, which is a
human priority decision, as is working on Phase 5 before the Phase 1 exit criteria.

**Change (branch `feature/gaze-keyboard` from main `c9b9ca4`):** new
`experiments/desktop_demo/keyboard.py` (text state, Turkish case rules, `Suggester`) with
no GUI or OS dependency; a `keyboard` phase in `protocol.py` that reuses the stabilizer,
`RegionMagnet` (0.3 s pull) and `RegionDwell` (0.8 s); `keyboard` and `key` bridge commands
and a `keyboard` object in the session record in `runtime.py`; keyboard screen, settings
switch and "Koyu" theme in `ui/`; `word_suggestions` in `preferences.py`;
`data/tr_words.txt` (20,000 forms from hermitdave/FrequencyWords `tr_50k.txt`,
OpenSubtitles 2018, CC-BY-SA-4.0, downloaded 2026-11-13; see `data/README.md`). Details
and limits are in `experiments/desktop_demo/README.md`. The typed text is never saved and
nothing is typed into other applications. The selection tasks, model, calibration and
their timings are unchanged; no Python dependency was added.

**Word list decision:** Fatih was offered this list or a short hand-written one and
answered only that suggestions should be built, so the recommended list was used. Its
license and informal subtitle vocabulary should be confirmed at review.

**Not established:** the keyboard was rendered in headless Chrome with a stub bridge
(letter keys about 140×94 px at 1512×949, 85×58 px at 960×640) and has synthetic tests.
It was **not run in the native window or with real gaze**; typing speed, wrong-key rate
and whether 0.3 s + 0.8 s suits Fatih are unmeasured. The headless region measurement was
flaky under virtual time (some runs ended before the regions call), so the render is an
appearance check, not an automated test.

**Checks:** see the pull request.

## 2026-11-13 18:50 +03:00 — Gaze keyboard published; review pending

Commit **`1929998035948d5ddc9f335d6e52661870e1e4cf`** on `feature/gaze-keyboard`. Opened
[PR #148](https://github.com/cagriinan46/eye-tracker/pull/148) (no linked issue), verified
OPEN, non-draft, UNMERGED, mergeable; [CI run 43454128291](https://github.com/cagriinan46/eye-tracker/actions/runs/43454128291)
on 1929998 completed **SUCCESS**. Local checks: `ruff check .` and `ruff format --check .`
PASS (363 files), `git diff --check` clean, `tests/desktop_demo` 123 passed, full suite 940
passed / 16 failed (the same 16 fail on unchanged main in the GazeFollower environment,
which lacks scikit-learn). This entry is a later commit with its own CI run. No merge by
the agent; Fatih decides. Still open: Fatih's native-window and real-gaze trial of the
keyboard, and confirmation of the word-list license.

## 2026-11-13 19:10 +03:00 — Gaze keyboard: full Q layout and adjustable size (same PR #148)

At Fatih's request after the first version: Q, W and X moved to the first page (full
Turkish Q layout, staggered rows of 12/11/9 keys; digits and punctuation stay on the
second page), and a "Klavye boyutu" choice in Settings (small 44 %, medium 56 %, large
70 % of the viewport height; preference `keyboard_size`, default medium). This reverses
his earlier choice of a 10-column first page; letter keys are now about 115 px wide
instead of 140 px at 1512×949 (headless render). Still no native-window or real-gaze run.

In the same message Fatih raised two further topics that are **not started and need his
approval as separate tasks**: live compensation for head movement after calibration, and
feeding the magnet with control positions outside this window (he suggested reading a
screenshot). Recorded for the proposal: `experiments/unigaze/adapter.py` already returns
the 3D gaze vector and face center per frame, which a geometric mapping could use;
ADR-005 chose accessibility-based discovery and excluded screenshot/OCR for its first
slice, and open issue #116 covers the missing web targets in Chrome.

## 2026-11-19 — macOS floating keyboard (Çağrı / Codex)

Based on PR #148 at 4747d79. Added an automatically displayed, nonactivating
click keyboard for external accessible text controls using the demo's Turkish Q
and symbol rows. Desktop demo tests: 123 passed. Native two-process smoke test
verified focus detection, panel display, a button click inserting ğ, and
backspace in a temporary Cocoa text field. Browser/Office coverage and Windows
system integration were not tested. Branch: feature/text-focus-keyboard.

2026-11-19 follow-up (Çağrı / Codex, PR #149): restored ignored UniGaze kit
and original camera intrinsics from local backup. Asset checks passed and the
default model read a frame from the built-in FaceTime HD camera (index 1).
Panel placement now uses AX caret/field bounds and follows visible focus changes.
Native tests with lower and upper text fields placed the panel above and below
respectively. A combined test missed focus on launching its second test app;
the separate upper-field test passed. Desktop demo tests: 123 passed.

## 2026-11-28 13:55 +03:00 — Issue #156: head pointer signal comparison, winner RAY

**Request:** Fatih asked for cursor control by head movement, to be made
flawless before any eye-based clicking, and asked whether the nose should be the
point. He approved a bounded comparison and asked for an issue
([#156](https://github.com/cagriinan46/eye-tracker/issues/156)). Making the head
the primary pointer was Issue #84's open decision; Fatih decided to pursue it,
and Çağrı may revise it.

**Change (branch `feature/head-pointer` from main `df30ec9`):** a new
`experiments/head_pointer/` with three candidates fitted on one shared 9-dot
"point your nose" calibration:
- **NOSE:** the nose-tip image position.
- **ANGLES:** yaw/pitch, as in #84.
- **RAY:** where the head's forward axis meets the camera plane.

The same One Euro filter (1.0 Hz, β 0.01) was used for all three. The test was
16 scored targets of 30 and 60 px per candidate, with a 0.8 s dwell and an 8 s
timeout. The winner rule was frozen in tests; the preregistration commit
`071d9f0` was pushed before any session. 16 synthetic tests were added. The
desktop demo, gaze code and OS cursor were not changed.

**Environment:** `.venv-fatih` numpy is broken on this Mac
(`numpy._core._multiarray_umath` missing). The sessions and checks ran in
`~/.virtualenvs/eye-tracker-gazefollower-20261019`.

**Camera check:** index 0 was identified as the built-in camera with 3-second
signal printouts; nothing was saved. The first check had the face off-centre;
the recheck had the nose at x 0.52 and yaw −2.8°. Index 1 found no face.

**Result:** sessions A (13:40) and B (13:46, after reseating), MacBook display
1512×982, both complete, with no failed reads and no no-face frames.

| Candidate | Selected / timeouts | Pooled median time | Pooled median hold jitter |
| --- | --- | --- | --- |
| NOSE | 31/32, 1 | 4.11 s | 7.26 px |
| ANGLES | 30/32, 2 | 3.91 s | 7.11 px |
| **RAY** | **32/32, 0** | **3.79 s** | **7.05 px** |

All three passed. **RAY won**: ANGLES was within the 5 % tie band and the
tie-break went to RAY on jitter. The margin over ANGLES is not robust.
Exploratory: first entry took about 1.9 s for every candidate; the rest was
re-entries at 30 px targets, so steadiness is the bottleneck. The full screen
needs about 36° of yaw and 28° of pitch. Details are in
`experiments/head_pointer/RESULTS.md`; the data are local in `.venv/`, with
hashes recorded there.

**Not established:** comfort, fatigue, other users, integration with the OS
cursor. **Next, pending Fatih's approval:** a preregistered RAY tuning step
(filter, gain, recentring).

## 2026-11-28 13:58 +03:00 — Issue #156 published; review pending

Commits `071d9f0` (preregistration) and `6cd27ba` (results) are on
`feature/head-pointer`, pushed. [PR #157](https://github.com/cagriinan46/eye-tracker/pull/157)
is OPEN, non-draft and UNMERGED; the CI result was not yet known when this was
written. No merge by the agent.

## 2026-11-28 17:35 +03:00 — correction: PR #157 merged

Verified at task start: [PR #157](https://github.com/cagriinan46/eye-tracker/pull/157)
is **MERGED** (2026-11-28T14:12:18Z, squash commit `7fb4fe492f86f2a28d573829abb322c858dddad1`).
`git diff main feature/head-pointer` is empty after syncing main. The entry
above recorded it as pending. The branch was not deleted.

## 2026-11-28 17:35 +03:00 — Issue #158: RAY head-pointer tuning, STEADY adopted on weak evidence

**Request:** after #156, Fatih approved ("devam") a tuning step on RAY for
steadiness and comfort. The issue is
[#158](https://github.com/cagriinan46/eye-tracker/issues/158); the branch
`feature/head-pointer-tuning` starts from main `7fb4fe4`.

**Change:** a new `experiments/head_pointer_tuning/` reuses the #156
calibration, filter, dwell and rule. `experiments/head_pointer/analysis.summarize`
gained an optional `names` argument; its default behaviour is unchanged and
tested. The conditions were:
- **BASE:** the #156 settings.
- **STEADY:** One Euro 0.3 Hz, β 0.03.
- **STEADY_GAIN:** STEADY with gain 1.5 around the centre.

An `r` recentre key and a 1–5 comfort rating per block were added. 9
synthetic tests were added. The preregistration commit `dffd1cc` was pushed
before the sessions.

**Result:** sessions A (17:15) and B (17:23, after reseating), both complete,
with no failed reads and no no-face frames.

| Condition | Selected / timeouts | Pooled median time | Pooled median jitter |
| --- | --- | --- | --- |
| BASE | 30/32, 2 (both in session A) | 3.58 s | 6.69 px |
| STEADY | 31/32, 1 | 3.89 s | 6.43 px |
| STEADY_GAIN | 28/32, 4 | 4.04 s | 6.21 px |

Comfort ratings: BASE 4 and 5, STEADY 4 and 4, STEADY_GAIN 3 and 4. Recentre
was used 0 times.

**Frozen rule: STEADY wins and is adopted** as the only condition that passed.
This is recorded as weak evidence:
- BASE was faster, and its two timeouts were at one position.
- The same settings had 0 timeouts in #156.
- Jitter was almost unchanged.

**Exploratory:** the unfiltered and filtered spread in the final 0.8 s of a
dwell are about equal (roughly 5–6 px), so the spread is slow head motion that
a filter cannot remove. Details are in
`experiments/head_pointer_tuning/RESULTS.md`; the data are local in `.venv/`.

**Pending:** human review of the PR. The next task needs approval: either a
head-cursor mode in desktop control with the existing magnet, or a
speed-dependent gain test. Whether integration uses STEADY or BASE is a human
decision.

## 2026-11-28 17:40 +03:00 — Issue #158 published; review pending

Commits `dffd1cc` (preregistration) and the results commit are on
`feature/head-pointer-tuning`, pushed. [PR #159](https://github.com/cagriinan46/eye-tracker/pull/159)
is OPEN and UNMERGED. No merge by the agent.

## 2026-11-28 18:10 +03:00 — correction: PR #159 merged

Verified at task start: [PR #159](https://github.com/cagriinan46/eye-tracker/pull/159)
is **MERGED** (squash commit `63c3778`). The entry above recorded it as pending.

## 2026-11-28 20:30 +03:00 — Issue #160: head cursor in the desktop demo, face-gesture controls

**Request:** Fatih asked to check, in the real desktop app, whether head control
beats gaze and to try recentring. He then asked for several changes after each
trial:
- wink clicks
- the keyboard opening on a text-field click
- a smoother keyboard
- a settings section for the gesture mappings
- a "Kafa ortala" button
- head-tilt scrolling stopped by an eye gesture
- Enter and "Kelime sil" keys
- matching keyboards
- a smile click
- dictation in the app keyboard, and a working dictation install
- the YouTube search box
- a configurable scroll-stop gesture
- a fix for the smile cursor drift
- a redesigned rail
- per-user detection times

The issue is [#160](https://github.com/cagriinan46/eye-tracker/issues/160);
the branch `feature/desktop-head-cursor` starts from main `63c3778`. These
were Fatih's explicit requests in chat; no new ADR was made. Head as an input
method stays Fatih's decision; Çağrı may revise it.

**Changes:** see `experiments/desktop_demo/README.md` (head cursor section).

- `HeadEngine` runs in the desktop worker, in the GazeFollower Python. It
  computes RAY with the same Ridge and the 13×20 calibration and uses the
  #158 STEADY filter.
- Hold-R recentring, and a "Kafa ortala" button that waits 1.5 s.
- `EyeGestures` classifies each closure by its duration and its mean
  right-minus-left asymmetry. It also detects long closures and smiles.
- New settings: per-gesture actions, a scroll-stop gesture, per-user times
  and one-eye sensitivity.
- Head scroll.
- A click opens the keyboard when a text field takes focus.
- The cursor glides over our own panels.
- Both keyboards share Enter, Kelime sil (Option+Backspace) and Dikte.
- In-app dictation.
- Chromium web accessibility.
- An expandable one-button rail.
- Gesture samples are buffered in the runtime.

**Observations (actual):**
- **Head-mode 5-point check, session `desktop-gaze-055a47ab…`:** mean error
  196.9 px, with every point biased upward (y −44 to −220 px). Fatih's recent
  gaze checks were 35–49 px. The check hides the cursor, and head pointing
  relies on seeing it, so this does not measure closed-loop use. No
  12-task head run was done.
- **Fatih, subjectively:** desktop head control is more comfortable than
  gaze. Winks "sometimes great, sometimes hard". Scroll did not work at
  first. The cursor slides down when smiling.
- **Face-gesture recording** (`.venv/face-gestures-fatih-1.json`, 498,217 B,
  SHA-256 `a8a04d85…eb04119`, 105 s, 2,370 frames, no images):
  - Natural blinks last 0.30–0.50 s, which explains why the first 0.3 s
    long-blink stop ended every scroll at once.
  - Fatih's winks half-close the other eye (0.56–0.62), so the first
    "other eye open" rule rejected them.
  - Right winks: mean asymmetry +0.10 to +0.17, 0.4–0.8 s. Left winks:
    −0.06 to −0.17, 0.63–0.9 s, close to his natural blinks.
  - Deliberate long closures: 1.2–1.7 s.
  - Smile score about 0.8; at most 0.06 at rest or while talking.
  - Median head pitch: 17.5° smiling against 11.4° neutral.
  - The tuned detector, replayed on the **same** recording (in-sample),
    found 7 right winks, 9 left winks, 3 long closures, 5 smiles and 0 false
    events in the rest phases.
- **YouTube search box in Brave:** an Accessibility probe found only the
  address bar until `AXEnhancedUserInterface` was set; after that, the search
  box appeared as a settable AXComboBox. `AXManualAccessibility` was
  rejected (−25205). The probe opened a YouTube tab in Brave and saved no
  text. Two earlier probe runs were useless, because the script read
  `frontmostApplication` without a run loop and always got Terminal.
- **Dictation install on Fatih's Mac (outside the repo):**
  - Whisper tiny was downloaded from OpenAI's public URL and its SHA-256
    matched.
  - The openai-whisper 20250625 package files were copied, because the
    sdist needs `pkg_resources`. tiktoken 0.9.0, more-itertools 10.5.0 and
    regex 2024.11.6 were installed `--no-deps`.
  - `brew install ffmpeg` installed 9.0.2.
  - The transcription subprocess rejected silence and returned empty text
    for a tone. Real speech is untested.
- **Environment:** the app was first launched from VS Code, which lacks
  Accessibility permission, so desktop control refused to start. Fatih's
  launches go through Terminal.

**Checks:**
- `ruff check .` and `ruff format --check .` pass; `git diff --check` is
  clean; `node --check` passes for app.js.
- pytest: 1024 passed, 16 failed. The 16 are the same SVR tests that fail
  for lack of scikit-learn in the GazeFollower environment.
- A headless AppKit render of the rail passed: collapsed 114×114, expanded
  12 rows, paused shows "Devam et".

**Not established:**
- The latest round (rail menu, timing settings, smile hold, sample buffer,
  Chromium fix in the app) has not been live-tested.
- Gesture thresholds are in-sample from one recording; there is no
  validation.
- Left winks are the least distinct from natural blinks.
- No 12-task comparison of head and gaze.
- Comfort and fatigue over long use.
- Other users.
- `AXEnhancedUserInterface` can affect some apps' window animations; it is
  limited to Chromium browsers.

## 2026-11-28 20:35 +03:00 — Issue #160 published; review pending

Commits `11311a8`, `efd53cd`, `4a35030`, `bdb4376` and `34e7a93` are on
`feature/desktop-head-cursor`, pushed. The PR is OPEN and UNMERGED; the CI
result was not yet known when this was written. No merge by the agent.

## 2026-11-28 21:15 +03:00 — Issue #160 follow-up: more face gestures, rail tiles restored (same PR #161)

**Request (Fatih):**
- Keep the one-button rail start, but open into the earlier two-column tiles
  rather than a list.
- Add mouth opening, and tongue-out for scrolling.
- Add any other gestures I would suggest.

**Finding:** MediaPipe's Face Landmarker exposes 52 blendshapes and no
`tongueOut`, so tongue-out cannot be detected. A second recording
(`face_gestures_check --phases extended`, `.venv/face-gestures-fatih-2.json`,
1,497,897 B, SHA-256 `543ec212…4371fd55`, 144 s, 3,426 frames, no images)
showed:

| Gesture | Recorded score | Head-pitch shift | Notes |
| --- | --- | --- | --- |
| jawOpen | 0.84–0.91 for about 2 s | up to 11° | talking at most 0.27 |
| browInnerUp | 0.94–0.96 for 0.6–1.3 s | 4–5° | appeared only when raising the brows |
| mouthPucker | 1.0 | 4–6° | talking reached 0.7+ for 0.73 s |
| mouth sideways | — | — | pulled by winks; not used |

**Fresh wink check (data not used to set the wink thresholds):**
- Right-wink phase: 6 right winks detected for 5 requested.
- Left-wink phase: 7 left winks detected for 5 requested.
- No wrong side, and no events while talking or blinking.
- False events: 1 wink while opening the mouth (now vetoed) and 4 while
  sliding the mouth sideways.

**Change:**
- **Held gestures:** mouth ≥ 0.5 held 0.5 s, pucker ≥ 0.7 held 0.8 s,
  brows ≥ 0.6 held 0.4 s.
- **Wink veto:** an eye closure during an open mouth, pucker or raised brows
  is not a wink.
- **Cursor hold:** the cursor is held while any enabled gesture is active.
- **Actions:** each of the six gestures chooses Sol tık, Sağ tık, Çift tık,
  Kaydırmayı başlat/durdur, Klavye, Menü, Kafa ortala or Kapalı. Defaults:
  mouth → scroll, brows → double click, pucker → off.
- **Head scroll from a gesture:** it takes its neutral height after the
  gesture ends.
- **Settings:** the scroll-stop choice gains mouth, pucker and brows, and
  each gesture's hold time is a setting.
- **Rail:** the expanded rail uses the two-column icon tiles again.
- **Replay on the second recording** (partly in-sample for the new
  thresholds): mouth 3/3, pucker 4, brows 8, winks 6/7. Remaining false
  events: 3 winks while sliding the mouth sideways and 1 long closure while
  moving the head.

**Checks:**
- Ruff and format pass.
- pytest: 1029 passed, 16 failed. The 16 are the SVR tests that need
  scikit-learn.
- A headless AppKit render of the rail passed: collapsed 114×114, expanded
  205×593 with 12 tiles.
- **No live test of this round yet.**

## 2026-11-28 21:45 +03:00 — Issue #160 fixes after Fatih's trial (same PR #161)

**Reported by Fatih:**
- A "NoneType object" error.
- He asked for the menu button without text.
- Smiling seemed to behave as before (the cursor slid).
- Control felt odd and not smooth.
- He asked to remove the post-calibration check.

**Cause of the error (traceback read from the app's Terminal window):**
`Toolbar.tick` computed `math.dist(point, self.mode_origin)` after a mouth
gesture had started head scrolling through `start_head_scroll`. That method
never set `mode_origin`, so desktop control stopped with
`TypeError: 'NoneType' object is not iterable`. This was my bug from the
previous round, not covered by its tests.

**Changes:**
- `start_head_scroll` sets `mode_origin` and `center_left`. A regression
  test was added.
- The menu button is icon-only, 72 px.
- Cursor-hold levels were raised to jawOpen 0.4, browInnerUp 0.55,
  mouthPucker 0.6 and smile 0.12. The hold also lasts 0.3 s after release.
- The 5-point check is skipped by default; the new `calibration_check`
  preference and its Settings switch turn it back on.

**Not established:** whether the raised hold levels fix the jerkiness, and
whether the smile hold now works for Fatih. Both await his next trial.

**Checks:** pytest 1031 passed, 16 failed (the 16 are the SVR tests that
need scikit-learn); ruff and format pass.

## 2026-11-28 20:30 +03:00 — Issue #160: diagnostics after "cursor got much worse" (same PR #161)

**Report (Fatih):**
- Scrolling worked, then stopped.
- The cursor felt less smooth, then "much worse".
- The open menu selected too fast.

The first diagnostic log went to the Terminal window only and was lost when
the window closed.

**Change:**
- Diagnostics also go to `~/.eye-tracker/desktop-diagnostics.log`.
  - Every 5 s: frames/fps, valid share, update time, magnet-lock share and
    cursor-held/hidden share.
  - Each gesture event and head-scroll transition.
  - No images and no cursor positions.
- New Settings switches:
  - "İmleç mıknatısı" (`magnet`)
  - "İfade sürerken imleci tut" (`face_hold`)
  - "Tarayıcı metin alanları" (`browser_fields`); Chromium web
    accessibility is handed back when desktop control stops or the switch
    is off.
- The open menu uses a 1.2 s dwell.

**Baseline for comparison:**
- I turned off `AXEnhancedUserInterface` in the running Brave. My
  Accessibility probe had left it on since 18:50.
- I set Fatih's preferences to `browser_fields` false, `face_hold` false and
  `magnet` true.

**Log, 20:24–20:26:**
- Camera 30.0–30.2 fps; valid share 93–100%, with one window at 62%.
- Update time p50 0.1–0.4 ms, p95 under 3.5 ms.
- Magnet locked 0–2% of ticks.
- Head scroll started and stopped by mouth opening twice.
- Smile clicks fired 4 times.

**Findings:**
- **Pucker → "Kafa ortala"** (Fatih's own setting) fired 3 times outside
  scrolling, each recentring the mapping. Pucker also occurs while talking.
  This is the likely cause of "much worse", not proven.
- **Scroll-neutral bug:** with `face_hold` off, the gesture-started head
  scroll took its neutral height 2–5 ms after the mouth opened, while the
  open mouth still shifted the head reading. It now waits for the
  expression to end, independent of the cursor-hold switch.
- After "a bit better", Fatih saw the smile drift return. That is expected:
  `face_hold` was off for the baseline. I set it back to true.
- Performance and the magnet are not implicated by these numbers.
  `browser_fields` was off during this log, so its effect is untested.

## 2026-11-28 20:40 +03:00 — Issue #160 paused; work published

At Fatih's request ("deneyleri sonra yapalım, GitHub'a yükle"), work stops
here. The branch `feature/desktop-head-cursor` is pushed and
[PR #161](https://github.com/cagriinan46/eye-tracker/pull/161) is OPEN and
UNMERGED; no merge by the agent. I closed the desktop app that I had
launched, freeing the camera.

**State on Fatih's Mac:**
- `~/.eye-tracker/desktop-preferences.json`: `face_hold` true,
  `browser_fields` false, `magnet` true; pucker is still set to "recentre"
  (his choice).
- Dictation assets are in `~/.eye-tracker/dictation`.
- ffmpeg 9.0.2 is installed via Homebrew.
- The face recordings `.venv/face-gestures-fatih-1.json` and `-2.json`
  are local and Git-ignored.

**Next, when Fatih resumes:**
1. Verify the PR state.
2. Read the newest `desktop-diagnostics.log` lines.
3. Ask Fatih to:
   - set pucker to Kapalı;
   - check the smile hold;
   - check that gesture-started scrolling no longer drifts;
   - compare "Tarayıcı metin alanları" on and off in Brave;
   - optionally run the 12 tasks in head mode, for a measured head-vs-gaze
     comparison.

## 2026-11-28 20:45 +03:00 — correction: PR #161 merged before the last fixes; follow-up PR

Verified while publishing: [PR #161](https://github.com/cagriinan46/eye-tracker/pull/161)
was **MERGED** at 2026-11-28T16:55:43Z (19:55 +03:00) as squash commit `0f7424d`,
with branch head `cd89fb0` at that time. The entries above from 21:45 onward
said the later commits went to "the same PR #161"; that is wrong.

The later commits `f11638b`, `3785a65`, `6875cf3`, `7f0763b` and `7547644`
were pushed to the merged branch, so they did not reach main. They contain:
the head-scroll crash fix, the icon-only menu, the cursor-hold levels, the
optional check, diagnostics, the switches, the scroll-neutral fix and the
pause notes.

They were cherry-picked unchanged onto `fix/160-desktop-head-followups` from
main `0f7424d`. `git diff feature/desktop-head-cursor` before this entry was
empty. A new PR carries them. The merged `feature/desktop-head-cursor` branch
was not deleted.
Published as [PR #162](https://github.com/cagriinan46/eye-tracker/pull/162) (OPEN, UNMERGED).

## 2026-11-30 12:55 +03:00 — correction: PR #162 merged; head-mode launcher

Verified: [PR #162](https://github.com/cagriinan46/eye-tracker/pull/162) is
**MERGED** (2026-11-28T17:36:12Z, squash commit `e8bd9e0`). The entry above
recorded it as OPEN. After syncing main, `git diff main
fix/160-desktop-head-followups -- experiments tests` is empty.

Fatih reported that the cursor no longer seemed head-controlled. The
diagnostic log for 2026-11-30 12:50 showed about 18 fps, against about 30 fps
in head mode: the app had been started from the Desktop launcher
`Eye Tracker.command`, which runs the default gaze model (MPIIFaceGaze), not
`--model head`. All earlier head sessions were launched by the agent with
`--model head`.

I added `~/Desktop/Eye Tracker Kafa.command`, outside the repository. It
calls the same `~/.eye-tracker/run-desktop.sh` with `--model head`. The gaze
launcher is unchanged.

## 2026-11-30 13:10 +03:00 — Issue #160: desktop stutter fix (cursor hold and head-mode eye gate)

**Report (Fatih):** desktop control "stutters a lot" in head mode.

**Diagnostic log, 2026-11-30 12:54–12:56:**
- Camera 30 fps; loop p95 under 2.5 ms.
- The cursor was **held for a facial expression 30–82% of ticks**, although
  Fatih was not deliberately gesturing.
- In several 5 s windows the valid share was 0–18%, with the cursor hidden
  up to 100%.
- Pucker (→ recentre, his setting) fired once.

The fixed hold levels came from the 2026-11-28 recordings, and on another day
his resting scores apparently sat above them. The log did not record which
expression was held, so that is inferred, not shown.

In head mode the cursor was also gated by `EyeClosure`. That returns None
when one eye looks closed, which also happens when the head turns and one eye
shrinks in the image. A None made the frame invalid and froze the cursor.

**Changes (branch `fix/160-desktop-stutter`):**
- Hold and fire levels for smile, mouth, pucker and brows are raised by how
  far the user's recent resting score sits above the recorded rest. The
  resting score is the 25th percentile of the last 300 sub-fire samples.
- A hold lasts at most 2 s.
- In head mode only a bilateral closure pauses the cursor.
- The stats log now names the expression that held the cursor (`by=`).

**Replay:** continuous replay of both recordings gives the same events as
before. Expressions were active 0% of the time in the neutral, look and
blink phases, and 10% while talking (pucker).

**Checks:** pytest 1035 passed, 16 failed (the 16 are the SVR tests that
need scikit-learn); ruff and format pass. **No live run yet.**

## 2026-11-30 23:06 +03:00 — Issue #160: per-gesture switches; a switched-off gesture is not detected

**Report (Fatih):** turning a face gesture off in Settings did not really turn
it off. With pucker set to "Kapalı" the screen still showed "Dudak büzme →
kapalı". He asked that a switched-off gesture not be detected at all, and that
every gesture have its own switch. Task approved by Fatih in this session,
stacked on `fix/160-desktop-stutter` (PR #164) because both change
`eye_gestures.py`.

**Cause (from the code):** "Kapalı" was only an action. The detector ran all
six gestures. A switched-off one still emitted events, so `perform()` showed
the "→ kapalı" hint. Its event also used up the 0.35 s refractory time, which
could swallow a real gesture right after it. The cursor hold already ignored
switched-off gestures.

**Changes (branch `fix/160-gesture-switches`):**
- Preferences: `wink_right_enabled` … `brows_enabled`. Pucker is off by
  default, with Kafa ortala kept as its action. "off" is no longer an action.
  Older saved files keep their meaning: "off" loads as switched off, and any
  other saved action as switched on.
- `wink_actions()` reports a switched-off gesture as "off". The desktop loop
  passes the switched-on set to the detector (`EyeGestures.enabled`) and never
  acts on or announces an "off" event.
- Detector: a switched-off wink, smile or held gesture emits nothing, never
  enters `active`, and its hold timer is cleared. `enabled = None` (default)
  still detects everything, so replays are unchanged.
- The "Kaydırmayı durdur" gesture is detected while a head scroll runs even if
  switched off, so a scroll can always be stopped (Fatih's choice).
- Settings: a switch in each "Yüz hareketleri" row. When a gesture is off its
  action menu and its own hold-time stepper are greyed out.
- **Deviation from the proposal:** the proposal said a switched-off gesture
  would also stop vetoing winks. The wink veto (mouth ≥ 0.3, pucker ≥ 0.5,
  brows ≥ 0.6 during a closure) was kept. It guards winks against talking and
  expressions rather than detecting those gestures, and dropping it would
  risk false clicks. Reported to Fatih; easy to remove if he prefers.

**Checks** (with `~/.virtualenvs/eye-tracker-gazefollower-20261019`, the only
local Python found with AppKit; the repo `.venv` points at a removed Homebrew
Python 3.12, and `.venv-fatih` has a NumPy missing `_multiarray_umath`):
- pytest: 1038 passed, 16 failed. The 16 are the SVR tests that need
  scikit-learn. `tests/desktop_demo`: 196 passed, 0 skipped.
- ruff check and ruff format --check pass. `git diff --check` is clean.
- **No live run.** The Settings page was not rendered.


Published as [PR #165](https://github.com/cagriinan46/eye-tracker/pull/165) (OPEN, UNMERGED; base `fix/160-desktop-stutter`), commit `91b689a`.

## 2026-11-30 23:37 +03:00 — Issue #160: one Face Landmarker in head mode (task A)

**Request (Fatih):** asked whether the stutter came from eye tracking. Answer from
the code: head mode loads no gaze model; the stutter came from the cursor holds
and the eye gate fixed in #164. But head mode runs two MediaPipe Face
Landmarkers on every frame:
- `HeadLandmarks`: 1 face, transformation matrix (head RAY).
- `BlinkStream` thread: 2 faces, blendshapes (winks, smile, mouth, pucker, brows).

Fatih approved merging them (task A) and a later rigid-landmark head-pose
experiment (task B, not started). He asked to return to two landmarkers if
one does not work well.

**Offline comparison** (matplotlib's public-domain sample portrait
`grace_hopper.jpg`, 640×480, 300 frames, same still image every frame; no
participant data, no camera):

| Setup | Median per frame | Head RAY vs current | Gesture scores vs current |
| --- | --- | --- | --- |
| Current: two landmarkers | 7.9 ms | — | — |
| One landmarker, up to 2 faces | 4.3 ms | max diff 0.60 | identical |
| One landmarker, 1 face | 3.5 ms | identical | max diff 0.21 |

The RAY difference is a constant offset after the first frame. With up to two
faces, MediaPipe re-detects every frame instead of tracking. Asked to choose,
Fatih answered that only the controlling person's face should be used,
"the one closer to the screen, or the one in the middle".

**Change (branch `perf/160-single-mediapipe`, stacked on #165):**
- `HeadLandmarks(blendshapes=True)` finds up to 2 faces and uses the largest
  (closest) face for both the RAY signal and the gesture scores. The other
  face is ignored rather than pausing gestures.
- `BlinkStream(external=True)` starts no thread; the head engine pushes each
  processed frame's blendshapes into it. Parsing is shared (`face_scores`).
- `EYE_TRACKER_DUAL_MEDIAPIPE=1` restores the two separate landmarkers. Gaze
  engines are unchanged. Session metadata records `face_landmarker`
  (`shared`/`dual`).
- Two copies of the portrait on one frame (near 300 px, far 200 or 240 px,
  either side): the near face was chosen in all 4 layouts, and only its
  blendshapes were passed on.

**Checks** (`~/.virtualenvs/eye-tracker-gazefollower-20261019`): pytest 1044
passed, 16 failed (the SVR tests that need scikit-learn); ruff check and
format pass; `git diff --check` clean.

**Not done / limitations:** no live camera run. The still image says nothing
about live jitter of the re-detected RAY. Fatih should check head-cursor
feel, gestures and `--perf-diagnostics`, and compare with
`EYE_TRACKER_DUAL_MEDIAPIPE=1` if anything feels worse. Task B (rigid-point
head pose) needs a new recording with landmarks and a preregistered criterion
before it starts.

Published as [PR #166](https://github.com/cagriinan46/eye-tracker/pull/166) (OPEN, UNMERGED; base `fix/160-gesture-switches`), commit `b0bc214`.

## 2026-11-30 23:53 +03:00 — Issue #160: live A-vs-dual check of the single Face Landmarker; Fatih keeps A

Fatih ran head mode on his Mac from the repository checkout on
`perf/160-single-mediapipe`. First the shared landmarker (A, launched
23:42), then the old two landmarkers (`EYE_TRACKER_DUAL_MEDIAPIPE=1`, launched
23:47). He recalibrated and started desktop control each time. The worker
process environment was checked: the variable was absent for A and set for
the dual run.

CPU was sampled with `ps -o %cpu` once per second for 20 s per mode, read
only, during desktop control (A 23:44:09–23:44:29, dual 23:48:44–23:49:04).
Stats are the medians of the 5 s windows in `~/.eye-tracker/desktop-diagnostics.log`
(A: 35 windows 23:43:54–23:46:45; dual: 16 windows to 23:50:05).

| | A (one landmarker) | Dual (two landmarkers) |
| --- | --- | --- |
| Camera worker %CPU | **21** mean (20–22) | **41** mean (29–46, median 43) |
| App UI %CPU | 25 | 14 |
| Frame rate, median (min) | 30.1 (29.5) fps | 30.1 (29.9) fps |
| Desktop update p95, median | 2.6 ms | 2.7 ms |
| Cursor held, median | 11 % | 11.5 % |
| Valid frames, min | 100 % | 100 % |
| Gesture events logged | 30 | 9 |

- The worker CPU halves with one landmarker, consistent with the offline
  4.3 vs 7.9 ms per frame. The app UI CPU depends on what was on screen and
  is not a comparison.
- Fatih's report: A "gayet güzel geldi". In dual mode the cursor seemed to
  move jerkily ("kasa kasa"); with one landmarker it did not.
- **Not measured:** the 5 s stats show no difference. They are averages and
  do not capture frame-to-frame timing irregularity. A plausible but unproven
  cause is the two landmarkers competing for CPU in the same process, which
  makes head-frame completion uneven. The order was fixed (A first) and
  Fatih knew which mode ran, so expectation and order may have played a part.
  A blinded run of both modes with `--perf-diagnostics` would settle it; it
  was offered and not requested.
- Each CPU sample is one 20 s window per mode at different moments of use.

**Decision (Fatih):** continue with A, the shared landmarker. The dual path
stays available through `EYE_TRACKER_DUAL_MEDIAPIPE=1`. PR #166 is still open
and pending review. Task B (rigid-landmark head pose) is not started; its
design and criteria were proposed, not approved.

## 2026-12-01 00:00 +03:00 — Issue #160: user-adjustable desktop magnet strength

**Report (Fatih):** the magnet pulls too strongly. In Brave it pulls the cursor
onto the address bar, so the tabs above cannot be opened. He asked for the
strength to be a user setting. Task approved by Fatih, with Orta as the
default, before B (rigid-landmark head pose).

**Cause (from the code, not observed in Brave):** `RingMagnet` pulls to a
verified control's centre once that control's edge has stayed within 45 px
for 0.22 s. Chromium tabs are probably not magnet targets (compare Issue
#116), so on a tab the nearest target is the address bar just below. A
read-only accessibility read of Brave's toolbar geometry was attempted and
failed: the agent's process is not Accessibility-trusted. The distances below
are a Chromium-like estimate.

**Changes (branch `feature/160-magnet-strength`, stacked on #166):**
- `magnet_strength` preference: `off` / `weak` (15 px, 0.40 s) / `medium`
  (30 px, 0.30 s, default) / `strong` (45 px, 0.22 s, the original). It
  replaces the `magnet` switch. A saved `false` loads as `off`, `true` as
  `medium`.
- `RingMagnet.configure(strength)` sets the radius and dwell. Changing the
  level drops a pending pull.
- The aim ring keeps a fixed 45 px radius (`RING_RADIUS`). The stats log
  names the level (`magnet=`).
- Settings: a four-way segmented control replaces the switch.
- **Deviation from the proposal:** it said Zayıf and Orta would not pull in a
  tab/address-bar layout. With tabs about 34 px tall and the bar a few pixels
  below, a tab's centre is about 23 px from the bar. So Orta still pulls from
  a tab's lower part, and only Zayıf never pulls from a tab. The tests encode
  this and it was reported to Fatih.
- Ruff caught an undefined `radius` in the ring setup before commit; it would
  have crashed desktop-control start. That path has no unit test.

**Checks** (`~/.virtualenvs/eye-tracker-gazefollower-20261019`): pytest 1052
passed, 16 failed (the SVR tests that need scikit-learn); ruff check and
format pass; `git diff --check` clean. **No live run**; the Settings page was
not rendered.

Published as [PR #167](https://github.com/cagriinan46/eye-tracker/pull/167) (OPEN, UNMERGED; base `perf/160-single-mediapipe`), commit `84a56f8`.

## 2026-12-01 00:09 +03:00 — correction: #165 and #166 merged into stacked branches, not main; carried by #167

Verified on GitHub:
- [PR #164](https://github.com/cagriinan46/eye-tracker/pull/164) **MERGED**
  into `main` at 2026-11-30T20:13:04Z as squash `65da7c6`.
- [PR #165](https://github.com/cagriinan46/eye-tracker/pull/165) **MERGED**
  at 20:13:20Z as `a6d229f`, but into `fix/160-desktop-stutter`, not `main`.
- [PR #166](https://github.com/cagriinan46/eye-tracker/pull/166) **MERGED**
  at 20:54:24Z as `8b800b9`, but into `fix/160-gesture-switches`, not `main`.

They had not been retargeted to `main` first. `main` therefore has neither the
per-gesture switches nor the shared Face Landmarker (`git grep` on
`origin/main`: no `pucker_enabled`, no `EYE_TRACKER_DUAL_MEDIAPIPE`).
Earlier entries recording them as pending review are now superseded by this.

`main`'s tree equals `4539fb5` (`git diff origin/main 4539fb5` empty), which is
an ancestor of `feature/160-magnet-strength`. A plain merge showed false
conflicts because #164 was squashed. `main` was therefore merged into the
branch with `-s ours` (`58b92c9`; tree unchanged; no conflicts against `main`
afterwards). With Fatih's approval, PR #167 was retargeted to `main`; it now
carries #165, #166 and the magnet strength. The merged stacked branches were
not deleted.

## 2026-12-01 00:14 +03:00 — Issue #160: hold the cursor during a wink and rewind the wink click

**Report (Fatih):** with magnet strength in place, things are "biraz daha iyi".
But when he tries to wink his right eye, the cursor moves. He approved a quick
fix first, then experiment B (rigid-landmark head pose, design still to be
approved).

**Measurement** (replay of `.venv/face-gestures-fatih-1.json` and `-2.json`
through `EyeGestures`, aggregates only; recording 1 has pitch only; angles are
the ANGLES signal, not RAY):
- Peak head-angle shift during a detected wink, from a median baseline
  0.4–0.0 s before the closure:

  | Wink | Yaw | Pitch | Events |
  | --- | --- | --- | --- |
  | Right | 0.9° | 1.5° (max 2.7°) | 7 yaw / 14 pitch |
  | Left | 1.8° | 2.3° (max 4.8°) | 9 / 18 |

- Profile against a baseline 0.6–0.3 s before the closure:

  | Time from closure start | Yaw | Pitch |
  | --- | --- | --- |
  | −0.3 s | 0.2° | 0.3° |
  | −0.1 s | 0.4° | 0.6° |
  | 0 | 0.6° | 0.6° |
  | +0.2 s | 0.8° | 1.3° |

  About half of the shift happens before the closure reaches the 0.45 start
  level.
- A hold-only fix therefore freezes an already displaced cursor; the click
  point also needs to move back.

**Threshold sweep:** right lean 0.07–0.15, left −0.12/−0.15, after 1/3/5
samples. Hold share in wink phases versus other phases: from 31.8 % / 6.5 %
down to 16.4 % / 2.3 %. Chosen: right = wink sensitivity threshold (0.07 at
Orta), left −0.12 (just beyond the natural-blink lean of −0.11), after 3
samples.

| Phase | Hold share |
| --- | --- |
| Right winks | 28 % |
| Left winks | 32 % |
| Natural blinks | 0 % |
| Neutral | 2 % |
| Talking | 2 % |
| Head movement | 8 % |
| Smile | 1 % |
| Mouth open | 8 % |
| Mouth sideways | 27 % |

These rules come from the same two recordings they are evaluated on, so they
are not independent evidence.

**Changes (branch `fix/160-wink-hold`, based on PR #167's branch):**
- `EyeGestures.active` gains `wink_right`/`wink_left` while a closure leans
  that way. The desktop's existing expression hold then applies: the face_hold
  switch, the 2 s cap and the 0.3 s release. A switched-off wink never holds.
- `MacOSDesktop.cursor_trail` keeps the shown cursor positions. The wink click
  point (`wink_point`) is the shown cursor 0.2 s before the closure was
  detected (`WINK_REWIND_SECONDS`); the posted click moves the cursor there.
  False holds only pause the cursor and never move it back.

**Checks:** pytest 1055 passed, 16 failed (the SVR tests that need
scikit-learn); ruff check and format pass; `git diff --check` clean. **No live
run.**

Published as [PR #168](https://github.com/cagriinan46/eye-tracker/pull/168) (OPEN, UNMERGED; base `main`, after #167), commit `b48b59b`.

## 2026-12-01 00:26 +03:00 — Issue #169: rigid-landmark head pose experiment prepared (no data)

**Trigger (Fatih):** with #168 he still saw the cursor move when winking, and
winking while pointing at the top left moved it toward the bottom right. He
asked to try B. Issue
[#169](https://github.com/cagriinan46/eye-tracker/issues/169) was created.

**Design changes from the earlier proposal**, all made before any data:
- Expressions are recorded at five head poses, not only the centre, because of
  his corner observation.
- Winks are included.
- The rule needs two sessions.
- Pucker is left out; it is off by default.

**Added (`experiments/rigid_head_pose/`):**
- `protocol.py` (frozen): the poses, the segments, the 14 rigid landmark
  indices and the blendshapes.
- `record.py`: a guided full-screen recording. It saves landmarks, the matrix
  and blendshapes to a local `.npz`, with no images. It refuses to overwrite.
- `analysis.py`: MP, RIGID (Kabsch) and NOSE are each mapped to px by an
  affine fit on the five neutral medians. It computes the event shift (baseline
  0.6–0.2 s before onset), the neutral jitter, the valid share and a
  per-session and overall verdict.
- `README.md`: the preregistration and run instructions.

**Privacy:** this recorder, unlike the earlier face-gesture recorder, saves
face landmarks. Files stay in the ignored `.venv/`. They are never committed or
sent, and only aggregates are reported. This is called out for Fatih's
confirmation before recording.

**Checks:**
- Synthetic recordings give PASS with only flexible landmarks moving and a 3°
  MP pitch bias (MP 105 px, RIGID 9 px). They give FAIL when half of the rigid
  set moves.
- Kabsch recovers a known rotation.
- Real MediaPipe output on matplotlib's sample portrait works: an 8° image
  rotation reads as an 8.7° rigid roll, with yaw and pitch under 0.3°.
- pytest 1063 passed, 16 failed (the SVR tests that need scikit-learn); ruff
  check and format pass.

**Not done:** no session recorded and no participant data opened. The branch
is built on #168's branch and targets `main`: merge #167, then #168, then this.

Published as [PR #170](https://github.com/cagriinan46/eye-tracker/pull/170) (OPEN, UNMERGED; base `main`, after #167 and #168), commit `69e673a`.

## 2026-12-01 00:35 +03:00 — correction: PR #167 merged into main

Verified: [PR #167](https://github.com/cagriinan46/eye-tracker/pull/167) is
**MERGED** into `main` at 2026-11-30T21:17:45Z as squash `612a532`. This time
it went to `main`. It brings the per-gesture switches (#165), the single Face
Landmarker (#166) and the magnet strength. `git diff origin/main
origin/feature/160-magnet-strength` is empty.

The squash made #168 and #170 show false conflicts. `main` was merged into
`fix/160-wink-hold` with `-s ours`, which leaves the tree unchanged (that
branch already contained #167). That branch was then merged into
`experiment/169-rigid-head-pose`. Neither branch shows conflicts against
`main` any more. Merged feature branches were not deleted.

## 2026-12-01 00:45 +03:00 — correction: PR #168 merged into main

Verified: [PR #168](https://github.com/cagriinan46/eye-tracker/pull/168) is
**MERGED** into `main` at 2026-11-30T21:33:40Z as squash `1573dd6`. `git diff
origin/main origin/fix/160-wink-hold` is empty.

PR #170 then showed conflicts in CURRENT_STATE and WORK_LOG again. Cause: the
repository squash-merges, and #170 was built on #168's branch. The squash
commit is new to #170's history, so Git saw the same documentation edits twice.
`main` was merged into `experiment/169-rigid-head-pose` with `-s ours`, which
leaves the tree unchanged. #170 is the last stacked branch; new branches will
start from an updated `main` after the previous PR merges.

## 2026-12-01 13:55 +03:00 — Issue #160: wink rewind guard and desktop diagnostics

**Report (Fatih, 13:50):** in Brave, on YouTube, the keyboard does not open
again. What worked yesterday does not work today, and gestures are detected
late or not at all.

**Checked:**
- The keyboard and reveal code (`macos_keyboard.py`, `macos_toolbar.py`) is
  unchanged since `e8bd9e0` (2026-11-30). His saved preferences still have
  `browser_fields` on; the old `magnet: true` loads as Orta.
- The log of the 13:46–13:49 session:
  - 30 fps and 100 % valid frames.
  - Gestures fired: 3 right winks and 3 smiles.
  - The cursor was held for a smile in up to 45 % of a 5 s window.
  - One 13 s window had 202 ticks (normally about 275 per 5 s). Fatih says the
    app's settings or menu was open then, so it is not a fault.
- There were no errors or tracebacks in the log.

**Likely cause (inferred, not observed):** the #168 wink click goes to the
cursor position 0.2 s before the closure. That assumes a still cursor. A
wink right after gliding onto the search field clicks outside it, so the
field never takes focus and no keyboard opens. Smiles may also be firing less
often because the #164 adaptive levels rise with a higher resting score. The
log could not show this.

**Changes (branch `fix/160-wink-rewind-guard-diagnostics`, from `main`; not
stacked):**
- `rewound_point` returns the current cursor when the cursor moved more than
  `WINK_REWIND_MAX_PX = 60` px in the rewind window. A wink alone is about
  30 px.
- `logger.info` lines are added for:
  - each action (gesture, action, click point, shown cursor, rewind distance);
  - the automatic keyboard reveal after a click (opened or not, the
    `FocusKeyboard.reason`, the duration);
  - main-loop gaps of at least 0.5 s.
- Stats lines gain `level_shift=` (current adaptive shifts) and `peak=` (peak
  scores per 5 s) from the new `EyeGestures.levels()`.

**Checks:** pytest 1066 passed, 16 failed (the SVR tests that need
scikit-learn). `test_unigaze::test_cancelled_startup_reaps_worker_and_nested_child`
failed once with `PermissionError` from `killpg`; it passed in 4 reruns, with
and without this change. Ruff check and format pass; `git diff --check` is
clean. **No live run.**

**Next:** Fatih uses Brave and YouTube again with this build. The new log lines
should then show whether the click lands in the field and why the keyboard
does or does not open.

Published as [PR #171](https://github.com/cagriinan46/eye-tracker/pull/171) (OPEN, UNMERGED; base `main`), commit `d2fd27e`.

## 2026-12-01 14:12 +03:00 — Issue #169: session A recorded; Amendment 1 (winks only) before any outcome

Fatih reported more wink drift with the #171 build. The new log lines
(13:58–14:01) show:
- Wink clicks land within 0–14 px of the shown cursor (one at 45 px), so the
  rewind is not the problem; the drift comes from the head signal itself.
- The keyboard opened when a smile click hit the YouTube search box
  (`AXComboBox`). The other clicks hit links, checkboxes or page groups.
- Smile peaks were 0.46–0.57 against a 0.5 fire level, which explains the
  missed and late smiles. Adaptive shifts were 0.

He chose to run B now. The app was closed and the checkout was switched to
`experiment/169-rigid-head-pose`.

Session A, `.venv/rigid-head-pose-fatih-A.npz` (local only, 28.9 MB), was
recorded at about 14:05–14:10 in a library. Data-quality check only:
- completed; 5415 frames at a median 33.7 ms; 1920×1080 camera frames;
- face and matrix found in 100 % of frames; all 30 segments present;
- events: right wink 8 (none at the top right), left wink 19, brows 13,
  smile 1, mouth open 0;
- smile and mouth-open peaks stayed below 0.5, and the recorder's wording was
  weaker than the 2026-11-28 recorder's.

Fatih chose to focus on winks for now. **Amendment 1** in the README: the
pooled shift uses wink events only; smile, mouth open and brows are
descriptive. No shift, jitter or verdict was computed before the amendment,
and session A counts. The synthetic test now expects 30 pooled events. The
rigid_head_pose tests pass; ruff check and format pass.

Next: session B, at least 10 minutes after A.

**Correction (14:16):** the entry above says the rigid_head_pose tests passed.
They did not. Commit `4dc6798` was pushed with one failure, because the
command chain did not stop on it. `EXPRESSIONS` was derived from `PRIMARY`, so
narrowing `PRIMARY` also dropped the smile and mouth-open events from the
descriptive report.

`EXPRESSIONS` now lists all five expressions explicitly. After the fix:
rigid_head_pose 8 passed; full suite 1063 passed, 16 failed (the SVR tests
that need scikit-learn); ruff check and format pass. No outcome was computed
at any point.

## 2026-12-01 14:26 +03:00 — Issue #160: nose-tip pointer option for head mode

Fatih approved adding a nose-tip pointer after the #169 exploratory result.

**Changes (branch `feature/160-nose-pointer`, from `main`):**
- `head_signal` preference: `ray` (default) or `nose`. Settings → "Kafa imleci
  kaynağı" offers Kafa yönü / Burun ucu, with a note on body movement and
  recalibration.
- `HeadLandmarks(signal=...)`: `nose` returns the controlling face's landmark 1
  (x, y) as the 2D feature. Everything downstream is unchanged: Ridge, One
  Euro, recentring, gestures and blendshapes.
- The runtime passes the preference to `CameraModel(head_signal=...)` at camera
  start. It reaches the worker as the 5th argument to
  `HeadEngine(signal=...)`. The metadata records `pointer_signal`.
- A change takes effect at the next camera start and calibration. Calibration
  is per camera start anyway.

**Checks:**
- Tests: the controlling face's nose tip is used; an unknown signal is
  rejected; the preference reaches the worker.
- Real-MediaPipe smoke test on matplotlib's sample portrait: both signals are
  valid and the gesture blendshapes still come from one face.
- pytest 1065 passed, 16 failed (the SVR tests that need scikit-learn); ruff
  check and format pass; `git diff --check` clean.

**Not done:** no live run.

Published as [PR #173](https://github.com/cagriinan46/eye-tracker/pull/173) (OPEN, UNMERGED; base `main`), commit `e102c63`.

## 2026-12-01 14:30 +03:00 — Issue #169: session B and the preregistered result (FAIL); NOSE exploratory

Session B, `.venv/rigid-head-pose-fatih-B.npz` (local only), ran about
14:14:54–14:19:12. Data quality:
- completed; 5407 frames; face found in 100 %; all 30 segments present;
- wink events: right 7 (none at the top left or top right), left 15; brows 13;
  no smile or mouth-open events.

**Deviation found before the analysis was run:** the break was about 5 minutes,
not the preregistered 10. The agent had told Fatih that B could start at once.
It was decided, without seeing outcomes, to count B and report the deviation.
The recorder also stored the save time as `started_local`; this is fixed for
future sessions (real start plus `saved_local`).

**Preregistered analysis** (run once on A and B):

| Session | MP | RIGID | NOSE (descriptive) |
| --- | --- | --- | --- |
| A | 100.1 px | 88.0 px (−12 %) | 37.8 px |
| B | 81.0 px | 75.2 px (−7 %) | 47.2 px |

These are pooled wink shifts. The rule needed RIGID ≤ 0.5 × MP, so both
sessions fail and the overall result is **FAIL**. Jitter was 20–27 px for all
signals, and all were valid in 100 % of frames.

**Exploratory, after the verdict:**
- Calibration RMS was 158–221 px for every signal. The bottom dots were
  pointed at with the same head pitch as the centre (MP about +20°, against
  +5–13° at the top), so the vertical scale is poorly determined.
- Calibration-free check, wink shift as a share of each signal's left–right
  pose span:

  | Signal | A | B |
  | --- | --- | --- |
  | MP | 11.5 % | 10.5 % |
  | RIGID | 9.0 % | 8.1 % |
  | NOSE | 4.1 % | 5.0 % |

- RIGID moves about as many degrees as MP during a wink (2.0–2.5°).

Recorded in `experiments/rigid_head_pose/RESULTS.md`.

**Decision needed (Fatih):** whether to add a NOSE pointer option to the desktop
head mode, as a separate task, and how to compare it with RAY. Nothing in the
desktop changed.

## 2026-12-01 14:40 +03:00 — correction: PR #170 merged before the results; follow-up PR

Verified: [PR #170](https://github.com/cagriinan46/eye-tracker/pull/170) was
**MERGED** into `main` at 2026-11-30T21:39:12Z (00:39 +03:00) as squash
`1cd1d77`. That was before session A. These later commits on the branch did
not reach `main`:
- Amendment 1;
- the `EXPRESSIONS` fix;
- the recorder metadata fix;
- RESULTS.md and their log entries.

`main` equals the branch at `70a448f`. `main` was linked with `-s ours`, which
leaves the tree unchanged, and a new PR carries the remaining commits.

## 2026-12-01 14:47 +03:00 — Issue #160: nose tip fixed as the head pointer; Settings switch removed

After trying Burun ucu live, Fatih decided: "burun iyi". The cursor is
controlled with the nose for now, and he will say if it should change back. He
asked to remove the switch from Settings.

**Changes (same branch, PR #173):**
- `runtime.HEAD_POINTER_SIGNAL = "nose"` is passed to the worker at camera
  start. `ray` is still supported by the worker and restores the #156 head
  pose.
- The `head_signal` preference and the Settings section are removed. A saved
  `head_signal` from the short-lived switch is ignored on load.
- Tests: head mode passes `nose`, and an old saved `head_signal` loads
  without error.

**Correction (14:52):** merge commit `a9157b3` was pushed with two Ruff E402
errors. The constant sat between imports in `runtime.py`, and the check's exit
code was lost by piping it into `tail`. The constant now follows the imports.
`ruff check .` and `ruff format --check .` exit 0; pytest 1068 passed, 16
failed (the SVR tests that need scikit-learn).

## 2026-12-01 14:55 +03:00 — merge record: PR #171; doc conflicts resolved

Verified: [PR #171](https://github.com/cagriinan46/eye-tracker/pull/171) is
**MERGED** into `main` (2026-12-01T11:38:46Z eb074c5): the wink rewind guard and the diagnostics.
PRs #172 (this branch) and #173 conflicted with it only in WORK_LOG and
CURRENT_STATE, because each appended entries. `main` was merged into both
with a normal merge, keeping every entry in time order. No code conflicted.

## 2026-12-01 15:00 +03:00 — merge record: PR #172

Verified: [PR #172](https://github.com/cagriinan46/eye-tracker/pull/172) is
**MERGED** into `main` (2026-12-01T11:51:19Z e0733de): the #169 Amendment 1, the RESULTS
(preregistered FAIL) and the recorder fix. PR #173 then conflicted only in
WORK_LOG and CURRENT_STATE. `main` was merged in, and the entries of both
branches were ordered by time.

## 2026-12-08 — merge record: PRs #173, #174, #175

Verified on GitHub: [PR #173](https://github.com/cagriinan46/eye-tracker/pull/173)
(nose-tip pointer) is **MERGED** (2026-12-01T11:56:02Z, 30f03b2).
[PR #174](https://github.com/cagriinan46/eye-tracker/pull/174) (head controls)
and [PR #175](https://github.com/cagriinan46/eye-tracker/pull/175) (setup,
preferences, command rail) are **MERGED** (2026-12-02, 895eb66 and 46ddd15).
The CURRENT_STATE row that said "PR #173 pending review" is corrected by a new
row; the old row is kept.

## 2026-12-08 — Issue #176: desktop cursor posts mouse-moved events

**Report (Fatih):** with the head cursor, YouTube's player controls did not
appear at the bottom of the video, the auto-hidden Dock did not open at the
bottom edge, and in Mission Control (F3) the Spaces bar at the top did not
expand, so desktops could not be switched. "Bilgisayar onu tam bir imleç gibi
algılamıyor."

**Cause:** `MacOSDesktop.display()` moved the cursor with
`CGWarpMouseCursorPosition`. That repositions the cursor without a mouse-moved
event. Browser `mousemove`, the Dock, Mission Control and hot corners react
to mouse-moved events, so they never saw the cursor arrive. The cursor could
reach the edges (`desktop_point` clamps to `size - 1`), and the ring and hint
panels already ignore mouse events, so neither was the cause.

**Change (approved by Fatih, branch `fix/desktop-cursor-mouse-moved`):** new
`move_cursor(point, previous)` in `experiments/desktop_demo/macos_desktop.py`
posts a `kCGEventMouseMoved` event at `kCGHIDEventTap` with the delta fields
set. If the event cannot be created it falls back to the warp, as before.
The brief warps before clicks and scrolls in `macos_toolbar.py` are
unchanged. No new dependency or permission: clicks already use `CGEventPost`.
The cursor is not moved while a physical button is held, so no drag event is
needed.

**Tests:** three synthetic tests in `tests/desktop_demo/test_pointer_display.py`
(event posted with deltas, warp fallback and its error, no move when the cursor
is unchanged).
- `.venv` in this checkout has no interpreter, so the suite ran with the head
  launcher runtime: `.airdrop-runtime/head/bin/python -m pytest -q -p no:cacheprovider`.
  Result: 1105 passed, 16 failed. All 16 failures are the SVR tests
  (`tests/gaze/test_svr_calibration.py` 13, `tests/test_live_svr_demo.py` 3),
  which need scikit-learn, missing from that runtime (the same failures as on
  2026-12-01).
- `uvx ruff check .` passed, `uvx ruff format --check .` reported 419 files
  formatted, and `git diff --check` was clean.

**Not verified:** there has been no live run. Whether the Dock, hot corners and
the Spaces bar react to posted events can only be checked on the Mac. Fatih's
live check of YouTube controls, the Dock, the F3 Spaces bar, and unchanged
clicks and scroll is the remaining acceptance step.

**Publication:** commit 1ccec2a on `fix/desktop-cursor-mouse-moved`, [PR #177](https://github.com/cagriinan46/eye-tracker/pull/177) open, pending human review and Fatih's live check.

## 2026-12-08 — merge record: PR #177; live check of the hover fix

Verified on GitHub: [PR #177](https://github.com/cagriinan46/eye-tracker/pull/177)
is **MERGED** into `main` (2026-12-08T11:50:42Z, squash 3f8ac79, by
MFatihErdemir). It contains the code change (1ccec2a) and the PR-number record
(ab6b2aa).

**Live check (Fatih, 2026-12-08):** after trying the branch, Fatih reported
"güzel çalışıyor". He did not confirm the four checks (YouTube controls, Dock,
F3 Spaces bar, clicks and scroll) one by one, and nothing was measured. This
note was committed as e96f431 on `fix/desktop-cursor-mouse-moved` 14 s after
the merge, so it is not on `main`. It is carried here instead.

**Process note:** the follow-up below was first committed on local `main`,
because the checkout had moved to `main` after the merge. The push was
rejected by the branch rule, so nothing reached `origin/main`. The commit was
moved to `fix/176-keyboard-web-accessibility`, and local `main` was reset to
`origin/main`. The old branch `fix/desktop-cursor-mouse-moved` keeps only
e96f431, whose content is here. It can be deleted once this PR is merged.

## 2026-12-08 — Issue #176 follow-up: keyboard regression and a free rail keyboard

**Report (Fatih, after the hover fix):** "youtubeda klavye açılmıyor". At noon,
on the old code, it had closed before he reached it; now it did not open at all.
He also asked for the right rail's keyboard to open in any case, because in
Spotify clicking the rail button did nothing: no text field was detected.

**Evidence (`~/.eye-tracker/desktop-diagnostics.log`, keyboard lines and nearby
action lines only):**
- At 15:03 (old code), left clicks at about (540–650, 150), the YouTube search
  box, opened the keyboard on `AXComboBox` four times.
- At 20:10 (with the hover fix), four clicks in the same area gave `no_focus`.
  A click on the Brave address bar (native browser UI) still opened the keyboard
  on `AXTextField`.

**Likely cause, not proven live:** Chromium automatically turns accessibility
off after at least three user input events within 30 s with no accessibility
request (`browser_accessibility_state_impl.cc`), and an accessibility request
turns it back on. `WebAccessibility` asked each browser process only once.
Before the hover fix the cursor was warped, so Chromium saw no mouse events
between clicks. Now it sees about 30 mouse-moved events per second.

**Changes (approved by Fatih; branch `fix/176-keyboard-web-accessibility`, new PR #178 because #177 was already merged):**
- `WebAccessibility.update` repeats the request to the frontmost
  Chromium-based app about every 1 s (the existing 0.4 s screen check, rate
  limited). It sets `AXManualAccessibility` (Electron) and
  `AXEnhancedUserInterface`, and reads `AXFocusedUIElement`, which counts as
  accessibility use. A 0.1 s messaging timeout keeps a hung app from blocking
  the loop. `disable_all` clears both attributes.
- `chromium_based(app)` replaces the bundle-ID list. Fatih asked whether
  Chromium apps must always be added by hand; now they need not be. An app
  counts as Chromium-based when its bundle has a `* Helper (Renderer).app`,
  either in `Contents/Frameworks` (Electron, CEF) or under
  `*.framework/Versions/*/Helpers` (Chrome, Brave). The old list stays as a
  fast path. A read-only check on this Mac:
  - True: Spotify, Brave, Chrome, VS Code, Claude.
  - False: Safari, Notes, WhatsApp.
  - Effect: Electron apps in front also get accessibility turned on, which may
    cost them some CPU. All of this stays under the existing Tarayıcı metin
    alanları switch.
- The free keyboard: the rail's Klavye button and the keyboard gesture call
  `reveal(any_app=True)`. When no writable text field is focused, the keyboard
  opens at the pointer and types into the frontmost app (`target = (pid,
  None)`).
  - It shows the hint "Metin alanı görülmedi. Tuşlar öndeki uygulamaya gider."
  - It follows the frontmost app.
  - When a text field becomes focused, it switches to the normal keyboard.
  - It never opens over or stays on a detected password field.
  - It does not read the field: suggestions come from the typed letters only,
    and no words are learned, because an unseen field might be a password.
  - The automatic open after a click stays limited to text fields.
- Normal keyboard (`sync()`):
  - Focus on another text field now moves the keyboard to that field instead
    of closing it.
  - An empty focus (`no_focus`) keeps the keyboard open while the same app is
    in front. This may be the noon "closed before I reached it", which is
    unconfirmed.
  - Focus on a non-text element still closes it, as before.
- Risk: with no field focused, the free keyboard's keys can act as app
  shortcuts. In Spotify the space bar plays or pauses; on YouTube, `k` and `f`
  control the video.

**Tests:**
- The old test asking each process exactly once was replaced by a test of the
  repeated request.
- New tests cover renderer-helper detection, the free keyboard (opens, stays,
  follows the app, switches to a field, password), momentary empty focus, and
  free-mode suggestions with no learning.
- `.airdrop-runtime/head/bin/python -m pytest -q -p no:cacheprovider`: 1109
  passed, 16 failed. The failures are the same SVR tests, which need
  scikit-learn.
- `uvx ruff check .` passed, `uvx ruff format --check .` reported 419 files
  formatted, and `git diff --check` was clean.

**Not verified:** no live run. The Chromium auto-disable explanation is a
hypothesis from the log pattern and the Chromium source. Fatih's live check
(YouTube search keyboard opens and stays; Spotify search typed through the
rail keyboard; the hover fixes still work) is pending.

## 2026-12-08 20:40 +03:00 — Issue #176: live results, and the keyboard closes only on a click outside

**Live (Fatih, new branch code, Brave started normally, ~20:28):** the rail's
free keyboard opened ("o iyi olmuş"). The YouTube search keyboard still did
not open. In the log, five clicks on the search box at about (540–705,
127–155) all gave `no_focus`, so the 1 s keep-alive was not enough.

**Diagnostic test (no code change):** at my suggestion Fatih quit Brave and
reopened it with `open -a "Brave Browser" --args --force-renderer-accessibility`.
YouTube search then opened the keyboard twice (20:36:19 and 20:36:27,
`AXComboBox`). This confirms that the missing piece was web accessibility
being off. The keep-alive alone does not hold it on. Fatih then reported that
the keyboard opened but closed again before he reached it with the cursor.

**Likely cause of the closing, not proven:** an open keyboard closed as soon
as the reported focus was not a text field (`role=...`). YouTube shows a
suggestion list under the search box. With real mouse-moved events, passing
over it highlights entries, and Chromium may report the highlighted entry as
the focus.

**Change (within the approved keyboard task):**
- `FocusKeyboard.sync(clicked=False)` now closes the keyboard only in these
  cases:
  - focus on a password field;
  - another app in front;
  - after a click outside the keyboard (`clicked=True`) onto something that is
    not a text field. An empty focus never closes it.
- A focus change without a click keeps the keyboard. Typing then goes to the
  same app, as before.
- `Toolbar.click` does not schedule the after-click check for clicks on the
  keyboard panel (`FocusKeyboard.covers`). After a click elsewhere,
  `pending_actions` calls `sync(clicked=True)` on an open keyboard.
- Every close is logged as `keyboard closed: <reason>`, so the next run shows
  why.

**Tests:**
- Updated the momentary-focus test and added a toolbar test: a click on the
  keyboard does not close it, and a click outside triggers the check.
- `.airdrop-runtime/head/bin/python -m pytest -q -p no:cacheprovider`: 1110
  passed, 16 failed. The failures are the same SVR tests, which need
  scikit-learn.
- `uvx ruff check .` passed. `uvx ruff format --check .` first reported one
  file to reformat (`macos_keyboard.py`); after `uvx ruff format .` it passes.
- `git diff --check` was clean.

**Still open:** keeping web accessibility on without the Brave start flag. The
keep-alive stays in the code, because it is harmless and may help Electron
apps, but it did not suffice for Brave. A Brave start with
`--force-renderer-accessibility` (for example a launcher) is the working
option. Setting that up on Fatih's Mac is his decision. No live run of the
close rule yet.

## 2026-12-08 21:00 +03:00 — Issue #176: close rule confirmed live; cause corrected; page wake on click

**Live (Fatih, Brave with `--force-renderer-accessibility`):** "tamam oldu".
- 20:42:45: the keyboard opened on YouTube search. At 20:42:58 it closed with
  `click outside (role=AXWebArea)`.
- 20:43:27: it opened again. At 20:43:49 it closed with
  `click outside (role=AXGroup)`.
- The keyboard now stays open until a click outside it. The passive focus
  changes behind the hover explanation were not logged, so that explanation
  is still unconfirmed.

**Fatih's observations:**
- Chrome has the same problem as Brave.
- Spotify opens the keyboard directly.
- He wants this to work for Çağrı after a pull, without a special Brave
  launcher. In-app approach approved.

**Correction to the earlier entries:** an agent read the current Chromium
source.
- `content/browser/accessibility/browser_accessibility_state_impl.cc` at
  HEAD has **no** "≥3 input events in 30 s" auto-disable. That rule, from an
  earlier search result, belongs to an older Chromium.
- Its only disabling is for WebContents hidden at least 5 min (±20 s), behind
  `features::kProgressiveAccessibilityPhase2`.
- Accessibility is added in stages through the `OnPropertiesUsed*` hooks. The
  web page mode is added when the page content is queried.
- `--force-renderer-accessibility` installs a fixed complete mode.
  `chrome_browser_application_mac.mm`, which handles `AXEnhancedUserInterface`,
  could not be read (HTTP 503).
- The earlier statement that mouse-moved events made Chromium turn
  accessibility off is therefore **not supported**. The new working hypothesis,
  also unproven: the page part is never switched on unless the page itself is
  queried.
- Why the warp-era 15:03 run worked is not explained.

**Change (same approved task and branch):**
- `WebAccessibility.wake(app, point)` repeats the request at once and asks the
  app what lies under the click point (`AXUIElementCopyElementAtPosition`).
  That is a query into the page content. It logs only the hit role and the
  error code.
- After a click, if the keyboard finds `no_focus` in a Chromium-based app, the
  toolbar wakes the page under the click point. It then looks once more after
  0.3 s. The log line carries `(retry)`.
- `FocusKeyboard.focused()` also asks the frontmost app directly when the
  system-wide query returns nothing.
- The per-second keep-alive does not hit-test, to avoid blocking the 30 fps
  loop.

**Tests:**
- Added a retry test (one retry, only on `no_focus`) and a wake hit-test test.
- `.airdrop-runtime/head/bin/python -m pytest -q -p no:cacheprovider`: 1112
  passed, 16 failed. The failures are the same SVR tests, which need
  scikit-learn.
- `uvx ruff check .` passed, `uvx ruff format --check .` reported 419 files
  formatted, and `git diff --check` was clean.

**Pending:** Fatih's live check with Brave and Chrome started **normally**.
The log will show `web accessibility wake: hit …` and
`keyboard after click: … (retry)`.

**Fatih's alternative idea:** real mouse events only near the top and bottom
of the screen, and the old warp in the middle. Not implemented.
- It would keep the Dock, the menu bar and the Spaces bar working.
- It would lose hover in the middle of the screen, including YouTube's player
  controls outside full screen.
- If the cause is not mouse events, it may not help the keyboard at all.
- This is to be decided after the live check.

## 2026-12-08 21:10 +03:00 — Issue #176: first live run of the page wake; longer retry

**Live (Fatih, Brave started normally):** "denedim brave de açıldı". The log
shows a mixed result:
- 20:59:27 and 20:59:30: `no_focus`, then `web accessibility wake: hit
  AXGroup` / `hit AXScrollArea` (error 0), then `no_focus (retry)` 0.3 s
  later.
- 21:02:22: the same, but the retry came only 20 ms after the wake. The retry
  time was counted from the loop's `now`, taken before a 168 ms reveal. This
  is a bug.
- 21:04:01: a click gave `role=AXWebArea`, so the page now exposed itself.
- 21:04:04: the keyboard opened on `AXComboBox`.

**Reading:** the wake probably makes the page expose its content, but not
within 0.3 s. On a page not yet woken, the first click fails and a later click
works. This is not proven: about 1.5 min passed between the last wake and the
success.

**Change:** after the single wake, the keyboard looks again up to 3 times, at
0.3, 0.6 and 1.0 s (about 1.9 s in total). Each wait is counted from
`time.monotonic()` after the previous attempt. Log lines carry `(retry n)`.

**Tests:**
- The retry tests were rewritten: the page is woken once, waits count from
  the current time, retries stop after 3, and other reasons wake nothing.
- `.airdrop-runtime/head/bin/python -m pytest -q -p no:cacheprovider`: 1113
  passed, 16 failed. The failures are the same SVR tests.
- `uvx ruff check .` passed, `uvx ruff format --check .` reported 419 files
  formatted, and `git diff --check` was clean.

**Pending:**
- Live check on the first click in a fresh Brave, and in Chrome.

## 2026-12-08 21:20 +03:00 — Issue #176: Brave works, Chrome does not; keyboard stuck in Chrome

**Live (Fatih):** "brave de açılıyor chrome da açılmıyor chromada birde
klavye sürekli ekranda kalıyor".

**Log:**
- 21:08:49: Brave, a click near the bottom of the window gave `no_focus`, the
  wake returned error -25204, and the keyboard opened on `AXTextField` at
  `(retry 1)`.
- 21:09:13–21:09:20, Chrome page: 4 clicks each gave `no_focus`, the wake hit
  `AXScrollArea` (error 0), and retries 1 and 2 also gave `no_focus`. Each
  following click came before retry 3.
- 21:09:21: the keyboard opened on Chrome's address bar (`AXTextField`).
- After that, 6 page clicks produced no close line: each read `no_focus`,
  which the close rule ignored, so the keyboard stayed open.
- 21:10:10 (likely Brave): YouTube search opened the keyboard
  (`AXComboBox`). A click on the page closed it.

**Reading:** in Chrome the hit test stops at the page's outer scroll area and
does not reach page content. Brave's hit returned a page element (`AXGroup`
earlier). The cause of the difference is unknown.

**Changes:**
- **Close rule:** `sync(clicked_at=point)`. A click outside the keyboard
  closes it if focus reads a non-text element (as before), or if it reads no
  focus and the click was outside the target field's frame (`on_field`, from
  `AXPosition`/`AXSize`). A click on the field itself keeps the keyboard.
- **Chrome wake, a guess:** `wake` also reads the roles of up to 8 children
  of the hit element. This queries one level into the scroll area, where the
  page root should be. The log line lists the child roles.

**Tests:**
- Close-rule test updated; `on_field` frame test added.
- `.airdrop-runtime/head/bin/python -m pytest -q -p no:cacheprovider`: 1114
  passed, 16 failed. The failures are the same SVR tests.
- `uvx ruff check .` passed. `uvx ruff format .` reformatted one file, after
  which `--check` reports 419 files formatted.
- `git diff --check` was clean.

**Pending:** a live check in Chrome. The log should show
`wake: hit AXScrollArea children [...]` and whether a retry opens the
keyboard. Also check that the keyboard now closes when the page is clicked.

## 2026-12-08 21:30 +03:00 — Issue #176: Chrome blocked by our own repeated request; now asked once

**Live (Fatih, Chrome):** "chrome da denedim açılmadı".
- The close rule worked: at 21:16:04 the log shows
  `keyboard closed: click outside (no_focus)`.
- Six page clicks each gave `no_focus`, and the wake reported
  `hit AXScrollArea children []` (one hit was `AXButton`). All three retries
  failed every time. Chrome exposed no page content at all.

**Source (agent read of
`github.com/chromium/chromium/blob/main/chrome/browser/chrome_browser_application_mac.mm`;
googlesource returned 503):**
- `accessibilitySetValue:forAttribute:` passes `AXEnhancedUserInterface` to
  `enableScreenReaderCompleteModeAfterDelay:`. That method delays the change
  "until there are no more state change requests within a two-second window"
  (`kTwoSecondDelay = 2.0`), and every request cancels the pending one. When
  the change happens, it enables `kAXModeComplete | kScreenReader`.
- The only exception is VoiceOver already being on. There is no same-value
  check.
- `AXManualAccessibility` is not handled in that file.
- When no mode is active, reading the app's `accessibilityRole` enables
  `kAXModeBasic`, or only `kNativeAPIs` if the Sonoma refinements flag is on.
  `kSonomaAccessibilityActivationRefinements` is `FEATURE_DISABLED_BY_DEFAULT`.

**Cause in our code:** the per-second keep-alive added earlier in this PR set
`AXEnhancedUserInterface` again every ~1 s. That restarted Chrome's 2 s wait
before it could ever finish. Brave apparently got its page enabled by
another route (its wake hits reached page elements); why Brave differs is not
explained. The original 15:03 → 20:10 Brave regression, from before the
keep-alive existed, is still unexplained.

**Change:**
- `AXManualAccessibility` and `AXEnhancedUserInterface` are set once per
  process (logged as `web accessibility requested for pid …`), as the code did
  before this PR.
- About every second, the keep-alive only reads the app's `AXRole` (the
  activation signal above) and `AXFocusedUIElement`.
- `wake` (forced) sets nothing again. It reads the role and hit-tests the
  page.

**Tests:**
- The keep-alive test now checks a single set followed by repeated role reads.
- `.airdrop-runtime/head/bin/python -m pytest -q -p no:cacheprovider`: 1114
  passed, 16 failed. The failures are the same SVR tests.
- `uvx ruff check .` passed, `uvx ruff format --check .` reported 419 files
  formatted, and `git diff --check` was clean.

**Pending:**
- A live check in Chrome after a fresh start. Expected: about 2 s after Chrome
  comes to the front, the page is exposed.
- Brave must be re-checked, since its path changed too.

## 2026-12-08 21:35 +03:00 — Issue #176: live pass in Chrome and Brave

**Live (Fatih):** "chrome da denedim açıldı, brave dede açıldı".

**Log:**
- 21:22:54: `web accessibility requested for pid 42716`. The keyboard opened
  on `AXTextField` at `(retry 1)`. Keyboards opened on `AXComboBox` at
  21:23:12 and 21:23:49, and closed on clicks outside at 21:23:06 and 21:23:25.
- For the second browser (pid 42777): the request was sent once at
  21:23:44.73. Retries at +0.3 s and +0.9 s still gave `no_focus` (the wake
  hit `AXScrollArea children []`). At 21:23:46.68 the page read `AXWebArea`
  (exposed), and at 21:23:49 the keyboard opened on `AXComboBox`. The
  ~1.9 s gap matches Chrome's documented 2 s wait.

**Status:**
- Acceptance for the approved keyboard work is met on Fatih's Mac in both
  browsers. Spotify search works through the free rail keyboard (earlier
  report).
- Not measured: CPU cost, or behaviour on Çağrı's Mac.
- Still unexplained: the first Brave regression (15:03 → 20:10, before any
  keep-alive existed).
- PR #178 awaits human review and merge. After the merge,
  `fix/desktop-cursor-mouse-moved` (only e96f431, carried here) can be
  deleted.

## 2026-12-16 — merge record: PR #178

PR #178 was merged on 2026-12-08 as 841cf15 (checked on GitHub). The #176 entries
above recorded it as pending.

## 2026-12-16 — Issue #179: optional eye control while the head is still

**Request (Fatih):** the cursor should follow the head while the head moves and the
eyes while the head is still, as a setting, because Fatih also likes the current
behaviour. The plan proposed MPIIFaceGaze. Fatih chose **UniGaze** and required
that no gaze model runs while the setting is off.

**Change (fe289c6, branch `feature/179-eye-assist-head-mode`):**
- `eye_assist` preference, default off, switch under Settings → İmleç (head mode).
- `experiments/unigaze/eye_worker.py` and `eye_stream.py`: a separate UniGaze
  process fed by a thread in the head worker with the newest frame (centre 4:3 part,
  640×480). Modes: `off` (no process), `idle` (loaded), `run` (eye round and desktop
  control only).
- A second 13-point round for the eyes after the nose round. Esc or a model failure
  skips it and keeps the head calibration.
- `eye_assist.py` (pure logic) in the desktop loop: 0.4 s of rest hands over without
  a jump, the cursor follows the change in gaze, and a head movement over 80 px
  glides back in 0.35 s. Closures and expressions hold it. Head scrolling,
  recentring, practice tasks and the in-app keyboard use the head only.
- Diagnostics log: an extra `eye assist` line while the setting is in use.

**Checks:**
- `.airdrop-runtime/head/bin/python -m pytest -q -p no:cacheprovider`: 1138 passed,
  16 failed. The same 16 SVR tests failed before the change (1114 passed, 16
  failed); `sklearn` is not installed in this environment.
- `uvx ruff check .`, `uvx ruff format --check .` (423 files) and `git diff --check`
  passed.
- Real processes, **no camera**, scikit-image's bundled `astronaut.png` scaled into a
  1920×1080 frame, `cv2.VideoCapture` replaced (Fatih's Mac, Apple M5). Head worker
  read rate over 4–8 s:

| Setting | Head | Gaze | Gaze processes |
| --- | --- | --- | --- |
| off | 26.5 fps | – | 0 |
| idle | 27.0 fps | – | 2 |
| run | 26.8 fps | 7.0 fps | 2 |
| off again | – | – | 0 |

- UniGaze load time: 57.3 s on the first start, 7.0–7.8 s on later starts.
- Settings, home, eye-round and ready screens were viewed in headless Chrome with a
  stubbed API.

**Not verified:** no camera was opened and no participant data was read or recorded.
Gaze accuracy, switching and the 20 % frame-rate limit in real desktop use are
pending Fatih's live check. Fatih's logs of 2026-12-11 show about 10–11 fps in
desktop control, lower than this benchmark; the reason was not investigated.

**Known limits:**
- The thresholds (0.4 s, 40 px, 80 px) are guesses to be judged live.
- The intrinsics file is another camera's, and the 640×480 frame is cropped from the
  1080p stream instead of being captured natively.
- UniGaze needs exactly one face in the picture; with a second person the head keeps
  control.

**Published:** PR #180 (open, pending human review).

## 2026-12-16 — Issue #179: first live run not good enough; eyes bring near, head places

**Live (Fatih, first version fe289c6):** "göz ile kontrol istedigim kadar iyi degil".
What bothered him most: the cursor going to the wrong place.

**Log of that run (14:35–14:39, 44 windows of 5 s):**
- Head 30 fps, gaze 8.7 fps on average, so speed was not the limit. The run was
  with the setting on only; there is no off run from the same session.
- The eyes took over 81 times in 220 s, about every 2.7 s. Each time the cursor had
  first returned to the nose point.
- Eye-round fit error 0.053 of the window, about 50–80 px. This is the error on the
  fitted points themselves, not a test on new points.

**Causes in our code:**
- A head movement over 80 px pulled the cursor back to the nose point.
- The first version followed the *change* in gaze and assumed the user was looking at
  the cursor when the eyes took over. If not, the cursor was off by that distance.

**Change (9072ca2, approved by Fatih: "evet onaylıyorum, ince ayarı ekle"):** this
replaces the issue's "when the head moves, the cursor glides back to the head".
- A clear, steady look puts the cursor at the gaze point. Small head movements then
  adjust it from there. The eyes act again only on a clear new look.
- A large head turn (160–450 px of travel) removes the offset in step with the turn.
- The gaze error at gesture clicks corrects later looks nearby (memory only), and is
  logged in pixels. This gives a first real accuracy measure.
- Head scrolling no longer loses the cursor's place. Recentring returns to the nose.

**Checks:**
- `.airdrop-runtime/head/bin/python -m pytest -q -p no:cacheprovider`: 1145 passed,
  16 failed (the same SVR tests, `sklearn` missing). `uvx ruff check .`,
  `uvx ruff format --check .` and `git diff --check` passed.
- Simulation with random targets, gaze error 60 or 120 px, gaze noise 25–60 px per
  axis: looks were detected in at least 24 of 25 trials. With 60 px noise the cursor
  first moved by itself 0.8–1.5 times per 20 s. Averaging the remembered look
  over 10 samples reduced this to at most 0.07. This is synthetic, not evidence of
  real accuracy.

**Pending:** Fatih's live check. Small targets still need the head: the gaze point
alone stays tens of pixels off.

## 2026-12-16 — Issue #179: second live run; gaze mapping made robust to head movement

**Live (Fatih, second version 9072ca2, 14:50–14:52):** "kafamız hareket ettiğinde
kalibrasyon mecburen bozuluyor bunu engelleyemez miyiz".

**Log of that run:**
- Head 30 fps (median), gaze mostly 5–11 fps.
- Gaze error at 9 gesture clicks: 143, 125, 326, 179, 107, 64, 238, 118, 125 px. Median
  125, mean 158. The eye-round fit error was 0.059 of the window.
- The click correction did **not** help in this run: corrected median 125, mean 157.
  It is kept for now and will be judged on the next log.

**Cause:** the mapping used gaze angles alone, fitted with a still head. Angles do not
contain where the eyes are, so a moved head shifts the point. This is known from
`experiments/comfortable_gaze/RESULTS.md`: after a deliberate sideways shift the mean
error was 330 px with angles and 59 px with the gaze ray projected to the camera plane.
With normal posture they were about equal (39.2 and 40.6 px). With a deliberate tilt
the ray was worse (126 against 97 px).

**Change (e5f57f1), eye control only; the UniGaze mode keeps its mapping:**
- `gaze_geometry.py`: gaze ray at the camera plane plus head yaw and pitch.
- `eye_mapping.py`: gaze recorded in the nose round (turned head) and in the eye round
  (still head) is fitted together. Head angles are used only if they lower the error
  at left-out points. They are not extrapolated.
- The calibration logs the turned-head error at left-out points for the new and the
  first mapping on the same data.

**Found by running the real model:** the first implementation rejected every gaze
sample, because UniGaze's gaze vector points away from the camera. The synthetic tests
had assumed the opposite sign. Fixed, and the tests now use the real sign.

**Checks:**
- `.airdrop-runtime/head/bin/python -m pytest -q -p no:cacheprovider`: 1150 passed,
  16 failed (the same SVR tests). Ruff check, format check and `git diff --check`
  passed.
- Real eye process on the bundled portrait: valid features, 7.9 fps.
- A synthetic test with a moved and turned head is included. It is not evidence of
  real accuracy.

**Pending:** Fatih's live check. The nose pointer itself is still the nose-tip position
in the image, which also moves when the user shifts in the seat. That was not changed.

## 2026-12-16 — Issue #179: third live run; gaze stopped when the face left the centre

**Live (Fatih, third version e5f57f1, 15:01–15:04):** after "Kafa ortala" it felt as if
eye control was lost.

**Log of that run:**
- Until 15:02:59 gaze ran at about 5–11 fps. From 15:03:00 it was 0 in most 5 s windows,
  while the head stayed at 30 fps and 100 % valid. The gaze process was still alive.
- The gaze loss came first. About 30 s later the cursor offset went to 0, which fits
  "Kafa ortala" or a large head turn. Recentring was not logged. Without gaze, no new
  look could bring the cursor back to the eyes.
- Turned-head error at left-out calibration points: 0.121 of the window with the gaze
  ray, 0.148 with the first version's angles, 0.125 with head angles added (so they were
  not used). 11 of 13 nose-round points had gaze data.
- Gaze error at 6 clicks with gaze: 538, 120, 51, 85, 22, 118 px (median 102), corrected
  median 84. Too few clicks to compare with the earlier run (median 125 at 9 clicks).

**Cause (most likely; that log has no reason field):** the gaze process searched the
face again in a fixed centre crop scaled to 640x480, and needed two further face models
to agree. With the real models on the bundled portrait, the old path gave gaze at only 6
of 24 face positions and sizes.

**Change (154f4be):**
- `eye_extractor.py`: the picture follows the face found by the head pointer and the
  camera matrix follows the picture. The two extra face models are no longer used here.
- `geometry.py`: `prepare_frame` and `normalize_frame` take an optional camera. The
  default is unchanged, so the UniGaze mode and the experiments behave as before.
- The log now has the outcome of every gaze frame and a line for each recentring.

**Checks:**
- `.airdrop-runtime/head/bin/python -m pytest -q -p no:cacheprovider`: 1162 passed, 16
  failed (the same SVR tests). Ruff check, format check and `git diff --check` passed.
- Same portrait, real models: gaze at 24 of 24 positions; close to the old values where
  both worked. This shows availability, not accuracy.
- Real head tracker and gaze process together, no camera, face moving: gaze on every
  processed frame at all 5 places where the head was tracked, 7.8–15.0 fps. At the other
  4 places (top, bottom, far and the last return) the head tracker itself lost the small
  portrait, so they say nothing about gaze.

**Pending:** Fatih's live check, then Fatih's review and merge.

## 2026-12-16 — Issue #179: fourth live run; gaze held, an open menu froze the cursor

**Live (Fatih, branch at bb1ff50, 20:47–20:48):** "kontrol gitti bir ara".

**Log of that run (about 25 s of control, then the freeze):**
- Gaze: every processed frame valid in all five 5 s windows, 11.8–15.0 fps, head 30 fps.
  No recentring was logged, so "Kafa ortala" was not tried. The run is too short to
  close the lost-gaze fix.
- Turned-head error at left-out calibration points: 0.113 of the window with the new
  mapping (head angles used), 0.189 with the first version's angles. 12 of 13 nose-round
  points had gaze data. One click: gaze error 48 px.
- 20:48:12.441 wink click at (29, 20), the place of the Apple menu. The main loop then
  stopped within about 40 ms and ran again 30.8 s later.

**Cause:** the loop was scheduled with `AppHelper.callLater`, which fires only in the
default run-loop mode. While a menu of our own app is open, macOS runs the loop in
menu-tracking mode, so cursor, gestures and Escape handling stop. Reproduced without UI:
0 calls per second in that mode. That the menu belonged to our app in the live run is
inferred from the position and timing. This is not part of eye control: the line is
the same on main and affects every desktop-control mode.

**Change (46af94e):** `call_later` in `macos_desktop.py` uses a timer in the common modes:
48 calls per second in menu-tracking mode, 50 in the default mode. New test for it.

**Checks:** `.airdrop-runtime/head/bin/python -m pytest -q -p no:cacheprovider`: 1163
passed, 16 failed (the same SVR tests). Ruff check, format check and `git diff --check`
passed. Not tried with a real open menu.

**Pending:** Fatih's live check (Apple menu, "Kafa ortala", moving in the seat), then
Fatih's review and merge.

## 2026-12-16 — Issue #179: fifth live run; Fatih accepts it as usable

**Live (Fatih, 20:54–20:58, branch at c51ded0):** "tamam şuanda kullanılabilir ileride
dahada geliştiririz".

**Log of the two runs (about 85 s and 95 s of control):**
- No main-loop gap. A click at (30, 18), the place of the Apple menu, no longer froze it.
- Gaze: no lost-face outcome; 2056 processed frames valid, 30 with closed eyes. One
  recentring, at 20:54:58; gaze went on and new looks moved the cursor after it.
- Gaze error at clicks, median: 122 px at 12 clicks in the first run (including 772 and
  643 px on eyebrow clicks near the Dock, so the user was probably looking elsewhere);
  90 px at 9 clicks in the second run. With the click correction: 117 and 71 px.
- Second calibration: turned-head error at left-out points 0.062 of the window, 0.121
  with the first version's angles.

**Open, for later tasks:**
- Accuracy is still tens of pixels; small targets need the head. The camera intrinsics
  are another camera's.
- The first calibration had usable gaze at none of the nose-round points (5 dropped, 8
  without data), so it fell back to the eye round alone. The cause is not known.
- Gaze fell from about 14 to 5–9 fps during the second run. The cause is not known.
- The click correction helped in this run but not in the second live run.

**Pending:** Fatih's review and merge of PR #180.

## 2026-12-16 — PR #180 merged (correction); Issue #181: two scrollbars in Settings

**Correction:** the entries above record PR #180 as pending. Fatih merged it on 2026-12-16
at 18:02 UTC (squash commit 52d7fc3). Main was identical to the branch, CI on main passed,
and the branch `feature/179-eye-assist-head-mode` was deleted locally and on GitHub.

**Request (Fatih):** fix the two scrollbars, which make the app look buggy; and write a
plan for the eye-control improvements for later days. The plan is issue #182. No step of it
is approved yet.

**Cause:** on the Settings page the absolutely positioned `.sr-only` labels had no
positioned parent inside the scrolling area, so they made the window itself 2889 px tall.

**Change:** `.main` is `position: relative`. One CSS rule and a test for it.

**Checks:**
- Headless Chrome, 960x640, 1280x800 and 1512x870: before, the window and the content area
  both scrolled in Settings; after, only the content area does, and the end of Settings can
  be reached. Home, Help, calibration and ready pages do not scroll the window.
- `.airdrop-runtime/head/bin/python -m pytest -q -p no:cacheprovider`: 16 failed, 1164 passed (the SVR tests, `sklearn` missing).
- Ruff check, format check and `git diff --check` passed. Not yet seen in the real app.

**Pending:** Fatih's review and merge.

## 2026-12-17 — PR #183 merged (correction); dwell line on the native keyboard

**Correction:** the entry above records the Settings scrollbar fix as pending. PR #183 was
merged on 2026-12-16 at 18:14 UTC. PRs #184–#191 were merged on 2026-12-17 without entries
here; see GitHub for them. This branch starts from main at fce1819.

**Request (Fatih, no issue):** a thin line under the key the cursor is on, filling from left
to right with the existing dwell, reset on leaving the key or on selection; no separate
timer, and no change to the design, key sizes or selection algorithm.

**Found:** the request named 1.2 s, which is the dwell of the demo targets. The keys use
0.8 s in the in-app keyboard, which already had such a line, and 1.0 s in the native macOS
keyboard, which had none. Told this, Fatih asked to continue; only the native keyboard
was changed and no duration was touched.

**Change:** `FocusKeyboard.show_dwell` draws a 3 px line from `key_dwell.progress`; the
toolbar calls it wherever it updates that dwell. The AAC sentence keyboard shares the class
and shows the line too. A blink holds the line, as it holds the dwell. The line passes mouse
clicks to the key below it.

**Checks:**
- `.airdrop-runtime/head/bin/python -m pytest -q -p no:cacheprovider`: 16 failed, 1290
  passed (the SVR tests, `sklearn` missing). Two new tests.
- Ruff 0.17.1 check and format check, and `git diff --check`, passed.
- The keyboard was rendered off screen and looked as intended.
- The app was started from this branch for Fatih to try. Fatih then asked to publish and
  gave no detailed observations, so nothing is recorded about smoothness at low frame rates.

**Pending:** Fatih's review and merge.
