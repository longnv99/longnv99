"""Compose vector type and local animation layers over the original WebP plates."""
import base64
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

from typeface import FACES, lettering
from theme import MORNING, nighttime, still

ROOT = Path(__file__).resolve().parents[1]

INK = MORNING["brand"]
GREEN = MORNING["green"]
PLATES = ROOT / "assets"
POSES = Path(__file__).with_name("poses")


def wordmark(x, y, size):
    letters = FACES["brand"]["glyphs"]
    chunks = []
    pen = 0
    for char in "Snoopy!":
        width, path = letters[char]
        shape = f'<path d="{path}"/>'
        if char == "o":
            shape += """
<g transform="translate(279 247)">
  <circle r="139" fill="#fffefa"/>
  <g class="wink"><g class="pupil">
    <ellipse cx="32" cy="12" rx="78" ry="101" fill="#101614"/>
    <circle cx="50" cy="65" r="20" fill="white"/>
  </g></g>
</g>"""
        elif char == "y":
            # A short curved terminal joins the original Fredoka descender.
            shape = """<path d="M270 6 32 366Q6 406 11 432Q16 459 59 486Q106 515 132 508Q157 502 184 461L346 216Z"/>
<path d="M480 408L260 -67" stroke="#111614" stroke-width="180" stroke-linecap="round"/>
<g class="curl"><path d="M260-67Q189-224 49-157" stroke="#111614" stroke-width="165" stroke-linecap="round" fill="none"/></g>"""
        elif char == "!":
            shape = f'<g class="bang" fill="#f56d51">{shape}</g>'
        chunks.append(f'<g transform="translate({pen})">{shape}</g>')
        pen += width + (42 if char in "py" else 10)
    return (f'<g aria-label="Snoopy!" fill="{INK}" transform="translate({x} {y}) '
            f'scale({size/1000} {-size/1000})">' + "".join(chunks) + "</g>")


def eyelids(*eyes, glance=False):
    out = ""
    looking = """<g>
      <circle r="21" fill="#191917"/><ellipse rx="17.4" ry="16.3" fill="url(#white)"/>
      <g class="look"><ellipse rx="7.7" ry="9.6" fill="#101111" transform="rotate(-23)"/>
      <circle cx="1.4" cy="-4.6" r="1.65" fill="white"/></g></g>""" if glance else ""
    for i, (cx, cy, radius) in enumerate(eyes):
        out += f"""
<g transform="translate({cx} {cy}) scale({radius/18.4})">
  <clipPath id="lid{i}"><circle r="21.5"/></clipPath>
  <g clip-path="url(#lid{i})">
{looking}
    <g class="blink"><rect x="-24" y="-26" width="48" height="50" rx="5" fill="#161616"/>
      <path d="M-18 0 Q0 12 18 0" stroke="#070907" stroke-width="3.5" fill="none"/></g>
  </g>
</g>"""
    return out


def layer(name, outline):
    return f"""
<clipPath id="{name}-clip"><path d="{outline}"/></clipPath>
<g class="{name}"><g clip-path="url(#{name}-clip)"><use href="#plate"/></g></g>"""


def hero(mobile):
    if mobile:
        w, h = 1402, 1122
        type_layer = (lettering("@longnv99", 701, 68, 57, "mono", GREEN, "center")
                      + lettering("Hi, I’m", 182, 223, 98, "strong", INK)
                      + wordmark(527, 222, 188)
                      + lettering("Nguyen Van Long", 701, 327, 68, "strong", INK, "center")
                      + lettering("Software Engineer", 701, 402, 62, "ui", GREEN, "center"))
        parts = (eyelids((744, 663, 19), (807, 637, 18), glance=True)
                 + layer("tail", "M990 686Q1002 583 1031 475C1045 407 1116 423 1103 485Q1076 603 1084 706L1005 702Z")
                 + layer("ear", "M648 671 Q625 590 660 598L740 619L717 681Z")
                 + layer("back", "M856 697L859 672Q956 661 1009 671L1014 714Z"))
        pivots = "1040px 694px", "687px 658px"
        screen = "translate(485 766) rotate(-5) scale(.99)"
    else:
        w, h = 2022, 778
        type_layer = (lettering("@longnv99", 86, 160, 50, "mono", GREEN)
                      + lettering("Hi, I’m", 84, 265, 76, "strong", INK)
                      + wordmark(78, 451, 202)
                      + lettering("Nguyen Van Long", 86, 585, 62, "strong", INK)
                      + lettering("Software Engineer", 86, 659, 52, "ui", GREEN))
        parts = (eyelids((1418, 276, 20), (1482, 250, 18), glance=True)
                 + layer("tail", "M1676 306Q1692 165 1723 65C1739 6 1816 29 1794 94Q1749 242 1755 323L1680 322Z")
                 + layer("ear", "M1329 278 Q1282 186 1354 210L1408 226L1375 280Z")
                 + layer("back", "M1556 302L1556 287Q1617 283 1697 287L1692 330Z"))
        pivots = "1719px 305px", "1359px 262px"
        screen = "translate(1128 384) rotate(-5)"
    # Each clip has a separate pivot. The desk, text baselines and body stay fixed.
    parts += f"""
<g transform="{screen}">
  <rect x="-111" y="-94" width="222" height="188" rx="26" fill="url(#glass)"/>
  <g class="extra code">
    {lettering("> test", -82, -28, 25, "mono", "#a8f5d0")}
    {lettering("> build", -82, 16, 25, "mono", "#a8f5d0")}
    <rect x="-82" y="42" width="17" height="7" fill="#fc927a"/>
  </g>
  <g class="compile">
    <circle cy="-18" r="29" fill="none" stroke="#568371" stroke-width="6"/>
    <path class="spin" d="M-29-18A29 29 0 0 1 0-47" stroke="#95f7c7" stroke-width="6" stroke-linecap="round" fill="none"/>
    {lettering("Building...", 0, 50, 25, "mono", "#98ffcb", "center")}
  </g>
  <g class="passed">
    <path d="M-25-27L-5-5L35-60" fill="none" stroke="#61fda8" stroke-width="14" stroke-linejoin="round"/>
    {lettering("Build passed", 0, 50, 25, "mono", "#77ffb3", "center")}
  </g>
</g>"""
    css = """
.look{animation:look 10s ease-in-out infinite}
@keyframes look{0%,5%,41%,100%{transform:translate(7px,-6px)}10%,18%{transform:translate(-1px,7px)}23%,35%{transform:translate(-8px,1px)}}
.wink{animation:wink 10s ease-in-out infinite}
.pupil{animation:glance 10s ease-in-out infinite}
.bang{animation:cheer 10s ease-in-out infinite}
.curl{transform-origin:260px -67px;animation:curl 10s ease-in-out infinite}
.tail{transform-origin:TAIL;animation:sway 5s ease-in-out infinite}
.ear{transform-origin:EAR;animation:twitch 10s ease-in-out infinite}
.back{animation:inhale 5s ease-in-out infinite}
.code{animation:code 10s ease-in-out infinite}
@keyframes code{0%,3%,17%,100%{opacity:0}6%,14%{opacity:1}}
.compile{animation:build 10s ease-in-out infinite}
.spin{animation:turn 1s linear infinite;transform-origin:0 -18px}
.passed{animation:pass 10s ease-in-out infinite}
@keyframes turn{to{transform:rotate(360deg)}}
@keyframes build{0%,14%,34%,100%{opacity:0}18%,30%{opacity:1}}
@keyframes pass{0%,3%,34%,100%{opacity:1}6%,30%{opacity:0}}
@keyframes wink{0%,73%,76%,100%{transform:scaleY(1)}74.5%{transform:scaleY(.04)}}
@keyframes glance{0%,35%,80%,100%{transform:translateX(0)}40%,72%{transform:translateX(23px)}}
@keyframes curl{0%,28%,48%,100%{transform:rotate(0)}36%{transform:rotate(10deg)}}
@keyframes cheer{0%,33%,40%,100%{transform:translateY(0)}36%{transform:translateY(85px)}}
@keyframes sway{0%,100%{transform:rotate(0)}40%{transform:rotate(3deg)}78%{transform:rotate(-2deg)}}
@keyframes twitch{0%,38%,44%,100%{transform:rotate(0)}41%{transform:rotate(-7deg)}}
@keyframes inhale{0%,100%{transform:translateY(0)}46%{transform:translateY(-6px)}}
""".replace("TAIL", pivots[0]).replace("EAR", pivots[1])
    return w, h, 10, type_layer + parts, css


def sheen(x, y, rx, ry, color="#88ffff", cls="shine"):
    return (f'<g opacity=".42"><radialGradient id="glow{int(x)}"><stop stop-color="{color}"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>'
            f'<ellipse class="{cls}" cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" '
            f'fill="url(#glow{int(x)})"/></g>')


def workspace(mobile):
    w, h, duration, art, css = hero(mobile)
    if mobile:
        mark1, mark2 = (835, 490), (909, 534)
        paw, cheek = (742, 983), (687, 707)
        mask = '<path fill="#d9fcf6" d="M1011 624L1028 428H1111L1092 620Z"/><path fill="#c2f9ed" d="M1008 476Q1070 504 1100 557L1082 674L991 679Z"/>'
        paw_shape = "M696 992L702 957L779 881L845 908L779 977Q745 1007 696 992"
    else:
        mark1, mark2 = (1516, 91), (1596, 142)
        paw, cheek = (1413, 619), (1340, 316)
        mask = '<path fill="#e3fcf7" d="M1698 172L1725 24H1808L1776 190Z"/><path fill="#cbfced" d="M1709 91Q1762 123 1786 168L1752 292H1679Z"/>'
        paw_shape = "M1370 621Q1385 570 1443 505L1518 561L1455 625Q1415 642 1370 621"
    # Restore mint behind the punctuation. The original marks pop up separately.
    art = mask + art
    tint = "#c5faef" if mobile else "#ccfced"
    notes = (f'<radialGradient id="wipe"><stop offset=".68" stop-color="{tint}"/>'
             f'<stop offset="1" stop-color="{tint}" stop-opacity="0"/></radialGradient>')
    for (x, y), radius in zip((mark1, mark2), (89, 61)):
        notes += f'<ellipse cx="{x}" cy="{y}" rx="{radius*.69}" ry="{radius}" fill="url(#wipe)"/>'
    for n, ((x, y), r) in enumerate(zip((mark1, mark2), (64, 44))):
        notes += layer(f"q{n}", f"M{x-37} {y-r}h75v{2*r}h-67l-8-48Z")
    parts = (notes + layer("press", paw_shape) + sheen(*cheek, 89, 95, "#57ffa9", "bounce")
             + sheen(*paw, 76, 36, "#ff975f", "tap"))
    css += """
.q0{animation:appear 10s ease-in-out infinite}
.q1{animation:appear 10s .23s ease-in-out infinite backwards}
.press{animation:push 10s ease-in-out infinite}
.tap{animation:touch 10s ease-in-out infinite}
.bounce{animation:reflect 10s ease-in-out infinite}
@keyframes reflect{0%,31%,53%,100%{opacity:.1}37%{opacity:.56}}
@keyframes appear{0%,8%,46%,100%{transform:translateY(0);opacity:1}12%,39%{opacity:0;transform:translateY(12px)}43%{opacity:1;transform:translateY(-7px)}}
@keyframes push{0%,10%,20%,100%{transform:translateY(0)}12%{transform:translateY(-2px)}15%{transform:translateY(7px)}}
@keyframes touch{0%,11%,22%,100%{opacity:0}15%{opacity:1}}
"""
    return w, h, duration, art + parts, css


def compose(name, description, data, *, pose=False):
    for dark in (False, True):
        paint(name, description, data, pose, dark)


def paint(name, description, data, pose, dark):
    w, h, duration, foreground, css = data
    filename = name + ("-dark" if dark else "")
    dest = (POSES if pose else PLATES) / f"{filename}.svg"
    if dark:
        foreground = nighttime(foreground)
        if name == "sleep":
            # This plate is 3:2. Match the 2:1 nap framing with a central
            # crop of the empty desk margins, preserving Bug's proportions.
            foreground = ('<g transform="translate(0 -148) scale(1.155)">'
                          + layer("sleep", "M724 238Q968 106 1098 330L1040 428L807 322Z")
                          + layer("tip", "M742 505L903 447L955 562L771 597Z")
                          + sheen(393, 626, 191, 89, "#ffac77") + '</g>')
        if name == "slow-life":
            foreground = foreground.replace('fill="#ff987f"', 'fill="#ffcd77"')
            foreground = foreground.replace('class="day-cloud"', 'class="day-cloud" opacity="0"')
            foreground = foreground.replace('class="flutter"', 'class="flutter" opacity=".4"')
            foreground += sheen(994, 302, 88, 68, "#ffba57") + sheen(1267, 635, 120, 53, "#d5b6ff")
        if name.startswith("hero"):
            foreground += (sheen(1323, 745, 127, 116, "#ffca72") if name == "hero-mobile"
                           else sheen(1940, 299, 133, 122, "#ffca72"))
    if len(sys.argv) > 1:
        plate = (Path(sys.argv[1]) / (filename + ".webp")).read_bytes()
        source = base64.b64encode(plate).decode("ascii")
    else:
        source = re.search(r"data:image/webp;base64,([A-Za-z0-9+/=]+)", dest.read_text(encoding="utf8"))[1]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img">
<title>{description}</title>
<defs>
  <radialGradient id="white" cx=".38" cy=".36" r=".66"><stop stop-color="#fff"/><stop offset=".68" stop-color="#faf6eb"/><stop offset="1" stop-color="#aaa598"/></radialGradient>
  <linearGradient id="glass" x2=".2" y2="1">
    <stop stop-color="#393935"/><stop offset=".5" stop-color="#232c28"/><stop offset="1" stop-color="#2e3731"/>
  </linearGradient>
  <linearGradient id="mint"><stop stop-color="#cbfbed"/><stop offset="1" stop-color="#cdfbed"/></linearGradient>
  <image id="plate" width="{w}" height="{h}" preserveAspectRatio="none" href="data:image/webp;base64,{source}"/>
</defs>
<style>
.look{{transform:translate(7px,-6px)}}.blink{{transform:translateY(-50px)}}.compile,.extra,.tap{{opacity:0}}.bounce{{opacity:.1}}
@media (prefers-reduced-motion:no-preference){{
.blink{{animation:lid {duration * .64:g}s ease-in-out infinite}}
.shine{{animation:light 4.3s ease-in-out infinite alternate}}
@keyframes lid{{0%,64%,69%,100%{{transform:translateY(-50px)}}66.25%,66.75%{{transform:translateY(0)}}}}
@keyframes light{{from{{opacity:.12}}to{{opacity:.83}}}}
{css}
}}
</style>
<use href="#plate"/>
{foreground}
</svg>
"""
    if dark and name == "sleep":
        svg = svg.replace('width="1774" height="887" preserveAspectRatio="none"',
                          'width="1536" height="1024" preserveAspectRatio="xMidYMid meet"')
        svg = svg.replace('<use href="#plate"/>', '<use href="#plate" transform="translate(0 -148) scale(1.155)"/>', 1)
    if dark:
        svg = svg.replace("#393935", "#0c2321").replace("#232c28", "#032e24").replace("#2e3731", "#0b392a")
    # Leave transparent corners around spot illustrations. Keep the full
    # workspace and landscape compositions edge to edge.
    if pose or name in ("mail", "toolbox", "asleep", "nestjs", "terminal"):
        clip = (f'<clipPath id="edge"><rect width="{w}" height="{h}" '
                f'rx="{round(h * .13)}"/></clipPath>')
        svg = svg.replace('</style>', '</style>\n' + clip + '\n<g clip-path="url(#edge)">')
        svg = svg.replace('</svg>', '</g>\n</svg>')
    ET.fromstring(svg)
    dest.write_text(svg, encoding="utf8", newline="\n")
    if not pose:
        fixed = still(svg)
        ET.fromstring(fixed)
        dest.with_name(f"{filename}-still.svg").write_text(fixed, encoding="utf8", newline="\n")


def banners():
    for mobile in (False, True):
        compose("hero-mobile" if mobile else "hero",
                "Hi, I’m Snoopy! Nguyen Van Long · Software Engineer · @longnv99",
                workspace(mobile))


def lake():
    art = (eyelids((1493, 447, 17), (1547, 420, 18))
           + layer("bob", "M1333 572L1334 536L1356 532V510H1379V533Q1407 540 1397 574Z")
           + layer("leaves", "M602 263Q644 153 722 237L718 279L619 275Z")
           + layer("tail", "M1773 242L1808 27Q1862-17 1884 45L1836 246Z"))
    art += """
<g fill="none" stroke="#fbfff1" stroke-width="3">
  <ellipse class="ripple" cx="1367" cy="572" rx="69" ry="12"/>
  <ellipse class="ripple late" cx="1367" cy="572" rx="69" ry="12"/>
</g>
<g transform="translate(1206 570)">
  <g class="extra leap">
    <path d="M-29-2L-51-19L-49 14L-29 4Q13 37 36-1Q5-35-29-2Z" fill="url(#fish)"/>
    <path d="M-8-14L-14-24L8-16M-8 5L-19 17L2 11" fill="#ed7450"/>
    <circle cx="20" cy="-6" r="3.6" fill="#271c1a"/>
  </g>
</g>
<linearGradient id="fish" x2="0" y2="1"><stop stop-color="#e56842"/><stop offset=".45" stop-color="#ff9a54"/><stop offset=".84" stop-color="#ffe3ac"/></linearGradient>
<clipPath id="sky"><ellipse cx="762" cy="204" rx="47" ry="39"/></clipPath>
<g clip-path="url(#sky)"><use href="#plate" x="-103" y="23"/></g>
<g class="day-cloud">
  <linearGradient id="haze" x2="0" y2="1"><stop stop-color="white" stop-opacity=".78"/><stop offset="1" stop-color="white" stop-opacity=".04"/></linearGradient>
  <path class="cloud" d="M598 95Q587 58 639 63C658 14 716 20 733 60Q786 45 795 93Z" fill="url(#haze)"/>
</g>
<g class="drift"><g transform="translate(762 204)">
<g class="night-lights" opacity="0">
  <radialGradient id="firefly"><stop stop-color="#fff9b9"/><stop offset="1" stop-color="#ffa833" stop-opacity="0"/></radialGradient>
  <circle r="42" fill="url(#firefly)" class="shine"/><circle r="7" fill="#fff7ab"/>
</g><g class="flutter">
<path d="M0 5C4-20 31-29 18-4Q14 2 8 3C22 17 7 28 0 7C-5 27-22 17-10 3C-35-15-10-31 0 5" fill="#ff896f" stroke="#c35f40" stroke-width="1.3"/>
<path d="M0-6V9" stroke="#694737" stroke-width="2.6" stroke-linecap="round"/>
</g></g></g>
<g class="extra puzzled" fill="none" stroke="#191a19" stroke-linecap="round" stroke-width="11">
<path d="M1471 241C1456 216 1504 205 1495 232Q1490 243 1492 250M1497 265v.1"/>
<path transform="translate(1445 251) rotate(-29) scale(.7)" d="M-10 0C-16-23 22-27 11-8Q2 0 4 9M4 24v.1"/>
</g>"""
    css = """
.ripple{transform-origin:1367px 572px;animation:water 5s ease-out infinite}
.late{animation-delay:-2.5s}
.bob{animation:float 3.7s ease-in-out infinite}
.tail{animation:lean 7s ease-in-out infinite;transform-origin:1808px 240px}
.leaves{animation:wind 6.4s ease-in-out infinite alternate;transform-origin:660px 270px}
.leap{animation:fish 20s linear infinite}
.puzzled{animation:notice 20s ease-in-out infinite}
.drift{animation:drift 17s ease-in-out infinite}
.cloud{animation:cloud 38s ease-in-out infinite}
@keyframes cloud{0%,100%{opacity:0;transform:translateX(-38px)}22%{opacity:.8}68%{opacity:.66}97%{opacity:0;transform:translateX(207px)}}
.flutter{animation:flutter .44s ease-in-out infinite alternate}
@keyframes flutter{to{transform:scaleX(.44)}}
@keyframes drift{0%,100%{transform:translate(0)}35%{transform:translate(-68px,-71px)}67%{transform:translate(84px,-30px)}}
@keyframes float{0%,100%{transform:translateY(-2px)}50%{transform:translateY(5px)}}
@keyframes lean{0%,100%{transform:rotate(-1.2deg)}44%{transform:rotate(1.6deg)}}
@keyframes wind{to{transform:rotate(2.6deg)}}
@keyframes water{0%{opacity:0;transform:scale(.6)}20%{opacity:.75}100%{opacity:0;transform:scale(2.2)}}
@keyframes fish{
  0%,23%,29%,100%{opacity:0;transform:translate(-77px,8px) rotate(-53deg)}
  23.5%{opacity:1;transform:translate(-65px,-28px) rotate(-50deg)}
  24.8%{opacity:1;transform:translate(-32px,-82px) rotate(-26deg)}
  26%{opacity:1;transform:translate(0,-96px) rotate(3deg)}
  27.2%{opacity:1;transform:translate(32px,-82px) rotate(35deg)}
  28.5%{opacity:1;transform:translate(65px,-28px) rotate(56deg)}
  28.99%{opacity:0;transform:translate(77px,8px) rotate(60deg)}
}
@keyframes notice{0%,25%,39%,100%{opacity:0;transform:translateY(10px)}27%,36%{opacity:1;transform:translateY(0)}}
"""
    return 2172, 724, 10, art + sheen(1044, 548, 176, 16, "#fffee0"), css


def server():
    art = (eyelids((1019, 329, 22), (1094, 298, 21))
           + layer("paw", "M755 672L800 582L859 532L941 505L950 592L910 636L860 710L802 707Z")
           + "".join(sheen(780+i, y, 42, 45, "#8dffad", "led"+str(i))
                     for i, y in enumerate((369, 474, 580))))
    art += """
<g transform="translate(420 570) skewY(12) scale(.72 1)">
  <circle r="49" fill="#7c9785"/><circle r="45" fill="#476357"/>
  <g class="fan" fill="#a5c6b0"><path id="blade" d="M-4-6Q-31-43 3-41Q24-39 5-7Z"/>
    <use href="#blade" transform="rotate(72)"/><use href="#blade" transform="rotate(144)"/>
    <use href="#blade" transform="rotate(216)"/><use href="#blade" transform="rotate(288)"/></g>
  <circle r="11" fill="#e9f0d6"/>
</g>
<path class="signal" d="M561 423L788 412M561 528L788 519" stroke="#9bf7c4" fill="none" stroke-width="6" stroke-linecap="round" stroke-dasharray="25 240"/>"""
    css = """
.fan{animation:turn 4s linear infinite}
.signal{animation:data 3.2s ease-in-out infinite}
.led0,.led1,.led2{animation:led 3.5s ease-in-out infinite}
.led1{animation-delay:-.9s}.led2{animation-delay:-1.8s}
.paw{animation:nudge 8s ease-in-out infinite}
@keyframes turn{to{transform:rotate(360deg)}}
@keyframes led{0%,70%,100%{opacity:.08}35%{opacity:1}}
@keyframes data{to{stroke-dashoffset:-265}}
@keyframes nudge{0%,34%,58%,100%{transform:translate(0)}42%{transform:translate(-4px,6px)}50%{transform:translate(3px,-2px)}}
"""
    return 1774, 887, 10, art, css


def terminal():
    art = (eyelids((704, 395, 23), (755, 365, 21), glance=True)
           + sheen(685, 281, 93, 109, "#9658fa")
           + sheen(795, 408, 77, 116, "#51d4f3"))
    art += """
<g transform="translate(1124 369) rotate(6)">
  <rect x="-144" y="-124" width="288" height="238" rx="29" fill="#22232b"/>
  <clipPath id="glass-edge"><rect x="-143" y="-124" width="286" height="238" rx="29"/></clipPath>
  <g clip-path="url(#glass-edge)">
    <path class="stream" d="M-103-79h148M-103-42H-9M-103-4H77" stroke="#8959bb" stroke-width="13" stroke-linecap="round" stroke-dasharray="44 14 18 9" opacity=".85"/>
    <rect class="cursor" x="-102" y="32" width="26" height="43" fill="#6beef9" rx="2"/>
    <path class="scan" d="M-146-123H146" stroke="#79ebff" stroke-width="5" opacity=".32"/>
  </g>
</g>"""
    css = """
.stream{animation:stream 6s linear infinite}
.cursor{animation:cursor 2.8s ease-in-out infinite,travel 8.4s ease-in-out infinite}
.look{animation:trace 8.4s .16s ease-in-out infinite backwards}
.scan{animation:scan 7.4s linear infinite}
@keyframes stream{to{stroke-dashoffset:-170}}
@keyframes cursor{0%,90%,100%{opacity:1}42%,57%{opacity:.18}}
@keyframes travel{0%,14%,100%{transform:translateX(0)}34%,43%{transform:translateX(78px)}58%,77%{transform:translateX(156px)}}
@keyframes trace{0%,14%,100%{transform:translate(6px,-4px)}34%,43%{transform:translate(8px,-1px)}58%,77%{transform:translate(8px,3px)}}
@keyframes scan{from{transform:translateY(-6px)}to{transform:translateY(252px)}}
"""
    return 1774, 887, 11, art, css


def sleeping(nap=False):
    if nap:
        back = "M834 233Q951 112 1116 167L1210 304L960 395Z"
        tail = "M862 454Q839 379 920 385L1060 412L1066 503L905 486Z"
        x, y = 784, 164
    else:
        back = "M1171 254Q1303 45 1553 187L1628 309L1364 385Z"
        tail = "M1154 415Q1109 347 1206 339L1400 373L1414 462L1224 459Z"
        x, y = 1077, 143
    art = layer("sleep", back) + layer("tip", tail)
    if not nap:
        art += (sheen(682, 326, 148, 119, "#4dffc3")
                + '<path class="dim" d="M568 293Q566 252 602 249L743 232Q776 232 779 265L791 365Q793 399 760 405L615 420Q579 425 576 395Z" fill="#132a26" opacity=".1"/>')
    art += f'<g transform="translate({x} {y})"><g class="extra dream">{lettering("z",0,0,68,"ui",GREEN)}</g></g>'
    css = """
.sleep{animation:breathe 4.6s ease-in-out infinite}
.tip{animation:curl 9.2s ease-in-out infinite}
.dim{animation:dim 13.8s ease-in-out infinite}
.dream{animation:dream 9.2s -4s ease-in-out infinite}
@keyframes breathe{0%,100%{transform:translateY(0)}44%{transform:translateY(-10px)}}
@keyframes curl{0%,65%,100%{transform:translate(0)}76%{transform:translate(-7px,-5px)}85%{transform:translate(-2px,-3px)}}
@keyframes dim{0%,100%{opacity:.14}52%{opacity:.53}}
@keyframes dream{0%,30%,100%{opacity:0;transform:translate(0)}44%{opacity:.65}71%{opacity:0;transform:translate(62px,-79px)}}
"""
    return (1774, 887, 9, art, css) if nap else (2172, 724, 9, art, css)


def vignette(name):
    # Source plate coordinates, in model space. The highlighted object and
    # joint move independently and never transform the full composition.
    views = {
        "toolbox": (2172, 724, (1332,313,20,1392,284,20), (1228,504),
                    "M1252 471L1304 399L1461 316L1505 397L1307 493Z"),
        "mail": (1774, 887, (1046,366,22,1116,325,20), (1123,454),
                 "M1040 416L1201 357L1250 482L1081 541Z"),
        "wake": (1536, 1024, None, (447,197), "M355 861L455 766L613 687L706 747L540 909Z"),
        "mouse": (1536, 1024, (842,649,27,934,601,25), (643,860),
                  "M924 648L982 621L1124 693L1103 779L988 762Z"),
        "code": (1536, 1024, (858,325,21,924,296,19), (559,414),
                 "M858 504L958 392L1039 448L919 604L799 607Z"),
        "game": (1536, 1024, (710,453,33,821,412,34), (714,654),
                 "M661 622L755 535L819 574L760 698L663 660Z"),
    }
    w, h, eyes, point, focus = views[name]
    art = layer("focus", focus) + sheen(*point, 154, 94, "#ffcd9c" if name != "code" else "#82ffdb")
    if eyes:
        art += eyelids(eyes[:3], eyes[3:])
    else:
        art += sheen(750, 479, 155, 70, "#ffbb80", "stretch")
    if name == "mail":
        art += layer("wings", "M1241 198L1252 132L1353 103L1394 202L1318 252Z")
    if name == "toolbox":
        art += sheen(896, 469, 122, 105, "#71ffed", "key")
    css = """
.focus{animation:pat 6.4s -1s ease-in-out infinite}
.key,.stretch{animation:drift 4.8s ease-in-out infinite}
.wings{animation:drift 3.6s ease-in-out infinite}
@keyframes pat{0%,20%,50%,100%{transform:translateY(0)}34%{transform:translateY(8px)}43%{transform:translateY(-2px)}}
@keyframes drift{0%,100%{opacity:.75;transform:translate(0)}48%{opacity:1;transform:translate(-8px,-9px)}}
"""
    return w, h, 9.5, art, css


if __name__ == "__main__":
    banners()
    compose("slow-life", "Bug finds a fish at the lakeside farm", lake())
    compose("nestjs", "Bug investigates the authentication key", server())
    compose("terminal", "Bug follows the CRT cursor", terminal())
    compose("toolbox", "Bug tests the Enter key", vignette("toolbox"))
    compose("mail", "A delivery from Bug", vignette("mail"))
    compose("asleep", "Build passed. Cat asleep.", sleeping())
    for pose in ("wake", "mouse", "game", "code", "sleep", "night"):
        scene = sleeping(pose == "sleep") if pose in ("sleep", "night") else vignette(pose)
        compose(pose, "A moment in Bug’s day", scene, pose=True)
