"""Optional authoring step. Run with a folder of the three source files described in README."""
import json
from pathlib import Path
import string
import sys

from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
import uharfbuzz as hb

ALPHABET = string.ascii_letters + string.digits + " >.,:/@'’+-#·–!&"
FACES = {
    "ui": ("plusjakartasans", 500, ALPHABET),
    "strong": ("plusjakartasans", 600, "Hi, I’mNguyen Van Long"),
    "brand": ("fredoka", 700, "Snopy!"),
    "mono": ("jetbrainsmono", 500, ALPHABET),
    "number": ("jetbrainsmono", 600, "0123456789,-"),
}


def convert(path, weight, alphabet):
    font = TTFont(path)
    assert font["head"].unitsPerEm == 1000
    glyphs = font.getGlyphSet(location={"wght": weight})
    outlines = {}
    for char in sorted(set(alphabet)):
        glyph = glyphs[font.getBestCmap()[ord(char)]]
        pen = SVGPathPen(glyphs, ntos=lambda n: str(round(n)))
        glyph.draw(pen)
        outlines[char] = [round(glyph.width), pen.getCommands()]
    face = hb.Font(hb.Face(path.read_bytes()))
    face.set_variations({"wght": weight})
    kern = {}
    if not face.face.upem == 1000:
        raise ValueError("Unexpected font metrics")
    for first in outlines:
        for second in outlines:
            buf = hb.Buffer()
            pair = first + second
            buf.add_str(pair)
            buf.guess_segment_properties()
            hb.shape(face, buf, {"liga": False, "calt": False})
            adjust = sum(g.x_advance for g in buf.glyph_positions) - sum(outlines[c][0] for c in pair)
            if abs(adjust) > 1:
                kern[pair] = adjust
    return {"glyphs": outlines, "kerning": kern}


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    data = {key: convert(folder / (name + ".ttf"), weight, alphabet)
            for key, (name, weight, alphabet) in FACES.items()}
    Path(__file__).with_name("type.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
