"""Build the profile SVGs in ../assets.

GitHub shows README images through <img>, so SVGs cannot load web fonts.
This script embeds trimmed copies of Anton and Roboto Mono (both open
licence) inside each SVG, measures text with the real font metrics, and
writes every asset.

Needs: pip install fonttools brotli
Fonts: Anton-Regular.ttf and RobotoMono-VariableFont_wght.ttf, looked up in
~/Library/Fonts unless FONT_DIR is set.

Run:  python3 tools/build_assets.py
"""
import base64
import io
import math
import os
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
FONT_DIR = Path(os.environ.get("FONT_DIR", Path.home() / "Library/Fonts"))

# ---------------------------------------------------------------- palette
VOID = "#060D16"
NAVY = "#0D1B2B"
PANEL = "#0B1826"
LINE = "#1F4466"
GOLD = "#D9C57E"
GOLD_HOT = "#F4DE8E"
RED = "#FF4D5E"
CYAN = "#3FD0FF"
GREEN = "#3DDC97"
MUTED = "#7F95AB"
WHITE = "#F5F7FA"

# ---------------------------------------------------------------- fonts
CHARS = "".join(chr(c) for c in range(32, 127)) + "·—–×"


def _load_fonts():
    anton = TTFont(FONT_DIR / "Anton-Regular.ttf")
    rm = {}
    for w in (500, 700):
        f = TTFont(FONT_DIR / "RobotoMono-VariableFont_wght.ttf")
        rm[w] = instantiateVariableFont(f, {"wght": w})
    return {"anton": anton, "rm": rm[500], "rmb": rm[700]}


FONTS = _load_fonts()
FAMILY = {"anton": "Anton", "rm": "RM", "rmb": "RMB"}


def _woff2_b64(font, text):
    buf = io.BytesIO()
    font.save(buf)
    buf.seek(0)
    f = TTFont(buf)
    opts = Options()
    opts.flavor = "woff2"
    opts.layout_features = ["*"]
    opts.name_IDs = []
    opts.notdef_outline = True
    sub = Subsetter(opts)
    sub.populate(text=text)
    sub.subset(f)
    out = io.BytesIO()
    f.flavor = "woff2"
    f.save(out)
    return base64.b64encode(out.getvalue()).decode()


_FACE_CACHE = {}


def font_faces(used):
    css = []
    for key in used:
        if key not in _FACE_CACHE:
            _FACE_CACHE[key] = _woff2_b64(FONTS[key], CHARS)
        css.append(
            "@font-face{font-family:'%s';src:url(data:font/woff2;base64,%s) format('woff2')}"
            % (FAMILY[key], _FACE_CACHE[key])
        )
    return "".join(css)


def width(text, key, size):
    f = FONTS[key]
    cmap = f.getBestCmap()
    hmtx = f["hmtx"]
    upm = f["head"].unitsPerEm
    total = 0
    for ch in text:
        g = cmap.get(ord(ch))
        if g is None:
            raise ValueError(f"glyph {ch!r} missing in {key}")
        total += hmtx[g][0]
    return total * size / upm


BASE_CSS = (
    ".a{font-family:'Anton',Impact,'Arial Narrow',sans-serif}"
    ".m{font-family:'RM','SFMono-Regular',Menlo,Consolas,monospace}"
    ".mb{font-family:'RMB','SFMono-Regular',Menlo,Consolas,monospace;font-weight:700}"
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
)


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def svg(w, h, label, body, css="", fonts=("anton", "rm", "rmb")):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">\n'
        f"<style>{font_faces(fonts)}{BASE_CSS}{css}</style>\n{body}\n</svg>\n"
    )


def grid(w, h, step=40, color="#0E2033"):
    return (
        f'<defs><pattern id="grid" width="{step}" height="{step}" patternUnits="userSpaceOnUse">'
        f'<path d="M{step} 0H0V{step}" fill="none" stroke="{color}" stroke-width="1"/></pattern></defs>'
        f'<rect width="{w}" height="{h}" fill="url(#grid)"/>'
    )


def hud_corners(w, h, inset=22, size=26, color=GOLD, sw=3):
    i, s = inset, size
    paths = [
        f"M{i} {i+s}V{i}H{i+s}",
        f"M{w-i-s} {i}H{w-i}V{i+s}",
        f"M{i} {h-i-s}V{h-i}H{i+s}",
        f"M{w-i-s} {h-i}H{w-i}V{h-i-s}",
    ]
    return "".join(
        f'<path d="{p}" fill="none" stroke="{color}" stroke-width="{sw}"/>' for p in paths
    )


def beetle(cx, cy, s=1.0, stroke=WHITE, sw=3):
    # drawn around (0,0), body ~ 60 wide x 150 tall
    parts = [
        "M-12 -50 C-20 -68 -34 -76 -48 -74",
        "M12 -50 C20 -68 34 -76 48 -74",
        "M0 -53 m-16 0 a16 13 0 1 0 32 0 a16 13 0 1 0 -32 0",
        "M0 -14 m-30 0 a30 15 0 1 0 60 0 a30 15 0 1 0 -60 0",
        "M0 0 C-38 2 -46 36 -34 62 C-24 82 -8 88 0 88 C8 88 24 82 34 62 C46 36 38 2 0 0 Z",
        "M0 2 L0 86",
        "M-28 -14 L-54 -24 L-68 -40",
        "M28 -14 L54 -24 L68 -40",
        "M-32 26 L-62 28 L-78 16",
        "M32 26 L62 28 L78 16",
        "M-28 58 L-54 72 L-64 92",
        "M28 58 L54 72 L64 92",
    ]
    d = " ".join(parts)
    return (
        f'<g transform="translate({cx} {cy}) scale({s})">'
        f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{sw/s:.2f}" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
        f'<g fill="{GOLD}"><circle cx="-16" cy="32" r="4"/><circle cx="16" cy="32" r="4"/>'
        f'<circle cx="-12" cy="60" r="3"/><circle cx="12" cy="60" r="3"/></g></g>'
    )


def text(x, y, t, cls, size, fill, anchor="start", extra=""):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" font-size="{size}" fill="{fill}"{a}{extra}>{esc(t)}</text>'


def write(name, content):
    (OUT / name).write_text(content)
    print(f"{name:24} {len(content)/1024:6.1f} KB")


# ================================================================ hero
def hero():
    W, H = 1200, 600
    cx, cy = 905, 318
    css = (
        ".spin{animation:spin 24s linear infinite;transform-origin:%dpx %dpx}"
        ".sweep{animation:spin 5s linear infinite;transform-origin:%dpx %dpx}"
        ".lock{animation:lock 2.4s ease-in-out infinite;transform-origin:%dpx %dpx}"
        ".blink{animation:blink 1.2s steps(1) infinite}"
        ".gr{animation:gr 5s steps(1) infinite}.gc{animation:gc 5s steps(1) infinite}"
        ".rise{animation:rise .9s cubic-bezier(.2,.8,.2,1) both}"
        ".d1{animation-delay:.1s}.d2{animation-delay:.25s}.d3{animation-delay:.45s}.d4{animation-delay:.65s}"
        "@keyframes spin{to{transform:rotate(360deg)}}"
        "@keyframes lock{0%%,100%%{transform:scale(1)}50%%{transform:scale(1.08)}}"
        "@keyframes blink{50%%{opacity:0}}"
        "@keyframes gr{0%%,88%%{opacity:0;transform:translate(0,0)}89%%{opacity:.9;transform:translate(-7px,2px)}"
        "92%%{opacity:.9;transform:translate(5px,-3px)}94%%{opacity:0}}"
        "@keyframes gc{0%%,88%%{opacity:0;transform:translate(0,0)}89%%{opacity:.9;transform:translate(7px,-2px)}"
        "92%%{opacity:.9;transform:translate(-5px,3px)}94%%{opacity:0}}"
        "@keyframes rise{from{opacity:0;transform:translateY(24px)}}"
    ) % (cx, cy, cx, cy, cx, cy)

    ticks = []
    for deg in range(0, 360, 6):
        r1 = 196 if deg % 30 else 184
        a = math.radians(deg)
        ticks.append(
            f'<line x1="{cx+r1*math.cos(a):.1f}" y1="{cy+r1*math.sin(a):.1f}" '
            f'x2="{cx+204*math.cos(a):.1f}" y2="{cy+204*math.sin(a):.1f}" '
            f'stroke="{GOLD if deg % 30 == 0 else LINE}" stroke-width="{2 if deg % 30 == 0 else 1.5}"/>'
        )
    wedge_a = math.radians(-50)
    sweep = (
        f'<path class="sweep" d="M{cx} {cy} L{cx+196} {cy} '
        f'A196 196 0 0 0 {cx+196*math.cos(wedge_a):.1f} {cy+196*math.sin(wedge_a):.1f} Z" fill="url(#sw)"/>'
    )

    name_size = 158
    b = []
    b.append(f'<rect width="{W}" height="{H}" rx="26" fill="{VOID}"/>')
    b.append(
        '<defs>'
        f'<radialGradient id="glow" cx="{cx/W:.3f}" cy="{cy/H:.3f}" r="0.42">'
        f'<stop offset="0" stop-color="{GOLD}" stop-opacity=".30"/>'
        f'<stop offset=".55" stop-color="{GOLD}" stop-opacity=".06"/>'
        f'<stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="sw" x1="0" y1="1" x2="1" y2="0"><stop offset="0" stop-color="{GOLD}" stop-opacity=".45"/>'
        f'<stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></linearGradient>'
        '<filter id="neon" x="-20%" y="-40%" width="140%" height="180%">'
        '<feGaussianBlur stdDeviation="9" result="b"/><feMerge><feMergeNode in="b"/>'
        '<feMergeNode in="SourceGraphic"/></feMerge></filter>'
        f'<clipPath id="card"><rect width="{W}" height="{H}" rx="26"/></clipPath>'
        '</defs>'
    )
    b.append('<g clip-path="url(#card)">')
    b.append(grid(W, H))
    b.append(f'<rect width="{W}" height="{H}" fill="url(#glow)"/>')
    b.append("</g>")
    b.append(hud_corners(W, H))

    # top bar
    b.append(f'<circle class="blink" cx="70" cy="62" r="6" fill="{RED}"/>')
    b.append(text(86, 67, "REC  ·  QA SESSION 2026  ·  MANSOURA, EG", "m", 15, MUTED))
    b.append(text(W - 64, 67, "SOFTWARE TEST ENGINEER @ NEOP", "mb", 15, GOLD, "end"))
    b.append(f'<line x1="56" y1="90" x2="{W-56}" y2="90" stroke="{LINE}" stroke-width="1.5"/>')

    # name
    b.append(f'<g class="rise d1">{text(66, 150, "// HELLO, I AM", "mb", 20, GOLD)}</g>')
    y1, y2 = 300, 456
    b.append('<g class="rise d2">')
    b.append(f'<g class="gr">{text(62, y1, "MAHMOUD", "a", name_size, RED)}</g>')
    b.append(f'<g class="gc">{text(62, y1, "MAHMOUD", "a", name_size, CYAN)}</g>')
    b.append(text(62, y1, "MAHMOUD", "a", name_size, WHITE))
    b.append("</g>")
    b.append(f'<g class="rise d3"><g filter="url(#neon)">{text(62, y2, "MAHER", "a", name_size, GOLD)}</g></g>')
    maher_w = width("MAHER", "anton", name_size)
    b.append(
        f'<g class="rise d3"><rect x="{62+maher_w+16:.0f}" y="{y2-112}" width="14" height="112" fill="{GOLD}" class="blink"/></g>'
    )

    b.append('<g class="rise d4">')
    b.append(text(66, 510, "I break software on purpose,", "m", 22, WHITE))
    b.append(text(66, 542, "so your users never do.", "mb", 22, GOLD))
    b.append("</g>")

    # reticle
    b.append(f'<circle cx="{cx}" cy="{cy}" r="204" fill="{NAVY}" fill-opacity=".55"/>')
    b.append("".join(ticks))
    b.append(sweep)
    b.append(f'<circle cx="{cx}" cy="{cy}" r="150" fill="none" stroke="{GOLD}" stroke-width="2" stroke-dasharray="10 14" class="spin"/>')
    b.append(f'<circle cx="{cx}" cy="{cy}" r="108" fill="none" stroke="{LINE}" stroke-width="1.5"/>')
    for x1, y1_, x2, y2_ in (
        (cx - 240, cy, cx - 120, cy), (cx + 120, cy, cx + 240, cy),
        (cx, cy - 240, cx, cy - 120), (cx, cy + 120, cx, cy + 240),
    ):
        b.append(f'<line x1="{x1}" y1="{y1_}" x2="{x2}" y2="{y2_}" stroke="{GOLD}" stroke-width="1.5" stroke-opacity=".7"/>')
    b.append(beetle(cx, cy - 6, 0.95))
    b.append(f'<circle cx="{cx}" cy="{cy+24}" r="7" fill="{RED}" stroke="{VOID}" stroke-width="2"/>')
    s = 74
    lock = "".join(
        f'<path d="{d}" fill="none" stroke="{RED}" stroke-width="3"/>'
        for d in (
            f"M{cx-s} {cy-s+22}V{cy-s}H{cx-s+22}", f"M{cx+s-22} {cy-s}H{cx+s}V{cy-s+22}",
            f"M{cx-s} {cy+s-22}V{cy+s}H{cx-s+22}", f"M{cx+s-22} {cy+s}H{cx+s}V{cy+s-22}",
        )
    )
    b.append(f'<g class="lock">{lock}</g>')

    # callouts
    chip1 = "SEVERITY: CRITICAL"
    w1 = width(chip1, "rmb", 14) + 28
    b.append(f'<path d="M{cx+s} {cy-s} L{cx+120} {cy-150} H{W-60-w1:.0f}" fill="none" stroke="{RED}" stroke-width="1.5"/>')
    b.append(f'<rect x="{W-60-w1:.0f}" y="{cy-168}" width="{w1:.0f}" height="34" rx="4" fill="{RED}"/>')
    b.append(text(W - 60 - w1 / 2, cy - 145, chip1, "mb", 14, VOID, "middle"))
    chip2 = "STATUS: CAUGHT"
    w2 = width(chip2, "rmb", 14) + 28
    b.append(f'<path d="M{cx+s} {cy+s} L{cx+120} {cy+170} H{W-60-w2:.0f}" fill="none" stroke="{GREEN}" stroke-width="1.5"/>')
    b.append(f'<rect x="{W-60-w2:.0f}" y="{cy+153}" width="{w2:.0f}" height="34" rx="4" fill="none" stroke="{GREEN}" stroke-width="2"/>')
    b.append(text(W - 60 - w2 / 2, cy + 176, chip2, "mb", 14, GREEN, "middle"))
    b.append(text(cx - 204, cy + 236, "BUG #832  ·  LOCKED", "m", 13, MUTED))

    return svg(W, H, "Hello, I am Mahmoud Maher. Software Test Engineer at Neop. I break software on purpose, so your users never do.", "".join(b), css)


# ================================================================ ticker
TICKER_ITEMS = [
    "LIVE MAP FROZE AT 100+ CHECK-INS",
    "COUPON EXPIRED MID-CHECKOUT",
    "COINS DEDUCTED, NOTHING REDEEMED",
    "TWO DISCOUNT RULES COLLIDED",
    "GEOFENCE CHECK-IN FROM THE WRONG ZONE",
    "MISLEADING ERROR MESSAGES",
]


def ticker():
    W, H = 1200, 64
    size = 30
    gap = 70
    parts, x = [], 0.0
    for item in TICKER_ITEMS:
        parts.append(text(x, 44, item, "a", size, VOID))
        x += width(item, "anton", size) + gap / 2
        parts.append(f'<rect x="{x-9:.1f}" y="23" width="14" height="14" fill="{RED}" transform="rotate(45 {x-2:.1f} 30)"/>')
        x += gap / 2
    seq_w = x
    seq = "".join(parts)
    dur = seq_w / 70
    css = (
        "@keyframes mq{to{transform:translateX(-%.1fpx)}}"
        ".mq{animation:mq %.1fs linear infinite}"
    ) % (seq_w, dur)
    copies = math.ceil(W / seq_w) + 1
    body = (
        f'<defs><clipPath id="c"><rect width="{W}" height="{H}" rx="14"/></clipPath></defs>'
        f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="{GOLD}"/>'
        f'<g class="mq">'
        + "".join(f'<g transform="translate({20+i*seq_w:.1f} 0)">{seq}</g>' for i in range(copies))
        + "</g></g>"
    )
    return svg(W, H, "Bugs I caught: " + "; ".join(TICKER_ITEMS), body, css, fonts=("anton",))


# ================================================================ section header
def header(num, title, sub):
    W, H = 1200, 96
    b = [
        f'<rect width="{W}" height="{H}" rx="14" fill="{VOID}"/>',
        text(34, 72, num, "a", 60, "none", extra=f' stroke="{GOLD}" stroke-width="1.6"'),
    ]
    nx = 34 + width(num, "anton", 60) + 22
    b.append(text(nx, 70, title, "a", 46, WHITE))
    tx = nx + width(title, "anton", 46) + 24
    b.append(f'<rect x="{tx:.0f}" y="44" width="{W-34-tx-width(sub, "rm", 14)-20:.0f}" height="3" fill="{LINE}"/>')
    b.append(f'<rect x="{tx:.0f}" y="44" width="60" height="3" fill="{GOLD}"/>')
    b.append(text(W - 34, 51, sub, "m", 14, MUTED, "end"))
    return svg(W, H, f"{num} {title}", "".join(b), fonts=("anton", "rm"))


# ================================================================ terminal
TERMINAL = [
    ("cmd", "whoami"),
    ("out", WHITE, "Mahmoud Maher, Software Test Engineer @ Neop"),
    ("cmd", "cat scope.txt"),
    ("out", WHITE, "web · mobile · api · performance · automation"),
    ("cmd", "./hunt --since 2024"),
    ("tag", GREEN, "[PASS]", "12 products tested, from LMS to guard management"),
    ("tag", GREEN, "[PASS]", "ISTQB CTFL v4.0 + CT-MAT certified"),
    ("tag", RED, "[FAIL]", "832 bugs caught before users ever saw them"),
    ("cmd", "echo $MOTTO"),
    ("out", GOLD, '"I break it on purpose, so your users never do."'),
    ("cursor",),
]


def terminal():
    W = 1200
    top, step = 118, 32
    H = top + step * (len(TERMINAL) - 1) + 54
    css = (
        "@keyframes in{from{opacity:0;transform:translateX(-10px)}}"
        ".ln{animation:in .35s ease-out both}"
        "@keyframes blink{50%{opacity:0}}.blink{animation:blink 1s steps(1) infinite}"
    )
    b = [
        f'<rect width="{W}" height="{H}" rx="18" fill="{PANEL}" stroke="{LINE}" stroke-width="2"/>',
        f'<path d="M0 18a18 18 0 0 1 18-18h{W-36}a18 18 0 0 1 18 18v38H0z" fill="{VOID}"/>',
        f'<circle cx="34" cy="28" r="8" fill="{RED}"/><circle cx="60" cy="28" r="8" fill="{GOLD}"/><circle cx="86" cy="28" r="8" fill="{GREEN}"/>',
        text(W / 2, 34, "mahmoud@qa: ~/neop", "m", 15, MUTED, "middle"),
    ]
    x0 = 44
    for i, row in enumerate(TERMINAL):
        y = top + i * step
        delay = f' style="animation-delay:{0.3 + i*0.32:.2f}s"'
        if row[0] == "cmd":
            inner = text(x0, y, "$", "mb", 20, GOLD) + text(x0 + 26, y, row[1], "mb", 20, WHITE)
        elif row[0] == "out":
            inner = text(x0 + 26, y, row[2], "m", 19, row[1])
        elif row[0] == "tag":
            inner = text(x0 + 26, y, row[2], "mb", 19, row[1]) + text(
                x0 + 26 + width(row[2] + " ", "rmb", 19), y, row[3], "m", 19, WHITE
            )
        else:
            inner = text(x0, y, "$", "mb", 20, GOLD) + f'<rect class="blink" x="{x0+26}" y="{y-18}" width="12" height="22" fill="{GOLD}"/>'
        b.append(f'<g class="ln"{delay}>{inner}</g>')
    label = "Terminal. whoami: Mahmoud Maher, Software Test Engineer at Neop. Scope: web, mobile, API, performance, automation. 12 products tested. ISTQB CTFL v4.0 and CT-MAT certified. 832 bugs caught before users saw them. Motto: I break it on purpose, so your users never do."
    return svg(W, H, label, "".join(b), css)


# ================================================================ journey
ROUTE = [
    ("UNI", "MANSOURA", "B.Sc. Electronics & Comm.", "ENGINEERING", 0, "where it started"),
    ("04/24 – 10/24", "DEPI", "Software Testing Intern", "", 0, "selenium · bdd"),
    ("07/25 – 09/25", "ALGORIZA", "QA Intern · AZM Squad", "", 26, "+26 bugs"),
    ("05/25 – 10/25", "PIXBYTE", "Software Test Engineer", "", 342, "+316 bugs"),
    ("11/25 – NOW", "NEOP", "Software Test Engineer", "", 832, "+490 bugs"),
]


def journey():
    W, H = 1200, 480
    xs = [130, 365, 600, 835, 1070]
    base, maxh = 252, 128
    track_y = 290
    css = (
        "@keyframes grow{from{transform:scaleY(0)}}"
        "@keyframes fade{from{opacity:0;transform:translateY(10px)}}"
        "@keyframes draw{from{stroke-dashoffset:940}}"
        "@keyframes pulse{0%{transform:scale(1);opacity:.8}100%{transform:scale(3);opacity:0}}"
        ".bar{animation:grow 1s cubic-bezier(.2,.8,.2,1) both}"
        ".fd{animation:fade .6s ease-out both}"
        ".trk{stroke-dasharray:940;animation:draw 2.2s cubic-bezier(.4,0,.2,1) both}"
        f".pulse{{animation:pulse 2s ease-out infinite;transform-origin:{xs[-1]}px {track_y}px}}"
    )
    b = [
        f'<defs><clipPath id="c"><rect width="{W}" height="{H}" rx="22"/></clipPath>'
        f'<linearGradient id="bg1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{GOLD_HOT}"/>'
        f'<stop offset="1" stop-color="{GOLD}" stop-opacity=".25"/></linearGradient>'
        f'<linearGradient id="bg2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{LINE}"/>'
        f'<stop offset="1" stop-color="{LINE}" stop-opacity=".2"/></linearGradient>'
        '<filter id="neon" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="10" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>',
        f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="{VOID}"/>{grid(W, H)}</g>',
        text(40, 50, "BUGS CAUGHT, RUNNING TOTAL", "mb", 14, GOLD),
        text(W - 40, 50, "2024 — NOW", "m", 14, MUTED, "end"),
    ]
    for i, (date, org, role, _, total, note) in enumerate(ROUTE):
        x = xs[i]
        h = max(6, maxh * total / 832)
        last = i == len(ROUTE) - 1
        fill = "url(#bg1)" if total else "url(#bg2)"
        bar = f'<rect x="{x-40}" y="{base-h:.1f}" width="80" height="{h:.1f}" fill="{fill}"/>'
        if last:
            bar = f'<g filter="url(#neon)">{bar}</g>'
        b.append(
            f'<g class="bar" style="transform-origin:{x}px {base}px;animation-delay:{0.4+i*0.25:.2f}s">{bar}</g>'
        )
        num = f"{total}"
        b.append(
            f'<g class="fd" style="animation-delay:{0.9+i*0.25:.2f}s">'
            + text(x, base - h - 14, num, "a", 44 if last else 34, GOLD_HOT if last else (WHITE if total else MUTED), "middle")
            + "</g>"
        )
    b.append(f'<line x1="{xs[0]}" y1="{track_y}" x2="{xs[-1]}" y2="{track_y}" stroke="{LINE}" stroke-width="4"/>')
    b.append(f'<line class="trk" x1="{xs[0]}" y1="{track_y}" x2="{xs[-1]}" y2="{track_y}" stroke="{GOLD}" stroke-width="4"/>')
    for i, (date, org, role, _, total, note) in enumerate(ROUTE):
        x = xs[i]
        last = i == len(ROUTE) - 1
        if last:
            b.append(f'<circle class="pulse" cx="{x}" cy="{track_y}" r="11" fill="{GOLD}"/>')
            b.append(f'<circle cx="{x}" cy="{track_y}" r="11" fill="{GOLD}"/>')
        else:
            b.append(f'<circle cx="{x}" cy="{track_y}" r="9" fill="{VOID}" stroke="{GOLD}" stroke-width="3"/>')
        g = []
        if last:
            dw = width(date, "rmb", 14) + 24
            g.append(f'<rect x="{x-dw/2:.1f}" y="{track_y+28}" width="{dw:.1f}" height="26" rx="13" fill="{GOLD}"/>')
            g.append(text(x, track_y + 46, date, "mb", 14, VOID, "middle"))
        else:
            g.append(text(x, track_y + 46, date, "mb", 14, GOLD, "middle"))
        g.append(text(x, track_y + 100, org, "a", 40, GOLD_HOT if last else WHITE, "middle"))
        g.append(text(x, track_y + 128, role, "m", 14, "#B5C4D3", "middle"))
        g.append(text(x, track_y + 156, note.upper(), "mb", 13, GREEN if note.startswith("+") else MUTED, "middle"))
        b.append(f'<g class="fd" style="animation-delay:{0.2+i*0.2:.2f}s">{"".join(g)}</g>')
    label = "Journey with running bug total: Mansoura University engineering (0), DEPI testing intern 2024 (0), Algoriza with AZM Squad QA intern 2025 (26), Pixbyte Software Test Engineer 2025 (342), Neop Software Test Engineer since November 2025 (832)."
    return svg(W, H, label, "".join(b), css)


# ================================================================ numbers
NUMBERS = [
    ("830+", "BUGS CAUGHT", "documented in jira"),
    ("490", "IN ONE PRODUCT", "secu · 2 apps, 4 dashboards"),
    ("12", "PRODUCTS TESTED", "web · mobile · dashboards"),
    ("02", "ISTQB CERTS", "ctfl v4.0 · ct-mat"),
]


def numbers():
    W, H = 1200, 290
    cw = W / 4
    css = (
        "@keyframes up{from{opacity:0;transform:translateY(30px)}}"
        ".up{animation:up .8s cubic-bezier(.2,.8,.2,1) both}"
    )
    b = [
        '<defs><filter id="neon" x="-30%" y="-50%" width="160%" height="200%"><feGaussianBlur stdDeviation="12" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>',
        f'<rect width="{W}" height="{H}" rx="22" fill="{VOID}"/>',
        f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="21" fill="none" stroke="{LINE}" stroke-width="2"/>',
    ]
    for i, (n, lbl, sub) in enumerate(NUMBERS):
        x = cw * i + cw / 2
        if i:
            b.append(f'<line x1="{cw*i:.0f}" y1="44" x2="{cw*i:.0f}" y2="{H-44}" stroke="{LINE}" stroke-width="2"/>')
        big = text(x, 168, n, "a", 130, GOLD_HOT if i == 0 else GOLD, "middle")
        if i == 0:
            big = f'<g filter="url(#neon)">{big}</g>'
        b.append(
            f'<g class="up" style="animation-delay:{0.15+i*0.18:.2f}s">{big}'
            + text(x, 214, lbl, "a", 26, WHITE, "middle")
            + text(x, 244, sub, "m", 14, MUTED, "middle")
            + "</g>"
        )
    label = "By the numbers: " + "; ".join(f"{n} {l.lower()} ({s})" for n, l, s in NUMBERS)
    return svg(W, H, label, "".join(b), css)


# ================================================================ case files
CASES = [
    ("01", "secu", "SECU", "NEOP · 2026", "guard workforce management", "490", "live map froze at 100+ check-ins", ["mobile", "api", "perf"]),
    ("02", "penguin", "PENGUIN LMS", "PIXBYTE · 2025", "payments, discounts, live classes", "160", "coupon expired mid-checkout", ["manual", "api"]),
    ("03", "dorra", "DORRA PRINT", "PIXBYTE · 2025", "canvas design editor from scratch", "100", "every tool, layer and shortcut", ["manual", "ux"]),
]


def case(num, title, org, sub, n, evidence, tags):
    W, H = 390, 360
    b = [
        f'<defs><clipPath id="c"><rect width="{W}" height="{H}" rx="18"/></clipPath>'
        '<filter id="neon" x="-30%" y="-50%" width="160%" height="200%"><feGaussianBlur stdDeviation="8" result="b"/>'
        '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>',
        f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="{VOID}"/>{grid(W, H, 30)}'
        f'<rect width="{W}" height="6" fill="{GOLD}"/></g>',
        f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="17" fill="none" stroke="{LINE}" stroke-width="2"/>',
        text(26, 46, f"CASE FILE #{num}", "mb", 13, GOLD),
        text(W - 26, 46, org, "m", 13, MUTED, "end"),
        text(24, 104, title, "a", 48, WHITE),
        text(26, 132, sub, "m", 14, "#B5C4D3"),
        f'<g filter="url(#neon)">{text(22, 236, n, "a", 96, GOLD_HOT)}</g>',
        text(26 + width(n, "anton", 96) + 10, 236, "BUGS", "a", 30, WHITE),
        text(26, 274, "> " + evidence, "m", 14, WHITE),
    ]
    x = 26
    for t in tags:
        tw = width(t, "rm", 13) + 22
        b.append(f'<rect x="{x:.1f}" y="302" width="{tw:.1f}" height="28" rx="14" fill="none" stroke="{LINE}" stroke-width="1.5"/>')
        b.append(text(x + tw / 2, 321, t, "m", 13, "#C9D3DD", "middle"))
        x += tw + 8
    # stamp
    st = "CAUGHT"
    sw = width(st, "anton", 30) + 30
    b.append(
        f'<g transform="translate({W-26-sw/2:.1f} 312) rotate(-10)" opacity=".92">'
        f'<rect x="{-sw/2:.1f}" y="-24" width="{sw:.1f}" height="48" rx="6" fill="none" stroke="{RED}" stroke-width="3"/>'
        f'<rect x="{-sw/2+5:.1f}" y="-19" width="{sw-10:.1f}" height="38" rx="3" fill="none" stroke="{RED}" stroke-width="1.2"/>'
        + text(0, 12, st, "a", 30, RED, "middle")
        + "</g>"
    )
    return svg(W, H, f"Case file {num}: {title}, {org}. {sub}. {n} bugs documented. Example: {evidence}.", "".join(b))


# ================================================================ arsenal
ARSENAL = [
    ("AUTOMATION", ["Selenium", "Cucumber BDD", "TestNG", "Appium", "Maven", "Page Object Model"]),
    ("API", ["Postman", "Apidog", "Hoppscotch"]),
    ("PERFORMANCE", ["JMeter"]),
    ("TRACKING", ["Jira", "GitHub", "Stripe test mode"]),
    ("LANGUAGES", ["Java", "C", "SQL"]),
    ("WORKSPACE", ["IntelliJ IDEA", "Antigravity", "Photoshop", "Illustrator"]),
]


def arsenal():
    W = 1200
    pw, gap, ph = 380, 30, 204
    H = ph * 2 + gap
    css = "@keyframes in{from{opacity:0;transform:translateY(16px)}}.in{animation:in .6s ease-out both}"
    b = []
    for i, (group, tools) in enumerate(ARSENAL):
        px = (i % 3) * (pw + gap)
        py = (i // 3) * (ph + gap)
        g = [
            f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="16" fill="{VOID}" stroke="{LINE}" stroke-width="2"/>',
            f'<rect x="{px+24}" y="{py+24}" width="5" height="28" fill="{GOLD}"/>',
            text(px + 40, py + 50, group, "a", 30, WHITE),
            text(px + pw - 24, py + 48, f"{len(tools):02d}", "mb", 14, GOLD, "end"),
        ]
        x, y = px + 24, py + 76
        for t in tools:
            tw = width(t, "rm", 15) + 26
            if x + tw > px + pw - 24:
                x, y = px + 24, y + 42
            g.append(f'<rect x="{x:.1f}" y="{y}" width="{tw:.1f}" height="32" rx="6" fill="{NAVY}" stroke="{LINE}" stroke-width="1.2"/>')
            g.append(text(x + tw / 2, y + 21, t, "m", 15, WHITE, "middle"))
            x += tw + 10
        b.append(f'<g class="in" style="animation-delay:{0.1+i*0.12:.2f}s">{"".join(g)}</g>')
    label = "Toolkit. " + " ".join(f"{g.title()}: {', '.join(t)}." for g, t in ARSENAL)
    return svg(W, H, label, "".join(b), css)


# ================================================================ footer
def footer():
    W, H = 1200, 220
    css = "@keyframes nudge{50%{transform:translateX(10px)}}.ng{animation:nudge 1.4s ease-in-out infinite}"
    b = [
        f'<defs><clipPath id="c"><rect width="{W}" height="{H}" rx="22"/></clipPath></defs>',
        f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="{GOLD}"/>{grid(W, H, 40, "#CDB86C")}</g>',
        text(56, 128, "FOUND A BUG?", "a", 104, VOID),
        text(60, 178, "Let's talk on LinkedIn", "mb", 22, VOID),
    ]
    aw = 60 + width("Let's talk on LinkedIn", "rmb", 22) + 18
    b.append(f'<g class="ng"><path d="M{aw:.0f} 171h40m-14-12 14 12-14 12" fill="none" stroke="{VOID}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/></g>')
    b.append(beetle(1040, 104, 0.95, VOID, 4))
    return svg(W, H, "Found a bug? Let's talk on LinkedIn.", "".join(b), css, fonts=("anton", "rmb"))


def main():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    write("hero.svg", hero())
    write("ticker.svg", ticker())
    write("terminal.svg", terminal())
    write("journey.svg", journey())
    write("numbers.svg", numbers())
    for c in CASES:
        write(f"case-{c[1]}.svg", case(c[0], *c[2:]))
    write("arsenal.svg", arsenal())
    write("footer.svg", footer())
    for i, (num, title, sub) in enumerate(SECTIONS):
        write(f"h-{i+1}.svg", header(num, title, sub))


SECTIONS = [
    ("01", "WHO'S TESTING", "$ whoami"),
    ("02", "THE ROUTE", "education / internships / jobs"),
    ("03", "BY THE NUMBERS", "receipts, not adjectives"),
    ("04", "CASE FILES", "selected investigations"),
    ("05", "ARSENAL", "tools of the trade"),
    ("06", "GIVING BACK", "for the testing community"),
]

if __name__ == "__main__":
    main()
