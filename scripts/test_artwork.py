"""Validate the exact images referenced by the profile, without network calls."""
import base64
from pathlib import Path
import re
import unittest
from xml.etree import ElementTree as ET

from theme import still

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
POSES = ROOT / "scripts" / "poses"


class TestArtwork(unittest.TestCase):
    def test_readme_sources(self):
        text = (ROOT / "README.md").read_text(encoding="utf8")
        pictures = re.findall(r"<picture>.*?</picture>", text, re.S)
        self.assertEqual(len(pictures), 10)
        self.assertEqual(len(pictures), text.count("<img "))
        files = set()
        for pic in pictures:
            self.assertRegex(pic, r'<img [^>]*alt="[^"]+"')
            self.assertIn("(prefers-color-scheme: dark)", pic)
            self.assertIn("(prefers-reduced-motion: reduce)", pic)
            variants = re.findall(r'(?:src|srcset)="\./assets/([a-z-]+\.svg)"', pic)
            files.update(variants)
            self.assertEqual(len(variants), pic.count("<source ") + 1)
            dimensions = {ET.parse(ASSETS / name).getroot().get("viewBox")
                          for name in variants}
            self.assertEqual(len(dimensions), 2 if "-mobile" in pic else 1)
        self.assertEqual(files, {p.name for p in ASSETS.glob("*.svg")})

    def test_self_contained(self):
        for file in [*ASSETS.glob("*.svg"), *POSES.glob("*.svg")]:
            with self.subTest(file=file.name):
                text = file.read_text(encoding="utf8")
                self.assertNotRegex(text, r"(?m)[ \t]+$")
                self.assertNotRegex(text, r"(?i)<!|<\?|@import|@font-face|<script|foreignObject|<text\b|<animate")
                self.assertNotIn("TEST FIXTURE", text)
                tree = ET.fromstring(text)
                self.assertTrue(tree.get("viewBox"))
                ids = [el.get("id") for el in tree.iter() if el.get("id")]
                self.assertEqual(len(ids), len(set(ids)))
                for ref in re.findall(r"url\(([^)]+)\)", text):
                    self.assertIn(ref, ["#" + i for i in ids])
                for el in tree.iter():
                    for key, value in el.attrib.items():
                        key = key.split("}")[-1].lower()
                        self.assertFalse(key.startswith("on"))
                        if key != "href":
                            continue
                        if value.startswith("#"):
                            self.assertIn(value[1:], ids)
                        else:
                            self.assertEqual(el.tag, "{http://www.w3.org/2000/svg}image")
                            header, data = value.split(",", 1)
                            self.assertEqual(header, "data:image/webp;base64")
                            raw = base64.b64decode(data, validate=True)
                            self.assertEqual(raw[:4] + raw[8:12], b"RIFFWEBP")
                if file.stem.endswith("-still"):
                    self.assertNotRegex(text, "@keyframes|animation:")
                    continue
                self.assertIn("@keyframes", text)
                if file.parent == ASSETS:
                    fixed = file.with_name(file.stem + "-still.svg")
                    self.assertEqual(fixed.read_text(encoding="utf8"), still(text))

    def test_theme_parity(self):
        for folder in (ASSETS, POSES):
            for file in folder.glob("*.svg"):
                if "-dark" in file.stem:
                    continue
                with self.subTest(file=file.name):
                    other = file.stem.removesuffix("-still") + "-dark"
                    if file.stem.endswith("-still"):
                        other += "-still"
                    day = ET.parse(file).getroot()
                    night = ET.parse(folder / (other + ".svg")).getroot()
                    self.assertEqual(day.get("viewBox"), night.get("viewBox"))
                    self.assertEqual(day.findtext("{*}title"), night.findtext("{*}title"))
                    if file.name.startswith("trail"):
                        self.assertEqual([e.attrib for e in day.findall(".//*[@data-date]")],
                                         [e.attrib for e in night.findall(".//*[@data-date]")])
                    if file.name.startswith("activity"):
                        self.assertEqual(day.findtext("{*}desc"), night.findtext("{*}desc"))
