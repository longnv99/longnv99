"""Oblique projection of the keycaps and a jointed, shaded vector illustration."""
from html import escape
from pathlib import Path
from string import Template

from typeface import lettering
from theme import DAY_KEYS as PALETTE

MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()



def keycaps():
    parts = []
    for i, (light, top, side, h) in enumerate(PALETTE):
        parts.append(f"""
<linearGradient id="paint{i}" x2=".45" y2="1">
  <stop stop-color="{light}"/><stop offset="1" stop-color="{top}"/>
</linearGradient>
<g id="k{i}">
  <rect x="1" y="2" width="17" height="12" rx="3" fill="#16543b" opacity=".14"/>
  <rect y="{-h}" width="17" height="{12+h}" rx="3" fill="{side}"/>
  <rect y="{-h}" width="17" height="12" rx="3" fill="url(#paint{i})"/>
  <path d="M1.5 {3-h}q.2-2 2-2H14" fill="none" stroke="white" stroke-opacity=".52"/>
</g>""")
    return "".join(parts)


def board(days, mobile):
    cols = (days[-1].date - days[0].date).days + days[0].date.isoweekday() % 7
    cols = cols // 7 + 1
    left, dx, dy = (44, 26, 20) if mobile else (53, 19, 16)
    scale = "1.36 1.25" if mobile else "1 1"
    labels, tiles = [], []
    offset = days[0].date.isoweekday() % 7
    for i, day in enumerate(days):
        col, row = divmod(i + offset, 7)
        x, y = left + dx * col + 2 * row, 53 + dy * row
        if day.date.day == 1 and col <= cols - 2:
            labels.append(lettering(MONTHS[day.date.month-1], left+dx*col, 28, 17))
        tiles.append((row, col, f'<use href="#k{day.level}" data-date="{day.date}" '
                      f'transform="translate({x} {y}) scale({scale})"/>'))
    for row, label in enumerate(("Sun", "Tue", "Thu", "Sat")):
        labels.append(lettering(label, left-8+4*row, 63+2*row*dy, 16, align="right"))
    # Back rows paint first. The difference between key heights is less than
    # one row pitch, so a raised key cannot hide the previous day's top.
    return "\n".join(labels + [tile for _, _, tile in sorted(tiles)])


def gait():
    """Alternate diagonal pairs, planting the support paws against body travel."""
    frames = [[], []]
    for start, duration, strides, distance in ((3, 5, 4, 128), (13, 3, 5, -160)):
        # Each stance lasts half a stride. The supporting paw moves in the
        # opposite direction to the body at the same speed during that time.
        for step in range(4 * strides + 1):
            t = start + duration * step / (4 * strides)
            for pair in range(2):
                phase = (step + pair * 2) % 4
                x = (0, -1, 0, 1)[phase] * distance / (4 * strides)
                y = -6 if phase == 2 and 0 < step < 4 * strides else 0
                frames[pair].append(f"{t*6.25:g}%{{transform:translate({x:g}px,{y}px)}}")
    return "\n".join(f"@keyframes step{n}{{{''.join(seq)}}}" for n, seq in enumerate(frames))


def pretty(d):
    return f"{MONTHS[d.month-1]} {d.day}, {d.year}"


def fragment(name):
    source = Path(__file__).with_name(name).read_text(encoding="utf8")
    return source.split(">", 1)[1].rsplit("</svg>", 1)[0]


def mascot():
    return fragment("bug.svg")


def render(days, *, mobile, fixture=False):
    width, height, ground = (416, 393, 338) if mobile else (1100, 360, 301)
    first, last = days[0].date, days[-1].date
    total = sum(d.count for d in days)
    span = f"{pretty(first)} – {pretty(last)}"
    caption = f"{total:,} contribution{'s' if total != 1 else ''} · {span} · Updated {pretty(last)}"
    if fixture:
        caption = "TEST FIXTURE · " + span
    if mobile:
        footer = lettering(caption if fixture else span, 208, 373, 18, "mono", align="center", limit=390)
    else:
        legend = "".join(f'<use href="#k{i}" x="{900+22*i}" y="332"/>' for i in range(5))
        footer = (lettering(caption, 38, 338, 17, "mono", limit=770)
                  + lettering("Less", 850, 338, 17) + legend + lettering("More", 1016, 338, 17))
    template = Template(Path(__file__).with_name("scene.svg").read_text(encoding="utf8"))
    svg = template.substitute(width=width, height=height, caption=escape(caption),
                              board=board(days, mobile), keys=keycaps(), steps=gait(),
                              mill="" if mobile else fragment("mill.svg"),
                              footer=footer,
                              origin=width//2 - 90, ground=ground, bug=mascot(),
                              prints="" if mobile else footprints())
    return "\n".join(line.rstrip() for line in svg.splitlines()) + "\n"


def footprints():
    locations = [(-273, -31), (-242, -18), (-201, -33), (-167, -21), (-125, -30), (-91, -16)]
    return "".join(f'<use href="#print" transform="translate({x} {y}) rotate(83)" opacity="{0.08+i*.038:.2f}"/>'
                   for i, (x, y) in enumerate(locations))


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


def activity(days, stats, mobile, fixture=False):
    repositories, stars, languages = stats
    state, streak = behavior(days)
    width, height = (416, 316) if mobile else (1050, 204)
    metrics = [(sum(d.count for d in days), "Contributions"), (repositories, "Public repos"),
               (stars, "Stars earned"), (streak, "Streak in days")]
    labels = []
    for i, (value, name) in enumerate(metrics):
        x = 20 + (i % 2)*126 if mobile else 38 + 190*i
        y = 54 + (i//2)*81 if mobile else 69
        labels.append(lettering(f"{value:,}", x, y, 34 if mobile else 42, "number", "#0e2721", limit=106))
        labels.append(lettering(name, x, y+26, 16 if mobile else 19, limit=118 if mobile else 165))
    span = f"{pretty(days[0].date)} – {pretty(days[-1].date)}"
    if fixture:
        span = "TEST FIXTURE"
    top = " · ".join(languages)
    if mobile:
        labels.extend([lettering("Top languages by size", 20, 206, 17),
                       lettering(top, 20, 239, 19, "mono", limit=374),
                       lettering(span, 20, 287, 17, "mono", limit=375)])
    else:
        labels.extend([lettering("Top languages by size", 38, 143, 18),
                       lettering(top, 246, 143, 19, "mono", limit=555),
                       lettering(span + " · UTC", 38, 178, 17, "mono")])
    props = ""
    if state == "record":
        props = '<path class="prize" d="M20-93L12-112L26-106L30-120L38-107L50-115L44-94Z" fill="#ffbb58" stroke="#bb7226"/>'
    if streak and streak % 7 == 0:
        props += '<path class="prize" d="M57-19Q76-36 90-20L102-26V-11L90-17Q77-4 57-19" fill="#ff8467"/><circle cx="66" cy="-19" r="2"/>'
    if state in ("celebrating", "record"):
        props += '<g class="stars" fill="#fc865e"><path d="M-9-103l4 10 10 4-10 4-4 10-4-10-10-4 10-4Z"/><path d="M70-98l3 7 7 3-7 3-3 7-3-7-7-3 7-3Z"/></g>'
    if state == "playing":
        props = '<g class="ball"><circle cx="68" cy="-12" r="12" fill="#ff7f60"/><ellipse cx="65" cy="-17" rx="5" ry="3" fill="#ffc0a3"/></g>'
    if state == "sleeping":
        props = '<path d="M-36-29Q-55-3 1-7" fill="none" stroke="#101111" stroke-width="14" stroke-linecap="round"/>'
    position = "translate(318 144) scale(.88)" if mobile else "translate(906 167) scale(1.24)"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img">
<title>Public activity · {span} · Bug is {state}</title>
<desc>{escape(', '.join(f'{v} {n}' for v, n in metrics))}. Top languages by byte count in public, non-fork repositories: {escape(top)}.</desc>
<style>
.sleeping .eyes,.sleeping .feet,.sleeping .tail{{opacity:0}}
.sleeping .closed{{opacity:1}}
.sleeping .breath{{transform:translateY(13px)}}
.sleeping .head{{transform:translate(-16px,39px)}}
@media (prefers-reduced-motion:no-preference){{
.eyes{{animation:blink 6.7s ease-in-out infinite;transform-origin:4px -5px}}
.tail{{animation:sway 5.4s ease-in-out infinite alternate;transform-origin:-36px -52px}}
.head{{animation:tip 8s ease-in-out infinite}}
.sleeping .head{{animation:nap 4.8s ease-in-out infinite}}
.walking .step0,.walking .step1{{animation:walk 1.5s ease-in-out infinite}}
.walking .step1{{animation-delay:-.75s}}
.walking #bug{{animation:stroll 6s ease-in-out infinite}}
.playing .step1{{animation:tap 3.7s ease-in-out infinite}}
.ball{{animation:roll 3.7s ease-in-out infinite}}
.celebrating .jump,.record .jump,.prize,.stars{{animation:yay 4.6s ease-in-out infinite}}
@keyframes yay{{0%,30%,52%,100%{{transform:translateY(0)}}40%{{transform:translateY(-10px)}}}}
@keyframes roll{{0%,100%{{transform:translateX(0)}}45%{{transform:translateX(-22px)}}}}
@keyframes tap{{0%,30%,70%,100%{{transform:translate(0)}}50%{{transform:translate(17px,-8px)}}}}
@keyframes walk{{0%,100%{{transform:translate(-4px,0)}}50%{{transform:translate(4px,-5px)}}}}
@keyframes stroll{{0%,100%{{transform:translateX(-9px)}}50%{{transform:translateX(9px)}}}}
@keyframes blink{{0%,72%,76%,100%{{transform:scaleY(1)}}74%{{transform:scaleY(.06)}}}}
@keyframes tip{{0%,24%,59%,100%{{transform:rotate(0)}}39%{{transform:rotate(15deg)}}}}
@keyframes nap{{0%,100%{{transform:translate(-16px,39px)}}46%{{transform:translate(-16px,36px)}}}}
@keyframes sway{{from{{transform:rotate(-9deg)}}to{{transform:rotate(8deg)}}}}
}}
</style>
<rect width="100%" height="100%" fill="#e4fbf3"/>
{''.join(labels)}
<g transform="{position}" class="{state}">
<circle cy="-58" r="69" fill="#caf7e6"/>
{mascot()}{props}
</g>
</svg>
"""
