"""Local path lettering. No runtime font loading, text shaping or system fallback."""
from html import escape
import json
from pathlib import Path

from theme import MORNING

FACES = json.loads(Path(__file__).with_name("type.json").read_text(encoding="utf8"))


def lettering(text, x, y, size, face="ui", color=MORNING["label"], align="left", limit=None):
    font = FACES[face]
    pen, paths = 0, []
    for index, char in enumerate(text):
        if index:
            pen += font["kerning"].get(text[index - 1:index + 1], 0)
        width, path = font["glyphs"][char]
        if path:
            paths.append(f'<path transform="translate({pen})" d="{path}"/>')
        pen += width
    scale = min(size / 1000, limit / pen) if limit and pen else size / 1000
    x -= {"left": 0, "center": .5, "right": 1}[align] * pen * scale
    return (f'<g aria-label="{escape(text)}" fill="{color}" '
            f'transform="translate({x:.2f} {y}) scale({scale:.7f} -{scale:.7f})">'
            + "".join(paths) + "</g>")
