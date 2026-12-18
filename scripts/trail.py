"""Render Bug’s weekly adventure, public activity and desk. Python 3.10+."""
import argparse
import base64
import json
import os
import re
import tempfile
from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from illustration import activity, render
from theme import still

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
LOGIN = "longnv99"
LEVELS = ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")
QUERY = """
query Trail($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    login
    repositories(first: 100, privacy: PUBLIC, ownerAffiliations: [OWNER]) {
      totalCount
      nodes {
        isFork isPrivate stargazerCount
        languages(first: 50) { totalCount edges { size node { name } } }
      }
    }
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks { firstDay contributionDays { date weekday contributionCount contributionLevel } }
      }
    }
  }
}
"""


@dataclass(frozen=True)
class Day:
    date: date
    count: int
    level: int


def start_date(end):
    # Include Feb 29 when present and never request more than one calendar year.
    if (end.month, end.day) == (2, 29):
        return date(end.year - 1, 3, 1)
    return end.replace(year=end.year - 1) + timedelta(days=1)


def parse_calendar(payload, end):
    if payload.get("errors"):
        raise ValueError("GitHub GraphQL returned errors")
    user = payload["data"]["user"]
    if user["login"] != LOGIN:
        raise ValueError("Unexpected GitHub account")
    calendar = user["contributionsCollection"]["contributionCalendar"]
    expected = start_date(end)
    days = []
    for week in calendar["weeks"]:
        if not week["contributionDays"] or week["firstDay"] != expected.isoformat():
            raise ValueError("Missing or inconsistent week")
        for index, row in enumerate(week["contributionDays"]):
            weekday = expected.isoweekday() % 7
            if (expected > end or row["date"] != expected.isoformat()
                    or type(row["weekday"]) is not int or row["weekday"] != weekday
                    or (index == 0) != (not days or weekday == 0)):
                raise ValueError("Unexpected date or weekday")
            count = row["contributionCount"]
            level = LEVELS.index(row["contributionLevel"])
            if type(count) is not int or count < 0 or (level == 0) != (count == 0):
                raise ValueError("Invalid contribution value")
            days.append(Day(expected, count, level))
            expected += timedelta(days=1)
    total = calendar["totalContributions"]
    if (not days or days[-1].date != end or type(total) is not int
            or sum(d.count for d in days) != total):
        raise ValueError("Incomplete calendar or incorrect total")
    return days


def repo_stats(payload):
    connection = payload["data"]["user"]["repositories"]
    repos = connection["nodes"]
    if not repos or len(repos) != connection["totalCount"]:
        raise ValueError("Incomplete public repository list")
    sizes, stars = Counter(), 0
    for repo in repos:
        if repo["isPrivate"] is not False or type(repo["isFork"]) is not bool:
            raise ValueError("Unexpected repository visibility")
        if repo["isFork"]:
            continue
        value = repo["stargazerCount"]
        if type(value) is not int or value < 0:
            raise ValueError("Invalid star count")
        stars += value
        languages = repo["languages"]
        if len(languages["edges"]) != languages["totalCount"]:
            raise ValueError("Incomplete language list")
        for edge in languages["edges"]:
            name, size = edge["node"]["name"], edge["size"]
            if not re.fullmatch(r"[A-Za-z0-9 .+#-]{1,48}", name) or type(size) is not int or size < 0:
                raise ValueError("Unexpected language data")
            sizes[name] += size
    return len(repos), stars, sorted(sizes, key=lambda name: (-sizes[name], name))[:3]


def desk_pose(now):
    try:
        vietnam = ZoneInfo("Asia/Ho_Chi_Minh")
    except ZoneInfoNotFoundError:  # Windows without the optional tzdata package
        vietnam = timezone(timedelta(hours=7))
    hour = now.astimezone(vietnam).hour
    for stop, pose in ((6, "night"), (9, "wake"), (12, "code"), (14, "sleep"),
                       (18, "mouse"), (22, "game"), (24, "night")):
        if hour < stop:
            return pose


class PublicCalendar(HTMLParser):
    """Anonymous GitHub visibility check, even if a local token can see private work."""

    def __init__(self):
        super().__init__()
        self.owner = None
        self.cells = {}
        self.tips = {}
        self.tip = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "data-graph-url" in attrs:
            self.owner = attrs.get("data-url")
        if tag == "td" and "data-date" in attrs:
            key = attrs["data-date"]
            if key in self.cells or attrs["data-level"] not in "01234" or len(attrs["data-level"]) != 1:
                raise ValueError("Invalid public calendar cell")
            self.cells[key] = (attrs["id"], int(attrs["data-level"]))
        if tag == "tool-tip":
            self.tip = attrs.get("for")

    def handle_data(self, text):
        if self.tip:
            match = re.match(r"^(No|[0-9,]+) contributions? on ", text.strip())
            if match:
                count = match[1].replace(",", "")
                self.tips[self.tip] = 0 if count == "No" else int(count)

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.tip = None

    def visible(self, days):
        if self.owner != "/" + LOGIN:
            raise ValueError("Cannot confirm public calendar owner")
        result = []
        for day in days:
            cell, level = self.cells[day.date.isoformat()]
            count = self.tips[cell]
            if (count == 0) != (level == 0) or (count and day.count != count):
                raise ValueError("Public and API calendars disagree")
            # Only the signed-out calendar can turn on an activity light.
            result.append(Day(day.date, day.count if count else 0, level))
        return result


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def request(url, **kwargs):
    req = Request(url, **kwargs)
    req.add_header("User-Agent", "longnv99-profile-trail")
    with build_opener(NoRedirects).open(req, timeout=25) as response:
        if response.status != 200:
            raise ValueError("Unexpected response")
        return response.read(2_000_000).decode("utf-8")


def fetch(end):
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise ValueError("Missing GITHUB_TOKEN")
    variables = {"login": LOGIN, "from": f"{start_date(end)}T00:00:00Z", "to": f"{end}T23:59:59Z"}
    raw = request("https://api.github.com/graphql",
                  data=json.dumps({"query": QUERY, "variables": variables}).encode(),
                  headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    payload = json.loads(raw)
    days = parse_calendar(payload, end)
    public = PublicCalendar()
    public.feed(request(f"https://github.com/users/{LOGIN}/contributions",
                        headers={"Accept-Language": "en-US"}))
    public.close()
    totals = repo_stats(payload)
    profile = json.loads(request(f"https://api.github.com/users/{LOGIN}"))
    if profile["login"] != LOGIN or profile["public_repos"] != totals[0]:
        raise ValueError("Inconsistent public repository count")
    return public.visible(days), totals


def validate(svg, size, *, plates=()):
    if re.search(r"<!|<\?|@import|@font-face|url\((?!#[\w-]+\))", svg, re.IGNORECASE):
        raise ValueError("Unsafe SVG content")
    root = ET.fromstring(svg)
    if root.tag != "{http://www.w3.org/2000/svg}svg" or not root.get("viewBox"):
        raise ValueError("Invalid SVG")
    allowed = {"svg", "title", "desc", "defs", "g", "style", "linearGradient",
               "radialGradient", "stop", "path", "ellipse", "circle", "rect", "use", "clipPath"}
    ids = {e.get("id") for e in root.iter() if "id" in e.attrib}
    cells = 0
    missing = set(plates)
    for el in root.iter():
        if el.tag == "{http://www.w3.org/2000/svg}image":
            if (el.get("id") not in missing
                    or set(el.attrib) - {"id", "width", "height", "preserveAspectRatio", "href"}):
                raise ValueError("Unexpected image attributes")
            header, _, encoded = el.get("href", "").partition(",")
            if header != "data:image/webp;base64":
                raise ValueError("A local WebP plate is required")
            raw = base64.b64decode(encoded, validate=True)
            if raw[:4] != b"RIFF" or raw[8:12] != b"WEBP":
                raise ValueError("Invalid WebP plate")
            missing.remove(el.get("id"))
            continue
        if el.tag.split("}")[-1] not in allowed:
            raise ValueError("Unexpected SVG tag")
        for key, val in el.attrib.items():
            name = key.split("}")[-1].lower()
            if name.startswith("on") or (name == "href" and
                                         (not val.startswith("#") or val[1:] not in ids)):
                raise ValueError("Unsafe SVG attribute")
        cells += "data-date" in el.attrib
    if cells != size:
        raise ValueError("Wrong number of contribution days")
    if missing:
        raise ValueError("Unexpected image count")


def save(days, folder, *, fixture=False, stats=None, now=None):
    documents = {}
    for mobile in (False, True):
        suffix = "-mobile" if mobile else ""
        for theme in ("", "-dark"):
            documents[f"trail{suffix}{theme}.svg"] = render(
                days[-7:], mobile=mobile, fixture=fixture, dark=bool(theme))
            if stats:
                documents[f"activity{suffix}{theme}.svg"] = activity(
                    days, stats, mobile, fixture, dark=bool(theme))
    if now and not fixture:
        for suffix in (".svg", "-dark.svg"):
            pose = Path(__file__).with_name("poses") / (desk_pose(now) + suffix)
            documents["desk" + suffix] = pose.read_text(encoding="utf8")
    for name, svg in list(documents.items()):
        documents[name.replace(".svg", "-still.svg")] = still(svg)
    pending = {}
    folder.mkdir(exist_ok=True, parents=True)
    try:
        for name, svg in documents.items():
            dest = folder / name
            if fixture and dest.resolve().is_relative_to(ASSETS.resolve()):
                raise ValueError("Fixture output must stay outside published assets")
            if name.startswith("trail"):
                validate(svg, 7, plates=("plate", "poses"))
            else:
                validate(svg, 0, plates=("plate",))
            content = svg.encode("utf-8")
            if dest.is_file() and dest.read_bytes() == content:
                continue
            with tempfile.NamedTemporaryFile(dir=folder, delete=False) as temp:
                pending[dest] = Path(temp.name)
                temp.write(content)
        # Only replace individual files once the whole set has passed validation.
        for dest, temp in pending.items():
            os.replace(temp, dest)
    finally:
        for temp in pending.values():
            temp.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", type=Path, help="Offline GraphQL response for testing only")
    parser.add_argument("--end", type=date.fromisoformat, help="Last date in the fixture (YYYY-MM-DD)")
    parser.add_argument("--out", type=Path, help="Separate preview directory")
    args = parser.parse_args()
    if args.fixture:
        if not args.end or not args.out:
            parser.error("--fixture requires --end and --out")
        days = parse_calendar(json.loads(args.fixture.read_text(encoding="utf8")), args.end)
        save(days, args.out, fixture=True)
    else:
        if args.end:
            parser.error("--end is for offline fixtures only")
        now = datetime.now(timezone.utc)
        days, stats = fetch(now.date())
        save(days, args.out or ASSETS, stats=stats, now=now)
    print(f"{len(days)} days from {days[0].date} to {days[-1].date} validated.")


if __name__ == "__main__":
    try:
        main()
    except HTTPError as error:
        raise SystemExit(f"GitHub HTTP {error.code}. No update.") from None
    except (OSError, KeyError, TypeError, AttributeError, ValueError, ET.ParseError):
        raise SystemExit("Trail update failed. Check credentials, API availability and calendar data.") from None
