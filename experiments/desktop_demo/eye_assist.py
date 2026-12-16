"""Head pointer whose resting cursor is moved by the eyes (Issue #179).

While the head moves, the cursor is the head point, unchanged. Once the head has
been still for a moment, the cursor continues from where it is and follows the
*change* in gaze, so neither the gaze model's constant error nor the switch itself
moves it. A real head movement glides it back to the head point.

Pure logic in screen pixels; no camera, model or OS access. The constants are
development values to be judged live, not validated thresholds.
"""

from collections import deque
from math import dist, exp, isfinite
from statistics import median

STILL_SECONDS = 0.4  # the head must rest this long before the eyes take over
STILL_PX = 40.0  # largest distance from the window's median that still counts as rest
HEAD_WINDOW_SECONDS = 0.5
MOVE_PX = 80.0  # a head movement beyond this takes the cursor back
DRIFT_SECONDS = 4.0  # slow posture drift is absorbed, not read as a movement
RETURN_SECONDS = 0.35  # glide from the gaze position back to the head position
EYE_MIN_SAMPLES = 2  # gaze samples needed, captured since the head became still
EYE_STEADY_PX = 150.0  # and no farther apart than this, so a glance is no reference
EYE_TIMEOUT_SECONDS = 1.0  # without gaze for this long the head takes over again
HEAD_GAP_SECONDS = 0.6  # after a longer tracking gap everything starts again
# Gaze captured just before, during or just after a closure or expression is wrong.
HOLD_BEFORE_SECONDS, HOLD_AFTER_SECONDS = 0.1, 0.2
# A longer "closure" is someone looking down, not a wink.
MAX_HOLD_SECONDS = 1.5


def centre(points):
    return tuple(median(axis) for axis in zip(*points, strict=True))


class HeadEyePointer:
    def __init__(self, size):
        self.size = size
        self.switches = self.frames = self.eye_frames = self.gaze_samples = 0
        self.reset()

    def reset(self):
        self.mode = "head"
        self.stamp = self.output = None
        self.heads = deque()  # (stamp, point) of the recent unheld head samples
        self.eyes = deque(maxlen=6)  # (stamp, point) of accepted gaze samples
        self.held_stamps = deque(maxlen=90)
        self.still_since = self.held_since = None
        self.offset = self.left_at = None
        self.base = self.head_anchor = self.eye_anchor = self.eyes_from = None

    def counts(self):
        """Counters since the last call, for the diagnostics log (no positions)."""
        values = (self.switches, self.frames, self.eye_frames, self.gaze_samples)
        self.switches = self.frames = self.eye_frames = self.gaze_samples = 0
        return values

    def update(self, stamp, head, gaze=(), held=False, head_only=False):
        """The cursor target for one head sample (None while the head is missing).

        ``gaze``: new ``(capture time, point or None)`` samples. ``held``: an eye
        closure or face gesture is in progress. ``head_only``: head scrolling, which
        must never be driven by the eyes.
        """
        fresh = stamp != self.stamp
        if fresh and self.stamp is not None and not 0 < stamp - self.stamp <= HEAD_GAP_SECONDS:
            self.reset()
        if head_only:
            self.reset()
            self.stamp, self.output = stamp, head
            return head
        held = self._capped(stamp, held)
        if held and stamp not in self.held_stamps:
            self.held_stamps.append(stamp)
        self._accept(gaze)
        if head is None:
            if held:
                self.stamp = stamp  # eyes closed, not a lost face
            return None
        if not fresh:
            return self.output
        previous, self.stamp = self.stamp, stamp
        self.frames += 1
        if held:
            self.heads.clear()
            self.still_since = None
        else:
            self.heads.append((stamp, head))
            while stamp - self.heads[0][0] > HEAD_WINDOW_SECONDS:
                self.heads.popleft()
        if self.mode == "eye":
            self._follow_eyes(stamp, previous, head, held)
        if self.mode == "head":
            self.output = self._head_point(stamp, head)
            if not held:
                self._try_eyes(stamp)
        else:
            self.eye_frames += 1
        return self.output

    def _capped(self, stamp, held):
        if not held:
            self.held_since = None
            return False
        if self.held_since is None:
            self.held_since = stamp
        return stamp - self.held_since <= MAX_HOLD_SECONDS

    def _accept(self, gaze):
        for stamp, point in gaze or ():
            if point is None or not all(isfinite(v) for v in point):
                continue
            if self.eyes and stamp <= self.eyes[-1][0]:
                continue
            if any(
                -HOLD_AFTER_SECONDS <= held - stamp <= HOLD_BEFORE_SECONDS
                for held in self.held_stamps
            ):
                continue
            self.eyes.append((stamp, tuple(point)))
            self.gaze_samples += 1

    def _head_point(self, stamp, head):
        if self.offset is None:
            return head
        done = (stamp - self.left_at) / RETURN_SECONDS
        if done >= 1:
            self.offset = None
            return head
        rest = 1 - done * done * (3 - 2 * done)
        return tuple(h + rest * o for h, o in zip(head, self.offset, strict=True))

    def _try_eyes(self, stamp):
        points = [point for _, point in self.heads]
        middle = centre(points)
        if any(dist(point, middle) > STILL_PX for point in points):
            self.still_since = None
            return
        if self.still_since is None:
            self.still_since = self.heads[0][0]
        if stamp - self.still_since < STILL_SECONDS or self.offset is not None:
            return
        eyes = [point for seen, point in self.eyes if seen >= self.still_since][-3:]
        if len(eyes) < EYE_MIN_SAMPLES or stamp - self.eyes[-1][0] > EYE_TIMEOUT_SECONDS:
            return
        anchor = centre(eyes)
        if any(dist(point, anchor) > EYE_STEADY_PX for point in eyes):
            return
        self.mode = "eye"
        self.switches += 1
        self.base, self.head_anchor, self.eye_anchor = self.output, middle, anchor
        self.eyes_from = self.still_since

    def _follow_eyes(self, stamp, previous, head, held):
        if held:
            return  # the cursor stays; the head shift of a wink or smile is no movement
        if not self.eyes or stamp - self.eyes[-1][0] > EYE_TIMEOUT_SECONDS + self._held_for(stamp):
            self._leave(stamp, head)
            return
        recent = [point for _, point in self.heads][-3:]
        if len(recent) == 3:
            middle = centre(recent)
            if dist(middle, self.head_anchor) > MOVE_PX:
                self._leave(stamp, head)
                return
            gain = 1 - exp(-(stamp - previous) / DRIFT_SECONDS)
            self.head_anchor = tuple(
                a + gain * (m - a) for a, m in zip(self.head_anchor, middle, strict=True)
            )
        gaze = centre([point for seen, point in self.eyes if seen >= self.eyes_from][-3:])
        self.output = tuple(
            max(0.0, min(limit - 1, b + g - a))
            for b, g, a, limit in zip(self.base, gaze, self.eye_anchor, self.size, strict=True)
        )

    def _held_for(self, stamp):
        """How long gaze was recently unusable because of a closure or expression."""
        recent = [s for s in self.held_stamps if stamp - s <= EYE_TIMEOUT_SECONDS]
        if not recent:
            return 0.0
        last_gaze = self.eyes[-1][0]
        return max(0.0, recent[-1] + HOLD_AFTER_SECONDS - last_gaze)

    def _leave(self, stamp, head):
        self.mode, self.still_since = "head", None
        self.left_at = stamp
        self.offset = tuple(o - h for o, h in zip(self.output, head, strict=True))
