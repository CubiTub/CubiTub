"""Draws every image on the profile as an animated pixel art SVG, in a day (light) and night (dark) version.

Run:  python tools/build.py      (standard library only, writes to assets/)
Colours, the room and the Y.Y face come from the portfolio site. Letters are sampled from Pixelify Sans (OFL 1.1).
"""
import json, math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
LOGOS = json.loads((ROOT / "tools" / "logos.json").read_text())  # 20x20 pixel versions, trademarks of their owners
PROJECT_LOGOS = json.loads((ROOT / "tools" / "project_logos.json").read_text())  # 100x100, same as the site's cards
FONT = json.loads((ROOT / "tools" / "pixel_font.json").read_text())

# Plain shapes for letters that misread at small sizes (B as G, Z as 2, 5 as S)
for _c, _g in {
    "B": "####.|#...#|#...#|####.|#...#|#...#|####.", "Z": "#####|....#|...#.|..#..|.#...|#....|#####",
    "5": "#####|#....|####.|....#|....#|#...#|.###.", "2": ".###.|#...#|....#|...#.|..#..|.#...|#####",
    "7": "#####|....#|...#.|...#.|..#..|..#..|..#..", "E": "#####|#....|#....|####.|#....|#....|#####",
    "T": "#####|..#..|..#..|..#..|..#..|..#..|..#..", "8": ".###.|#...#|#...#|.###.|#...#|#...#|.###.",
    "C": ".###.|#...#|#....|#....|#....|#...#|.###.", "&": ".##..|#..#.|#.#..|.#...|#.#.#|#..#.|.##.#",
    "\\": "#....|#....|.#...|..#..|...#.|....#|....#", "f": "..##|.#..|####|.#..|.#..|.#..|.#..", ",": "..|..|..|..|..|.#|.#|#.",
}.items():
    _r = _g.split("|")
    FONT[_c] = _r + ["." * len(_r[0])] * (9 - len(_r))

DAY = dict(
    night=False, sky=["#3A1424", "#6E1E36", "#B8344A", "#FF5C7A", "#FF8A3D", "#FFC15E"],
    bg="#1C0F16", surface="#2B1720", edge="#4A2430", shadow="#6E1E36",
    wall="#24121A", wall2="#2B1720", frame="#4A2430", sill="#5A2C38", city="#3A1424", city2="#2A1019",
    desk="#5A3328", deskTop="#7A4A38", deskEdge="#3E221B", floor="#1A0D13", bezel="#120A0E", screen="#0B0508",
    glow="#FF8A3D", glowA=.10, hair="#2A1A14", hairHi="#5A3A2C", skin="#C98E6E", shirt="#1E1A22", shirtHi="#3A2E3A",
    chair="#0F0A0D", chairHi="#2A1A20", txt="#FFF2E6", dim="#E8B9A0", a1="#FF8A3D", a2="#FF5C7A", ok="#7CFF9A",
    head="#2B1720", headA="#C2410C")
NIGHT = dict(
    night=True, sky=["#0D0B1E", "#120F2A", "#1A1636", "#241D4A", "#2F2560", "#3B2C72"],
    bg="#0D0B1E", surface="#1A1636", edge="#332A60", shadow="#4B3A8C",
    wall="#100D22", wall2="#151231", frame="#2A2350", sill="#332A60", city="#16122E", city2="#0F0C22",
    desk="#2E2440", deskTop="#3E3258", deskEdge="#1C1630", floor="#0A0818", bezel="#07060F", screen="#05040F",
    glow="#5EE6D0", glowA=.16, hair="#17121A", hairHi="#3A3050", skin="#8F7A8E", shirt="#14111F", shirtHi="#2A2450",
    chair="#07060F", chairHi="#1E1A3A", txt="#F1EDFF", dim="#B8AEE6", a1="#B794FF", a2="#5EE6D0", ok="#5EE6D0",
    head="#F1EDFF", headA="#B794FF")

# 3x5 letters for the tiny monitor text
TINY = {c: g for c, g in zip("HELOWRD_ ", ["#.##.#####.##.#", "####..##.#..###", "#..#..#..#..###", ".#.#.##.##.#.#.",
        "#.##.########.#", "##.#.###.#.##.#", "##.#.##.##.###.", "............###", "." * 15])}

# 8x8 icons, one string per row
ICONS = {
    "headset": "..####..|.#....#.|#......#|##....##|##....##|##....##|......#.|...###..",
    "key": "........|.###....|#...#...|#...####|#...#.#.|.###..#.|........|........",
    "network": "..####..|..####..|...##...|.######.|.#....#.|.#....#.|###..###|###..###",
    "server": "........|########|#.#.####|########|........|########|#.#.####|########",
    "trophy": "########|#.####.#|#.####.#|.######.|..####..|...##...|..####..|.######.",
    "lock": "..####..|.#....#.|.#....#.|########|###..###|###..###|########|########",
    "mail": "........|########|##....##|#.#..#.#|#..##..#|#......#|########|........",
    "in": ".#......|........|.#.###..|.#.#..#.|.#.#..#.|.#.#..#.|.#.#..#.|........",
    "globe": "..####..|.#.##.#.|#..##..#|########|########|#..##..#|.#.##.#.|..####..",
    "wrench": ".##..##.|.#....#.|.##..##.|..####..|...##...|...##...|...##...|...##...",
    "core": "...##...|.##..##.|#......#|#..##..#|#..##..#|#......#|.##..##.|...##...",
    "pine": "...##...|..####..|...##...|.######.|..####..|########|...##...|...##...",
    "check": "........|......#.|.....##.|#...##..|##.##...|.###....|..#.....|........",
}

BASE_CSS = (
    "@keyframes blink{50%{opacity:0}}@keyframes tw{50%{opacity:.25}}"
    "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")


class Svg:
    """Collects pixels, then writes them as merged paths. Later pixels cover earlier ones."""

    def __init__(self, w, h, unit, label, x0=0, y0=0, css=""):
        self.w, self.h, self.unit, self.label, self.x0, self.y0 = w, h, unit, label, x0, y0
        self.css, self.parts, self.buf = css, [], {}

    def px(self, x, y, w, h, c):
        for yy in range(int(y), int(y + h)):
            for xx in range(int(x), int(x + w)):
                self.buf[xx, yy] = c

    def flush(self):
        if self.buf:
            self.parts.append(paths(self.buf))
            self.buf = {}

    def raw(self, s):
        self.flush()
        self.parts.append(s)

    def group(self, attrs, draw):
        """draw() paints into its own animated group."""
        self.flush()
        self.parts.append(f"<g {attrs}>")
        draw()
        self.flush()
        self.parts.append("</g>")

    def disk(self, cx, cy, r, c):
        for y in range(-r, r + 1):
            w = round(math.sqrt(r * r - y * y))
            self.px(cx - w, cy + y, w * 2, 1, c)

    def text(self, s, x, y, c, pitch=1, size=1):
        """pitch: units per font pixel. size > pitch overlaps pixels, which is how Pixelify Sans makes its bold."""
        for ch in s:
            if ch == " ":
                x += 4 * pitch
                continue
            g = FONT[ch]
            for j, row in enumerate(g):
                for i, v in enumerate(row):
                    if v == "#":
                        self.px(x + i * pitch, y + j * pitch, size, size, c)
            x += (len(g[0]) + 1) * pitch + (size - pitch)
        return x

    def tiny(self, s, x, y, c):
        for ch in s:
            for i, v in enumerate(TINY[ch]):
                if v == "#":
                    self.px(x + i % 3, y + i // 3, 1, 1, c)
            x += 4

    def icon(self, name, x, y, c, k=1):
        for j, row in enumerate(ICONS[name].split("|")):
            for i, v in enumerate(row):
                if v == "#":
                    self.px(x + i * k, y + j * k, k, k, c)

    def save(self, name, gap=0):
        """gap: transparent space below, because GitHub gives stacked images none."""
        self.flush()
        self.h += gap
        (OUT / name).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w * self.unit}" height="{self.h * self.unit}" '
            f'viewBox="{self.x0} {self.y0} {self.w} {self.h}" shape-rendering="crispEdges" role="img">'
            f"<title>{esc(self.label)}</title><style>{BASE_CSS}{self.css}</style>{''.join(self.parts)}</svg>\n",
            encoding="utf-8", newline="\n")


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;")


def paths(buf):
    """Merge pixels into rectangles, one path per colour."""
    runs = {}
    rows = {}
    for (x, y), c in buf.items():
        rows.setdefault(y, {})[x] = c
    for y in sorted(rows):
        r, xs = rows[y], sorted(rows[y])
        i = 0
        while i < len(xs):
            s = xs[i]
            c = r[s]
            e = s + 1
            i += 1
            while i < len(xs) and xs[i] == e and r[e] == c:
                e += 1
                i += 1
            runs.setdefault(c, []).append([s, y, e - s, 1])
    out = []
    for c, rs in runs.items():
        open_, done = {}, []
        for s, y, w, _ in rs:
            p = open_.get((s, w))
            if p and p[1] + p[3] == y:
                p[3] += 1
            else:
                p = open_[s, w] = [s, y, w, 1]
                done.append(p)
        out.append(f'<path fill="{c}" d="' + "".join(f"M{x} {y}h{w}v{h}h-{w}z" for x, y, w, h in done) + '"/>')
    return "".join(out)


def mix(a, b, t):
    A, B = ([int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in (a, b))
    return "#%02X%02X%02X" % tuple(round(p + (q - p) * t) for p, q in zip(A, B))


def rnd(seed):
    while True:
        seed = seed * 16807 % 2147483647
        yield seed / 2147483647


def text_w(s, pitch=1, size=1):
    return sum(4 * pitch if c == " " else (len(FONT[c][0]) + 1) * pitch + size - pitch for c in s) - 1


# ---------------------------------------------------------------- banner

def banner(P, name):
    X, Y, W, H = 22, 92, 276, 136  # 828px, GitHub's column is 831px on a 1280px screen
    css = (
        ".c{animation:blink 1s steps(1) infinite}.s{animation:tw 3s steps(4) infinite}"
        "@keyframes bar{from{transform:translateY(13px)}to{transform:translateY(-1px)}}"
        ".b{animation:bar 5.6s steps(14) infinite}.b2{animation-delay:-2.8s}"
        "@keyframes tap{50%{transform:translateY(-1px)}}.t{animation:tap .32s steps(1) infinite}.t2{animation-delay:-.16s}"
        "@keyframes off{0%,88%{opacity:1}89%,98%{opacity:0}}@keyframes on{0%,88%{opacity:0}89%,98%{opacity:1}}"
        ".o{animation:off 5s steps(1) infinite}.w{opacity:0;animation:on 5s steps(1) infinite}"
        "@keyframes st{0%{opacity:0;transform:none}30%{opacity:1}100%{opacity:0;transform:translateY(-6px)}}"
        ".m{opacity:0;animation:st 3s steps(6) infinite}.m2{animation-delay:-1.5s}"
        ".l1{animation:blink .9s steps(1) infinite}.l2{animation:blink 1.7s steps(1) infinite}"
        ".l3{animation:blink 2.6s steps(1) infinite}")
    s = Svg(W, H, 3, "Pixel art of Yehonatan Yacobi at a desk with three monitors", X, Y, css)

    # wall with a light dither
    s.px(X, Y, W, H, P["wall"])
    d = "".join(f"M{X + (1 if y & 2 else 0)} {y}.5H{X + W}" for y in range(Y, Y + H, 2))
    s.raw(f'<path d="{d}" stroke="{P["wall2"]}" stroke-dasharray="1 3"/>')

    # window and sky
    wt, wb, wl, wr = 137, 206, 27, 293
    s.px(wl - 3, wt - 3, wr - wl + 6, wb - wt + 6, P["frame"])
    sky, n, dither = P["sky"], len(P["sky"]), {}
    for y in range(wt, wb):
        f = (y - wt) / (wb - wt) * (n - 1)
        i = min(n - 2, int(f))
        fr = f - i
        step = round(fr * 4) / 4  # few flat bands, so it reads as pixel art
        s.px(wl, y, wr - wl, 1, mix(sky[i], sky[i + 1], step * .8))
        if fr > .5:
            dither.setdefault(sky[i + 1], []).append(f"M{wl + (y & 1)} {y}.5H{wr}")
    for c, ds in dither.items():
        s.raw(f'<path d="{"".join(ds)}" stroke="{c}" stroke-dasharray="1"/>')

    if P["night"]:
        R = rnd(11)
        for k in range(4):
            def stars():
                for _ in range(13):
                    s.px(wl + 1 + next(R) * (wr - wl - 2), wt + 1 + next(R) * 50, 1, 1,
                         "#FFFFFF" if next(R) > .5 else "#8F86C4")
            s.group(f'class="s" style="animation-delay:-{k * .75}s"', stars)
        s.disk(64, 153, 8, "#F4EEDB")
        s.disk(61, 151, 2, "#D9D0B8")
        s.disk(67, 156, 1, "#D9D0B8")
    else:
        s.disk(58, 198, 14, "#FFD27A")
    R = rnd(5)
    for x in range(wl, wr, 5):
        h = 3 + int(next(R) * 11)
        s.px(x, wb - h, min(5, wr - x), h, P["city"])
        if next(R) > (.45 if P["night"] else .8):
            s.px(x + 2, wb - h + 2, 1, 1, "#FFD27A" if P["night"] else "#FF8A3D")
    for x in range(wl, wr, 3):
        h = 1 + int(next(R) * 3)
        s.px(x, wb - h, min(3, wr - x), h, P["city2"])
    for k in (1, 2):
        s.px(wl + (wr - wl) * k // 3 - 1, wt, 2, wb - wt, P["frame"])
    s.px(wl - 5, wb, wr - wl + 10, 3, P["sill"])
    s.px(X, 222, W, 10, P["floor"])

    # light from the screens
    s.raw(f'<path fill="{P["glow"]}" opacity="{P["glowA"]}" d="M78 148h164v58H78z"/>'
          f'<path fill="{P["glow"]}" opacity="{P["glowA"]}" d="M72 154h176v46H72z"/>')

    # desk, mug, mouse
    s.px(40, 206, 240, 6, P["deskTop"])
    s.px(40, 212, 240, 10, P["desk"])
    s.px(40, 221, 240, 1, P["deskEdge"])
    s.px(44, 222, 6, 10, P["deskEdge"])
    s.px(270, 222, 6, 10, P["deskEdge"])
    s.px(62, 199, 7, 7, P["a2"])
    s.px(69, 201, 2, 3, P["a2"])
    s.px(63, 200, 5, 1, P["deskEdge"])
    s.px(238, 208, 6, 3, P["bezel"])
    s.group('class="m"', lambda: s.px(64, 196, 1, 2, P["dim"]))
    s.group('class="m m2"', lambda: s.px(66, 195, 1, 2, P["dim"]))

    # home lab rack with LEDs
    s.px(250, 168, 26, 38, P["bezel"])
    for k in range(5):
        y = 170 + k * 7
        s.px(252, y, 22, 6, P["shirtHi"])
        s.px(252, y + 5, 22, 1, P["chair"])
        for v in range(5):
            s.px(264 + v * 2, y + 1, 1, 3, P["chair"])
    for j, (cls, c) in enumerate((("l1", "ok"), ("l2", "a1"), ("l3", "a2"))):
        def leds():
            for k in range(5):
                s.px(254 + (j + k) % 3 * 2, 172 + k * 7, 1, 1, P[c])
        s.group(f'class="{cls}"', leds)

    # monitors
    L, C, Rr = (84, 163, 46, 37), (135, 154, 50, 44), (190, 163, 46, 37)
    for x, y, w, h in (L, C, Rr):
        s.px(x - 2, y - 2, w + 4, h + 4, P["bezel"])
        s.px(x + w // 2 - 2, y + h + 2, 4, 204 - y - h, P["bezel"])
        s.px(x + w // 2 - 7, 205, 14, 1, P["bezel"])
        s.px(x, y, w, h, P["screen"])
    for i in range(8):
        s.px(L[0] + 3, L[1] + 3 + i * 4, 8 + i * 13 % 26, 2, P["dim"] if i % 2 else P["a1"])
    s.tiny("HELLO", C[0] + 4, C[1] + 4, P["txt"])
    s.tiny("WORLD", C[0] + 4, C[1] + 11, P["txt"])
    s.group('class="c"', lambda: s.tiny("_", C[0] + 24, C[1] + 11, P["txt"]))

    # the Y.Y face, winking every few seconds
    fx, fy = C[0] + 18, C[1] + 21

    def eye(x):
        for a, b, w, h in ((0, 0, 1, 1), (4, 0, 1, 1), (1, 1, 1, 1), (3, 1, 1, 1), (2, 2, 1, 3)):
            s.px(fx + x + a, fy + b, w, h, P["txt"])
    eye(0)

    def opened():
        eye(10)
        s.px(fx + 7, fy + 4, 1, 1, P["a1"])

    def wink():
        s.px(fx + 11, fy + 2, 3, 1, P["txt"])
        s.px(fx + 10, fy + 3, 1, 1, P["txt"])
        s.px(fx + 14, fy + 3, 1, 1, P["txt"])
        s.px(fx + 5, fy + 6, 1, 1, P["a1"])
        s.px(fx + 9, fy + 6, 1, 1, P["a1"])
        s.px(fx + 6, fy + 7, 3, 1, P["a1"])
    s.group('class="o"', opened)
    s.group('class="w"', wink)

    # moving graph
    x, y, w, h = Rr
    s.raw(f'<clipPath id="g"><path d="M{x} {y}h{w}v{h - 4}h-{w}z"/></clipPath><g clip-path="url(#g)">')
    for odd in (0, 1):
        s.group(f'class="b{" b2" if odd else ""}"', lambda: [
            s.px(x + 4 + i * 5, y + h - 21, 3, 18, P["a2"] if odd else P["a1"]) for i in range(odd, 8, 2)])
    s.raw("</g>")
    d = "".join(f"M{x} {yy}.5h{w}" for x, y, w, h in (L, C, Rr) for yy in range(y + 1, y + h, 2))
    s.raw(f'<path d="{d}" stroke="#000" opacity=".2"/>')

    # Yoni from behind
    s.px(136, 207, 46, 3, P["bezel"])
    hx, hy = 160, 192
    s.px(hx - 18, 220, 36, 3, P["chairHi"])
    s.px(hx - 20, 222, 40, 10, P["chair"])
    s.px(hx - 15, 206, 30, 3, P["shirt"])
    s.px(hx - 17, 208, 34, 14, P["shirt"])
    s.px(hx - 17, 208, 34, 1, P["shirtHi"])
    s.px(hx - 3, 204, 6, 3, P["skin"])
    s.px(hx - 6, hy, 12, 13, P["hair"])
    s.px(hx - 5, hy - 1, 10, 1, P["hair"])
    s.px(hx - 7, hy + 2, 14, 9, P["hair"])
    s.px(hx - 8, hy + 6, 1, 3, P["skin"])
    s.px(hx + 7, hy + 6, 1, 3, P["skin"])
    s.px(hx - 4, hy, 3, 1, P["hairHi"])
    s.px(hx - 7, hy + 5, 1, 1, P["dim"])
    s.px(hx + 6, hy + 5, 1, 1, P["dim"])
    s.px(hx - 21, 209, 5, 10, P["shirt"])
    s.px(hx + 16, 209, 5, 10, P["shirt"])
    s.group('class="t"', lambda: s.px(hx - 20, 206, 4, 3, P["skin"]))
    s.group('class="t t2"', lambda: s.px(hx + 16, 206, 4, 3, P["skin"]))

    # name and role
    s.text("YEHONATAN YACOBI", 28, 100, P["shadow"], 2, 3)
    s.text("YEHONATAN YACOBI", 27, 99, P["txt"], 2, 3)
    s.group('class="c"', lambda: s.px(27, 121, 4, 4, P["a2"]))
    s.text("IT Support | Help Desk | Junior Sysadmin", 35, 119, P["a1"])
    notch(s, X, Y, W, H)
    s.save(name)


def notch(s, x, y, w, h):
    """Cut the corners so frames look stepped, like the cards on the site."""
    s.flush()
    inner = "".join(s.parts)
    s.parts = [f'<clipPath id="n"><path d="M{x + 2} {y}h{w - 4}v1h1v1h1v{h - 4}h-1v1h-1v1h-{w - 4}v-1h-1v-1h-1v-{h - 4}h1v-1h1z"/>'
               f'</clipPath><g clip-path="url(#n)">{inner}</g>']


# ---------------------------------------------------------------- cards

CARD = 204  # 408px, so two cards fit side by side in GitHub's column


def card(P, h, label, css=""):
    s = Svg(CARD, h, 2, label, css=css)
    s.px(0, 0, CARD, h, P["edge"])
    s.px(2, 2, CARD - 4, h - 4, P["surface"])
    return s


def slot(s, P, x, y, icon, c, size=24):
    """Inventory slot with an icon."""
    s.px(x, y, size, size, P["edge"])
    s.px(x + 1, y + 1, size - 2, size - 2, P["bg"])
    s.icon(icon, x + (size - 16) // 2, y + (size - 16) // 2, c, 2)


def fit(s, right, x, limit):
    if right > limit:
        raise SystemExit(f"text overflows its card: {s!r} ends at {right}, limit {limit}")


def write(s, t, x, y, c, limit=CARD - 5, **k):
    fit(t, s.text(t, x, y, c, **k), x, limit)


PROJECT_H = 106


def project(P, name, label, key, colour, icon, kicker, title, lines, boxes, extra=None, css=""):
    """A window like the project cards on the site: its own colour, title bar and logo."""
    P = {**P, "a1": colour, "edge": mix(P["bg"], colour, .45), "surface": mix(P["surface"], colour, .07),
         "bg": mix(P["bg"], colour, .05), "slot": mix(P["surface"], colour, .2)}
    s = card(P, PROJECT_H, label, css)
    s.px(0, 0, CARD, 15, colour)
    s.icon(icon, 6, 4, P["bg"])
    write(s, "C:\\PROJECTS\\" + key.upper(), 18, 4, P["bg"], 160)
    for i in range(3):
        x = 168 + i * 11
        s.px(x, 3, 9, 9, P["surface"])
        if i == 0:
            s.px(x + 2, 8, 5, 1, P["dim"])
        elif i == 1:
            s.px(x + 2, 5, 5, 5, P["dim"])
            s.px(x + 3, 7, 3, 2, P["surface"])
        else:
            for d in range(5):
                s.px(x + 2 + d, 5 + d, 1, 1, P["dim"])
                s.px(x + 6 - d, 5 + d, 1, 1, P["dim"])
    write(s, kicker, 8, 20, colour, 146)
    write(s, title, 9, 33, mix(P["bg"], colour, .4), 153, pitch=2, size=3)
    write(s, title, 8, 32, P["txt"], 152, pitch=2, size=3)
    for i, t in enumerate(lines):
        write(s, t, 8, 53 + i * 10, P["dim"], 150)

    # the logo has twice the detail of the card, so it is drawn at half size
    logo = PROJECT_LOGOS[key]
    s.raw('<g transform="translate(151 22) scale(.5)">')
    for y, row in enumerate(logo["rows"]):
        for x, v in enumerate(row):
            if v != ".":
                s.px(x, y, 1, 1, logo["colours"][v])
    if extra:
        extra(s)
    s.raw("</g>")
    for i, b in enumerate(boxes):
        x = 8 + i * 48
        s.px(x, 78, 44, 22, P["bg"])
        b(P, s, x)
    notch(s, 0, 0, CARD, PROJECT_H)
    s.save(name, gap=4)


def stat(v, l):
    def draw(P, s, x):
        fit(l, x + (45 + text_w(l)) // 2, x, x + 45)
        s.text(v, x + (45 - text_w(v)) // 2, 80, P["a1"])
        s.text(l, x + (45 - text_w(l)) // 2, 90, P["txt"])
    return draw


def ticket(i, l):
    def draw(P, s, x):
        s.text(l, x + (45 - text_w(l)) // 2, 80, P["txt"])
        s.px(x + 19, 90, 8, 8, P["slot"])
        s.group(f'class="k k{i}"', lambda: s.icon("check", x + 19, 90, P["ok"]))
    return draw


def core_lights(s):
    """The six machines around the SmartCore light up one after another."""
    for i in range(6):
        x, y = round(50 + math.sin(i * math.pi / 3) * 36.5), round(47 - math.cos(i * math.pi / 3) * 36.5)
        s.group(f'class="n" style="animation-delay:{i * .4 - 2.4:.1f}s"', lambda: s.px(x - 1, y - 1, 3, 3, "#7CFF9A"))


CORE_CSS = "@keyframes n{0%{opacity:1}17%,100%{opacity:0}}.n{opacity:0;animation:n 2.4s steps(1) infinite}"
TICKET_CSS = "".join(
    f"@keyframes k{i}{{0%,{10 + i * 15}%{{opacity:0}}{11 + i * 15}%,96%{{opacity:1}}97%{{opacity:0}}}}"
    f".k{i}{{animation:k{i} 8s steps(1) infinite}}" for i in range(4))


def skill(P, name, icon, title, lines):
    s = card(P, 52, f"{title}: {', '.join(lines)}")
    slot(s, P, 8, 8, icon, P["a1"])
    write(s, title, 37, 8, P["a1"])
    for i, t in enumerate(lines):
        write(s, t, 37, 19 + i * 10, P["txt"])
    notch(s, 0, 0, CARD, 52)
    s.save(name, gap=4)


def cert(P, name, lines, locked=False):
    s = card(P, 42, " ".join(lines), ".c{animation:blink 1.4s steps(1) infinite}")
    slot(s, P, 8, 8, "lock" if locked else "trophy", P["dim"] if locked else P["a1"])
    for i, t in enumerate(lines):
        write(s, t, 37, 7 + i * 10, P["dim"] if locked or i == 2 else P["txt"], 187)
    if locked:
        s.group('class="c"', lambda: s.px(192, 8, 4, 4, P["a2"]))
    else:
        s.icon("check", 189, 6, P["ok"])
    notch(s, 0, 0, CARD, 42)
    s.save(name, gap=4)


def tool(P, name, label, logo):
    w = max(52, text_w(label) + 10)
    s = Svg(w, 42, 2, label)
    s.px(0, 0, w, 42, P["edge"])
    s.px(2, 2, w - 4, 38, P["surface"])
    for j, row in enumerate(LOGOS[logo]["rows"]):
        for i, v in enumerate(row):
            if v != ".":
                s.px((w - 20) // 2 + i, 5 + j, 1, 1, LOGOS[logo]["colours"][v])
    s.text(label, (w - text_w(label)) // 2, 29, P["txt"])
    notch(s, 0, 0, w, 42)
    s.save(name, gap=4)


def button(P, name, icon, label, primary=False):
    w = text_w(label) + 32
    s = Svg(w, 22, 2, label)
    s.px(0, 0, w, 22, P["shadow"] if primary else P["edge"])
    s.px(0, 0, w, 20, P["a1"] if primary else P["surface"])
    c = P["bg"] if primary else P["txt"]
    s.icon(icon, 9, 6, c)
    s.text(label, 22, 6, c)
    notch(s, 0, 0, w, 22)
    s.save(name)


def heading(P, name, icon, label):
    w = 34 + text_w(label, 3, 4) + 3
    s = Svg(w, 32, 1, label)
    s.icon(icon, 0, 3, P["headA"], 3)
    s.text(label, 34, 3, P["head"], 3, 4)
    s.save(name)


# Same tools, names and order as skills.tools on the portfolio site. Keys match logos.json.
TOOLS = [("claude", "Claude"), ("codex", "Codex"), ("gemini", "Gemini"), ("copilot", "Copilot"),
         ("antigravity", "Antigravity"), ("terraform", "Terraform"), ("m365admin", "M365 admin center"), ("entra", "Entra ID"),
         ("intune", "Intune"), ("exchange", "Exchange"), ("azure", "Azure"), ("aws", "AWS")]


def main():
    OUT.mkdir(exist_ok=True)
    for P, t in ((DAY, "light"), (NIGHT, "dark")):
        banner(P, f"banner-{t}.svg")
        project(P, f"project-smartcore-{t}.svg", "SmartCore, a seven-VM Windows Server 2025 lab, graded 98 out of 100",
                "smartcore", "#FF8A3D", "core", "John Bryce project, 2026", "SmartCore",
                ["7-VM Windows Server 2025", "lab, built in Hyper-V"],
                [stat("98/100", "grade"), stat("160", "AD users"), stat("26", "stages"), stat("9", "fixes")],
                core_lights, CORE_CSS)
        project(P, f"project-cedarlab-{t}.svg", "CedarLab, a personal Microsoft 365 and helpdesk lab for a fictional company",
                "cedarlab", "#FFCB2E", "pine", "Personal project, 2026", "CedarLab",
                ["M365 and helpdesk lab", "for a fictional company"],
                [stat("8", "tickets"), stat("15", "staff"), stat("3", "VMs"), stat("25s", "offboard")])
        project(P, f"project-servicedesk-{t}.svg", "Service Desk simulation, regular practice on realistic simulated tickets",
                "servicedesk", "#5CC4FF", "headset", "Ongoing practice", "Service Desk",
                ["Regular practice on", "simulated support tickets"],
                [ticket(i, l) for i, l in enumerate(("VPN", "Printer", "M365", "Access"))], css=TICKET_CSS)
        skill(P, f"skill-support-{t}.svg", "headset", "End-user support",
              ["Windows 10/11, printers, VPN", "PC hardware, remote support", "ping, tracert, nslookup"])
        skill(P, f"skill-identity-{t}.svg", "key", "Microsoft 365 & identity",
              ["Active Directory, Entra ID", "Exchange, Teams, SharePoint", "Intune, MFA, licensing"])
        skill(P, f"skill-network-{t}.svg", "network", "Networking",
              ["TCP/IP, DNS, DHCP", "VLANs, subnetting", "LAN, Wi-Fi, physical layer"])
        skill(P, f"skill-infra-{t}.svg", "server", "Infrastructure & cloud",
              ["Windows Server, Hyper-V", "PowerShell, Linux, Proxmox", "Azure, AWS, Terraform"])
        cert(P, f"cert-azure-{t}.svg", ["Microsoft Certified:", "Azure Fundamentals", "AZ-900, 2026"])
        cert(P, f"cert-google-{t}.svg", ["Google IT Support", "Professional Certificate", "Coursera"])
        cert(P, f"cert-johnbryce-{t}.svg", ["Multi Cloud Infrastructure", "& AI Operations Expert", "John Bryce, 532 hours"])
        cert(P, f"cert-ccna-{t}.svg", ["Cisco CCNA 200-301", "Studying for the exam", "Planned for Q1 2027"], locked=True)
        for logo, label in TOOLS:
            tool(P, f"tool-{logo}-{t}.svg", label, logo)
        heading(P, f"heading-tools-{t}.svg", "wrench", "Tools I use")
        button(P, f"button-portfolio-{t}.svg", "globe", "Portfolio", primary=True)
        button(P, f"button-linkedin-{t}.svg", "in", "LinkedIn")
        button(P, f"button-email-{t}.svg", "mail", "Email")
        heading(P, f"heading-projects-{t}.svg", "server", "Projects")
        heading(P, f"heading-skills-{t}.svg", "key", "Skills")
        heading(P, f"heading-certs-{t}.svg", "trophy", "Certifications")
    files = sorted(OUT.glob("*.svg"))
    print(f"{len(files)} files, {sum(f.stat().st_size for f in files) / 1024:.0f} KB in total, "
          f"largest {max(f.stat().st_size for f in files) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
