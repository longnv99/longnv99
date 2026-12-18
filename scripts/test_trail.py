"""Offline tests. Synthetic calendars never go into assets/."""
from datetime import date, datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from xml.etree import ElementTree as ET

from illustration import behavior, activity
import trail

END = date(2024, 12, 29)  # Starts on Saturday and ends on Sunday, spanning 54 columns.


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
        for suffix, weeks in (("", 54), ("-mobile", 13)):
            tree = ET.parse(self.folder / f"trail{suffix}.svg")
            cells = tree.findall(".//*[@data-date]")
            dates = sorted(date.fromisoformat(c.get("data-date")) for c in cells)
            self.assertEqual(dates[-1], END)
            self.assertEqual(dates, [d.date for d in self.days[-len(dates):]])
            self.assertEqual(len(dates), 366 if not suffix else 85)
            origins = {(d - timedelta(days=d.isoweekday() % 7)) for d in dates}
            self.assertEqual(len(origins), weeks)
            for c in cells:
                d = date.fromisoformat(c.get("data-date"))
                row = d.isoweekday() % 7
                col = ((d - min(origins)).days // 7)
                x = (44 + 26*col if suffix else 53 + 19*col) + 2*row
                y = 53 + row*(20 if suffix else 16)
                self.assertTrue(c.get("transform").startswith(f"translate({x} {y})"))

    def test_all_zero_and_idempotent(self):
        days = trail.parse_calendar(fixture(), END)
        trail.save(days, self.folder, fixture=True)
        first = {p.name: p.read_bytes() for p in self.folder.iterdir()}
        self.assertEqual(first["trail.svg"].count(b'href="#k0" data-date'), len(days))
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

    def test_failures_preserve_both_files(self):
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
        with patch("trail.render", side_effect=[before["trail.svg"].decode()+"\n", "<svg/>"]), \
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
        for state, counts in cases.items():
            days = trail.parse_calendar(fixture(counts=counts), END)
            self.assertEqual(behavior(days)[0], state)
            for mobile in (True, False):
                trail.validate(activity(days, (2, 3, ["Go"]), mobile, True), 0)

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
