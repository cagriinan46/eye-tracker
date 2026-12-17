# RETURNING DEVELOPER — READ THIS FIRST

Verified snapshot: **2026-10-13 14:43, Europe/Istanbul (UTC+03:00)**. This is the primary
operational dashboard. [WORK_LOG](WORK_LOG.md) records subsequent tasks and
corrections; [PROJECT_CONTEXT](PROJECT_CONTEXT.md) explains the entire product.
Refresh this dashboard after approved work; verify live GitHub state on return.

**The reusable camera → landmarks → binocular features → session calibration →
gaze-estimate pipeline is on main. It does not move an OS cursor. Vertical
transfer/accuracy remains unresolved, and the full assistive product is not
delivered. This handoff changes documentation only.**

| Work | Latest verified state | Practical consequence |
| --- | --- | --- |
| Phase 0 | Exit gate met for entering Phase 1 | Feasibility evidence, not a finished product |
| Phase 1 | Reusable pipeline implemented; interaction exit criteria incomplete | Precise OS-cursor work remains paused |
| Stage A / PR #69 | COMPLETE / MERGED | Raw-geometry instrumentation on main |
| geometry-1 and geometry-2 collection | COMPLETE; local files match recorded hashes/sizes | Fatih's Mac: all 57 manifest files hash-verified 2026-10-08 |
| Stage B1 / PR #70 | COMPLETE / MERGED by squash | Exactly R0/R1/R2 frozen; freeze content intact |
| Stage B2 / PR #71 | INCOMPLETE / OPEN, DRAFT, UNMERGED | Preserve active branch and failure evidence |
| PR #71 CI | **GREEN: 445 tests passed** | Previous missing-Git-object CI failure fixed |
| Scientific R1/R2 result | No retained PROMISING/FAIL decision | Serialization failure is not scientific failure |
| geometry-2 | **Consumed by the first authorized attempt** | Cannot be described as still unopened/untouched |
| Production behavior | No change from B2 or this handoff | R0 remains the baseline; no replacement selected |
| Handoff documentation / PR #72 | MERGED 2026-10-08 15:36 +03:00 as a703de9 | Main CI green; handoff is on main |
| Fatih environment `.venv-fatih` | Python 3.12.13; dev + vision deps; Ruff PASS; **422 passed** | Locally ignored; `.venv` untouched; PR #73 merged as b8aee60 |
| Fatih validation session 1 | Camera index 0; held-out x MAE 0.048 (21/21), **y MAE 0.249 (7/21), y bias +0.25** | Pipeline runs on Fatih's Mac; vertical fails for Fatih; next step needs approval |
| Vertical priority (Fatih decision) | Vertical before Phase 2; exit: y MAE ≤ 0.08, ordering ≥ 19/21, \|bias\| ≤ 0.05, 2 users × 2 sessions; 1–2 week timebox | Çağrı may revise on return |
| Full-screen target defect | Historical runs drew a 1200×700 canvas centered on screen; opt-in `--screen-size` fix on Issue #75 branch | Check Çağrı's display; old vertical results used reduced span |
| Issue #75 diagnosis (Fatih A/B) | Preregistered **SIGNAL** (3×3 row-major protocol): production vertical R² 0.24 / 0.21 | PR #76 merged; its eye-opening reading was later corrected by #77 |
| Issue #77 signal comparison (Fatih A/B) | **No winner.** Best COMBO y MAE 0.092 / 0.109; R0 R² 0.71 / 0.77 under 5×5 shuffled full screen | PR #78 merged; repeatability limits vertical; eye opening drifts |
| Issue #79 appearance-model options | Decision document (PR #80 merged); criterion 0.08 ≈ 1.57 cm is at/below published calibrated webcam accuracy | Human decisions on NC weights, L2CS spike, exit criterion, Çağrı #77 run still open |
| Issue #81 coarse zone targeting (Fatih A/B) | **FAIL:** 3×3 success 22% / 44%, wrong 61% / 22%; 4×4 6% / 19% | Code not merged (Fatih's decision); results-only record on main; Fatih reported a "mirror" feeling (head-rotation hypothesis) |
| Issue #84 head-assisted pointing (Fatih A/B) | **HEAD pointer PASSES**: 3×3 100% / 100%, 4×4 100% / 94%; HYBRID (eyes x + head y) fails | PR #85 MERGED (fe7d4a7). **Decision needed:** head as primary pointer (scope); gain/comfort untested |
| Issue #86 iPhone ARKit (Live Link Face) checks (Fatih) | Exploratory, valid run 5 only: eye pitch separates down weakly (≈1.5–2°), up inconsistent, `eyeLookUp` always 0; **no better vertical signal than webcam** | PR #87 MERGED (e15e793). Results-only record; no code, no `src/`; Stage 2/3 not started; next direction awaits Fatih |
| Issue #88 camera placement (Fatih, ABBA 4 sessions) | iPhone (Continuity Camera, USB) below screen: COMBO mean y MAE **0.077 vs 0.103** built-in → placement better (preregistered); passes iPhone A only, **vertical not solved**; drift not smaller | PR #89 MERGED (f042500) with the `run.py` output-path change |
| Issue #90 simultaneous dual camera (Fatih A/B) | **LATE fusion (mean of built-in-top and iPhone-bottom COMBO) passes both sessions**: y MAE 0.054 / 0.057 vs best single camera 0.068; first two-session pass for Fatih; margin over rule only 0.002; gain largely bias cancellation; drift persists; ≈13 fps per camera | PR #91 MERGED (9926105) with code. Next: webcam (e.g. Brio 100) below screen replacing the iPhone; Çağrı session and a longer drift session still open |
| Priority (Fatih decision, 2026-10-13) | **Eye (gaze) control first**; head pointing (#84) and other work secondary; standard webcam to be bought instead of iPhone | Çağrı may revise on return |
| Issue #92 3D eye-sphere feature (Orlosky prototype port, built-in camera, Fatih A/B) | **Negative**: SPHERE mean y MAE 0.140 vs R0 0.129; SPHERE_COMBO 0.139 vs COMBO 0.123; calibration R² 0.66 / 0.29; no sphere candidate passed any session | Code not merged (branch `experiment/92-sphere-gaze-vertical` kept); results-only record PR pending |
| Issue #143 desktop demo cursor/dwell/wording (2026-10-31) | Cursor glides between ≈8 FPS estimates; short missing measurements hold dwell ≤0.5 s uncredited; 12 location-specific Turkish task instructions; automated tests only, **no camera/model run** (local UniGaze/GazeFollower assets absent on Fatih's Mac) | PR #144 MERGED 2026-10-31 14:15 +03:00 as 8528974; this dashboard is otherwise not refreshed for Issues #94–#142 — see WORK_LOG, GitHub and `experiments/desktop_demo/README.md` |
| Issue #145 desktop demo lag diagnosis (2026-10-31) | Reported: smooth 2–3 s after calibration, then jerky; only 46.5–78.0 % of valid estimates on time. Added opt-in `--perf-diagnostics` (first 3 s / next 15 s per phase, per-stage timings, aggregates only); **measurement only, no cause assumed, no optimization**; synthetic tests only, **no real-model run** | PR pending human review; next step is the user's real run on the prepared Mac (command in `experiments/desktop_demo/README.md`), then a separately approved optimization |
| Desktop demo gaze magnet (2026-11-04) | Always-on 35 px pull toward nearby controls; 1.2 s dwell starts after the 0.8 s pull, so selection takes about 2 s; protocol suffix v3-magnet; synthetic tests only for correctness, **no accuracy improvement measured**, trial runs on Fatih's Mac used another camera's intrinsics | PR pending human review; no linked issue (explicit request by Fatih); Fatih's own camera intrinsics still unmeasured |
| Desktop demo blink stabilization (2026-11-04) | Jumps over 120 px need a confirming sample; cursor glides after gaps up to 0.6 s; ring stays through blinks; synthetic tests plus one subjective report from Fatih, **not measured** | Added to the same pending PR |
| PR #147 (magnet + blink stabilization) | **MERGED** 2026-11-04 20:43 +03:00 as c9b9ca4 (correction to the two rows above) | Both commits are on main |
| Mapping shadow comparison (2026-11-13, Fatih, 2 sessions) | Same-frame raw five-point error: live linear 35.4 / 49.2 px; trimmed linear 34.8 / 49.2; quadratic 33.3 / 45.9 (−6 % / −7 %). Preregistered rule needed 4 sessions and ≥15 %; **stopped after 2 by Fatih, no candidate adopted** | Code parked unpushed on local branch `feature/camera-intrinsics-baseline` (6addf3d) with an unused camera-intrinsics tool; Fatih's intrinsics still unmeasured |
| Gaze keyboard, word suggestions, dark theme (2026-11-13) | Turkish keyboard page in the desktop demo (lower 56 % of the window), 4-slot prefix suggestions from a bundled 20,000-word list (CC-BY-SA-4.0), suggestion switch and "Koyu" theme in Settings; text never saved or sent to other apps; synthetic tests and headless render only, **no native-window or real-gaze run** | PR #148 open, CI green, pending human review; word prediction (FR-021) brought forward by Fatih's explicit request; typing outside the app needs a separate decision |
| PR #148 and later work (correction, 2026-11-28) | PR #148 is **MERGED** (4747d79 on main); #149, #152 and #154 are also on main; PR #155 open | This dashboard was not refreshed for those PRs; see WORK_LOG and GitHub |
| Issue #156 head pointer signal comparison (Fatih A/B, 2026-11-28) | Preregistered; all three candidates pass. **Winner RAY** (head forward axis meets camera plane): 32/32 selected, pooled median 3.79 s vs ANGLES 3.91 s (inside the 5 % tie band; jitter 7.05 vs 7.11 px) and NOSE 4.11 s. **Margin over ANGLES is not robust.** Bottleneck is steadiness at small targets (≈7 px RMS jitter, ≈2 entries), not reaching | Fatih decided to pursue head as primary pointer (Çağrı may revise). **PR #157 MERGED** 2026-11-28 17:12 +03:00 as 7fb4fe4 |
| Issue #158 RAY tuning (Fatih A/B, 2026-11-28) | Frozen rule: **STEADY (One Euro 0.3 Hz, β 0.03) adopted** as the only passing condition, but **weak evidence**: BASE (#156 settings) was faster (3.58 vs 3.89 s) and failed only by 2 timeouts at one position; jitter almost unchanged (6.43 vs 6.69 px). Gain 1.5 failed (4 timeouts). Recentre never used. Exploratory: dwell spread is slow head motion, not frame noise, so filtering is the wrong lever | PR pending review. Next (needs approval): RAY head-cursor mode in desktop control with the existing magnet, or a speed-dependent gain test; STEADY vs BASE for integration is a human decision |
| PR #159 (correction, 2026-11-28) | **MERGED** as 63c3778 | #158 results are on main |
| Issue #160 desktop head cursor + face-gesture controls (2026-11-28) | `--model head` runs RAY through the app's calibration, tasks and desktop control. Face gestures (winks, smile, mouth open, pucker, brows) each map to an action in Settings. Also added: per-user detection times, head scroll (mouth-open toggle), Kafa ortala, a one-button rail opening to two-column tiles, fuller keyboards with dictation, an optional post-calibration check (off by default), Chromium web text fields (switch), magnet and face-hold switches, and file diagnostics (`~/.eye-tracker/desktop-diagnostics.log`). Fatih: head control more comfortable than gaze. Diagnostics: 30 fps, loop p95 under 3.5 ms, magnet 0–2%. Gesture thresholds come from 2 recordings of Fatih | **PR #161 MERGED** 2026-11-28 19:55 +03:00 as 0f7424d at head cd89fb0; follow-up **PR #162 MERGED** 2026-11-28 20:36 +03:00 as e8bd9e0. Head mode starts from the Desktop launcher "Eye Tracker Kafa.command". Paused at Fatih's request. Pending trials: smile hold now on again; pucker→recentre (his setting) misfired 3× — recommend off; Tarayıcı metin alanları on vs off; 12-task head run. Left wink least reliable; mouth-sideways and head movement still give rare false events |
| Issue #160 per-gesture switches (2026-11-30) | Fatih: pucker set to Kapalı was still detected ("Dudak büzme → kapalı" shown). Each face gesture now has its own switch; a switched-off one is not detected (no event, hint, cursor hold or refractory use), except the scroll-stop gesture while a head scroll runs; old saved "off" loads as switched off. Wink veto still reads expression scores. Synthetic tests only, **no live run** | #165 merged into the stacked branch, **not main** (2026-11-30); carried to main by PR #167 |
| Issue #160 one Face Landmarker in head mode (2026-11-30) | Head mode ran two MediaPipe landmarkers per frame; now one gives head pose and gesture scores, from the largest (closest) face only. Offline on a public sample portrait: 4.3 vs 7.9 ms/frame; gesture scores identical; RAY shifts by up to 0.60 (constant offset on a still image, absorbed by calibration). `EYE_TRACKER_DUAL_MEDIAPIPE=1` restores the old path. **Live check (Fatih, 2026-11-30):** worker CPU 21 % vs 41 % dual, 30 fps both; Fatih found dual jerky and A smooth (not measured) | #166 merged into the stacked branch, **not main**; carried to main by PR #167. **Fatih keeps A.** Task B (rigid-landmark head pose) proposed, not started |
| Issue #160 magnet strength (2026-12-01) | Fatih: in Brave the magnet pulled the cursor from the tab strip onto the address bar. Settings → İmleç mıknatısı is now Kapalı / Zayıf (15 px, 0.40 s) / Orta (30 px, 0.30 s, default) / Güçlü (45 px, 0.22 s, original); old switch loads as off/Orta. Synthetic tests only; Brave geometry estimated, not read. Orta may still pull from a tab's lower part | **PR #167 MERGED into main** 2026-12-01 00:17 +03:00 as 612a532 (with #165, #166). Fatih: "biraz daha iyi" live |
| Issue #160 wink hold + click rewind (2026-12-01) | Fatih: the cursor moves while winking. Recordings: a wink shifts head angle 1–2.5° (max 4.8°), starting 0.1–0.2 s before the closure is seen. Now a one-sided closure holds the cursor after ~0.1 s, and the wink clicks where the cursor was 0.2 s before the closure. Replay: hold 28–32 % of wink frames, 0 % natural blinks, 8 % head movement, 27 % mouth sideways. Synthetic tests + replay only, **no live run** | **PR #168 MERGED into main** 2026-12-01 00:33 +03:00 as 1573dd6. Root-cause experiment B next (needs approval of design) |
| Issue #160 rewind guard + diagnostics (2026-12-01) | Fatih: in Brave the YouTube search keyboard did not open; gestures late or missed. Keyboard code unchanged since 2026-11-30. Likely cause from #168: the 0.2 s wink rewind clicks off a field reached just before winking. The rewind is now skipped beyond 60 px of movement. The log adds actions (click point, cursor, rewind), keyboard reveal reason and timing, main-loop gaps, and level shifts and peaks. The 13:48 freeze was the settings window. Synthetic tests only, **no live run** | **PR #171 MERGED into main** (2026-12-01) |
| Issue #169 rigid-landmark head pose (2026-12-01) | **Preregistered verdict FAIL.** Sessions A and B (library, about 5 min apart instead of 10; Amendment 1 = winks only, made before any outcome). RIGID wink shift −12 % / −7 % vs MP (needed −50 %). Exploratory: NOSE about half of MP's wink shift in both sessions (4–5 % vs 10–12 % of the left–right span). Calibration poor for all signals because the head was not tilted for the bottom dots. See `experiments/rigid_head_pose/RESULTS.md` | **PR #172 MERGED into main** (2026-12-01). A NOSE pointer option for head mode is a candidate for a separate approved task |
| Issue #160 nose-tip pointer (2026-12-01) | **Head mode uses the nose tip** (Fatih's decision after #169 and a live try: "burun iyi"). The Settings switch was removed; `runtime.HEAD_POINTER_SIGNAL = "ray"` restores RAY. `pointer_signal` in metadata | PR #173 pending review |
| PRs #173–#175 (correction, 2026-12-08) | **#173 MERGED** 2026-12-01 as 30f03b2; **#174** (head controls) and **#175** (setup, preferences, command rail) **MERGED** 2026-12-02 as 895eb66 / 46ddd15 | This dashboard was not refreshed for #174/#175; see GitHub |
| Issue #176 desktop cursor hover (2026-12-08) | Fatih: YouTube player controls, the auto-hidden Dock and the F3 Spaces bar did not open under the head cursor. Cause: the cursor was moved with `CGWarpMouseCursorPosition`, which sends no mouse-moved event. It is now moved by a posted HID mouse-moved event (warp as fallback). Synthetic tests plus Fatih's live check ("güzel çalışıyor", 2026-12-08; not itemized, not measured) | **PR #177 MERGED** 2026-12-08 14:50 +03:00 as 3f8ac79. It caused the keyboard regression in the next row |
| Issue #176 keyboard regression + free rail keyboard (2026-12-08) | Fatih: after the hover fix the YouTube search keyboard no longer opened (log: same clicks gave `AXComboBox` at 15:03, `no_focus` at 20:10; the Brave address bar still opened). Likely cause, **not proven live**: Chromium turns accessibility off after ≥3 input events in 30 s with no accessibility request, and the cursor now posts mouse-moved events. Web accessibility is now re-requested about every second with a read. Chromium/Electron/CEF apps are found from their bundle (renderer helper), so Spotify, VS Code and Claude are included without a list. The rail Klavye button and the keyboard gesture open a **free keyboard** into the frontmost app when no text field is seen (no learned words; closes on password fields); an open keyboard follows a new text field and survives a momentary empty focus. Live (Fatih, 20:28): the keep-alive did **not** fix YouTube search (`no_focus` 5/5); with Brave started with `--force-renderer-accessibility` the keyboard opened (`AXComboBox`) but closed before he reached it. Now an open keyboard closes only on a click outside it, another app in front, or a password field; close reasons are logged. Live 20:42–20:43 (forced flag): the keyboard stayed open 13 s and 22 s and closed only on clicks outside ("tamam oldu"). **Correction:** the current Chromium source has no 3-events/30 s auto-disable (that rule was from an older version); likely cause now: the web page's accessibility is never switched on. A click that finds no focus now queries the page under the click point (hit test) and looks once more after 0.3 s. Live without the flag (Fatih, 20:59–21:04): "brave de açıldı". The log shows the woken page was not ready at the 0.3 s retry (3 clicks failed, wake hit `AXGroup`/`AXScrollArea`), and the keyboard opened on a later click (21:04:04). The retry now looks 3 times over about 2 s, counted from the current time. Live 21:08–21:10 (Fatih): **Brave opens; Chrome does not**, and in Chrome the keyboard stayed on screen. Chrome's wake hit only the page's outer `AXScrollArea` (4/4 clicks, all retries `no_focus`), and every page click read `no_focus`, which the close rule ignored. Now a click that reads no focus closes the keyboard unless it lands on the field's frame, and the wake also reads up to 8 children of the hit. Live 21:16: the close rule works; Chrome still showed an empty page (`AXScrollArea children []`, 6/6). **Cause found in Chromium source:** Chrome acts on `AXEnhancedUserInterface` only after 2 s without another request, and our per-second keep-alive (added in this PR) kept restarting that wait. Now the request is sent once per process, and only the app's `AXRole` (which Chromium also treats as an activation signal) is read every second. **Live (Fatih, 21:22–21:23): YouTube search keyboard opens in Chrome and Brave**; log: request at 21:23:44.73, page exposed at 21:23:46.68 (~1.9 s, matching Chrome's 2 s wait) | Branch `fix/176-keyboard-web-accessibility`, PR #178 open, ready for human review; Fatih's live check (YouTube search, Spotify search) and human merge pending |
| PR #178 (correction, 2026-12-16) | **MERGED** 2026-12-08 as 841cf15 | Issue #176 work is on main |
| Issue #179 eye control in head mode (2026-12-16, PR #180 merged, 52d7fc3) | New Settings switch "Baş sabitken gözle kontrol", **off by default**. Off: no UniGaze process exists and head mode is unchanged. On: a clear look brings the cursor near, small head movements place it. The gaze picture follows the face (d205819); in the fourth live run gaze stayed valid for the whole 25 s logged. That run froze for 30.8 s after a click on the Apple menu, a main-loop bug outside eye control, fixed in 46af94e | Accepted by Fatih as usable after the fifth live check (2026-12-16). **Next steps are planned in issue #182; none is approved yet.** Constants are development values |
| Issue #181 two scrollbars in Settings (2026-12-16) | Hidden labels made the window scroll besides the content area; the content area now contains them | Fatih's review and merge are pending |
| Native keyboard dwell line (2026-12-17) | The macOS keyboard and the AAC sentence keyboard show the existing key dwell (1.0 s, unchanged) as a 3 px line under the key; display only, selection unchanged | PR pending human review; no linked issue (explicit request by Fatih); #184–#191 are merged but not described in this dashboard, see GitHub |

The first B2 calculation returned both sessions' aggregates in memory but
failed serializing a NumPy boolean to JSON. The process exited; numerical
outcomes were not persisted or printed. PR #71's RESULTS and JSON are
**failure/provenance records**, not completed benchmark results. Its CI problem
was separate: a shallow checkout lacked the original squash-merged freeze Git
object. Commit `b0cb40dbb727eacc0091d5324285200e57dc6490` fixed retrieval and
identity checks. The [successful GitHub Actions run](https://github.com/cagriinan46/eye-tracker/actions/runs/37774315728)
completed on that SHA. Do not report CI as currently failing.

**Next attention: a human decision, not another evaluation.** Fatih/Çağrı must
choose between retaining B2 as incomplete/inconclusive and explicitly approving
a controlled, audited deterministic recovery of the lost output. Read the
[recovery decision document](STAGE_B2_RECOVERY.md). No recovery is authorized;
do not repair/rerun B2, read participant captures, reset its marker, change its
formulas/gates, merge/close PR #71 or delete its active branch during handoff.

The overall project also still needs intentional gestures and intent handling,
left/right click and scroll, configurable mappings, persistent profiles,
sensitivity settings, an accessible Turkish keyboard/text workflow, safe chair
prototype/communication/emergency stop, robustness and usability evidence, and
later UI-aware selection, Windows support and advanced personalization. Humans
must prioritize bounded tasks against the graduation prototype, rather than
let gaze research continue indefinitely. A wider/denser 5×5 calibration idea
from Çağrı is **unapproved future mapping research**, not B2 recovery permission.

## Exact provenance and source locations

| Identity | Verified value |
| --- | --- |
| Synchronized main at handoff start | `d175b4ce37eb11ede33ff75342af9b36ddd83d75` |
| Original B1 freeze | `c4ad261b63fcce3b3998ce8335f8d81fa2118b32` |
| Sealed B2 evaluator before outcome computation | `14843fd0e43f4e7f7e661b74498c32414452d84d` |
| Aborted B2 report commit | `58a8b860a164fd67c2174978004e22221d5a17d3` |
| Latest verified PR #71 head / CI fix | `b0cb40dbb727eacc0091d5324285200e57dc6490` |
| Active experiment branch — preserve | `experiment/gaze-representation-holdout-evaluation` |
| Local one-shot marker — preserve | `.venv/stage-b2-one-shot-evaluation.json` (`status: started`, historical report) |

[PR #69](https://github.com/cagriinan46/eye-tracker/pull/69) merged
2026-10-07T12:56:59Z; [PR #70](https://github.com/cagriinan46/eye-tracker/pull/70)
merged 2026-10-07T17:54:37Z. The original B1 SHA need not be a main ancestor:
squash merging created d175b4c. At handoff, `git diff <original-freeze> main`
returned no difference across the complete trees. Historical `refs/pull/70/head`
points to the original freeze; PR #71 CI fetches that ref and verifies its SHA,
commit object and readable frozen source. The CI step is on PR #71, not merged
into main. Preserve original source identity verification.

Authoritative [REPRESENTATION_FREEZE](../../experiments/gaze_representation_benchmark/REPRESENTATION_FREEZE.md)
and [preregistration](../../experiments/raw_geometry_gaze_diagnostic/PREREGISTRATION.md)
remain unchanged. Their phrases about an untouched holdout describe the
**pre-evaluation** boundary, not today's data status. B2 files are not on main:
use the preserved [PR #71 failure report at its verified head](https://github.com/cagriinan46/eye-tracker/blob/b0cb40dbb727eacc0091d5324285200e57dc6490/experiments/gaze_representation_benchmark/RESULTS.md)
and [machine-readable failure record](https://github.com/cagriinan46/eye-tracker/blob/b0cb40dbb727eacc0091d5324285200e57dc6490/experiments/gaze_representation_benchmark/results_summary.json).

## Operational blockers and approval boundaries

1. Output serialization defect and lost scientific metrics remain unresolved.
2. Explicit human authorization is required for any recovery/recomputation of
   consumed geometry-2. Infrastructure repair alone does not authorize it.
3. Private data/model identity on Fatih's Mac was hash-verified (57/57) without
   parsing; the old `.venv/real-calibration-fatih.json` is absent, and the new
   `.venv/real-calibration-fatih-20261008.json` holds session 1. Verification is not
   permission to use the data; see [DATA_INVENTORY](DATA_INVENTORY.md).
4. Vertical robustness/cross-user reliability and Phase 1 targeting are unresolved.
5. Third-party MediaPipe telemetry behavior is unresolved; no safe chair or
   desktop OS-input adapter has been delivered.

The historical CI blocker is **resolved**, not a second active blocker. As of
the GitHub inventory, PR #71 was the only open PR and no non-PR issues were open;
the separate [handoff documentation PR #72](https://github.com/cagriinan46/eye-tracker/pull/72)
was merged by Çağrı at 2026-10-08 15:36 +03:00 (see WORK_LOG correction).
Its initial artifact commit is `203210adc2daa20173845607f84f2928ffe10fcc`;
publication records are appended afterward. See WORK_LOG and GitHub for checks
at each head. No stale branch was deleted by this task. Old local experiment
branches were retained; cleanup requires separate proof of merged/inactive
status. Main was clean before switching; ignored experimental data were preserved.

## Human team and next session

Fatih temporarily supervises Claude; Çağrı returns in approximately 1–2 days.
Use [CLAUDE.md](../../CLAUDE.md) for the session reading order and mandatory task
lifecycle. Propose the next task with scope, risks and acceptance criteria and
obtain Fatih's explicit approval before implementation. Record each meaningful
attempt, failure, success and merge-state correction in the append-only log.
An approval discussion is not an approval; absent data or chat history must
not be replaced by guesses.
