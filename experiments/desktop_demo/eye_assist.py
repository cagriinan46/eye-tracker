"""Eyes bring the head cursor near a target, the head places it (Issue #179).

The cursor is always ``head point + offset``:

- With no offset it is the plain head pointer.
- A clear look elsewhere, with the head at rest, moves the cursor to the gaze point.
- A small head movement then moves it from there one to one (fine adjustment). The
  eyes stay out until they clearly look somewhere else.
- A large head turn removes the offset in step with the turn, so the cursor ends at
  the head point without moving on its own.

A click tells where the user was really looking, so the gaze error at clicks
corrects later looks nearby (in memory only).

Pure logic in screen pixels; no camera, model or OS access. The constants are
development values to be judged live, not validated thresholds.
"""

from collections import deque
from math import dist, exp, isfinite
from statistics import median

HEAD_WINDOW_SECONDS = 0.4  # the head must rest this long before a look counts
STILL_PX = 40.0  # largest distance from the window's median that still is rest
FINE_PX = 160.0  # head travel that only adjusts the cursor
TURN_PX = 450.0  # at this travel the cursor is back at the head point
GAZE_SAMPLES = 3  # a look: this many samples in a row ...
GAZE_STEADY_PX = 110.0  # ... this close to their median
GAZE_AGE_SECONDS = 0.5
LOOK_MEMORY = 10  # samples averaged into the remembered look, so noise cannot end it
LOOK_PX = 150.0  # the eyes must leave their last look, and the cursor, by this much
FIRST_LOOK_PX = 250.0  # stricter while no earlier look is known (after a head turn)
HEAD_GAP_SECONDS = 0.6  # after a longer tracking gap everything starts again
# Gaze captured just before, during or just after a closure or expression is wrong.
HOLD_BEFORE_SECONDS, HOLD_AFTER_SECONDS = 0.1, 0.2
# A longer "closure" is someone looking down, not a wink.
MAX_HOLD_SECONDS = 1.5
# Corrections from clicks: a larger error means the eyes had already left.
CLICK_ERROR_PX = 160.0
CLICK_REACH_PX = 400.0
CLICK_GAZE_AGE_SECONDS = 2.0


def centre(points):
    return tuple(median(axis) for axis in zip(*points, strict=True))


def shifted(point, by, scale=1.0):
    return tuple(p + scale * b for p, b in zip(point, by, strict=True))


def difference(a, b):
    return tuple(p - q for p, q in zip(a, b, strict=True))


class HeadEyePointer:
    def __init__(self, size):
        self.size = size
        self.looks = self.frames = self.offset_frames = self.gaze_samples = 0
        self.corrections = deque(maxlen=12)  # (gaze point, error) at recent clicks
        self.reset()

    def reset(self):
        """Back to the plain head pointer; learned corrections stay."""
        self.stamp = self.output = None
        self.heads = deque()  # (stamp, point) of the recent unheld head samples
        self.eyes = deque(maxlen=6)  # (stamp, point) of accepted gaze samples
        self.held_stamps = deque(maxlen=90)
        self.held_since = None
        self.offset = None
        self.anchor = None  # (head point, offset) where the current head travel began
        self.last_look = None  # gaze point of the last look; None after a head turn
        self.looked_at = -1.0
        self.look_samples = 0
        self.scrolling = False

    def counts(self):
        """Counters since the last call, for the diagnostics log (no positions)."""
        values = (self.looks, self.frames, self.offset_frames, self.gaze_samples)
        self.looks = self.frames = self.offset_frames = self.gaze_samples = 0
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
        held = self._capped(stamp, held)
        if held and stamp not in self.held_stamps:
            self.held_stamps.append(stamp)
        self._accept(gaze)
        if head is None:
            if held or head_only:
                self.stamp = stamp  # eyes closed, not a lost face
            return None
        if head_only:
            self.stamp, self.scrolling = stamp, True
            self.heads.clear()
            return head
        if not fresh:
            return self.output
        self.stamp = stamp
        self.frames += 1
        if self.scrolling:
            # The scrolling head movement must not move the cursor afterwards.
            self.scrolling = False
            if self.offset is not None and self.output is not None:
                self._place(head, self.output)
        if held or self._just_held(stamp):
            # A wink or smile shifts the nose reading; that is no head movement.
            self.heads.clear()
            if self.offset is None or self.output is None:
                self.output = head
            else:
                self.offset_frames += 1
            return self.output
        self.heads.append((stamp, head))
        while stamp - self.heads[0][0] > HEAD_WINDOW_SECONDS:
            self.heads.popleft()
        if self.offset is not None:
            self._follow_head()
        self.output = self._on_screen(head)
        if self.offset is not None and self.output != shifted(head, self.offset):
            self._place(head, self.output)  # no hidden travel beyond the screen edge
        if self._resting(stamp):
            if self.offset is not None:
                # Each rest starts a new adjustment; only one large turn returns.
                self.anchor = (centre([p for _, p in self.heads]), self.offset)
            self._look(stamp, head)
        elif self.offset is None:
            self.last_look = None  # the head is pointing: be strict about gaze errors
        self.offset_frames += self.offset is not None
        return self.output

    def _capped(self, stamp, held):
        if not held:
            self.held_since = None
            return False
        if self.held_since is None:
            self.held_since = stamp
        return stamp - self.held_since <= MAX_HOLD_SECONDS

    def _just_held(self, stamp):
        return bool(self.held_stamps) and stamp - self.held_stamps[-1] < HOLD_AFTER_SECONDS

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

    def _on_screen(self, head):
        if self.offset is None:
            return head
        return tuple(
            max(0.0, min(limit - 1, value))
            for value, limit in zip(shifted(head, self.offset), self.size, strict=True)
        )

    def _place(self, head, point):
        self.offset = difference(point, head)
        self.anchor = (head, self.offset)

    def _follow_head(self):
        """Keep the offset for small head travel; a large turn removes it gradually."""
        start, offset = self.anchor
        travel = dist(centre([p for _, p in self.heads][-3:]), start)
        if travel <= FINE_PX:
            return
        if travel >= TURN_PX:
            self.offset = self.anchor = self.last_look = None
            return
        part = (travel - FINE_PX) / (TURN_PX - FINE_PX)
        kept = 1 - part * part * (3 - 2 * part)
        # Turning back does not restore what the turn already removed.
        if kept * dist(offset, (0, 0)) < dist(self.offset, (0, 0)):
            self.offset = shifted((0.0, 0.0), offset, kept)

    def _resting(self, stamp):
        if stamp - self.heads[0][0] < 0.8 * HEAD_WINDOW_SECONDS:
            return False
        points = [point for _, point in self.heads]
        middle = centre(points)
        return all(dist(point, middle) <= STILL_PX for point in points)

    def _look(self, stamp, head):
        recent = [(seen, p) for seen, p in self.eyes if seen > self.looked_at][-GAZE_SAMPLES:]
        if len(recent) < GAZE_SAMPLES or stamp - recent[-1][0] > GAZE_AGE_SECONDS:
            return
        gaze = centre([point for _, point in recent])
        if any(dist(point, gaze) > GAZE_STEADY_PX for _, point in recent):
            return
        target = self.corrected(gaze)
        if self.last_look is None:
            away = dist(target, self.output) > FIRST_LOOK_PX
        elif any(dist(point, self.last_look) <= LOOK_PX for _, point in recent):
            # Still the same look: the head may adjust in peace.
            if self.look_samples < LOOK_MEMORY:
                self.look_samples += 1
                by = difference(recent[0][1], self.last_look)
                self.last_look = shifted(self.last_look, by, 1 / self.look_samples)
                self.looked_at = recent[0][0]
            return
        else:
            away = dist(target, self.output) > LOOK_PX
        self.last_look, self.looked_at = gaze, recent[-1][0]
        self.look_samples = GAZE_SAMPLES
        if away:
            self.looks += 1
            self._place(head, target)
            self.output = self._on_screen(head)
            self._place(head, self.output)

    def corrected(self, gaze):
        """``gaze`` plus the nearby click errors, held back while there are few."""
        total, weight = (0.0, 0.0), 1.0
        for seen, error in self.corrections:
            near = exp(-((dist(seen, gaze) / CLICK_REACH_PX) ** 2))
            total, weight = shifted(total, error, near), weight + near
        return shifted(gaze, total, 1 / weight)

    def clicked(self, point):
        """Learn from a click; returns the gaze error (before, after correction) in px."""
        if self.stamp is None or len(self.eyes) < GAZE_SAMPLES:
            return None
        recent = list(self.eyes)[-GAZE_SAMPLES:]
        if self.stamp - recent[0][0] > CLICK_GAZE_AGE_SECONDS:
            return None
        gaze = centre([seen for _, seen in recent])
        result = dist(point, gaze), dist(point, self.corrected(gaze))
        if result[0] <= CLICK_ERROR_PX:
            self.corrections.append((gaze, difference(point, gaze)))
        return result
