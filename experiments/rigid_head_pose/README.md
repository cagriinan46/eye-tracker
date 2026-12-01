# Rigid-landmark head pose (Issue #169)

## Why

The head cursor uses MediaPipe's facial transformation matrix. That matrix is
fitted to all face landmarks, so expressions that move the lids, brows, cheeks or
mouth read partly as a head turn, and the cursor moves.

Measured in Fatih's 2026-11-28 recordings:

| Expression | Head-angle shift |
| --- | --- |
| Smile | about 6° of pitch |
| Mouth open | up to 11° |
| Wink | median 0.9–2.3°, largest 4.8° |

The wink shift starts 0.1–0.2 s before the eye is detected as closed. On
2026-12-01 Fatih also reported that winking while pointing at the top left moved
the cursor toward the bottom right.

The desktop currently works around this:
- it holds the cursor during expressions;
- it rewinds the wink click by 0.2 s (#168).

This experiment asks whether a pose fitted only to rigid landmarks removes the
cause.

## Preregistration (frozen before the first session, 2026-12-01)

Everything in this section and in `protocol.py` is fixed before any data is
recorded. Changing it after the first session requires a new preregistration.
Thresholds are never tuned on these sessions.

### Recording

- One participant (Fatih), the MacBook camera (index 0), screen `1512x982`.
- Two sessions, A and B, recorded on separate occasions, with a break of at
  least 10 minutes.
- Five head poses, in this order: centre, top left, bottom right, top right,
  bottom left. At each pose the nose points at a dot at screen fractions
  (0.5, 0.5) or (0.15/0.85, 0.15/0.85).
- At each pose, six segments in order:

  | Segment | Duration | Instruction |
  | --- | --- | --- |
  | Neutral | 4 s | rest |
  | Right winks | 7 s | 3 right winks |
  | Left winks | 7 s | 3 left winks |
  | Smile | 6 s | 2 smiles |
  | Mouth open | 6 s | open the mouth twice |
  | Brows | 6 s | raise the brows twice |

  Each segment is preceded by 2.5 s of instruction that is not recorded.
- Face Landmarker settings are those of the desktop head mode: up to 2 faces,
  and the largest face is used.

### What is saved, and where

Per frame:
- the 478 landmarks;
- the 4×4 transformation matrix;
- seven blendshape scores;
- a timestamp and the segment index.

No images are saved. Landmarks describe face shape, so each file stays in the
ignored `.venv/` folder on Fatih's Mac. It is never committed, uploaded or sent.
Only aggregate numbers go into RESULTS.

### Signals

Each signal is mapped to screen pixels by its own least-squares affine fit of
the five neutral-segment medians to the dot positions. The first 0.5 s of each
neutral segment is skipped.

| Signal | Definition |
| --- | --- |
| **MP** | Yaw and pitch of MediaPipe's matrix (`angle_signal` convention). |
| **RIGID** | Yaw and pitch of the Kabsch rotation that aligns the rigid landmarks to their median in the centre-pose neutral segment. |
| **NOSE** | Image position of landmark 1. Descriptive only, no decision. |

Rigid landmarks (MediaPipe Face Mesh indices): 151, 9, 8 (forehead centre,
glabella), 168, 6, 197, 195, 5 (nose bridge and dorsum), 133, 362 (inner eye
corners), 127, 356, 234, 454 (sides of the face at the temples and cheekbones).
Lids, outer eye corners, brows, cheeks, mouth and jaw are excluded.

### Events and metrics

An event is a run of at least 3 frames in which the instructed expression is
visible, inside its own segment. Gaps of up to 2 frames are merged.

| Expression | Visible when |
| --- | --- |
| Right wink | `eyeBlinkRight` ≥ 0.45 and greater than `eyeBlinkLeft` |
| Left wink | `eyeBlinkLeft` ≥ 0.45 and greater than `eyeBlinkRight` |
| Smile | mean `mouthSmile` ≥ 0.5 |
| Mouth open | `jawOpen` ≥ 0.5 |
| Brows | `browInnerUp` ≥ 0.6 |

- **Shift of an event:** take the median position from 0.6 s to 0.2 s before
  the event's first frame as the baseline. The shift is the largest distance
  from that baseline between 0.2 s before the first frame and 0.2 s after the
  last frame, in px. An event needs at least 5 baseline frames.
- **Pooled shift:** the median shift over all right-wink and left-wink events
  (Amendment 1 below). Smile, mouth open and brows are reported but are not in
  the decision.
- **Jitter:** for each pose, the RMS distance from the neutral segment's median,
  in px. The jitter is the median over the five poses.
- **Valid share:** the share of frames in which the signal exists.

### Decision rule

A session **PASSES** if all of the following hold:
1. RIGID pooled shift ≤ 0.5 × MP pooled shift;
2. RIGID jitter ≤ 1.2 × MP jitter;
3. RIGID valid share ≥ MP valid share − 0.05.

A session is **INCONCLUSIVE** if MP or RIGID has fewer than 10 pooled events.
RIGID that cannot be calibrated counts as **FAIL**.

**Overall:**
- PASS only if both sessions pass.
- Any INCONCLUSIVE session makes the result INCONCLUSIVE.
- Otherwise FAIL.

A PASS does not change the desktop by itself. Moving the cursor to a rigid pose
(and dropping the holds) is a separate, human-approved task.

### Amendment 1 (2026-12-01 14:12 +03:00, before any outcome was computed)

**What session A recorded:** session A was recorded at 14:05–14:10 under the
protocol above, in a library. Only data-quality figures were looked at:
- 5415 frames, the face found in 100 % of them, all 30 segments present.
- Per-segment peak scores and event counts:

  | Expression | Events | Peak score | Threshold |
  | --- | --- | --- | --- |
  | Right wink | 8 | 0.53–0.63 | 0.45 |
  | Left wink | 19 | 0.61–0.71 | 0.45 |
  | Brows | 13 | 0.88–0.95 | 0.6 |
  | Smile | 1 | at most 0.58 | 0.5 |
  | Mouth open | 0 | at most 0.48 | 0.5 |

**Why it was amended:** smiles and mouth openings stayed below their
thresholds. The instruction wording was weaker than the 2026-11-28 recorder
("open wide and hold"), and a library is no place for them. Fatih chose to
focus on winks, his main complaint.

**What changed:** the pooled shift now uses **right and left wink events
only**. Smile, mouth open and brows become descriptive.

**What did not change:** the protocol, the thresholds, the metrics, the other
decision conditions and the two-session requirement. No shift, jitter or
verdict was computed for any session before this amendment, and session A
still counts. Smile and mouth open need a separate, later preregistration with
clearer instructions.

### Descriptive, not decisive

These are reported without any decision:
- shift per expression and per pose (for example, a wink at the top left);
- calibration residuals;
- NOSE.

## How to run

Close the Eye Tracker app first, since it uses the camera. From the repository
root, on Fatih's Mac:

```bash
PY=~/.virtualenvs/eye-tracker-gazefollower-20261019/bin/python
PYTHONPATH=src:. $PY -m experiments.rigid_head_pose.record \
  --camera-index 0 --screen-size 1512x982 --output .venv/rigid-head-pose-fatih-A.npz
# at least 10 minutes later:
PYTHONPATH=src:. $PY -m experiments.rigid_head_pose.record \
  --camera-index 0 --screen-size 1512x982 --output .venv/rigid-head-pose-fatih-B.npz
PYTHONPATH=src:. $PY -m experiments.rigid_head_pose.analysis \
  .venv/rigid-head-pose-fatih-A.npz .venv/rigid-head-pose-fatih-B.npz
```

The recording takes about 4.5 minutes. Keep your head still at the dot during
each segment and move only the face; between poses, turn your head to the new
dot. Press `q` to cancel; a cancelled session is kept but marked incomplete,
and it does not count.

## Checks before data

- Synthetic recordings (`tests/test_rigid_head_pose.py`):
  - The rule returns PASS when only flexible landmarks move and MediaPipe's
    pitch is biased by 3°: MP 105 px against RIGID 9 px.
  - It returns FAIL when half of the rigid set moves too.
  - Kabsch recovers a known rotation.
- On matplotlib's public sample portrait, real MediaPipe output gives 478
  finite landmarks and a matrix. An 8° image rotation reads as an 8.7° rigid
  roll, with less than 0.3° leaking into yaw and pitch.
