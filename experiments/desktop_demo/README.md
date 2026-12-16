# Desktop target-selection demo

Local Python + pywebview presentation prototype, issues #136 and #139.
MPIIFaceGaze ResNet-18 is the default on the prepared Mac. UniGaze is the
primary fallback, and MGazeNet remains available.

## Run

Use Python3.12 and the prepared GazeFollower environment described in
[the baseline README](../gazefollower_baseline/README.md). Install the optional
GUI dependency there: `python -m pip install pywebview==6.1`.

From the repository root:

```sh
PYTHONPATH=src:. python -m experiments.desktop_demo
```

The macOS native window uses WKWebView. Windows uses Edge WebView2 (runtime
required); choose a camera with `--camera-index 0`. Windows has not been tested.
This is a runnable development application, not a signed/distributable installer.
Models use prepared local weights. All UI assets are local.

## User flow

1. Application opens with camera off. Start camera explicitly and position yourself.
2. For MGaze, start fresh calibration: same13 normalized locations and45 accepted258-feature
   samples each, Ridge alpha0.1. The new GUI waits1.5seconds after rendering each
   point; unlike the old controller, it advances immediately after45 samples
   without the extra0.5second completion hold. A15second point timeout fails clearly.
   UniGaze uses its measured13x20 timed protocol, described below.
3. Five separate check points each use1second settling and2seconds measurement.
   At least5 valid samples per point are required. Mean error is expressed in
   logical window pixels, not physical display pixels or a success guarantee.
4. Start12 fixed tasks in a local web-style daily-planner interface. Eight
   registered controls include tabs, text fields, a checkbox, a large save button
   and small detail/clear controls. After1second cue time, dwell1.2seconds within
   one region activates it. A15second deadline records a timeout; wrong choices
   count as wrong. Each result records its target's logical pixel dimensions.
   Physical clicks pause gaze measurement before activating the local control;
   they never count as gaze success. Text fields receive focus; text entry uses
   the physical keyboard, not a new gaze keyboard. No user-entered text is saved
   in experiment records. Preparation/pause/retry still require operator input.
5. Results include all12 trials, correct/incorrect/timeout counts and mean elapsed
   active trial time (includes cue and timeout; excludes explicit pauses).

Calibration/check sampling starts only after the UI acknowledges rendered targets.
Coordinates use the measured drawable viewport. Moving/resizing the window or
changing display scaling invalidates calibration. Focus loss interrupts calibration
or pauses demo. Resume is explicit. A valid point outside the control, another
control, observation gaps over300ms without a missing-measurement report, UI
heartbeat loss (over800ms), pause and layout changes reset dwell. A short missing
measurement (blink, lost face, late frame) holds the progress for at most0.5s after
the last in-region observation; that gap time is never credited, so it can delay
but never complete or shorten a selection. The1.2s requirement is unchanged.
A single in-region frame after a long gap cannot finish a previous dwell.

## macOS desktop control

After calibration, on the home page, or from the 12-task results, choose
**Masaüstünü kontrol et**. Returning home from an unfinished trial preserves
the current calibration while the camera stays open.
Desktop control and the
12-task experiment use the same calibration. The icon toolbar stays visible on the right edge. Look at a command icon to select it. Escape ends desktop control while keeping
the window and camera session available.

- **Sol tık / Sağ tık**: look at the target until the crosshair and tone appear,
  then blink twice. **Hassas imleç** instead lets you adjust the crosshair with
  directional controls near the target before selecting a click. Hold your gaze
  on an arrow to move continuously and look away to stop.
- **Kaydır**: look at the content first. Hold a gaze on an arrow to scroll
  continuously and accelerate.
- **Klavye / Türkçe dikte**: focus an editable field in another app, then
  explicitly open the keyboard or start dictation. The keyboard uses the same
  optional local word suggestions as the practice screen. Dictation requires
  microphone permission, FFmpeg, and the local `speech-runtime/` under
  `~/.eye-tracker/dictation` or `EYE_TRACKER_DICTATION_DIR`. To enable the better
  Turkish transcription model, place the official OpenAI
  [multilingual Whisper Small checkpoint](https://openaipublic.azureedge.net/main/whisper/models/9ecf779972d90ba49c06d968637d720dd632c55bbf19d441fb42bf17a411e794/small.pt)
  in that directory as `small.pt`. If Small is absent or fails verification,
  dictation uses an existing, verified `tiny.pt` checkpoint.
  Turkish transcription runs locally and raw audio stays in memory.
- **Dock** lists pinned and running apps. **Kalibrasyon** returns to the same
  app's calibration. **Ayarlar** opens the main settings while desktop control
  remains active. **Duraklat** leaves only the resume affordance.

Desktop control uses macOS Accessibility permission and supports one display.
The white ring follows stabilized gaze. The same stabilization drives toolbar
and keyboard hit testing, and an armed click keeps its position while you blink.
Verified nearby controls can attract the pointer. The calibration record stores
per-target signed bias and RMS jitter for raw, model-filtered and desktop-stabilized points.

The camera label shows the actual capture size and measured rate. Eye close-ups
are display-only crops of the current camera format. The gaze model still uses
the accepted 640×480 optical calibration. Desktop blink confirmation can use
the prepared local MediaPipe Face Landmarker on the same captured frames. The
model path defaults to `.venv/models/face_landmarker.task` and may be set with
`EYE_TRACKER_BLINK_MODEL`. When unavailable, the worker uses gaze-frame eyelid
observations.


## Privacy and records

Preview JPEGs exist only in memory. No images or video are written or uploaded.
Each fresh calibration/repeated demo creates a UUID directory beneath
`validation/results/desktop-gaze-*` (or `--output`). `session.json` records model
hashes, code provenance, geometry, independent check errors and gaze-only trial
results. Training fit is metadata, never the reported selection success rate.
Incomplete sessions remain aborted/failed. New sessions never overwrite old ones.

The browser-only design mockup is not included as a measurement mode. Automated
synthetic checks never become human gaze results. Existing experiment records
remain unchanged. No head-movement robustness claim is made.

## Verify

```sh
python -m pytest tests/desktop_demo -q
ruff check experiments/desktop_demo src/eye_tracker/intent/region_dwell.py tests/desktop_demo
```

Native macOS checks cover cold bridge startup, persistent error dismissal,
calibration cancellation, home navigation and pause/resume using synthetic state
(no participant accuracy claim). The actual camera was also opened, stopped,
reopened and closed through the native UI; the worker released its resources
before process exit. Camera frames were not saved. Windows remains unverified.

The camera button supports cancel/stop/restart. Stopping the camera invalidates
the eye setup; returning home while it stays open preserves the setup. Errors
remain visible until dismissed or a user action succeeds.
A real participant session is still required to establish this UI's selection
accuracy. Existing calibration experiments do not validate the new UI geometry.

## Model selection and calibration

```sh
PYTHONPATH=src:. python -m experiments.desktop_demo
PYTHONPATH=src:. python -m experiments.desktop_demo --model unigaze
PYTHONPATH=src:. python -m experiments.desktop_demo --model mgaze
```

On the prepared development Mac, run these with
`~/.virtualenvs/eye-tracker-gazefollower-20261019/bin/python`. The UI runs in
pywebview and the two angle models run in the prepared separate inference
environment. Start a fresh calibration when changing models.

MPIIFaceGaze loads the [ResNet-18 checkpoint](https://huggingface.co/hysts/ptgaze-mpiifacegaze-resnet-simple)
from the local experiment assets. It uses the same single-face detection,
six-point pose estimate, and normalized BGR crop as the head-to-head experiment.
The worker records the engine and checkpoint hash in each saved session.

The tracked `experiments/unigaze` package contains the promoted research adapter,
not imports of ignored research Python scripts. Prepared model assets remain
local and are not downloaded at startup. Configure these existing paths if moved:

| Variable | Meaning |
| --- | --- |
| `EYE_TRACKER_MPIIFACEGAZE_WEIGHTS` | Local `model.safetensors` from the checkpoint above, defaulting to the prepared `validation/results/alternative-gaze-20261126/mpiiface.safetensors` |
| `EYE_TRACKER_UNIGAZE_HOME` | Prepared kit root containing `support/upstream`, `support/unigaze_b16_joint.safetensors`, `support/torch/hub/checkpoints` |
| `EYE_TRACKER_UNIGAZE_PYTHON` | Python with the tested UniGaze dependencies; defaults to kit `venv/bin/python` |
| `EYE_TRACKER_CAMERA_INTRINSICS` | Accepted measured-intrinsics completion JSON for the selected camera at native640x480 |
| `EYE_TRACKER_MGAZE_PYTHON` | Existing baseline worker Python; its support files retain the baseline loader's documented location |

The defaults are this development machine's measured FaceTime camera and local
assets. Do not apply those intrinsics to another camera. UniGaze rejects frames
not native640x480 instead of resizing against mismatched calibration. Upstream
source hashes and checkpoint hashes are verified. Missing assets fail visibly.
The dependency set already prepared/tested is torch2.7.1, torchvision0.22.1,
timm0.3.2, safetensors0.5.3, face-alignment1.5.0, numpy2.2.6, OpenCV4.11.0.86.
This is a local integration, not an installer or portable dependency lock.

MPIIFaceGaze and UniGaze use the 13-target layout and 13×20 training samples, selected
uniformly over each6second window after1.5seconds settling. Expected calibration
is about98seconds. Inadequate valid samples fail explicitly. Standardized two-angle
Ridge alpha0.1 and HeuristicFilter look_ahead3 match the measured implementation.
MGaze's13x45 behavior is unchanged. The five independent check points and12
selection trials remain; reports contain filtered check error and separate raw
error/sample count for both angle models. Training fit is not validation accuracy.

A baseline worker is still used inside the UniGaze extractor for the measured
face-matching and eligibility gates. This preserves the validated pipeline, and
costs processing time; it does not choose MGaze output. Same-frame comparison
experiments remain intact. Source/model/filter/camera provenance is recorded.

Keep a comfortable posture matching calibration; recalibrate after repositioning.
UniGaze's measured lateral-translation failure is unresolved. Invalid or stale
capture data resets selection; existing300ms freshness and800ms UI-heartbeat
limits are not relaxed to hide slow inference. Filter history age is logged
separately and is not end-to-end latency. Pause/focus loss clears filter history.

The UniGaze worker currently uses macOS/POSIX inherited sockets. Other operating
systems fail explicitly before starting this worker; MGaze remains selectable.
Windows remains a project target, but UniGaze transport/runtime verification is
pending. No Windows success or new human selection accuracy is claimed.

Python network connects and image/video writes are disabled inside the isolated
UniGaze inference process. Preview JPEGs travel only through local IPC to the
native UI. Native MediaPipe has previously logged failed Clearcut upload attempts;
its payload is unknown, so the Python guard is not a claim of native network
isolation. No camera was opened during this integration's automated checks.

## Desktop appearance and navigation (issue #141)

The preparation shell has Home, Calibration, Gaze practice, Settings and Help
pages. Navigation does not start the camera. Calibration and live trials use the
full viewport; their targets do not animate. The shell currently requires pointer,
keyboard or helper input; this is not hands-free navigation of every menu.

Settings offers Lavender, Sunflower and Sage color themes and reduced motion.
Only appearance preferences persist at `~/.eye-tracker/desktop-preferences.json`;
no calibration is restored from this file. System reduced-motion preferences are
also respected. A settings write failure leaves the previous appearance and
active calibration intact. Themes also color the calibration background and outer
target; its center stays white. Theme identity is recorded with measurements.
The model, sample protocol and dwell duration are not theme-dependent.

October 31 validation: native macOS UI and bridge checks with camera off,
including all five pages, persistent themes, reduced motion, minimum 960×640
window, and synthetic loading/error/ready/practice transitions. Synthetic state
checks are not human gaze-accuracy measurements. Local evidence and screenshots:
`validation/results/desktop-interface-20261031/`. Actual camera/model behavior
continues to use the existing UniGaze default and explicit MGaze fallback.

## October 31 feedback follow-up (same PR #142)

Preparation now has one numbered guide next to the image; redundant slogans and
sidebar/footer text are removed. Calibration displays a24px target with6px white
center, nearby phase/index and a50px shrinking time bar, modeled on the research
UI. UniGaze timing remains1.5s settle plus6s collection at each of13 points;
five short controls remain1s settle plus2s collection. MGaze shows sample progress
rather than a misleading fixed-duration countdown.

A camera-owner thread publishes only the latest native640x480 frame. Inference
consumes each capture at most once, while a separate local socket transports
preview snapshots independently. No frame backlog accumulates. Preview and eye
crops expire after500ms. Eye dots come from actual MGaze/MediaPipe eye and iris
landmarks on the corresponding raw frame, not decoration or a segmentation claim.
Eye close-ups update at inference speed; the full camera image updates separately.

Under the measured local conditions: previous preview2.41FPS and inference6.81FPS;
new adapter preview23.15FPS, capture23.07FPS, inference8.08FPS. Camera alone gave
23.09FPS despite a requested/reported30FPS. Native UI image-load rate was22.13FPS
with capture22.43FPS, and eye crops were available. These short, sequential tests
are not a guarantee of30FPS or a controlled model-speed benchmark. No camera
images were saved. Numeric reports: `validation/results/desktop-preview-20261031/`.

On macOS, the actual system cursor follows valid gaze only inside the focused,
unpaused demo viewport. Native Cocoa-to-Quartz logical-coordinate mapping avoids
Retina scaling errors. Stale gaze, focus loss, pause, camera stop and heartbeat
loss suppress movement; Escape requests a pause without blocking AppKit. No OS
click is emitted; local web controls are activated by measured dwell outcomes.
The cursor timer never waits for the model lock. Windows cursor presentation is
not implemented or validated in this prototype.

The new web-control scenario is versioned separately from historical four-shape
trials, which remain supported by the protocol for existing tests/records. Human
selection accuracy on the new controls remains unmeasured.

## Cursor glide, dwell gaps and task wording (October 31 follow-up)

The macOS cursor no longer jumps at each inference result (about8FPS). Its60Hz
timer glides toward the latest estimate with a distance-dependent time constant:
about30ms for moves of80 logical pixels or more, up to100ms for small jitter.
It never passes the estimate or extrapolates, holds still without a fresh sample,
snaps after a150ms gap and resets when the viewport rectangle changes. This is
display-only; dwell still uses the unsmoothed model point, and the model,
HeuristicFilter, calibration and freshness gates are unchanged.

Dwell treats short missing measurements as described above (hold at most0.5s,
uncredited). Records state `dwell_max_interruption_seconds` and the protocol suffix
`12-web-control-trials-v2`, which also marks the new task wording.

The12 planner tasks now say where each control is (for example: “Sağ üst köşedeki
“Notlarda ara” arama alanını seç.”). Each instruction fits on one heading line at
the960px minimum width; a headless Chrome render at960×640 and1280×800 kept target
positions identical to the old wording. Automated tests only; no camera or model
run was performed, and selection accuracy of these changes remains unmeasured.

## Gaze magnet (November 4 follow-up)

The 12 selection tasks now use a gradual pull toward a nearby control, implemented
in `src/eye_tracker/intent/region_magnet.py`. It is always on in this demo; there
is no switch. This changes the selection timing described above:

- A 35 logical-pixel ring is drawn around the cursor after the 1 second cue time.
- When a control lies within that distance of the **unassisted** gaze point, the
  point moves to the control's center over 0.8 s. The nearest control wins, with a
  20 px margin against switching between adjacent controls on small jitter.
- The 1.2 s dwell starts only after the pull has settled, so a selection takes at
  least about 2 s. A passing glance can attract the cursor but cannot select.
- Looking away releases at once because the decision always uses unassisted gaze.
  A gap over 0.5 s restarts the pull.

Records use the protocol suffix `12-web-control-trials-v3-magnet` and add
`magnet_radius_px` and `magnet_pull_seconds`; compare them with v2 records only as
a different protocol. Each trial also records `mean_error_px` and `error_samples`:
the mean distance from unassisted gaze to the requested control's center in logical
window pixels, excluding cue time, pauses and missing measurements. This is not
shown in the UI, and a correct selection on a large control can still score high.

The magnet needs application-owned control rectangles, so it only works inside this
window. Radius and pull time are development values set by trial on one user, not
validated thresholds. No selection-accuracy improvement has been measured, and the
trial runs used another camera's intrinsics, so they do not establish accuracy.

### Blink stabilization

Gaze goes missing during a blink, and frames while the eyes close or reopen can pass
validity checks yet point far away. `src/eye_tracker/intent/gaze_stabilizer.py` holds
a jump over 120 px until the next sample lands within 80 px of it, in every demo task
before the magnet and dwell. Real saccades therefore start about one inference frame
later. `PointerSmoother` now glides after gaps of up to 0.6 s (it used to snap after
150 ms) with its fast time constant raised from 30 ms to 60 ms. The ring stays visible
through gaps of up to 0.5 s. Model, HeuristicFilter and calibration are unchanged.
The thresholds are development values; blink behavior has only synthetic tests.

## Gaze keyboard, word suggestions and dark theme (November 13)

Requested directly by Fatih (no linked issue). "Klavye" in the sidebar opens a
Turkish on-screen keyboard inside this window (FR-012, FR-013). Fatih also asked for
word suggestions now, although FR-021 places them in a later stage.

- **Layout:** the Turkish Q layout on three staggered rows (12/11/9 keys, including
  Q, W and X), backspace at the end of the third row, and a bottom row with page
  switch, shift, space, period and delete-word. Digits and punctuation are on the
  second page. The keyboard sits at the bottom of the viewport at full width and the
  typed text fills the area above it. Its height is chosen in Settings ("Klavye
  boyutu"): small 44 %, medium 56 % (default) or large 70 % of the viewport.
- **Suggestions:** four slots above the letters complete the current word from a
  local list of 20,000 word forms ranked by corpus frequency
  ([source and license](data/README.md)); with no word started they show the most
  frequent words. Personal word counts take precedence over corpus frequency. Up to
  1,024 completed words are kept in the OS user’s ~/.eye-tracker/keyboard-words.sqlite3.
  Choosing one replaces the partial word and adds a space, which
  gives way to closing punctuation. There is no language model, next-word
  prediction or network access. Switching suggestions off also pauses learning. The row is switched in
  Settings ("Kelime önerisi"); when off, the letter rows use its space.
- **Case:** shift applies to one letter and turns on at the start of the text and
  after `.`, `!` or `?`. Turkish pairs are kept apart (ı/I, i/İ).
- **Selection:** as in the selection tasks, gaze passes the blink stabilizer and the
  magnet; a key is pressed after a 0.3 s pull and a 0.8 s dwell, and repeating a key
  needs a new pull and dwell. These are untested development values. Pause, focus
  loss, stale gaze and heartbeat loss stop selection as elsewhere.
- **Without calibration:** the keyboard opens with the camera off and keys can be
  clicked. Clicks are counted as `manual`, gaze selections as `gaze`.
- **Records:** the complete text stays in memory. The personal dictionary stores individual words and counts. If a calibration
  record is open, `session.json` gains a `keyboard` object with counts, elapsed time,
  words per minute (five characters per word) and the time to complete the fixed
  sentence "Bugün hava çok güzel."; a record that only used the keyboard is saved
  with status `aborted` because no selection trial ran.
- **Text stays in this window.** Nothing is typed into other applications and no OS
  key event is sent. `keyboard.py` has no GUI or OS dependency, so a later floating
  window with an OS text adapter could reuse it; that is a separate decision.

Settings also gains a neutral "Koyu" (dark) theme next to Lavender, Sunflower and
Sage, and the preferences file now stores `word_suggestions` and `keyboard_size`.

Key sizes from a headless Chrome render (not a human measurement), suggestions on:
letter keys about 115 px wide at 1512×949 and about 72, 94 and 119 px tall for small,
medium and large; about 69×58 px at the 960×640 minimum with medium. An earlier
10-column layout with Q, W and X on the second page had 140 px keys; Fatih chose the
full layout. The five-point check on this Mac gave 28–49 px mean unfiltered error
right after calibration, so wrong-key selections are expected, more so at the small
size. **No human typing result exists yet**: the keyboard
has synthetic tests and a browser render only; it has not been run in the native
window or with real gaze.

## Head cursor mode (issue #160)

`--model head` replaces the gaze model with the head pointer chosen in
[Issue #156](../head_pointer/RESULTS.md): RAY, the point where the head's
forward axis meets the camera plane (MediaPipe Face Landmarker transformation
matrix).

- **Calibration:** the same 13×20 timed calibration and the same standardized
  Ridge (alpha 0.1). Point the **nose**, not the eyes, at each dot.
- **Point filter:** One Euro 0.3 Hz / β 0.03, the frozen-rule outcome of
  [Issue #158](../head_pointer_tuning/RESULTS.md), whose evidence was weak.
- **Shared with gaze mode:** the 5-point check, the 12 tasks, desktop control,
  the magnet, the toolbar and the double-blink clicks. They run unchanged.
- **Blinks:** eye closure comes from MediaPipe eye landmarks. A blink does not
  remove the head signal, so the cursor holds still during a blink.
- **Recentring:** hold **R** for at least 0.35 s to make the current head pose
  the screen centre. It works in the app window and during desktop control,
  after calibration. A short tap does nothing, so typing "r" does not
  recentre. Each session record counts the recentres in `head_recentres`.
- **Environment:** the worker runs in the GazeFollower environment
  (`EYE_TRACKER_MGAZE_PYTHON`, MediaPipe 0.10.35) and needs only
  `.venv/models/face_landmarker.task` (or `EYE_TRACKER_BLINK_MODEL`). It does
  not use UniGaze weights or camera intrinsics.

```sh
source ~/.eye-tracker/env.sh   # this Mac's local configuration
PYTHONPATH=src:. "$EYE_TRACKER_MGAZE_PYTHON" -m experiments.desktop_demo --model head --camera-index 0
```

Limits: one participant has used it. Comfort over long use and other users
are unmeasured. Windows is not supported.

### Wink clicks, head scroll and smoother panels (Fatih's feedback, same issue)

- **Winks and smile (both modes):** Settings choose Sol tık / Sağ tık /
  Kapalı for "Sağ göz kırpma", "Sol göz kırpma" and "Gülümseme" (`wink_right`,
  `wink_left`, `smile`). Defaults: right → right click, left → left click,
  smile → left click.
  - A wink clicks where the cursor was when the closure began. A smile clicks
    at the current cursor.
  - A hint names the detected gesture. Double-blink clicks and the rail
    buttons still work.
  - Scores are MediaPipe blendshapes from the existing blink stream:
    `eyeBlinkLeft`/`eyeBlinkRight` and the mean of `mouthSmileLeft`/`Right`.
  - **Thresholds come from one recording of Fatih**
    (`experiments/head_pointer/face_gestures_check.py`, 2026-11-28,
    `.venv/face-gestures-fatih-1.json`, 105 s, 2,370 frames).
  - His winks also half-close the other eye (other-eye score 0.56–0.62). A
    "one eye open" rule therefore rejected them.
  - A closure (either eye ≥ 0.45, ends when both < 0.40) is classified when
    it ends:
    - right wink: mean(right − left) ≥ 0.07, lasting 0.25–1.0 s
    - left wink: mean ≤ −0.06, lasting 0.55–1.0 s; his left winks lasted
      0.63–0.90 s, his natural blinks 0.30–0.50 s
    - long closure: both eyes closed for ≥ 1.0 s; his deliberate ones lasted
      1.2–1.7 s. A long closure stops head scrolling. The earlier 0.3 s
      threshold fired on his natural blinks, which is why scrolling never
      worked.
    - smile: mean smile ≥ 0.5 held for 0.4 s, with no eye closure in
      progress (a left-wink squint raised it to 0.86)
  - Replayed on the same recording (in-sample, not a validation), the
    detector found:
    - right winks: 7
    - left winks: 9
    - long closures: 3 of 3
    - smiles: 5
    - false events in the neutral, down, up, natural-blink and talking
      phases: 0
  - Left winks are close to this user's natural blinks and rely on duration;
    expect them to be the least reliable.
- **Keyboard after a click:** about 0.35 s after any click, if a text field
  has focus, the floating keyboard opens.
- **Keyboards:** the floating desktop keyboard now has the in-app
  keyboard's controls: `⌫`, `123/ABC`, `⇧`, Dikte, Boşluk, `.`, "Kelime sil"
  (Option+Backspace) and "↵ Enter" (Return), plus Kapat. The in-app keyboard
  gained Enter (a new line) and Dikte. Dikte starts or stops a recording of up
  to 10 s; the local Whisper text is appended to the in-app text.
- **Dictation setup on Fatih's Mac (2026-11-28, outside the repository):**
  - `~/.eye-tracker/dictation/tiny.pt`, downloaded from OpenAI's public URL;
    SHA-256 `65147644…ce22b9` is the legacy Tiny checksum.
  - `speech-runtime/`: the `whisper/` package files from
    openai-whisper 20250625 (its sdist could not build without
    `pkg_resources`), plus tiktoken 0.9.0, more-itertools 10.5.0 and regex
    2024.11.6, installed `--no-deps` for the UniGaze Python. That Python
    already has torch, numba and tqdm.
  - `brew install ffmpeg` (9.0.2).
- **Browser text fields:** Chromium browsers (Brave, Chrome, Edge, Vivaldi,
  Opera, Chromium, Arc) hide web-page elements from Accessibility until an
  assistive tool sets `AXEnhancedUserInterface`, as VoiceOver does.
  - Before this change, clicking the YouTube search box in Brave did not open
    the keyboard, and the rail Klavye button reported no text field.
  - Probe on 2026-11-28: before the setting, only the address bar was a text
    field; after it, the search box was a settable `AXComboBox`. Brave
    rejected `AXManualAccessibility` (−25205), and the enhanced call reports
    −25208 but takes effect.
  - Desktop control now sets it once per frontmost Chromium process.
    Safari is not affected.
- **Head-scroll stop gesture:** Settings → "Kaydırmayı durdur" chooses
  Gözleri kapat (≥ 1 s, default), Gülümse, Sağ göz or Sol göz
  (`scroll_stop`). While head scrolling, only that gesture acts and no
  gesture clicks.
- **Rail menu:** the rail starts as one icon-only menu button (72 px).
  Selecting it opens
  the earlier two-column icon tiles, with Kapat first; Fatih preferred the
  tiles to a labelled list. The menu closes after a rail command or after
  3 s off it. While paused, the rail shows only "Devam et".
- **Smile holds the cursor:** smiling reshapes the face mesh and reads as a
  downward head tilt. In Fatih's recording the median pitch was 17.5° while
  smiling, against 11.4° neutral and 10.4° talking, so the cursor slid down.
  - While the smile score is ≥ 0.15 (rest ≤ 0.06) and the smile gesture is
    not "Kapalı", the cursor is held.
  - The smile click goes to the point where the smile began.
- **Per-user detection:** Settings → "Algılama ayarları" sets:
  - one-eye sensitivity: Düşük, Orta or Yüksek, giving asymmetry thresholds
    of ±0.10/0.09, 0.07/0.06 or 0.05/0.04
  - right-wink minimum: 100–800 ms
  - left-wink minimum: 200–1000 ms
  - wink maximum: 500–2000 ms
  - eye-closing time: 500–3000 ms
  - smile hold: 200–1500 ms

  Steps are 50 ms, and the defaults are the recorded values above.
- **No lost gesture samples:** gesture scores used to reach the desktop loop
  only with the latest frame. A busy main thread could therefore drop samples
  mid-closure, and the 0.25 s gap rule then discarded the wink. They are now
  buffered (240 samples) and drained by the desktop loop. This is a
  plausible cause of "sometimes it does not click"; it is not proven.
- **More face gestures (second recording, `.venv/face-gestures-fatih-2.json`):**
  MediaPipe has no tongue blendshape, so tongue-out cannot be detected. Held
  gestures fire once after their hold time and re-arm when relaxed:
  - **Ağız açma**: `jawOpen` ≥ 0.5 held 0.5 s. Recorded 0.84–0.91 for about
    2 s; talking reached at most 0.27.
  - **Kaş kaldırma**: `browInnerUp` ≥ 0.6 held 0.4 s. Recorded 0.94–0.96;
    it appeared in no other phase.
  - **Dudak büzme**: `mouthPucker` ≥ 0.7 held 0.8 s. Talking also reached
    0.7+ for 0.73 s, so it is switched off by default.

  Every gesture (winks, smile, mouth, pucker, brows) chooses one action in
  Settings → "Yüz hareketleri": Sol tık, Sağ tık, Çift tık, Kaydırmayı
  başlat/durdur, Klavyeyi aç/kapat, Menüyü aç/kapat or Kafa ortala.
  - Defaults: mouth → scroll, brows → double click, pucker → Kafa ortala.
  - Each gesture's hold time is a per-user setting.
  - While an enabled gesture is active, the cursor is held, because these
    expressions shift the head-pitch reading. An open mouth shifted it by up
    to 11°, brows by 4–5° and a pucker by 4–6°.
  - A gesture-started head scroll takes its neutral height after the gesture
    ends.
  - An eye closure during an open mouth, pucker or raised brows is not a wink.
    This removed the false wink recorded while opening the mouth.
- **Per-gesture switches (Fatih's report, 2026-11-30):** with pucker set to
  "Kapalı", the app still detected it and showed "Dudak büzme → kapalı".
  "Kapalı" was only an action; the detector ran every gesture. Each gesture
  now has its own switch in its "Yüz hareketleri" row (`<gesture>_enabled`),
  and "Kapalı" is gone from the action list.
  - A switched-off gesture is not detected: no event, no hint, no cursor
    hold, no hold timer, and it does not use up the 0.35 s refractory time.
    Its action and hold time stay saved and are greyed out.
  - Exception: the "Kaydırmayı durdur" gesture is detected while a head
    scroll runs even if switched off, so a scroll can always be ended.
  - The wink veto still uses the mouth, pucker and brow scores when those
    gestures are off. It guards winks against talking and expressions.
  - Saved files from before keep their meaning: an action of "off" loads as
    switched off, and any other saved action as switched on. Pucker is off
    by default.
- **One Face Landmarker in head mode (2026-11-30):** head mode used to run two
  MediaPipe Face Landmarkers on every frame: one for the head pose (1 face) and
  a separate thread for the gesture blendshapes (2 faces). Now the head
  landmarker also outputs the blendshapes, and the second one is not started.
  - Up to two faces are found. The head signal and the gesture scores both
    come from the largest face, which is the person closest to the camera, as
    Fatih asked. A bystander further back cannot move the cursor or click.
    Before, a second face paused gestures, and the head landmarker tracked
    whichever single face it found.
  - Offline check on matplotlib's public sample portrait, 640×480, 300 frames:
    median 4.3 ms per frame against 7.9 ms for the two landmarkers. Gesture
    scores are identical to the separate landmarker. The head RAY signal
    shifts by up to 0.60 (a constant offset on the still image), because with
    two faces MediaPipe re-detects the face every frame instead of tracking
    it. Calibration absorbs a constant offset; live jitter is untested.
  - With two copies of that portrait on one frame, the near (larger) one was
    chosen in all 4 layouts.
  - `EYE_TRACKER_DUAL_MEDIAPIPE=1` restores the two separate landmarkers.
    Gaze models are unchanged.
- **Nose-tip pointer (Fatih's decision, 2026-12-01):** head mode now drives the
  cursor with the nose tip's image position (landmark 1) of the controlling
  face, instead of RAY.
  - The same app calibration, Ridge mapping, One Euro filter, recentring and
    gestures apply. Session metadata records `pointer_signal`.
  - There is no Settings choice. A short-lived "Kafa imleci kaynağı" switch
    was removed at Fatih's request, and a saved `head_signal` is ignored.
    `runtime.HEAD_POINTER_SIGNAL = "ray"` restores the #156 head pose.
  - Why: in the #169 sessions the nose tip shifted about half as much as the
    head pose during winks (4–5 % against 10–12 % of the left–right span).
    This is exploratory, not preregistered. Fatih found it good in live use.
  - Costs: the nose tip also follows sideways body movement. In #156 it was
    the slowest of three passing pointers (median 4.11 s against 3.79 s for
    RAY).
- **Magnet strength (Fatih's report, 2026-12-01):** in Brave the desktop magnet
  pulled the cursor from the tab strip onto the address bar, so tabs could not
  be selected. The magnet pulls to a verified control's centre once the
  control's edge has stayed within a radius for a dwell time. Chromium tabs
  are probably not magnet targets, so the address bar just below won. This is
  inferred from the code; the Brave geometry was not read, because the agent's
  process has no Accessibility permission.
  - Settings → "İmleç mıknatısı" is now Kapalı / Zayıf / Orta / Güçlü
    (`magnet_strength`), replacing the on/off switch:

    | Level | Pull radius | Dwell |
    | --- | --- | --- |
    | Güçlü (`strong`) | 45 px | 0.22 s |
    | Orta (`medium`, default) | 30 px | 0.30 s |
    | Zayıf (`weak`) | 15 px | 0.40 s |

    Güçlü is the original setting.
  - The aim ring keeps its 45 px radius at every level.
  - A saved switch from before loads as Kapalı (off) or Orta (on).
  - With a Chromium-like layout (tabs about 34 px tall, the address bar a few
    pixels below), Zayıf never pulls from a tab. Orta does not pull from the
    upper part of a tab but can still pull from its lower part; Güçlü pulls
    from anywhere on it.
  - The stats log line names the level (`magnet=`).
- **Wink hold and click rewind (Fatih's report, 2026-12-01):** the cursor moved
  while he winked his right eye. A wink also reads as a head turn. Replaying
  both face-gesture recordings (ANGLES; recording 1 has pitch only):
  - Peak head-angle shift during a wink, median: right wink yaw 0.9°,
    pitch 1.5°; left wink yaw 1.8°, pitch 2.3°. The largest was 4.8°.
  - The shift starts 0.1–0.2 s before the closure reaches the 0.45 start
    level. At that level it is already about 0.6°, about half of the total.

  Two changes follow:
  - While a closure leans to one side for 3 samples (about 0.1 s), the
    cursor is held, like other expressions. Right: mean asymmetry ≥ the wink
    sensitivity threshold (0.07 at Orta). Left: ≤ −0.12, beyond this user's
    natural blinks. A switched-off wink never holds. "İfade sürerken imleci
    tut" and the 2 s cap still apply.
  - A wink clicks where the shown cursor was 0.2 s before the closure began,
    not at its start. The click moves the cursor there.

  Hold share per recorded phase:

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

  In head movement, mouth open and mouth sideways the cursor is briefly held
  with no wink. The 0.2 s rewind is chosen from the recordings, not measured
  live.
- **Rewind guard and diagnostics (Fatih's report, 2026-12-01):** in Brave the
  YouTube search keyboard did not open, and gestures felt late or missed.
  - The 0.2 s wink rewind assumed a still cursor. A wink made right after
    moving onto a field clicked outside it. The rewind is now skipped when
    the cursor moved more than 60 px in those 0.2 s
    (`WINK_REWIND_MAX_PX`). A wink alone moves it about 30 px.
  - The diagnostics log (`~/.eye-tracker/desktop-diagnostics.log`) now
    records:
    - every gesture action, with its click point, the shown cursor and the
      rewind distance;
    - each automatic keyboard reveal after a click: opened or not, why (for
      example `role=AXGroup`, `no_focus`) and how long the accessibility call
      took;
    - main-loop gaps of 0.5 s or more;
    - the current expression level shifts (`level_shift=`) and peak scores
      (`peak=`) in every stats line.
  - The 9 s low-tick window on 2026-12-01 13:48 was the app's settings or menu
    window being open (Fatih), not a fault.
  - Replay on the second recording: winks 6 right and 7 left for 5
    requested each, with no wrong side and nothing while talking or
    blinking. Mouth 3/3, pucker 4, brows 8. Remaining false events: 3 winks
    while sliding the mouth sideways (not used as a gesture) and 1 long
    closure while moving the head.
- **Post-calibration check off by default:** at Fatih's request, calibration
  goes straight to "ready". Settings → "Kalibrasyon sonrası kontrol"
  (`calibration_check`) turns the 5-point check back on. Without it the
  ready page shows "kontrol atlandı", and session records have no `checks`.
- **Cursor-hold levels (after "not smooth" feedback):** the cursor is held at
  jawOpen ≥ 0.4, browInnerUp ≥ 0.55, mouthPucker ≥ 0.6 and smile ≥ 0.12 (all
  above the recorded rest, talk and look-around values). It stays held
  0.3 s after the expression relaxes, so it does not snap while the face mesh
  settles. The first version held at 0.3 / 0.5 / 0.5, which could freeze
  the cursor during ordinary use. That is suspected, not measured, as the
  cause of the jerkiness Fatih felt.
- **Smoother keyboard and panels:** over the keyboard, the rail and open
  panel pages, the cursor keeps gliding without the magnet. Before this
  change it was hidden there and its smoothing was reset, so it jumped
  ("teleported") when it reappeared. Keys are hit-tested with the smoothed
  point.
- **"Kafa ortala" rail button (head mode):** after selecting it, there are
  1.5 s to turn the head back to a comfortable centre, then the recentre runs.
- **Head scroll (head mode):** choose Kaydır and rest the cursor on the
  content for 0.55 s.
  - Tilting the head down scrolls down and tilting it up scrolls up. Speed
    grows with the cursor's offset from where it started: 40 px dead zone,
    0.25 px per px, at most 60 px per frame.
  - The gesture chosen in "Kaydırmayı durdur" stops scrolling; by default,
    closing both eyes for 1.0 s.
  - In gaze mode, the arrow panel is unchanged.

### Eye control while the head is still (issue #179)

Settings → İmleç → **"Baş sabitken gözle kontrol"** (`eye_assist`), head mode only,
**off by default**.

- **Off:** head mode as before. No UniGaze process is started or loaded, and there
  is no extra calibration round.
- **On:** the head worker starts UniGaze in its own process and hands it the newest
  camera frame (the part around the face, 640×480), so head frames never wait for it. The
  model infers only during the eye round and desktop control. The first start can
  take about a minute; calibration waits for it.
- **Calibration:** after the nose round, the same 13 points are shown again. Keep
  the head still and look with the eyes only. Esc skips this round and keeps the
  head calibration.
- **Face position** (`eye_extractor.py`): the gaze model gets a picture that follows
  the face found by the head pointer, with a matching camera matrix. Sitting off-centre
  or farther away therefore does not stop the gaze while the head is tracked.
- **Head movement** (`gaze_geometry.py`, `eye_mapping.py`): the mapping uses where the
  gaze ray meets the camera plane, not the gaze angles alone, so moving in the seat
  does not shift the point by itself. Gaze is also recorded in the nose round, where
  the head turns and the eyes look at the dot. Both rounds are fitted together. Head
  angles are added only if they lower the error at left-out points. The log line
  `eye calibration` gives the turned-head error of the new mapping (`ray`,
  `ray_head`) and of the first version (`angles`), as a share of the window.
- **Desktop control** (`eye_assist.py`): the cursor is always the head point plus an
  offset. A clear, steady look (150 px away from the last look and from the cursor,
  head at rest for 0.4 s) puts the cursor at the gaze point. Small head movements
  then adjust it from there, one to one, and the eyes stay out until they clearly
  look somewhere else. A large head turn (160 to 450 px of travel) removes the
  offset in step with the turn, so the cursor ends at the nose point.
- **Clicks teach:** a gesture click shows where the user was really looking. The
  gaze error at recent clicks (at most 160 px) corrects later looks nearby. This
  stays in memory and is lost when desktop control ends.
- Closures and face gestures hold the cursor (at most 1.5 s, because looking down
  can also read as closed lids). Recentring and a tracking gap over 0.6 s return to
  the nose point. Head scrolling, the 12 practice tasks and the in-app keyboard use
  the head only. Without gaze, the head keeps moving the cursor.
- The diagnostics log adds, only while the setting is in use, an `eye assist` line
  (gaze rate, looks, share of time with an offset) and the gaze error at each click.

All constants are development values, not validated thresholds. The 640×480 picture is
cropped from the 1080p head stream, and the camera intrinsics are another camera's,
so gaze accuracy in this mode has not been measured.

## Performance diagnostics (issue #145)

Measurement only, for the reported lag (smooth for 2–3 s after calibration, then
jerky; laggy from the start after a second calibration). Nothing in the gaze
pipeline, models, weights, calibration, 300 ms freshness gate, dwell,
PointerSmoother or UI changes. Off by default; `--perf-diagnostics` turns it on.

Each calibration, check and demo segment is summarized as two windows measured
from the moment the phase starts: **`first_3s`** (0–3 s) and **`next_15s`**
(3–18 s). Leaving a phase early closes the open window as `"complete": false`.
Per window: processed FPS, tracking / processing_delayed / no_gaze counts and
on-time %, eligibility counts, camera capture FPS and skipped frames, cursor
poll / contended-lock / fresh-estimate rates, CPU % of the GUI, UniGaze worker
and MGaze/MediaPipe vision worker processes (100 % = one core), worker peak RSS,
and median / p90 / max of these times in ms:

| Key | Meaning |
| --- | --- |
| `age_ms` | GUI receipt minus capture time; the value the 300 ms gate tests |
| `interval_ms` | Time between processed frames in the GUI loop |
| `start_age_ms` | Frame age when the worker starts processing it |
| `wait_ms` | Worker wait for a newer camera frame |
| `worker_ms` | Worker processing of one frame (all stages below) |
| `prepare_ms` | Frame copy, undistortion and identity hashes |
| `vision_ms` | Round trip to the vision worker; inside it `mgaze_ms`, `landmarks_ms` (MediaPipe), `vision_diag_ms`, plus `vision_overhead_ms` (IPC, hashing) |
| `unigaze_ms` | UniGaze branch: `ug_detect_ms` (face detector + FAN landmarks), `ug_normalize_ms` (face matching + normalization), `ug_model_ms` (UniGaze forward) |
| `post_ms` | Eye-preview crop, eligibility, Ridge mapping and filter |
| `request_ms`, `transport_ms`, `reset_ms` | GUI-side read request, its IPC share, filter-reset request |
| `lock_wait_ms`, `gui_ms` | GUI wait for and time holding the shared lock |

Output: one `[perf]` line per window on the terminal and one small JSON file
(about 4 KB per segment, at most 40 segments) at
`validation/results/desktop-perf-<time>-<id>.json` (or `--output`). It holds
aggregates only: no camera frames, video, eye crops, gaze points or per-frame
rows. Synthetic cost: about 1 µs per frame and a few ms per window summary.

### Run on the prepared Mac

Mains power connected, other heavy applications closed:

```sh
cd <eye-tracker repository>
git fetch origin && git switch feature/145-desktop-perf-diagnostics && git pull
sysctl -n machdep.cpu.brand_string; pmset -g batt | head -1; pmset -g therm
PYTHONPATH=src:. ~/.virtualenvs/eye-tracker-gazefollower-20261019/bin/python \
  -m experiments.desktop_demo --perf-diagnostics
pmset -g therm
cat "$(ls -t validation/results/desktop-perf-*.json | head -1)"
```

In the application: start the camera, calibrate (13 points + 5 checks), start
the web test and keep doing tasks for **at least 20 s**; then go back, calibrate
a **second** time, start the web test again for at least 20 s, and close the
window. Share the `[perf]` lines, the JSON file contents and the `sysctl` /
`pmset` output. Compare `first_3s` with `next_15s`, and the first demo segment
with the second.

Limitations: capture time is taken when OpenCV returns the frame inside the
worker's capture thread, so any buffering inside AVFoundation or the camera is
not visible. Stage times are wall-clock; MPS work is synchronized by the
existing CPU copies. `--model mgaze` reports only GUI-side values. The
instrumentation has not been run with the real UniGaze model on Fatih's Mac
(its local assets are absent); only synthetic tests have run.

### Typing into other applications on macOS

Keep the demo running and click an editable text control in another application.
The floating Turkish Q keyboard chooses a position on the editor’s display to keep the caret and text field visible. Click a
key to type at the current selection. Use ⇧ for capitals, 123 for symbols and
Kapat to dismiss the panel until focus changes. The system panel supports mouse
clicks. The in-app practice keyboard continues to support gaze and suggestions.

Enable Accessibility access for the process launching the demo in System
Settings → Privacy & Security → Accessibility. The target application must
expose its focused editable control through macOS Accessibility. Secure password
fields are excluded. On existing macOS installations with PyObjC 12.2.2, install
the additional bridge in the same Python environment as pywebview:

```sh
python -m pip install pyobjc-framework-ApplicationServices==12.2.2 pyobjc-framework-CoreText==12.2.2 pyobjc-framework-FSEvents==12.2.2 pyobjc-core==12.2.2
```


**Hızlı kalibrasyon (deney)** is an optional MPIIFaceGaze and UniGaze comparison.
It keeps the same 13 training locations and the same checks. Per location it
waits one second before accepting samples and advances after at least ten valid
samples spanning one second. A point without enough samples within five seconds
can be retried. Standard calibration stays the default. The session records
the selected variant and calibration time, excluding the five checks.
