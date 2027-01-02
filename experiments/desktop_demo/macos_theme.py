"""AppKit colors matching the desktop web themes."""

from dataclasses import dataclass
from functools import lru_cache

import AppKit as UI


@dataclass(frozen=True)
class Palette:
    background: UI.NSColor
    surface: UI.NSColor
    selected: UI.NSColor
    line: UI.NSColor
    text: UI.NSColor
    muted: UI.NSColor
    accent: UI.NSColor
    accent_ink: UI.NSColor


THEMES = {
    "lavender": "15131b 211d2b 342a46 3b3449 f3eff8 bdb3cc c6b0ef 261b39",
    "sage": "141917 202a25 2b3e31 3c4c43 eff6f1 b7c9bc acd3b9 1c3023",
    "dark": "101318 191f29 283346 364052 eef1f7 b9c1d0 aab9d2 1b2537",
    "copper": "1a1513 2b221e 433024 533e34 f9f0eb cebdb3 e6a077 3b2117",
}


@lru_cache(maxsize=len(THEMES))
def palette_for(theme):
    return Palette(
        *(
            UI.NSColor.colorWithSRGBRed_green_blue_alpha_(
                *(int(rgb[i : i + 2], 16) / 255 for i in (0, 2, 4)), 1.0
            )
            for rgb in THEMES.get(theme, THEMES["lavender"]).split()
        )
    )
