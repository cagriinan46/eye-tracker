# Rigid-landmark head pose: results (Issue #169)

**Preregistered verdict: FAIL.** The rigid-landmark pose did not halve the wink
shift in either session. Exploratory only: the nose tip shifted about half as
much as MediaPipe's pose during winks, in both sessions.

## Sessions

Both sessions were recorded by Fatih on 2026-12-01 in a library, with the
MacBook camera (frames 1920×1080), on a 1512×982 screen. The files are
`.venv/rigid-head-pose-fatih-{A,B}.npz`. They stay local on Fatih's Mac and
were not committed or sent.

| Session | Time (+03:00) | Frames | Face found | Wink events (right / left) |
| --- | --- | --- | --- | --- |
| A | about 14:05:50–14:10:08 | 5415 | 100 % | 8 / 19 |
| B | about 14:14:54–14:19:12 | 5407 | 100 % | 7 / 15 |

The times are the file save time minus the recorded duration.

### Deviations, all fixed before the analysis was run

1. **Amendment 1 (14:12):** the decision uses wink events only. Smiles and
   mouth openings stayed below their thresholds in A; see the README. No
   outcome had been computed.
2. **Break between sessions:** about 5 minutes instead of the preregistered 10.
   The agent miscounted when telling Fatih that B could start. Before running
   the analysis it was decided to count B and report this.
3. **Metadata:** the recorder's `started_local` field holds the save time, not
   the start time. The recorder was fixed afterwards (`saved_local` plus a real
   `started_local`); the existing files keep the old meaning.

## Preregistered analysis

The analysis was run once, after both sessions. "Shift" is the median
pooled wink shift, in screen pixels through each signal's own affine
calibration.

| Session | Signal | Shift | Wink events | Jitter | Calibration RMS |
| --- | --- | --- | --- | --- | --- |
| A | MP | 100.1 px | 25 | 23.9 px | 158.9 px |
| A | RIGID | 88.0 px (−12 %) | 25 | 22.0 px | 167.5 px |
| A | NOSE* | 37.8 px | 25 | 20.3 px | 157.5 px |
| B | MP | 81.0 px | 22 | 23.0 px | 195.5 px |
| B | RIGID | 75.2 px (−7 %) | 22 | 22.9 px | 221.3 px |
| B | NOSE* | 47.2 px | 22 | 27.2 px | 180.5 px |

\* NOSE is descriptive only.

The rule needed RIGID ≤ 0.5 × MP. Sessions A and B both fail, so the overall
result is **FAIL**. The jitter and valid-share conditions were met; all
signals were valid in 100 % of frames.

## Exploratory (after the verdict; not part of the rule)

**Calibration was poor for every signal** (RMS 158–221 px). The cause: Fatih
did not tilt his head down for the bottom dots. MP pitch at the neutral
segments:

| Pose | A | B |
| --- | --- | --- |
| Centre | +21.8° | +20.5° |
| Bottom left | +20.8° | +19.8° |
| Bottom right | +24.0° | +19.4° |
| Top left | +12.8° | +11.6° |
| Top right | +5.2° | +2.6° |

Yaw was consistent. The vertical pixel scale is therefore badly determined,
and every pixel value above is inflated.

**A calibration-free check:** the wink shift in each signal's own units,
divided by its left–right pose span (the mean of the left poses against the
mean of the right poses):

| Signal | A | B |
| --- | --- | --- |
| MP | 2.50° = 11.5 % of a 21.6° span | 2.08° = 10.5 % of 19.9° |
| RIGID | 2.45° = 9.0 % of 27.1° | 2.00° = 8.1 % of 24.8° |
| NOSE | 0.004 = 4.1 % of 0.100 (image width) | 0.005 = 5.0 % of 0.093 |

- RIGID moves about as many degrees as MP during a wink. The rigid set still
  deforms (inner eye corners, temples), or the head really turns a little.
- NOSE is lower at almost every pose. Per-pose counts are small (1–8 winks).

| Pose | MP (A / B) | NOSE (A / B) |
| --- | --- | --- |
| Centre | 12 % / 9 % | 8 % / 5 % |
| Top left | 9 % / 11 % | 3 % / 5 % |
| Bottom right | 9 % / 11 % | 4 % / 6 % |
| Top right | 10 % / 13 % | 7 % / 4 % |
| Bottom left | 14 % / 6 % | 3 % / 3 % |

**Caveats:**
- One participant, a library setting and a short break.
- NOSE was not preregistered as a candidate.
- The nose tip also moves with head translation, not only rotation. In #156
  NOSE passed the targeting test but was the slowest of the three (median
  4.11 s against 3.79 s for RAY).
- Smile and mouth open were not tested.

## Consequences

- The rigid-landmark pose is not pursued as specified.
- A NOSE pointer for the desktop head mode is a candidate for a separate,
  human-approved task, for example a Settings switch, plus a preregistered
  comparison with RAY that includes vertical poses with a clear head tilt
  instruction. Nothing in the desktop changes because of this experiment.
