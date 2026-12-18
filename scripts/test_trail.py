"""Offline tests. Synthetic calendars never go into assets/."""
import json
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from xml.etree import ElementTree as ET

import trail
from illustration import activity, behavior

END = date(2024, 12, 29)  # The test year includes leap day and two partial weeks.


def fixture(end=END, counts=()):
    weeks = []
    start = trail.start_date(end)
    for i in range((end - start).days + 1):
        d = start + timedelta(days=i)
        wd = d.isoweekday() % 7
        if not weeks or wd == 0:
            weeks.append({"firstDay": d.isoformat(), "contributionDays": []})
        j = (end - d).days
        count = counts[-j-1] if j < len(counts) else 0
        weeks[-1]["contributionDays"].append({
            "date": d.isoformat(), "weekday": wd, "contributionCount": count,
            "contributionLevel": trail.LEVELS[min(count, 4)]})
    return {"data": {"user": {"login": trail.LOGIN, "contributionsCollection": {
        "contributionCalendar": {"totalContributions": sum(counts), "weeks": weeks}}}}}


class TestTrail(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.days = trail.parse_calendar(fixture(counts=[1, 0, 2]), END)

    def test_leap_and_partial_weeks(self):
        self.assertEqual(len(self.days), 366)
        self.assertEqual(trail.start_date(date(2024, 2, 29)), date(2023, 3, 1))
        self.assertIn(date(2024, 2, 29), [d.date for d in self.days])
        trail.save(self.days, self.folder, fixture=True)
        for path in self.folder.glob("trail*.svg"):
            with self.subTest(file=path.name):
                tree = ET.parse(path)
                lights = tree.findall(".//*[@data-date]")
                self.assertEqual([el.get("data-date") for el in lights],
                                 [str(d.date) for d in self.days[-7:]])
                self.assertEqual([el.get("data-level") for el in lights],
                                 ["0", "0", "0", "0", "1", "0", "2"])
                self.assertEqual([el.find('./*[@class="pulse"]') is not None for el in lights],
                                 [False, False, False, False, True, False, True])
                self.assertIn("0, 0, 0, 0, 1, 0, 2", tree.findtext("{*}desc"))
                self.assertIn("TEST FIXTURE", tree.findtext("{*}title"))

    def test_adventure_sources(self):
        trail.save(self.days, self.folder, fixture=True)
        for mobile in ("", "-mobile"):
            for theme in ("", "-dark"):
                path = self.folder / f"trail{mobile}{theme}.svg"
                svg = path.read_text(encoding="utf8")
                self.assertIn("16s steps(1,end) infinite", svg)
                fixed = path.with_name(path.stem + "-still.svg").read_text(encoding="utf8")
                self.assertEqual(fixed, trail.still(svg))
                self.assertNotIn("@keyframes", fixed)
                self.assertIn(".frames{transform:translate(0,-627px)}", fixed)
                for bad in ('id="plate"', 'id="poses" onload="alert()"', 'id="other"'):
                    with self.assertRaises(ValueError):
                        trail.validate(svg.replace('id="poses"', bad), 7, plates=("plate", "poses"))

    def test_week_rollover(self):
        end = date(2025, 1, 2)
        days = trail.parse_calendar(fixture(end, [4, 1, 2, 3, 4, 1, 2, 3]), end)
        trail.save(days, self.folder, fixture=True)
        lights = ET.parse(self.folder / "trail.svg").findall(".//*[@data-date]")
        self.assertEqual([el.get("data-date") for el in lights], [str(d.date) for d in days[-7:]])
        self.assertTrue(all(el.find('./*[@class="pulse"]') is not None for el in lights))
        with self.assertRaises(ValueError):
            trail.save(days[-6:], self.folder, fixture=True)

    def test_all_zero_and_idempotent(self):
        days = trail.parse_calendar(fixture(), END)
        trail.save(days, self.folder, fixture=True)
        first = {p.name: p.read_bytes() for p in self.folder.iterdir()}
        lights = ET.fromstring(first["trail.svg"]).findall(".//*[@data-date]")
        self.assertEqual(len(lights), 7)
        self.assertTrue(all(el.find('./*[@class="pulse"]') is None for el in lights))
        with patch("trail.os.replace") as replace:
            trail.save(days, self.folder, fixture=True)
            replace.assert_not_called()
        self.assertEqual(first, {p.name: p.read_bytes() for p in self.folder.iterdir()})

    def test_fixture_cli_and_isolation(self):
        source = self.folder / "test.json"
        source.write_text(json.dumps(fixture()), encoding="utf8")
        with patch("sys.argv", ["trail.py", "--fixture", str(source), "--end", str(END),
                                "--out", str(self.folder)]):
            trail.main()
        self.assertIn("TEST FIXTURE", (self.folder / "trail.svg").read_text(encoding="utf8"))
        with patch("trail.ASSETS", self.folder), self.assertRaises(ValueError):
            trail.save(self.days, self.folder, fixture=True)

    def test_invalid_response(self):
        for key, invalid in (("weekday", 1), ("date", "2028-02-29"), ("contributionCount", -1),
                             ("contributionCount", True), ("contributionLevel", "INVALID")):
            data = fixture()
            cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
            cal["weeks"][0]["contributionDays"][0][key] = invalid
            with self.assertRaises(ValueError):
                trail.parse_calendar(data, END)
        for mutate in ("empty", "gap", "total", "owner", "api"):
            data = fixture()
            cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
            if mutate == "empty":
                cal["weeks"] = []
            if mutate == "gap":
                del cal["weeks"][5]
            if mutate == "total":
                cal["totalContributions"] = 3
            if mutate == "owner":
                data["data"]["user"]["login"] = "other"
            if mutate == "api":
                data["errors"] = [{"type": "RATE_LIMITED"}]
            with self.assertRaises(ValueError):
                trail.parse_calendar(data, END)

    def test_failures_preserve_all_files(self):
        trail.save(self.days, self.folder, fixture=True)
        before = {p.name: p.read_bytes() for p in self.folder.iterdir()}
        with patch("sys.argv", ["trail.py", "--out", str(self.folder)]), \
             patch.dict("os.environ", {"GITHUB_TOKEN": "offline-test"}):
            for code in (403, 429, 502):
                error = HTTPError("", code, "", {}, None)
                self.addCleanup(error.close)
                with patch("trail.request", side_effect=error), \
                     self.assertRaises(HTTPError):
                    trail.main()
        # A change to the first scene must not land if a later one fails validation.
        scenes = [before["trail.svg"].decode()+"\n", before["trail-dark.svg"].decode(),
                  before["trail-mobile.svg"].decode(), "<svg/>"]
        with patch("trail.render", side_effect=scenes), \
             self.assertRaises(ValueError):
            trail.save(self.days, self.folder, fixture=True)
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.folder.iterdir()})

    def test_public_visibility(self):
        parser = trail.PublicCalendar()
        parser.feed(f'<div data-graph-url="/x" data-url="/longnv99"><td id="a" data-date="{END}" '
                    'data-level="0"></td><tool-tip for="a">No contributions on Sunday.</tool-tip></div>')
        self.assertEqual(parser.visible(self.days[-1:]), [trail.Day(END, 0, 0)])
        parser.cells[str(END)] = ("a", 1)
        parser.tips["a"] = 1
        with self.assertRaises(ValueError):
            parser.visible(self.days[-1:])

    def test_stats_exclude_forks(self):
        repo = {"isPrivate": False, "isFork": False, "stargazerCount": 2,
                "languages": {"totalCount": 1, "edges": [{"node": {"name": "Go"}, "size": 3}]}}
        data = {"data": {"user": {"repositories": {"totalCount": 2,
                "nodes": [repo, dict(repo, isFork=True)]}}}}
        self.assertEqual(trail.repo_stats(data), (2, 2, ["Go"]))
        repo["languages"]["edges"][0]["node"]["name"] = "<script/>"
        with self.assertRaises(ValueError):
            trail.repo_stats(data)

    def test_states_and_thresholds(self):
        cases = {"sleeping": [0], "walking": [1], "playing": [1, 2, 3, 4, 3],
                 "celebrating": [1, 2, 3, 4, 4], "tuna": [2]*7, "record": [2]*6 + [3]}
        details = {"sleeping": "dozing", "walking": "inspecting the circuit",
                   "playing": "playing with a ball", "celebrating": "celebrating",
                   "tuna": "earned a fish", "record": "earned a crown"}
        for state, counts in cases.items():
            days = trail.parse_calendar(fixture(counts=counts), END)
            self.assertEqual(behavior(days)[0], state)
            for mobile in (True, False):
                for dark in (False, True):
                    svg = activity(days, (2, 3, ["Go"]), mobile, True, dark=dark)
                    trail.validate(svg, 0, plates=("plate",))
                    self.assertIn("TEST FIXTURE", svg)
                    self.assertIn(details[state], svg)
                    self.assertIn('aria-label="Go"', svg)
                    self.assertNotIn("@keyframes", trail.still(svg))

    def test_hood_sources(self):
        trail.save(self.days, self.folder, fixture=True, stats=(12, 4, ["Go", "Java"]))
        for size in ("", "-mobile"):
            for theme in ("", "-dark"):
                path = self.folder / f"activity{size}{theme}.svg"
                svg = path.read_text(encoding="utf8")
                self.assertIn("3 Contributions, 12 Public repos, 4 Stars earned, 1 Streak in days", svg)
                self.assertIn("Go · Java", svg)
                self.assertEqual(trail.still(svg),
                                 path.with_name(path.stem+"-still.svg").read_text(encoding="utf8"))
                for changed in (svg.replace('id="plate"', 'id="plate" onload="alert()"'),
                                svg.replace('data:image/webp', 'https://example.com/image'),
                                svg.replace('data:image/webp;base64,', 'data:image/webp;base64,AAAA')):
                    with self.assertRaises(ValueError):
                        trail.validate(changed, 0, plates=("plate",))

    def test_local_clock_and_poses(self):
        for hour, target in ((23, "wake"), (2, "code"), (5, "sleep"),
                             (7, "mouse"), (11, "game"), (15, "night")):
            now = datetime(2024, 1, 1, hour, 17, tzinfo=timezone.utc)
            self.assertEqual(trail.desk_pose(now), target)
            trail.save(self.days, self.folder, now=now)
            for theme in ("", "-dark"):
                pose = Path(__file__).parent / "poses" / f"{target}{theme}.svg"
                expected = pose.read_text(encoding="utf8")
                desk = self.folder / f"desk{theme}.svg"
                self.assertEqual(desk.read_text(encoding="utf8"), expected)
                fixed = self.folder / f"desk{theme}-still.svg"
                self.assertEqual(fixed.read_text(encoding="utf8"), trail.still(expected))

    def test_unsafe_svg(self):
        for bad in ('<script/>', '<foreignObject/>', '<use href="https://example.com"/>',
                    '<g onclick="x()"/>', '<style>@import "font";</style>'):
            with self.assertRaises(ValueError):
                trail.validate(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1">{bad}</svg>', 0)


if __name__ == "__main__":
    unittest.main()
