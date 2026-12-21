"""Draws the "silk" profile: every image rises out of the same sheet of silk, woven from thin lines.

python build.py          redraw everything (needs pillow)
python build.py field    redraw only the contribution chart (standard library and gh)

Assembled from parts on 21st.dev and rewritten as SVG:
  silk lines       Wave Lines        21st.dev/@balick/components/wave-lines
  dot chart        Dot Graph Card    21st.dev/@aloksivastava1025/components/dot-graph-card
  project grid     layout inspired by Project Showcase, 21st.dev/@jatin-yadav05/components/project-showcase
Font: Be Vietnam Pro (SIL Open Font License), subset in the fonts folder.
"""
import base64
import json
import math
import subprocess
import sys
from html import escape
from pathlib import Path

USER = "Wis-olle"
ROOT = Path(__file__).parent
ART = ROOT / "art"
THEMES = {
    "dark": dict(ink="#f4f5f7", soft="#9aa3ad", line=.34),
    "light": dict(ink="#0c0e12", soft="#5b636d", line=.36),
}


def f(v):
    return f"{v:.1f}".rstrip("0").rstrip(".").replace("-0.", "-.") or "0"


def svg(w, h, title, css, body, fonts=("Regular", "SemiBold")):
    faces = ""
    for name in fonts:
        data = base64.b64encode((ROOT / "fonts" / f"{name}.woff").read_bytes()).decode()
        faces += (f"@font-face{{font-family:V;font-weight:{600 if name == 'SemiBold' else 400};"
                  f"src:url(data:font/woff;base64,{data})}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img">'
            f"<title>{escape(title)}</title><style>{faces}text{{font-family:V,'Segoe UI',system-ui,sans-serif}}{css}"
            "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>"
            f"{body}</svg>\n")


def text(x, y, s, size, fill, extra=""):
    return f'<text x="{f(x)}" y="{f(y)}" font-size="{size}" fill="{fill}" {extra}>{escape(s)}</text>'


# ---------------------------------------------------------------- silk
def silk(t, W, H, height, lift, gap, amp, uid, step=6, emerge=False, delay=0.0, top=0, edge=.16):
    """Wave Lines, pushed up by the height map `height` (0..1) so a shape rises out of the silk."""
    xs = range(-step, W + step + 1, step)

    def wave(i, time):
        return [top + (i + .5) * gap + amp * math.sin(x*.004 + time*.6 + i*.18) * math.cos(x*.0017 - time*.35 + i*.07)
                + amp*.35 * math.sin(x*.011 - time*.9 + i*.33) for x in xs]

    def path(ys):
        q = [round(v, 1) for v in ys]
        return f"M{-step} {f(q[0])}l" + " ".join(f"{step} {f(n - m)}" for m, n in zip(q, q[1:]))

    base, raised = [], []
    n = int((H - top) / gap)
    for i in range(n):
        y0 = wave(i, 2.0)
        h = [height(min(max(x, 0), W-1), min(max(round(v), 0), H-1)) for x, v in zip(xs, y0)]
        y = [v - lift * e for v, e in zip(y0, h)]
        fade = math.sin(math.pi * (i + .5) / n) ** .6      # middle lines are stronger than edge lines, as in the original
        d = path(y)
        anim = ""
        if emerge:
            anim = (f'<animate attributeName="d" dur="3.4s" values="{path(wave(i, -.6))};{d}" '
                    'calcMode="spline" keyTimes="0;1" keySplines=".3 0 .1 1"/>')
        base.append(f'<path opacity="{fade:.2f}" d="{d}">{anim}</path>' if anim else f'<path opacity="{fade:.2f}" d="{d}"/>')
        run = []
        for k in range(1, len(xs)):                        # cut exactly at the threshold for clean edges
            a, c = h[k-1] - .3, h[k] - .3
            if (a > 0) != (c > 0):
                u = a / (a - c)
                run.append((xs[k-1] + u*step, y[k-1] + u*(y[k] - y[k-1])))
                if a > 0:
                    raised.append("M" + "L".join(f"{f(px)} {f(py)}" for px, py in run))
                    run = []
            if c > 0:
                run.append((xs[k], y[k]))
    ink = t["ink"]
    ends = "".join(f'<stop offset="{o}" stop-color="{ink}" stop-opacity="{a}"/>' for o, a in ((0, 0), (edge, 1), (1-edge, 1), (1, 0)))
    glow = "".join(f'<stop offset="{o}" stop-color="#fff" stop-opacity="{a}"/>' for o, a in ((0, 0), (.5, 1), (1, 0)))
    sw = W * .42
    css = (f"@keyframes s{uid}{{0%{{transform:translateX({f(-sw)}px)}}55%,100%{{transform:translateX({W}px)}}}}"
           f".s{uid}{{transform:translateX({f(-sw)}px);animation:s{uid} 9s cubic-bezier(.45,0,.3,1) {delay:.1f}s infinite}}")
    if emerge:
        css += f"@keyframes r{uid}{{from{{opacity:0}}}}.r{uid}{{animation:r{uid} 2.2s ease-out 1.6s both}}"
    body = (f'<defs><linearGradient id="e{uid}" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{W}" y2="0">{ends}</linearGradient>'
            f'<linearGradient id="g{uid}">{glow}</linearGradient>'
            f'<mask id="m{uid}" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">'
            f'<rect class="s{uid}" width="{f(sw)}" height="{H}" fill="url(#g{uid})"/></mask></defs>'
            f'<g fill="none" stroke="url(#e{uid})" stroke-linejoin="round">'
            f'<g opacity="{t["line"]}"><g id="l{uid}">{"".join(base)}</g></g>'
            f'<g mask="url(#m{uid})"><use href="#l{uid}" stroke-width="1.3"/></g>'
            f'<path class="r{uid}" stroke-width="{1.6 if emerge else 1.8}" d="{"".join(raised)}"/></g>')
    return css, body


def relief(W, H, paint, soft=2.4, dome=9):
    """Paint a shape with pillow, then dome it slightly into a height map."""
    from PIL import Image, ImageDraw, ImageFilter
    k = 3
    im = Image.new("L", (W*k, H*k), 0)
    paint(ImageDraw.Draw(im), k, im)
    im = im.resize((W, H), Image.LANCZOS)
    a, b = (im.filter(ImageFilter.GaussianBlur(r)).load() for r in (soft, dome))
    return lambda x, y: a[x, y] / 255 * (.55 + .45 * b[x, y] / 255)


# ---------------------------------------------------------------- banner
def hero(t):
    from PIL import ImageFont
    W, H = 1200, 420

    def paint(d, k, im):
        font = ImageFont.truetype(str(FONT_DIR / "BeVietnamPro-Bold.ttf"), 176*k)
        d.text((W*k/2, 212*k), "Quang Minh", 255, font=font, anchor="mm")
    css, body = silk(t, W, H, relief(W, H, paint, 1.8, 6), 8, 4.7, 9, "h", step=5, emerge=True, delay=3.2, top=12, edge=.09)
    return svg(W, H, "Quang Minh, rising out of a sheet of silk woven from thin lines", css, body, ())


# ---------------------------------------------------------------- projects
def poly(cx, cy, pts, k):
    return [((cx + x)*k, (cy + y)*k) for x, y in pts]


def leaf(cx, cy, l, w, angle, k):
    """A petal or leaf rooted at (cx, cy)."""
    a, pts = math.radians(angle), []
    for side in (1, -1):
        for i in range(25) if side == 1 else range(24, -1, -1):
            u = i / 24
            x, y = side * w * math.sin(math.pi * u**.8), -l*u
            pts.append((x*math.cos(a) - y*math.sin(a), x*math.sin(a) + y*math.cos(a)))
    return poly(cx, cy, pts, k)


def ball(d, k, x, y, r, v=255):
    d.ellipse([(x-r)*k, (y-r)*k, (x+r)*k, (y+r)*k], fill=v)


def box(d, k, x0, y0, x1, y1, r=8, v=255):
    d.rounded_rectangle([x0*k, y0*k, x1*k, y1*k], r*k, fill=v)


def p_trace(d, k, im):      # protein interaction network
    nodes = ((168, 70, 24), (246, 160, 30), (318, 62, 36), (398, 158, 26), (446, 66, 20))
    for i, j in ((0, 1), (1, 2), (2, 3), (3, 4), (0, 2), (1, 3), (2, 4)):
        d.line([nodes[i][0]*k, nodes[i][1]*k, nodes[j][0]*k, nodes[j][1]*k], fill=150, width=9*k)
    for x, y, r in nodes:
        ball(d, k, x, y, r + 5, 0)
        ball(d, k, x, y, r)


def p_deepfake(d, k, im):   # a face, its right half slipping into slices
    from PIL import Image, ImageDraw
    face = Image.new("L", im.size, 0)
    g = ImageDraw.Draw(face)
    g.ellipse([222*k, 6*k, 378*k, 214*k], fill=255)
    for x in (264, 336):
        g.ellipse([(x-22)*k, 68*k, (x+22)*k, 106*k], fill=0)
    g.rounded_rectangle([262*k, 148*k, 338*k, 174*k], 13*k, fill=0)
    im.paste(face.crop((0, 0, 296*k, im.size[1])), (0, 0))
    for i, dx in enumerate((0, 26, 8, 34, 4)):
        y0, y1 = i*44*k, (i+1)*44*k
        im.paste(face.crop((304*k, y0, 384*k, y1 - 6*k)), ((304 + dx)*k, y0))


def p_sen(d, k, im):        # lotus
    for a, l, w, v in ((-68, 122, 23, 120), (68, 122, 23, 120), (-43, 142, 27, 175), (43, 142, 27, 175), (-20, 158, 28, 220), (20, 158, 28, 220), (0, 166, 29, 255)):
        d.polygon(leaf(300, 194, l, w, a, k), fill=v, outline=0, width=6*k)


def p_lens(d, k, im):       # magnifier over a page
    for i, w in enumerate((210, 168, 224, 140, 196)):
        box(d, k, 170, 26 + i*36, 170 + w, 43 + i*36, 8, 160)
    d.line([(388*k, 144*k), (440*k, 196*k)], fill=255, width=22*k)
    ball(d, k, 346, 100, 70, 0)
    ball(d, k, 346, 100, 64)
    ball(d, k, 346, 100, 48, 60)


def p_oak(d, k, im):        # a fan of leaves, one per time slot
    for i in range(7):
        a = math.radians(-81 + i*27)
        d.polygon(leaf(300 + 46*math.sin(a), 208 - 46*math.cos(a), 142, 25, -81 + i*27, k), fill=255 if i == 4 else 170)


def p_campus(d, k, im):     # timetable
    for c, y, h, v in ((0, 22, 74, 255), (0, 132, 64, 150), (1, 60, 96, 170), (2, 22, 50, 150), (2, 96, 100, 255), (3, 40, 74, 200), (4, 22, 96, 150), (4, 148, 48, 255)):
        box(d, k, 158 + c*60, y, 206 + c*60, y + h, 8, v)


def p_chat(d, k, im):       # two speech bubbles
    box(d, k, 158, 28, 366, 104, 34, 255)
    d.polygon(poly(0, 0, ((192, 92), (180, 130), (236, 98)), k), fill=255)
    box(d, k, 266, 126, 442, 190, 30, 165)
    d.polygon(poly(0, 0, ((408, 180), (426, 212), (374, 186)), k), fill=165)


def p_civic(d, k, im):      # stacked case files and a stamp
    for x, y, v in ((190, 46, 130), (232, 30, 185), (274, 14, 255)):
        box(d, k, x - 7, y - 7, x + 131, y + 171, 12, 0)
        box(d, k, x, y, x + 124, y + 164, 9, v)
    ball(d, k, 398, 158, 46, 0)
    ball(d, k, 398, 158, 38)
    ball(d, k, 398, 158, 17, 0)


CARDS = {
    "trace": (p_trace, "TRACEscope", "Python", "Checks whether protein interaction models", "really work or just take shortcuts."),
    "deepfake": (p_deepfake, "Deepfake DSS", "Python", "Spots fake videos, then decides: remove,", "let through, or send to a human reviewer."),
    "sen": (p_sen, "Sen", "TypeScript", "Turns course material into a knowledge map,", "with every point cited to its source."),
    "lens": (p_lens, "Thesis Examiner Lens", "Claude skill", "Mock-examines a thesis the way", "examiners actually read one."),
    "oak": (p_oak, "OAK Beauty", "JavaScript", "Nail, hair and spa booking in Ho Chi Minh", "City, for clients, salons and technicians."),
    "campus": (p_campus, "Campus", "C# / .NET", "Course registration on the desktop: find,", "swap and plan classes around a timetable."),
    "chat": (p_chat, "Sen Hosting", "JavaScript", "A Vietnamese FAQ and booking chatbot,", "built for the Vibe Coding 2026 contest."),
    "civic": (p_civic, "CivicFlow AI", "Python", "One-stop public service demo: find", "procedures, draft cases, queue them."),
}


def card(t, key):
    paint, title, tech, l1, l2 = CARDS[key]
    W, A, H = 600, 222, 356
    order = list(CARDS).index(key)
    css, body = silk(t, W, A, relief(W, A, paint, 1.8, 8), 8, 4.9, 5, "c", step=5, delay=1 + order*.7, top=6)
    body += (text(14, 264, title, 30, t["ink"], 'font-weight="600"')
             + text(W-14, 264, tech, 20, t["soft"], 'text-anchor="end"')
             + text(14, 298, l1, 21, t["soft"]) + text(14, 327, l2, 21, t["soft"]))
    return svg(W, H, f"{title}: {l1} {l2}", css, body)


# ---------------------------------------------------------------- dot chart = contribution calendar
def calendar():
    q = ("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar"
         "{totalContributions weeks{contributionDays{date contributionCount}}}}}}")
    r = subprocess.run(["gh", "api", "graphql", "-f", f"query={q}", "-f", f"u={USER}"],
                       capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(r.stdout)["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def unit_for(top, rows):
    """How many contributions one dot stands for, so the tallest column fits in `rows` dots."""
    return next(u for u in (1, 2, 3, 5, 10, 20, 50, 100, 200, 500, 1000, 10**9) if math.ceil(top / u) <= rows)


MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def field(t, cal):
    W, H, floor, rows = 1200, 372, 318, 17
    weeks = [w["contributionDays"] for w in cal["weeks"]]
    sums = [sum(d["contributionCount"] for d in w) for w in weeks]
    active = sum(d["contributionCount"] > 0 for w in weeks for d in w)
    unit, step = unit_for(max(sums + [1]), rows), (W - 40) / len(weeks)
    b, last = [], None
    for i, (w, s) in enumerate(zip(weeks, sums)):
        x = 20 + (i + .5) * step
        dots = math.ceil(s / unit)
        if not dots:
            b.append(f'<circle cx="{f(x)}" cy="{floor}" r="2" fill="{t["soft"]}" opacity=".55"/>')
        b += [f'<circle class="d" style="animation-delay:{i*.02 + j*.04:.2f}s" cx="{f(x)}" cy="{f(floor - j*13.5)}" r="4.7" fill="{t["ink"]}"/>'
              for j in range(dots)]
        month, day = int(w[0]["date"][5:7]), int(w[0]["date"][8:])
        if month != last and day < 15 and i < len(weeks) - 1:
            b.append(text(x - 5, 358, MONTHS[month - 1], 20, t["soft"]))
        last = month
    b.append(text(12, 78, str(cal["totalContributions"]), 84, t["ink"], 'letter-spacing="-3"'))
    b.append(text(16, 116, "contributions in a year", 23, t["soft"]))
    b.append(text(16, 148, f"{active} active days", 23, t["soft"]))
    note = "Each dot is one contribution" if unit == 1 else f"Each dot is up to {unit} contributions"
    b.append(text(W-16, 34, note, 20, t["soft"], 'text-anchor="end"'))
    css = ("@keyframes p{from{opacity:0;transform:translateY(10px) scale(0)}}"
           ".d{transform-box:fill-box;transform-origin:center;animation:p .5s cubic-bezier(.34,1.56,.64,1) both}")
    return svg(W, H, f"{cal['totalContributions']} contributions on {active} active days in the past year", css, "".join(b))


FONT_DIR = Path.home() / "AppData/Local/Microsoft/Windows/Fonts"


def main():
    cal = calendar()
    ART.mkdir(exist_ok=True)
    for name, t in THEMES.items():
        out = {"field": field(t, cal)}
        if "field" not in sys.argv[1:]:
            out["hero"] = hero(t)
            out.update({k: card(t, k) for k in CARDS})
        for k, s in out.items():
            (ART / f"{k}-{name}.svg").write_bytes(s.encode("utf-8"))


if __name__ == "__main__":
    assert (unit_for(14, 14), unit_for(15, 14), unit_for(29, 14)) == (1, 2, 3)
    main()
