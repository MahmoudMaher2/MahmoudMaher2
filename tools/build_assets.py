"""Build the profile SVGs in ../assets (bright "Daylight" style).

GitHub shows README images through <img>, so SVGs cannot load web fonts.
This script embeds trimmed copies of Poppins and Roboto Mono (both open
licence) inside each SVG, measures text with the real font metrics, and
writes every asset.

Needs: pip install fonttools brotli
Fonts: Poppins-Bold.ttf, Poppins-Medium.ttf, Poppins-Regular.ttf and
RobotoMono-VariableFont_wght.ttf, looked up in ~/Library/Fonts unless
FONT_DIR is set.

Run:  python3 tools/build_assets.py
"""
import base64
import io
import os
from pathlib import Path

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
FONT_DIR = Path(os.environ.get("FONT_DIR", Path.home() / "Library/Fonts"))

# ---------------------------------------------------------------- palette
CREAM = "#FBF6EC"
SAND = "#F1E4C8"
INK = "#132B44"
INK_SOFT = "#4F6479"
WHITE = "#FFFFFF"
GOLD = "#F2B33D"
GOLD_SOFT = "#FDEFC6"
CORAL = "#FF7A6B"
CORAL_SOFT = "#FFE3DE"
SKY = "#4FA3E0"
SKY_SOFT = "#DDEFFC"
MINT = "#33C08F"
MINT_SOFT = "#D7F4E8"
LILAC = "#8E7CF0"
LILAC_SOFT = "#EAE6FD"
PEACH = "#FFA866"
PEACH_SOFT = "#FFEBDB"

# ---------------------------------------------------------------- fonts
CHARS = "".join(chr(c) for c in range(32, 127)) + "·—–"


def _load_fonts():
    fonts = {
        "pb": TTFont(FONT_DIR / "Poppins-Bold.ttf"),
        "pm": TTFont(FONT_DIR / "Poppins-Medium.ttf"),
        "pr": TTFont(FONT_DIR / "Poppins-Regular.ttf"),
    }
    rm = TTFont(FONT_DIR / "RobotoMono-VariableFont_wght.ttf")
    fonts["rm"] = instantiateVariableFont(rm, {"wght": 500})
    return fonts


FONTS = _load_fonts()
FAMILY = {"pb": "PB", "pm": "PM", "pr": "PR", "rm": "RM"}
_FACE_CACHE = {}


def _woff2_b64(font, chars):
    buf = io.BytesIO()
    font.save(buf)
    buf.seek(0)
    f = TTFont(buf)
    opts = Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga"]
    opts.name_IDs = []
    opts.notdef_outline = True
    sub = Subsetter(opts)
    sub.populate(text=chars)
    sub.subset(f)
    out = io.BytesIO()
    f.flavor = "woff2"
    f.save(out)
    return base64.b64encode(out.getvalue()).decode()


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


def width(t, key, size):
    f = FONTS[key]
    cmap = f.getBestCmap()
    hmtx = f["hmtx"]
    total = 0
    for ch in t:
        g = cmap.get(ord(ch))
        if g is None:
            raise ValueError(f"glyph {ch!r} missing in {key}")
        total += hmtx[g][0]
    return total * size / f["head"].unitsPerEm


BASE_CSS = (
    ".pb{font-family:'PB',Poppins,'Segoe UI',Arial,sans-serif;font-weight:700}"
    ".pm{font-family:'PM',Poppins,'Segoe UI',Arial,sans-serif;font-weight:500}"
    ".pr{font-family:'PR',Poppins,'Segoe UI',Arial,sans-serif}"
    ".rm{font-family:'RM','SFMono-Regular',Menlo,Consolas,monospace;font-weight:500}"
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
)


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def svg(w, h, label, body, css="", fonts=("pb", "pm", "pr", "rm")):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="{esc(label)}">\n'
        f"<style>{font_faces(fonts)}{BASE_CSS}{css}</style>\n{body}\n</svg>\n"
    )


def text(x, y, t, cls, size, fill, anchor="start", extra=""):
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" font-size="{size}" fill="{fill}"{a}{extra}>{esc(t)}</text>'


def pill(x, y, label, bg, fg, cls="pm", size=15, h=34, pad=16, stroke=None):
    w = width(label, cls, size) + pad * 2
    s = f' stroke="{stroke}" stroke-width="1.5"' if stroke else ""
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{bg}"{s}/>'
        + text(x + w / 2, y + h / 2 + size * 0.36, label, cls, size, fg, "middle")
    ), w


def dots(pid, color, step=26, r=1.6, opacity=1):
    return (
        f'<pattern id="{pid}" width="{step}" height="{step}" patternUnits="userSpaceOnUse">'
        f'<circle cx="3" cy="3" r="{r}" fill="{color}" fill-opacity="{opacity}"/></pattern>'
    )


def sparkle(x, y, s, color, delay=0):
    k = s * 0.15
    d = (f"M0 -{s} C{k} -{k} {k} -{k} {s} 0 C{k} {k} {k} {k} 0 {s} "
         f"C-{k} {k} -{k} {k} -{s} 0 C-{k} -{k} -{k} -{k} 0 -{s}Z")
    return f'<g transform="translate({x:.1f} {y:.1f})"><path class="tw" style="animation-delay:{delay}s" d="{d}" fill="{color}"/></g>'


def cute_bug(cx, cy, s=1.0, body=CORAL):
    """A friendly ladybug-ish beetle, top view, ~ 100 x 120 at s=1."""
    return (
        f'<g transform="translate({cx} {cy}) scale({s})">'
        f'<g fill="none" stroke="{INK}" stroke-width="4" stroke-linecap="round">'
        '<path class="ant" d="M-10 -44 C-16 -60 -26 -66 -34 -64"/>'
        '<path class="ant" d="M10 -44 C16 -60 26 -66 34 -64"/>'
        '<path d="M-30 -6 L-48 -14"/><path d="M30 -6 L48 -14"/>'
        '<path d="M-34 14 L-52 16"/><path d="M34 14 L52 16"/>'
        '<path d="M-30 34 L-46 46"/><path d="M30 34 L46 46"/></g>'
        f'<circle cx="-34" cy="-64" r="5" fill="{INK}"/><circle cx="34" cy="-64" r="5" fill="{INK}"/>'
        f'<ellipse cx="0" cy="12" rx="38" ry="42" fill="{body}"/>'
        f'<path d="M0 -26 V52" stroke="{INK}" stroke-width="3" stroke-opacity=".35"/>'
        f'<circle cx="-16" cy="6" r="6" fill="{INK}" fill-opacity=".85"/><circle cx="16" cy="6" r="6" fill="{INK}" fill-opacity=".85"/>'
        f'<circle cx="-14" cy="32" r="5" fill="{INK}" fill-opacity=".85"/><circle cx="14" cy="32" r="5" fill="{INK}" fill-opacity=".85"/>'
        f'<ellipse cx="0" cy="-30" rx="24" ry="20" fill="{INK}"/>'
        f'<g class="blink"><circle cx="-9" cy="-34" r="6.5" fill="{WHITE}"/><circle cx="9" cy="-34" r="6.5" fill="{WHITE}"/>'
        f'<circle cx="-8" cy="-33" r="3" fill="{INK}"/><circle cx="10" cy="-33" r="3" fill="{INK}"/></g>'
        f'<path d="M-7 -22 Q0 -16 7 -22" fill="none" stroke="{WHITE}" stroke-width="2.5" stroke-linecap="round"/>'
        "</g>"
    )


ANIM = (
    "@keyframes tw{0%,100%{transform:scale(.6);opacity:.55}50%{transform:scale(1.1);opacity:1}}"
    ".tw{animation:tw 2.6s ease-in-out infinite;transform-box:fill-box;transform-origin:center}"
    "@keyframes blink{0%,92%,100%{transform:scaleY(1)}95%{transform:scaleY(.1)}}"
    ".blink{animation:blink 4s infinite;transform-box:fill-box;transform-origin:center}"
    "@keyframes ant{0%,100%{transform:rotate(0)}50%{transform:rotate(-8deg)}}"
    ".ant{animation:ant 1.6s ease-in-out infinite;transform-box:fill-box;transform-origin:bottom center}"
    "@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}"
    ".bob{animation:bob 3.2s ease-in-out infinite}"
    "@keyframes steam{0%{opacity:0;transform:translateY(6px)}40%{opacity:.8}100%{opacity:0;transform:translateY(-14px)}}"
    ".steam{animation:steam 2.4s ease-out infinite}"
)


# Bump when assets change: GitHub and browsers cache images by file name.
VERSION = "v3"


def write(name, content):
    name = name.replace(".svg", f"-{VERSION}.svg")
    (OUT / name).write_text(content)
    print(f"{name:22} {len(content)/1024:6.1f} KB")


# ================================================================ hero
def hero():
    W, H = 1200, 470
    b = [
        "<defs>",
        f'<clipPath id="card"><rect width="{W}" height="{H}" rx="28"/></clipPath>',
        dots("dt", "#E7D7B4"),
        f'<linearGradient id="nm" x1="0" x2="1"><stop offset="0" stop-color="{CORAL}"/><stop offset="1" stop-color="{GOLD}"/></linearGradient>',
        "</defs>",
        '<g clip-path="url(#card)">',
        f'<rect width="{W}" height="{H}" fill="{CREAM}"/>',
        f'<rect width="{W}" height="{H}" fill="url(#dt)"/>',
        f'<circle cx="1000" cy="110" r="170" fill="{SKY_SOFT}"/>',
        f'<circle cx="700" cy="470" r="130" fill="{CORAL_SOFT}"/>',
        f'<circle cx="1180" cy="440" r="110" fill="{MINT_SOFT}"/>',
        f'<circle cx="40" cy="20" r="90" fill="{GOLD_SOFT}"/>',
    ]

    # ---- left text
    b.append(text(72, 118, "// hello, i'm", "rm", 20, CORAL))
    b.append(text(68, 206, "Mahmoud", "pb", 86, INK))
    b.append(text(68, 300, "Maher", "pb", 86, "url(#nm)"))
    mw = width("Maher", "pb", 86)
    b.append(sparkle(68 + mw + 30, 236, 16, GOLD))
    b.append(sparkle(68 + mw + 58, 270, 9, CORAL, 0.8))
    b.append(text(72, 350, "Software Test Engineer at Neop", "pm", 24, INK_SOFT))
    x, y = 72, 380
    for label, bg, fg in (
        ("Manual", SKY_SOFT, "#1D6FB0"), ("API", MINT_SOFT, "#16855F"),
        ("Mobile", LILAC_SOFT, "#5A47C9"), ("Performance", CORAL_SOFT, "#C9473A"),
        ("Automation", GOLD_SOFT, "#9A6A00"),
    ):
        p, w = pill(x, y, label, bg, fg, size=15, h=34)
        if x + w > 640:
            x, y = 72, y + 44
            p, w = pill(x, y, label, bg, fg, size=15, h=34)
        b.append(p)
        x += w + 10

    # ---- scene: sticky notes
    b.append(
        f'<g transform="translate(690 70) rotate(-7)"><rect width="128" height="118" rx="6" fill="#FFE27A"/>'
        f'<rect x="44" y="-10" width="40" height="18" rx="3" fill="{WHITE}" fill-opacity=".7"/>'
        + text(64, 62, "830+", "pb", 34, INK, "middle")
        + text(64, 90, "bugs found", "pm", 15, INK_SOFT, "middle")
        + "</g>"
    )
    b.append(
        f'<g transform="translate(1040 58) rotate(6)"><rect width="112" height="104" rx="6" fill="#FFC6D3"/>'
        f'<rect x="36" y="-10" width="40" height="18" rx="3" fill="{WHITE}" fill-opacity=".7"/>'
        + text(56, 52, "ISTQB", "pb", 24, INK, "middle")
        + text(56, 78, "x2 certified", "pm", 14, INK_SOFT, "middle")
        + "</g>"
    )
    # desk
    b.append('<rect x="640" y="372" width="540" height="20" rx="10" fill="#E5C996"/>')
    b.append('<rect x="676" y="390" width="16" height="90" rx="6" fill="#D4B47C"/><rect x="1120" y="390" width="16" height="90" rx="6" fill="#D4B47C"/>')
    # monitor
    mx, my, mw_, mh = 800, 150, 290, 196
    b.append(f'<rect x="{mx+128}" y="{my+mh-4}" width="34" height="34" fill="{INK}"/><rect x="{mx+95}" y="{my+mh+26}" width="100" height="12" rx="6" fill="{INK}"/>')
    b.append(f'<rect x="{mx}" y="{my}" width="{mw_}" height="{mh}" rx="16" fill="{INK}"/>')
    b.append(f'<rect x="{mx+12}" y="{my+12}" width="{mw_-24}" height="{mh-24}" rx="9" fill="#F7FAFE"/>')
    b.append(f'<circle cx="{mx+30}" cy="{my+30}" r="5" fill="{CORAL}"/><circle cx="{mx+46}" cy="{my+30}" r="5" fill="{GOLD}"/><circle cx="{mx+62}" cy="{my+30}" r="5" fill="{MINT}"/>')
    b.append(text(mx + mw_ - 26, my + 35, "test run", "rm", 12, INK_SOFT, "end"))
    for i in range(4):
        ry = my + 54 + i * 30
        if i == 2:
            b.append(f'<rect x="{mx+20}" y="{ry-4}" width="{mw_-40}" height="28" rx="8" fill="{CORAL_SOFT}"/>')
            b.append(f'<circle cx="{mx+36}" cy="{ry+10}" r="9" fill="{CORAL}"/>')
            b.append(f'<path d="M{mx+32} {ry+6}l8 8m0-8l-8 8" stroke="{WHITE}" stroke-width="2.5" stroke-linecap="round"/>')
            b.append(f'<rect x="{mx+54}" y="{ry+5}" width="110" height="9" rx="4.5" fill="{CORAL}" fill-opacity=".55"/>')
            b.append(text(mx + mw_ - 30, ry + 15, "BUG", "rm", 12, "#C9473A", "end"))
        else:
            b.append(f'<circle cx="{mx+36}" cy="{ry+10}" r="9" fill="{MINT}"/>')
            b.append(f'<path d="M{mx+31} {ry+10}l4 4 7-8" fill="none" stroke="{WHITE}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>')
            b.append(f'<rect x="{mx+54}" y="{ry+5}" width="{150 - i*18}" height="9" rx="4.5" fill="#D5DFEA"/>')
    # magnifier over the bug row
    gx, gy = mx + 205, my + 124
    b.append(
        f'<g class="bob"><line x1="{gx+28}" y1="{gy+28}" x2="{gx+66}" y2="{gy+66}" stroke="{GOLD}" stroke-width="12" stroke-linecap="round"/>'
        f'<circle cx="{gx}" cy="{gy}" r="36" fill="{WHITE}" fill-opacity=".35" stroke="{GOLD}" stroke-width="9"/>'
        f'<path d="M{gx-18} {gy-14} a22 22 0 0 1 14 -10" fill="none" stroke="{WHITE}" stroke-width="4" stroke-linecap="round"/></g>'
    )
    # mug
    b.append(
        f'<rect x="700" y="318" width="48" height="54" rx="9" fill="{SKY}"/>'
        f'<path d="M748 332 h8 a12 12 0 0 1 0 24 h-8" fill="none" stroke="{SKY}" stroke-width="6"/>'
        f'<g fill="none" stroke="{INK_SOFT}" stroke-width="3" stroke-linecap="round" stroke-opacity=".6">'
        '<path class="steam" d="M714 306 q-6 -8 0 -16 q6 -8 0 -16"/>'
        '<path class="steam" style="animation-delay:.8s" d="M732 306 q-6 -8 0 -16 q6 -8 0 -16"/></g>'
    )
    # plant
    b.append(
        f'<ellipse cx="1132" cy="300" rx="14" ry="34" fill="{MINT}" transform="rotate(-28 1132 330)"/>'
        '<ellipse cx="1150" cy="296" rx="13" ry="36" fill="#2BA97C" transform="rotate(10 1150 330)"/>'
        f'<ellipse cx="1166" cy="306" rx="12" ry="30" fill="{MINT}" transform="rotate(38 1166 334)"/>'
        f'<path d="M1124 330 h52 l-7 42 h-38 z" fill="{PEACH}"/>'
    )
    # cute bug on the desk
    b.append(cute_bug(785, 340, 0.42))
    # sparkles
    b.append(sparkle(660, 230, 10, SKY, 0.3))
    b.append(sparkle(1150, 210, 12, GOLD, 1.1))
    b.append(sparkle(960, 120, 8, CORAL, 1.7))
    b.append("</g>")
    return svg(W, H, "Hello, I'm Mahmoud Maher, Software Test Engineer at Neop. Manual, API, mobile, performance and automation testing. 830+ bugs found, ISTQB certified twice.", "".join(b), ANIM)


# ================================================================ journey
ROUTE = [
    ("Engineering", "Mansoura Uni", "B.Sc. Electronics & Comm.", "where it started", LILAC, LILAC_SOFT),
    ("04/24 – 10/24", "DEPI", "Software Testing Intern", "Selenium · BDD", SKY, SKY_SOFT),
    ("07/25 – 09/25", "Algoriza", "QA Intern · AZM Squad", "26 bugs", MINT, MINT_SOFT),
    ("05/25 – 10/25", "Pixbyte", "Software Test Engineer", "342 bugs", PEACH, PEACH_SOFT),
    ("11/25 – Now", "Neop", "Software Test Engineer", "832 bugs", GOLD, GOLD_SOFT),
]


def journey():
    W, H = 1200, 350
    xs = [130, 365, 600, 835, 1070]
    ty = 190
    css = (
        "@keyframes pulse{0%{transform:scale(1);opacity:.7}100%{transform:scale(2.6);opacity:0}}"
        f".pulse{{animation:pulse 2.2s ease-out infinite;transform-origin:{xs[-1]}px {ty}px}}"
        "@keyframes draw{from{stroke-dashoffset:940}}"
        ".trk{stroke-dasharray:940;animation:draw 2s ease-out both}"
    ) + ANIM
    b = [
        "<defs>",
        '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2D6CB4"/><stop offset="1" stop-color="#55B0EC"/></linearGradient>',
        dots("dt", WHITE, 26, 1.5, 0.14),
        f'<clipPath id="c"><rect width="{W}" height="{H}" rx="26"/></clipPath>',
        "</defs>",
        f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="url(#bg)"/><rect width="{W}" height="{H}" fill="url(#dt)"/>'
        f'<circle cx="1140" cy="20" r="120" fill="{WHITE}" fill-opacity=".08"/><circle cx="40" cy="340" r="90" fill="{WHITE}" fill-opacity=".07"/></g>',
        text(56, 72, "Journey", "pb", 36, WHITE),
        text(58, 102, "// from the first test case to 832 bugs caught", "rm", 15, "#FFE7A3"),
        sparkle(56 + width("Journey", "pb", 36) + 22, 50, 11, "#FFE7A3"),
        f'<line x1="{xs[0]}" y1="{ty}" x2="{xs[-1]}" y2="{ty}" stroke="{WHITE}" stroke-opacity=".3" stroke-width="5" stroke-linecap="round"/>',
        f'<line class="trk" x1="{xs[0]}" y1="{ty}" x2="{xs[-1]}" y2="{ty}" stroke="{WHITE}" stroke-width="5" stroke-linecap="round"/>',
    ]
    for i, (date, org, role, note, col, soft) in enumerate(ROUTE):
        x = xs[i]
        last = i == len(ROUTE) - 1
        dw = width(date, "rm", 13) + 24
        b.append(f'<rect x="{x-dw/2:.1f}" y="{ty-52}" width="{dw:.1f}" height="26" rx="13" fill="{WHITE}" fill-opacity="{1 if last else .18}"/>')
        b.append(text(x, ty - 34.5, date, "rm", 13, INK if last else WHITE, "middle"))
        if last:
            b.append(f'<circle class="pulse" cx="{x}" cy="{ty}" r="13" fill="{col}"/>')
        b.append(f'<circle cx="{x}" cy="{ty}" r="{14 if last else 11}" fill="{col}" stroke="{WHITE}" stroke-width="4"/>')
        b.append(text(x, ty + 50, org, "pb", 22, WHITE, "middle"))
        b.append(text(x, ty + 76, role, "pr", 14, "#E4F2FD", "middle"))
        nw = width(note, "pm", 13) + 26
        b.append(f'<rect x="{x-nw/2:.1f}" y="{ty+92}" width="{nw:.1f}" height="28" rx="14" fill="{soft}"/>')
        b.append(text(x, ty + 111, note, "pm", 13, INK, "middle"))
    return svg(W, H, "Journey: Mansoura University engineering; DEPI testing intern 2024; Algoriza with AZM Squad QA intern 2025 (26 bugs); Pixbyte Software Test Engineer 2025 (342 bugs); Neop Software Test Engineer since November 2025 (832 bugs).", "".join(b), css)


# ================================================================ toolbox
# (name, simple-icons slug or None, brand colour)
TOOLBOX = [
    ("Automation", MINT, MINT_SOFT, [
        ("Selenium", "selenium", "43B02A"), ("Cucumber BDD", "cucumber", "23D96C"),
        ("TestNG", None, "FF7F00"), ("Appium", "appium", "662CBC"),
        ("Maven", "apachemaven", "C71A36"), ("Page Object Model", None, "8E7CF0"),
    ]),
    ("API", SKY, SKY_SOFT, [
        ("Postman", "postman", "FF6C37"), ("Apidog", None, "F2557A"), ("Hoppscotch", "hoppscotch", "10B981"),
    ]),
    ("Performance", CORAL, CORAL_SOFT, [("JMeter", "apachejmeter", "D22128")]),
    ("Tracking", LILAC, LILAC_SOFT, [
        ("Jira", "jira", "0052CC"), ("GitHub", "github", "181717"), ("Stripe test mode", "stripe", "635BFF"),
    ]),
    ("Languages", GOLD, GOLD_SOFT, [
        ("Java", "openjdk", "ED8B00"), ("C", "c", "5C6BC0"), ("SQL", "mysql", "4479A1"),
    ]),
    ("Workspace", PEACH, PEACH_SOFT, [
        ("IntelliJ IDEA", "intellijidea", "087CFA"), ("Antigravity", None, "4285F4"),
        ("Photoshop", None, "31A8FF"), ("Illustrator", None, "FF9A00"),
    ]),
]
LOGO_CACHE = Path(__file__).resolve().parent / "logos.json"


def logos():
    """Brand logos as data URIs, taken once from shields.io (simple-icons) and cached."""
    import json
    import re
    import urllib.request

    cache = json.loads(LOGO_CACHE.read_text()) if LOGO_CACHE.exists() else {}
    changed = False
    for _, _, _, tools in TOOLBOX:
        for _, slug, color in tools:
            key = f"{slug}:{color}"
            if slug and key not in cache:
                url = f"https://img.shields.io/badge/x-fff?logo={slug}&logoColor={color}"
                req = urllib.request.Request(url, headers={"User-Agent": "profile-asset-builder"})
                body = urllib.request.urlopen(req, timeout=20).read().decode()
                m = re.search(r'href="(data:image/svg\+xml;base64,[^"]+)"', body)
                if not m:
                    raise RuntimeError(f"no logo for {slug}")
                cache[key] = m.group(1)
                changed = True
    if changed:
        LOGO_CACHE.write_text(json.dumps(cache, indent=1, sort_keys=True))
    return cache


def toolbox():
    W = 1200
    lx, lw = 26, 210
    cx0, cx1 = lx + lw + 26, W - 26
    ch, gap, vpad = 42, 10, 16
    logo = logos()
    rows, y = [], 20
    for group, col, soft, tools in TOOLBOX:
        chips, x, line = [], cx0, 0
        for name, slug, color in tools:
            w = 44 + width(name, "pm", 15) + 16  # logo + text + right padding
            if x + w > cx1:
                x, line = cx0, line + 1
            chips.append((x, line, w, name, slug, color))
            x += w + gap
        lines = line + 1
        rh = lines * ch + (lines - 1) * gap + vpad * 2
        rows.append((y, rh, group, col, soft, chips))
        y += rh
    H = y + 20
    css = "@keyframes in{from{transform:translateX(-8px)}}.in{animation:in .5s ease-out both}"
    b = [
        f'<rect width="{W}" height="{H}" rx="24" fill="{CREAM}"/>',
        f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="23" fill="none" stroke="{SAND}" stroke-width="2"/>',
    ]
    for i, (ry, rh, group, col, soft, chips) in enumerate(rows):
        if i:
            b.append(f'<line x1="26" y1="{ry}" x2="{W-26}" y2="{ry}" stroke="{SAND}" stroke-width="1.5" stroke-dasharray="6 6"/>')
        g = []
        ly = ry + vpad
        g.append(f'<rect x="{lx}" y="{ly}" width="{lw}" height="{ch}" rx="14" fill="{soft}"/>')
        g.append(f'<circle cx="{lx+22}" cy="{ly+ch/2}" r="7" fill="{col}"/>')
        g.append(text(lx + 40, ly + ch / 2 + 6, group, "pb", 17, INK))
        g.append(text(lx + lw - 16, ly + ch / 2 + 5, f"{len(chips):02d}", "rm", 13, INK_SOFT, "end"))
        for x, line, w, name, slug, color in chips:
            cy = ry + vpad + line * (ch + gap)
            g.append(f'<rect x="{x:.1f}" y="{cy}" width="{w:.1f}" height="{ch}" rx="12" fill="{WHITE}" stroke="{SAND}" stroke-width="1.5"/>')
            if slug:
                g.append(f'<image x="{x+14:.1f}" y="{cy+11}" width="20" height="20" href="{logo[f"{slug}:{color}"]}"/>')
            else:
                g.append(f'<rect x="{x+16:.1f}" y="{cy+13}" width="16" height="16" rx="5" fill="#{color}"/>')
            g.append(text(x + 44, cy + ch / 2 + 5.5, name, "pm", 15, INK))
        b.append(f'<g class="in" style="animation-delay:{0.05+i*0.08:.2f}s">{"".join(g)}</g>')
    label = "Toolbox. " + " ".join(f"{g}: {', '.join(t[0] for t in tools)}." for g, _, _, tools in TOOLBOX)
    return svg(W, H, label, "".join(b), css, fonts=("pb", "pm", "rm"))


# ================================================================ footer
def footer():
    W, H = 1200, 200
    css = "@keyframes nudge{50%{transform:translateX(8px)}}.ng{animation:nudge 1.4s ease-in-out infinite}" + ANIM
    b = [
        "<defs>",
        f'<linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="{CORAL}"/><stop offset="1" stop-color="{GOLD}"/></linearGradient>',
        dots("dt", WHITE, 26, 1.5, 0.2),
        f'<clipPath id="c"><rect width="{W}" height="{H}" rx="26"/></clipPath>',
        "</defs>",
        f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="url(#g)"/><rect width="{W}" height="{H}" fill="url(#dt)"/>'
        f'<circle cx="1060" cy="100" r="120" fill="{WHITE}" fill-opacity=".18"/></g>',
        text(60, 96, "Found a bug? Let's talk.", "pb", 48, WHITE),
    ]
    p, w = pill(60, 122, "Say hi on LinkedIn", WHITE, INK, "pm", 17, 46, 24)
    b.append(p)
    b.append(f'<g class="ng"><path d="M{60+w+16:.0f} 145h26m-10-10 10 10-10 10" fill="none" stroke="{WHITE}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/></g>')
    b.append(f'<g class="bob">{cute_bug(1060, 104, 0.85, "#FF5E4D")}</g>')
    b.append(sparkle(960, 50, 12, WHITE, 0.4))
    b.append(sparkle(1160, 160, 9, WHITE, 1.2))
    return svg(W, H, "Found a bug? Let's talk. Say hi on LinkedIn.", "".join(b), css, fonts=("pb", "pm"))


def main():
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    write("hero.svg", hero())
    write("journey.svg", journey())
    write("toolbox.svg", toolbox())
    write("footer.svg", footer())


if __name__ == "__main__":
    main()
