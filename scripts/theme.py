"""Shared colors for both clocks, the calendar, paintings and wordmark."""
import re

MORNING = {
    "background": "#f6fff9", "surface": "#ecfdf5", "primary": "#10b981",
    "secondary": "#a7f3d0", "text": "#111827", "muted": "#64748b",
    "accent": "#ff896f", "moonlight": "#e2fff4", "label": "#115345",
    "brand": "#111614", "green": "#086b54", "halo": "#caf7e6",
    "key": "#fffef6", "face": "#ece8d7", "base": "#c4c6ac",
    "lamp": "#fff5b3", "grass": "#71caa2", "shade": "#16543b",
}
MIDNIGHT = {
    "background": "#0d1117", "surface": "#161b22", "primary": "#6ee7b7",
    "secondary": "#134e4a", "text": "#f0f6fc", "muted": "#9ca3af",
    "accent": "#ff987f", "moonlight": "#a5b4fc", "label": "#c9ede4",
    "brand": "#f0f6fc", "green": "#6ee7b7", "halo": "#245b5d",
    "key": "#495765", "face": "#384653", "base": "#192934",
    "lamp": "#ffcf7c", "grass": "#227061", "shade": "#05080d",
}
DAY_KEYS = [
    (MORNING["key"], MORNING["face"], MORNING["base"], 2),
    ("#c2fbd9", "#8fe5bb", "#4aaf8e", 4),
    ("#80ebbf", "#40c698", "#16856c", 6),
    ("#40cc9c", "#0c9a74", "#06664e", 8),
    ("#159a78", "#086b53", "#034337", 10),
]
NIGHT_KEYS = [
    (MIDNIGHT["key"], MIDNIGHT["face"], MIDNIGHT["base"], 2),
    ("#28755d", "#1d624f", "#104537", 4),
    ("#34aa88", "#259577", "#19553e", 6),
    ("#62dab2", "#42bf99", "#267c5b", 8),
    ("#abffe0", "#73f4bf", "#389f80", 10),
]


def nighttime(svg):
    # Keep the cat's charcoal fur. Only change the highlights and surroundings.
    colors = {v: MIDNIGHT[k] for k, v in MORNING.items()}
    colors.update({
        "#f1fff9": "#111d2c", "#caf4e5": "#153238", "#e7fcf5": "#16212c",
        "#e4fbf3": MIDNIGHT["surface"], "#0e2721": MIDNIGHT["primary"],
        "#151716": "#eafff6", "#60c099": "#95ffdb", "#527565": "#68d6bc",
        "#416958": "#559888", "#213b32": "#246c5e", "#403f3b": "#427065",
        "#393838": "#55778a", "#529c83": "#76e3c8", "#09382c": "#020711",
        "#136c50": "#062125", "#f56d51": MIDNIGHT["accent"],
    })
    for light, dark in zip(DAY_KEYS, NIGHT_KEYS):
        colors.update(zip(light[:3], dark[:3]))
    colors.update({
        MORNING["green"]: MIDNIGHT["green"], "#e3fcf7": "#06121c", "#d9fcf6": "#06121c",
        "#cbfced": "#03242d", "#c2f9ed": "#03242d", "#c5faef": "#01232c",
        "#ccfced": "#041b24", "#191a19": "#c8ebeb", "#393935": "#0c2321",
        "#232c28": "#032e24", "#2e3731": "#0b392a", "#7c9785": "#293f48",
        "#fff5ef": MIDNIGHT["lamp"], "#f4efdf": "#335561",
    })
    svg = (svg.replace('class="night-lights" opacity="0"', 'class="night-lights" opacity="1"')
           .replace('class="wings"', 'class="wings" opacity=".48"')
           .replace('class="thorax" d="M0-3V6" stroke="#5d3629"', 'class="thorax" d="M0-3V6" stroke="#fff6ae"')
           .replace("a butterfly", "a glowing firefly")
           .replace('stroke="#171718"', 'stroke="#a1c7c9"')
           .replace('id="paw"', 'id="paw" stroke="#4f887f" stroke-width=".6"')
           .replace('<circle r="139" fill="#fffefa"/>', '<circle r="139" fill="#fffefa" stroke="#133831" stroke-width="25"/>'))
    return re.sub(r"#[0-9a-fA-F]{6}\b", lambda m: colors.get(m[0].lower(), m[0]), svg)


def still(svg):
    """Explicit fallback for browsers ignoring reduced motion inside img."""
    return re.sub(r"@media \(prefers-reduced-motion:no-preference\)\s*\{.*?\}\s*</style>",
                  "</style>", svg, flags=re.S)
