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


# ================================================================ icons (white, centred on 0,0, ~30px)
def icon(kind, color=WHITE):
    s = f'fill="none" stroke="{color}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"'
    if kind == "bug":
        return (f'<g {s}><ellipse cx="0" cy="3" rx="8" ry="10"/><circle cx="0" cy="-9" r="4.5"/><path d="M0 -6 V13"/>'
                '<path d="M-8 -1 L-14 -5M8 -1 L14 -5M-8 6 L-14 8M8 6 L14 8M-6 11 L-11 16M6 11 L11 16"/></g>')
    if kind == "layers":
        return f'<g {s}><path d="M0 -13 L14 -6 L0 1 L-14 -6Z"/><path d="M-14 1 L0 8 L14 1"/><path d="M-14 8 L0 15 L14 8"/></g>'
    if kind == "target":
        return f'<g {s}><circle r="12"/><circle r="5"/><path d="M0 -17V-12M0 12V17M-17 0H-12M12 0H17"/></g>'
    if kind == "medal":
        return f'<g {s}><circle cy="4" r="9"/><path d="M-6 -4 L-10 -15 H-3 L0 -8 L3 -15 H10 L6 -4"/><path d="M-3 4 l2 2 4 -4"/></g>'
    if kind == "shield":
        return f'<g {s}><path d="M0 -15 L12 -10 V0 C12 8 6 13 0 15 C-6 13 -12 8 -12 0 V-10Z"/><path d="M-5 0 l4 4 7 -8"/></g>'
    if kind == "cap":
        return f'<g {s}><path d="M-16 -4 L0 -11 L16 -4 L0 3Z"/><path d="M-9 0 V8 C-4 12 4 12 9 8 V0"/><path d="M16 -4 V6"/></g>'
    if kind == "brush":
        return (f'<g {s}><path d="M0 -14 C-10 -14 -15 -6 -15 1 C-15 9 -8 14 -1 14 C3 14 3 10 1 8 C-1 5 2 3 5 3 H9 C13 3 15 0 15 -3 C15 -9 8 -14 0 -14Z"/>'
                f'<circle cx="-7" cy="-2" r="1.6" fill="{color}"/><circle cx="-1" cy="-8" r="1.6" fill="{color}"/><circle cx="7" cy="-6" r="1.6" fill="{color}"/></g>')
    raise ValueError(kind)


# ================================================================ numbers
NUMBERS = [
    ("830+", "bugs caught", "documented in Jira", "bug", CORAL, CORAL_SOFT),
    ("490", "in one product", "SECU · 2 apps, 4 dashboards", "target", LILAC, LILAC_SOFT),
    ("12", "products tested", "web · mobile · dashboards", "layers", SKY, SKY_SOFT),
    ("2", "ISTQB certificates", "CTFL v4.0 · CT-MAT", "medal", GOLD, GOLD_SOFT),
]


def numbers():
    W, H = 1200, 250
    gap, pad = 20, 22
    tw = (W - pad * 2 - gap * 3) / 4
    css = ("@keyframes up{from{transform:translateY(14px)}}"
           ".up{animation:up .7s ease-out both}") + ANIM
    b = [
        f'<rect width="{W}" height="{H}" rx="26" fill="{CREAM}"/>',
        f'<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="25" fill="none" stroke="{SAND}" stroke-width="2"/>',
    ]
    for i, (n, lbl, sub, ic, col, soft) in enumerate(NUMBERS):
        x = pad + i * (tw + gap)
        g = [
            f'<rect x="{x:.1f}" y="{pad}" width="{tw:.1f}" height="{H-pad*2}" rx="20" fill="{soft}"/>',
            f'<g transform="translate({x+48:.1f} {pad+48})"><circle r="25" fill="{col}"/>{icon(ic)}</g>',
            text(x + 26, pad + 140, n, "pb", 56, INK),
            text(x + 28, pad + 170, lbl, "pm", 17, INK),
            text(x + 28, pad + 194, sub, "pr", 13.5, INK_SOFT),
        ]
        b.append(f'<g class="up" style="animation-delay:{0.1+i*0.15:.2f}s">{"".join(g)}</g>')
    label = "By the numbers: " + "; ".join(f"{n} {l} ({s})" for n, l, s, *_ in NUMBERS)
    return svg(W, H, label, "".join(b), css)


# ================================================================ case cards
CASES = [
    ("secu", "SECU Security", "Neop · 2026", "Workforce app for a guard company", "490", "Live map froze at 100+ check-ins", ["Mobile", "API", "Performance"], "shield", SKY, SKY_SOFT),
    ("penguin", "Penguin LMS", "Pixbyte · 2025", "Payments, discounts, live classes", "160", "Coupon expired mid-checkout", ["Manual", "API"], "cap", LILAC, LILAC_SOFT),
    ("dorra", "Dorra Print", "Pixbyte · 2025", "Canvas design editor, from scratch", "100", "Every tool, layer and shortcut", ["Manual", "UX"], "brush", CORAL, CORAL_SOFT),
]


def case(cid, title, org, sub, n, evidence, tags, ic, col, soft):
    W, H = 390, 330
    b = [
        f'<defs><clipPath id="c"><rect width="{W}" height="{H}" rx="24"/></clipPath></defs>',
        f'<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="{soft}"/>'
        f'<circle cx="{W-20}" cy="20" r="90" fill="{WHITE}" fill-opacity=".45"/></g>',
        f'<g transform="translate(54 58)"><circle r="28" fill="{col}"/>{icon(ic)}</g>',
        text(W - 26, 64, org, "rm", 13, INK_SOFT, "end"),
        text(26, 130, title, "pb", 30, INK),
        text(26, 156, sub, "pr", 14.5, INK_SOFT),
        text(24, 224, n, "pb", 56, col),
        text(26 + width(n, "pb", 56) + 10, 224, "bugs found", "pm", 16, INK),
    ]
    ew = width(evidence, "pm", 13.5) + 50
    b.append(f'<rect x="26" y="240" width="{ew:.1f}" height="32" rx="10" fill="{WHITE}"/>')
    b.append(f'<g transform="translate(44 256) scale(.55)">{icon("bug", col)}</g>')
    b.append(text(62, 261, evidence, "pm", 13.5, INK))
    x = 26
    for t in tags:
        p, w = pill(x, 286, t, WHITE, INK_SOFT, "pr", 12.5, 28, 12)
        b.append(p)
        x += w + 8
    b.append(sparkle(W - 40, 150, 9, col))
    return svg(W, H, f"{title} ({org}): {sub}. {n} bugs found. Example: {evidence}.", "".join(b), ANIM)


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
    write("numbers.svg", numbers())
    for c in CASES:
        write(f"case-{c[0]}.svg", case(*c))
    write("footer.svg", footer())


if __name__ == "__main__":
    main()
