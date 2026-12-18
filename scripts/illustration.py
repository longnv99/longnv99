"""Compose the circuit-board story and activity card from public data."""
import base64
from pathlib import Path
from string import Template

from hood import card
from typeface import lettering

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
PLATES = Path(__file__).with_name("plates")


def pretty(d):
    return f"{MONTHS[d.month-1]} {d.day}, {d.year}"


def plate(name, dark):
    path = PLATES / (name + ("-dark" if dark else "") + ".webp")
    return "data:image/webp;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def lights(week, mobile, dark):
    on, off = ("#98fff0", "#142b31") if dark else ("#058361", "#749989")
    spacing = 60 if mobile else 55
    scale = 1.32 if mobile else 1
    parts = []
    for i, day in enumerate(week):
        x = 600 + (i - 3) * spacing
        lit = day.count > 0
        parts.append(f'''<g transform="translate({x} 352) scale({scale})" data-date="{day.date}" data-level="{day.level}">
  <title>{day.date} UTC · {day.count} public contribution{"s" if day.count != 1 else ""}</title>
  <ellipse rx="12" ry="7" cy="1.3" fill="#bd8341"/>
  <ellipse rx="12" ry="7" fill="#ffdc94"/>
  <ellipse rx="10" ry="5.3" fill="{on if lit else off}"/>''')
        if lit:
            parts.append(f'''  <ellipse class="pulse" rx="29" ry="19" fill="url(#mint)" style="animation-delay:-{i*.7:.2f}s"/>
  <ellipse rx="6" ry="2.7" fill="#c2ffdf"/>''')
        parts.append("</g>")
    return "\n".join(parts)


def render(week, *, mobile, dark=False, fixture=False):
    """Hold each pose for four seconds. A static reader sees the tilted head."""
    if len(week) != 7 or (week[-1].date - week[0].date).days != 6:
        raise ValueError("The circuit needs seven consecutive days")
    ink = "#fff5d5" if dark else "#14392f"
    snores = lettering("z", 461, 93, 61, "ui", ink) + lettering("z", 503, 51, 43, "ui", ink)
    span = f"{pretty(week[0].date)} – {pretty(week[-1].date)} UTC"
    if fixture:
        span = "TEST FIXTURE · " + span
    counts = ", ".join(str(day.count) for day in week)
    template = Template(Path(__file__).with_name("scene.svg").read_text(encoding="utf8"))
    return template.substitute(
        left=60 if mobile else 0, width=1080 if mobile else 1200,
        span=span, counts=counts, ink=ink, snores=snores,
        plate=plate("circuit", dark), poses=plate("poses", dark),
        lights=lights(week, mobile, dark),
    )


def behavior(days):
    # Compare with positive days preceding the current UTC date, excluding today.
    history = sorted(d.count for d in days[:-1] if d.count)
    today = days[-1].count
    streak = 0
    for day in reversed(days):
        if day.count == 0:
            break
        streak += 1
    if not today:
        return "sleeping", 0
    if history and today > history[-1]:
        return "record", streak
    if streak and streak % 7 == 0:
        return "tuna", streak
    if not history or today <= history[(len(history)-1)//3]:
        return "walking", streak
    if today <= history[2*(len(history)-1)//3]:
        return "playing", streak
    return "celebrating", streak


def activity(days, stats, mobile, fixture=False, *, dark=False):
    repos, stars, languages = stats
    state, streak = behavior(days)
    span = "TEST FIXTURE" if fixture else f"{pretty(days[0].date)} – {pretty(days[-1].date)}"
    metrics = (sum(day.count for day in days), repos, stars, streak)
    return card(span, [f"{value:,}" for value in metrics], languages, state, streak, mobile, dark)
