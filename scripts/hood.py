"""Under the hood. Render metrics and articulated layers over the two local plates."""

import base64
from html import escape
from pathlib import Path

from art import eyelids, layer, sheen
from theme import MIDNIGHT, MORNING
from typeface import lettering

PLATES = Path(__file__).with_name("plates")


def label(s, x, y, size, width, color, face="ui", align="left"):
    return lettering(s, x, y, size, face, color, align, width)


def icon(kind, x, y, size, color):
    d = {
        "repo": "M5 19V5Q5 3 7 3H20V21H7C3.8 21 3.8 16 7 16H20 M9 3V12L11.8 10L14.6 12V3",
        "star": "M12 2.5L15.1 8.6L22 9.6L17 14.4L18.2 21.4L12 18.1L5.8 21.4L7 14.4L2 9.6L8.9 8.6Z",
        "fire": "M12 22C4 22 1.5 13.6 7.3 8.1Q7.1 11.5 9.4 12.6C12.9 9.8 10.2 6.4 13.1 2Q20.7 8.7 20.1 14.4Q19.2 21.4 12 22ZM12 22Q6.9 20.9 12.7 14.9Q17.4 20.6 12 22Z",
        "code": "M7 6L1.5 12L7 18M17 6L22.5 12L17 18M14 3L10 21",
    }[kind]
    return f'<path transform="translate({x} {y}) scale({size / 24:.6f})" fill="none" stroke="{color}" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" d="{d}"/>'


def panel(w, h, date_range, summary, style, content):
    title = f"Public activity · {date_range}"
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img">
<title>{escape(title)}</title><desc>{escape(summary)}</desc>
<style>
.blink{{transform:translateY(-50px)}}
@media (prefers-reduced-motion:no-preference){{
.blink{{animation:lid 6.4s ease-in-out infinite}}
@keyframes lid{{0%,66%,71%,100%{{transform:translateY(-50px)}}68%,68.8%{{transform:translateY(0)}}}}
{style}
}}
</style>
<defs><clipPath id="panel"><rect width="{w}" height="{h}" rx="{16 if w < 500 else 23}"/></clipPath></defs>
<g clip-path="url(#panel)">{content}</g></svg>'''
    return "\n".join(s.rstrip() for s in svg.splitlines()) + "\n"


def workbench(dark, state, streak):
    name = "hood-dark.webp" if dark else "hood.webp"
    data = base64.b64encode((PLATES / name).read_bytes()).decode("ascii")
    shadow = "#000407" if dark else "#38745c"
    art = f'''<defs>
      <image id="plate" width="1536" height="1024" href="data:image/webp;base64,{data}"/>
      <radialGradient id="shadow"><stop stop-color="{shadow}" stop-opacity=".62"/><stop offset="1" stop-color="{shadow}" stop-opacity="0"/></radialGradient>
    </defs>
    <g fill="url(#shadow)">
      <ellipse cx="955" cy="934" rx="220" ry="48"/><ellipse cx="1225" cy="965" rx="154" ry="44"/>
      <ellipse cx="499" cy="960" rx="483" ry="87"/>
    </g>
    <clipPath id="torso"><path d="M0 0H1174V355L1311 416H1536V1024H0Z"/></clipPath>
    <g clip-path="url(#torso)"><use href="#plate"/></g>'''
    art += layer("tail", "M1174 0H1536V417H1306L1174 358Z")
    lids = eyelids((747, 526, 30), (831, 463, 31))
    if state == "sleeping":
        lids = lids.replace('class="blink"', 'class="rest"')
    art += lids
    art += layer(
        "tap",
        "M513 821L529 778L597 751Q575 701 735 638L791 704L692 780L702 844L569 875Z",
    )
    art += layer("ear", "M748 352Q769 214 823 247L917 348L860 388Z")
    art += layer("back", "M965 387Q1048 317 1191 349L1180 440L1021 455Z")
    art += sheen(604, 785, 157, 104, "#ffd390", "press")
    art += sheen(673, 915, 55, 51, "#78fff0", "led")
    art += """<g transform="translate(382 783) rotate(8) scale(1 .52)">
    <clipPath id="guard"><circle r="65"/></clipPath>
    <g clip-path="url(#guard)"><g class="fan"><g transform="scale(1 1.923) rotate(-8) translate(-382 -783)"><use href="#plate"/></g></g></g></g>"""
    style = """
    .fan{animation:turn 6.2s linear infinite}
    .tail{animation:sway 5.7s ease-in-out infinite;transform-origin:1251px 395px}
    .tap{animation:tap 8.2s ease-in-out infinite}
    .press{animation:press 8.2s ease-in-out infinite}
    .led{animation:led 2.85s ease-in-out infinite}
    .ear{animation:twitch 9.8s -3s ease-in-out infinite;transform-origin:831px 355px}
    .back{animation:breathe 4.35s ease-in-out infinite}
    .dream,.prize{animation:lift 4.3s ease-in-out infinite}
    .ball{animation:roll 4.2s ease-in-out infinite}
    @keyframes lift{0%,100%{transform:translateY(0)}47%{transform:translateY(-23px)}}
    @keyframes roll{0%,100%{transform:translateX(0)}55%{transform:translateX(121px)}}
    @keyframes turn{to{transform:rotate(360deg)}}
    @keyframes sway{0%,100%{transform:rotate(0)}40%{transform:rotate(2.8deg)}77%{transform:rotate(-2deg)}}
    @keyframes tap{0%,26%,38%,100%{transform:translateY(0)}28%{transform:translateY(-3px)}32%{transform:translateY(9px)}}
    @keyframes press{0%,28%,45%,100%{opacity:.09}33%{opacity:1}}
    @keyframes led{0%,69%,100%{opacity:.05}35%{opacity:1}}
    @keyframes twitch{0%,49%,56%,100%{transform:rotate(0)}52%{transform:rotate(4deg)}}
    @keyframes breathe{0%,100%{transform:translateY(0)}46%{transform:translateY(-6px)}}
    """
    if state == "sleeping":
        style += ".tap,.ear,.fan,.press{animation:none}"
        art += (
            '<g class="dream">'
            + lettering(
                "z",
                665,
                312,
                83,
                "ui",
                MIDNIGHT["primary"] if dark else MORNING["green"],
            )
            + "</g>"
        )
    if state == "playing":
        art += '<radialGradient id="ball" cx=".32" cy=".26" r=".7"><stop stop-color="#ffdf9e"/><stop offset="1" stop-color="#eb5630"/></radialGradient><circle class="ball" cx="826" cy="961" r="47" fill="url(#ball)"/>'
    if state in ("celebrating", "record"):
        art += '<g class="prize" fill="#ffb152"><path d="M558 124l12 38 37 11-37 12-12 38-11-38-38-12 38-11Z M1115 139l10 28 28 10-28 10-10 28-10-28-28-10 28-10Z"/></g>'
    if state == "record":
        art += '<path class="prize" d="M852 310L806 195L880 228L897 151L951 207L1010 144L991 263Z" fill="#ffca58" stroke="#c98d28" stroke-width="6"/>'
    if streak and streak % 7 == 0:
        art += '<g class="prize"><path d="M1024 270Q1100 198 1164 261L1211 223V305L1164 272Q1100 340 1024 270" fill="#ff886d"/><circle cx="1060" cy="263" r="7"/></g>'
    return art, style


def card(date_range, values, languages, state, streak, m, dark):
    labels = ("Contributions", "Public repos", "Stars earned", "Streak in days")
    summary = ", ".join(f"{n} {label}" for n, label in zip(values, labels))
    summary += (
        ". Top languages by byte count in public, non-fork repositories: "
        + " · ".join(languages)
        + "."
    )
    action = {
        "sleeping": "is dozing by the Enter key",
        "walking": "is inspecting the circuit",
        "playing": "is playing with a ball",
        "celebrating": "is celebrating",
        "tuna": "has earned a fish",
        "record": "has earned a crown",
    }[state]
    summary += f" Bug {action}."

    w, h = (416, 374) if m else (1100, 302)
    c = MIDNIGHT if dark else MORNING
    ink, green, muted = c["brand"], c["green"], c["label"]
    start, finish = ("#101c27", "#102f32") if dark else ("#f5fcf7", "#d1f8ec")
    soft = "#335055" if dark else "#a9dbcd"
    art, style = workbench(dark, state, streak)
    content = f'''<defs><linearGradient id="card" x2="1" y2=".35"><stop stop-color="{start}"/><stop offset="1" stop-color="{finish}"/></linearGradient></defs>
    <rect width="100%" height="100%" fill="url(#card)"/>'''
    ox, oy, scale = (179, 9, 0.154) if m else (660, 10, 0.266)
    circuit = "#50a68e" if dark else "#91d4b8"
    content += f'''<g transform="translate({ox} {oy}) scale({scale})">
      <g stroke="{circuit}" stroke-width="5" opacity=".32" fill="none">
        <path d="M-34 208H263L325 146H526M52 278H281L338 221H420M366 84H633"/>
        <circle cx="542" cy="146" r="15"/><circle cx="436" cy="221" r="15"/><circle cx="649" cy="84" r="15"/>
      </g>{art}</g>'''
    if m:
        content += label(values[0], 22, 70, 60, 145, green, "number")
        content += label("Contributions", 23, 99, 22, 156, ink)
        content += (
            f'<path d="M28 123V151" stroke="{green}" opacity=".52" stroke-width="1.5"/>'
        )
        for i, date in enumerate(date_range.split(" – ")):
            content += f'<circle cx="28" cy="{123 + i * 28}" r="3.4" fill="{green}"/>'
            content += label(date, 42, 129 + i * 28, 16.5, 142, muted, "mono")
        content += f'<path d="M23 182H393M23 277H393M151 201V258M276 201V258" stroke="{soft}" fill="none"/>'
    else:
        content += label(values[0], 45, 95, 74, 141, green, "number")
        content += label(
            "Contributions", 60 + min(141, len(values[0]) * 44.4), 64, 30, 265, ink
        )
        content += label(
            date_range + " · UTC",
            62 + min(141, len(values[0]) * 44.4),
            96,
            19,
            391,
            muted,
            "mono",
        )
        content += f'<path d="M47 120H649M47 222H649M251 140V202M459 140V202" stroke="{soft}" stroke-width="1.25" fill="none"/>'
    for i, (kind, title, value) in enumerate(
        zip(
            ("repo", "star", "fire"),
            ("Public repos", "Stars earned", "Day streak"),
            values[1:],
        )
    ):
        x = (23, 168, 295)[i] if m else (46, 285, 495)[i]
        y = 226 if m else 169
        content += icon(
            kind,
            x,
            y - (23 if m else 25),
            24 if m else 28,
            (green, "#ed9b34" if dark else "#bb7311", "#ff9378" if dark else "#da5437")[
                i
            ],
        )
        content += label(
            value,
            x + (30 if m else 38),
            y,
            30 if m else 35,
            64 if m else 110,
            ink,
            "number",
        )
        content += label(title, x, y + 28, 16.5 if m else 20, 110 if m else 160, muted)
    if state == "walking":
        content = content.replace(
            'stroke-width="5" opacity=".32"',
            'class="current" stroke-width="5" opacity=".32"',
        )
        style += " .current{stroke-dasharray:120 24;animation:flow 5s linear infinite}@keyframes flow{to{stroke-dashoffset:-144}}"
    content += icon("code", 23 if m else 47, 294 if m else 247, 21 if m else 24, green)
    content += label(
        "Top languages by size",
        54 if m else 81,
        311 if m else 266,
        16.3 if m else 18.5,
        210,
        muted,
    )
    dots = {"TypeScript": "#368dd0", "JavaScript": "#efb545", "Java": "#f08065"}
    for i, language in enumerate(languages[:3]):
        col = dots.get(language, green)
        x = (26, 168, 315)[i] if m else (299, 447, 592)[i]
        y = 348 if m else 266
        content += f'<circle cx="{x}" cy="{y - 6}" r="5.5" fill="{col}"/>'
        content += label(
            language, x + 13, y, 17 if m else 18.5, 118 if i < 2 else 80, ink, "mono"
        )
    return panel(w, h, date_range, summary, style, content)
