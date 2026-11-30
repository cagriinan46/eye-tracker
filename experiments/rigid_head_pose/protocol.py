"""Frozen recording protocol and signal definitions (Issue #169 preregistration).

Changing anything here after the first session invalidates the preregistered rule.
"""

# Head poses: the participant points the nose at a dot at these screen fractions.
POSES = (
    ("centre", (0.50, 0.50)),
    ("top_left", (0.15, 0.15)),
    ("bottom_right", (0.85, 0.85)),
    ("top_right", (0.85, 0.15)),
    ("bottom_left", (0.15, 0.85)),
)
# Segments recorded at every pose: (name, seconds, Turkish instruction).
SEGMENTS = (
    ("neutral", 4.0, "Burnunu noktaya cevir, rahat dur."),
    ("wink_right", 7.0, "Burun noktada: SAG gozunu 3 kez kirp."),
    ("wink_left", 7.0, "Burun noktada: SOL gozunu 3 kez kirp."),
    ("smile", 6.0, "Burun noktada: 2 kez gulumse, aralarda normal yuz."),
    ("mouth_open", 6.0, "Burun noktada: 2 kez agzini ac ve kapat."),
    ("brows", 6.0, "Burun noktada: 2 kez kaslarini kaldir."),
)
READY_SECONDS = 2.5  # instruction shown, nothing recorded
SESSIONS_REQUIRED = 2

# MediaPipe Face Mesh indices treated as rigid: forehead centre, glabella, nose
# bridge and dorsum, inner eye corners, and the face's sides at the temples and
# cheekbones. Lids, outer eye corners, brows, cheeks, mouth and jaw are excluded.
RIGID = (151, 9, 8, 168, 6, 197, 195, 5, 133, 362, 127, 356, 234, 454)
NOSE_TIP = 1
# Blendshapes saved per frame (MediaPipe names).
BLENDSHAPES = (
    "eyeBlinkLeft",
    "eyeBlinkRight",
    "mouthSmileLeft",
    "mouthSmileRight",
    "jawOpen",
    "browInnerUp",
    "mouthPucker",
)


def schedule():
    """Every (pose name, pose fraction, segment name, seconds, text) in order."""
    return [
        (pose, fraction, name, seconds, text)
        for pose, fraction in POSES
        for name, seconds, text in SEGMENTS
    ]
