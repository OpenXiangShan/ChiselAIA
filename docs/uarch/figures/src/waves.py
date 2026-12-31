"""Render the timing diagrams (waveforms) of the uArch specification.

Source of each waveform: figures/chNN/wave-<name>.json (or -a.json and -b.json for a waveform drawn in two rows),
plain WaveJSON that opens in the WaveDrom editor. The .json files are written by sim/wave/gen.py of the analysis
workspace from the VCD of a short run of the RTL; no value in them is typed by hand.

This script draws the subset of WaveJSON used by those files (clock 'p', levels '0' '1', unknown 'x', data
'2'..'9' and '=', '.' and the gap '|', nodes and '~>' edges) as a flat SVG in printed points, in the house look
of the figures: Carlito, 7.5 pt text, navy border 12 pt outside the drawing. A lane named "cycle" is drawn as the
header lane of cycle numbers. Output: figures/chNN/wave-<name>.svg.

Usage: python3 figures/src/waves.py
"""
import json
import os
import subprocess
import tempfile
from xml.sax.saxutils import escape

from PIL import ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.dirname(HERE)
FONT = "Carlito"
TTF = os.path.join(FIG, "..", "fonts", "Carlito-Regular.ttf")
FS = 7.5                     # printed size of every text, pt
LANE = 16.0                  # lane pitch
SWING = 9.0                  # height of a level change
SLOPE = 1.6                  # horizontal length of a transition
GAPF = 0.5                   # width of a gap slot, as a fraction of a cycle
ROWGAP = 14.0                # space between the rows of a two-row waveform
BORDER_GAP = 12.0            # gap between the drawing and the border, printed points
BORDER_COLOUR = "#002060"
PAGE_W = {"portrait": 523.0, "landscape": 770.0}
CW_MAX = 34.0                # widest cycle (an 8-digit hex value fits one cycle)
COLOURS = {"2": "#ffffff", "=": "#ffffff", "3": "#ffffb4", "4": "#ffe0b9", "5": "#b9e0ff", "6": "#ccfdfe",
           "7": "#cdfdc5", "8": "#f0c1fb", "9": "#f6b8b4"}
GRID = "#d0d0d0"
# short forms of link-message names that do not fit in a one-cycle box (the chapter text gives the long form)
ABBREV = {"INV_ACK": "IACK", "FENCE_ACK": "FACK", "waitAckSet": "AckSet", "waitAckClr": "AckClr", "waiting_ack": "wait"}

# (output, sources, page) -- placement as in the chapters
WAVES = [
    # ("chNN/wave-<name>", ["chNN/wave-<name>.json"], "portrait"),
    ("ch05/wave-imsic-write-backpressure", ["ch05/wave-imsic-write-backpressure-a.json",
                                            "ch05/wave-imsic-write-backpressure-b.json"], "portrait"),   # W5-1
    ("ch05/wave-axi4tolite-write", ["ch05/wave-axi4tolite-write.json"], "portrait"),                     # W5-2
    ("ch06/wave-msi-link-handshake", ["ch06/wave-msi-link-handshake.json"], "portrait"),                 # W6-1
    ("ch06/wave-msi-link-two-msis", ["ch06/wave-msi-link-two-msis.json"], "portrait"),                   # W6-2
    ("ch07/wave-msi-to-pending", ["ch07/wave-msi-to-pending.json"], "portrait"),                         # W7-1
    ("ch07/wave-claim", ["ch07/wave-claim.json"], "portrait"),                                           # W7-2
    ("ch08/wave-indirect-csr-access", ["ch08/wave-indirect-csr-access.json"], "portrait"),               # W8-1
    ("ch10/wave-aplic-register-access", ["ch10/wave-aplic-register-access.json"], "portrait"),           # W10-1
    ("ch11/wave-wired-edge-to-pending", ["ch11/wave-wired-edge-to-pending.json"], "portrait"),           # W11-1
    ("ch12/wave-wired-interrupt-to-msi", ["ch12/wave-wired-interrupt-to-msi.json"], "portrait"),         # W12-1
    ("ch12/wave-genmsi", ["ch12/wave-genmsi.json"], "portrait"),                                         # W12-2
    ("ch12/wave-msi-crossbar", ["ch12/wave-msi-crossbar.json"], "portrait"),                             # W12-3
]

_font = ImageFont.truetype(TTF, 100)


def tw(s, size=FS):
    return _font.getlength(str(s)) * size / 100.0


def f(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


class Svg:
    def __init__(self):
        self.items = []

    def line(self, pts, colour="#000000", sw=0.6, dash=None):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        p = " ".join(f"{f(x)},{f(y)}" for x, y in pts)
        self.items.append(f'<polyline points="{p}" fill="none" stroke="{colour}" stroke-width="{sw}" '
                          f'stroke-linejoin="round"{d}/>')

    def poly(self, pts, fill, stroke="none", sw=0.6):
        p = " ".join(f"{f(x)},{f(y)}" for x, y in pts)
        self.items.append(f'<polygon points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def rect(self, x, y, w, h, fill="#ffffff", stroke="none", sw=0.6):
        self.items.append(f'<rect x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" fill="{fill}" '
                          f'stroke="{stroke}" stroke-width="{sw}"/>')

    def path(self, d, fill="none", stroke="#000000", sw=0.6):
        self.items.append(f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    def text(self, x, y, s, anchor="start", size=FS, colour="#000000"):
        self.items.append(f'<text x="{f(x)}" y="{f(y)}" font-family="{FONT}" font-size="{size}" fill="{colour}" '
                          f'text-anchor="{anchor}">{escape(str(s))}</text>')


def slots_of(doc):
    """Slot kinds from the clock lane: 'c' a cycle, 'g' a gap."""
    return ["g" if ch == "|" else "c" for ch in doc["signal"][0]["wave"]]


def xpos(kinds, x0, cw):
    xs = [x0]
    for k in kinds:
        xs.append(xs[-1] + (cw * GAPF if k == "g" else cw))
    return xs


def segments(wave, data):
    """Expand a wave string to one (kind, value, label) per slot; '.' and '|' extend the previous symbol."""
    out = []
    it = iter(data or [])
    cur = None
    for ch in wave:
        if ch in ".|":
            out.append(cur)
            continue
        if ch in "23456789=":
            cur = ("d", ch, next(it), len(out))       # the start slot identifies a data box
        elif ch == "p":
            cur = ("p", None, None, len(out))
        else:
            cur = (ch, None, None, len(out))
        out.append(cur)
    return out


def hatch(svg, x0, x1, yt, yb, step=3.0):
    """Unknown value: diagonal hatching between the two levels (computed line segments, no clip path)."""
    if x1 - x0 <= 0:
        return
    h = yb - yt
    c = x0 - h
    while c < x1:
        # line from (c, yb) to (c + h, yt), clipped to [x0, x1]
        ax, ay, bx, by = c, yb, c + h, yt
        if ax < x0:
            ay -= (x0 - ax); ax = x0
        if bx > x1:
            by += (bx - x1); bx = x1
        if bx > ax:
            svg.line([(ax, ay), (bx, by)], colour="#000000", sw=0.35)
        c += step


def markers_of(doc, kinds, xs, y):
    """(x, y top, y bottom) of the dashed markers that the edges of doc draw (see draw_edges), y the top of its row."""
    pos = {}
    for j, sig in enumerate(doc["signal"]):
        for i, ch in enumerate(sig.get("node", "")):
            if ch != "." and i < len(kinds):
                pos[ch] = (xs[i], y + j * LANE + LANE / 2)
    out = []
    for e in doc.get("edge", []):
        spec = e.partition(" ")[0]
        a, b = spec[0], spec[-1]
        if a in pos and b in pos and abs(pos[b][1] - pos[a][1]) > 0.1:
            out.append((pos[a][0], min(pos[a][1], pos[b][1]), max(pos[a][1], pos[b][1])))
    return out


def draw_lane(svg, sig, kinds, xs, y, cw, markers=()):
    """One lane; y is the top of the lane. markers: dashed edge markers (x, y0, y1) that cross the lanes; a value
    label that one of them would run through is moved beside it, in the same box (else the marker is broken
    around the label by draw_edges)."""
    hi, lo = y + (LANE - SWING) / 2, y + (LANE + SWING) / 2
    mid = (hi + lo) / 2
    n = len(kinds)
    segs = segments(sig["wave"], sig.get("data"))
    nodes = {}
    for i, ch in enumerate(sig.get("node", "")):
        if ch != "." and i < n:
            nodes[ch] = (xs[i], mid)
    name = sig["name"]
    if name == "cycle":
        for i, k in enumerate(kinds):
            if k == "c":
                svg.text((xs[i] + xs[i + 1]) / 2, mid + FS * 0.35, segs[i][2], anchor="middle")
        return nodes
    if segs[0][0] == "p":
        for i, k in enumerate(kinds):
            a, b = xs[i], xs[i + 1]
            if k == "g":
                svg.line([(a, lo), (b, lo)])
                continue
            m = (a + b) / 2
            svg.line([(a, lo), (a, hi), (m, hi), (m, lo), (b, lo)])
        return nodes
    # group runs of the same segment
    runs = []
    for i, s in enumerate(segs):
        if runs and runs[-1][0] is s:
            runs[-1][2] = i + 1
        else:
            runs.append([s, i, i + 1])
    labels = []
    bus = lambda r: r is not None and r[0][0] not in "01"
    lvl_of = lambda r: hi if r[0][0] == "1" else lo
    for k, r in enumerate(runs):
        s, i0, i1 = r
        a, b = xs[i0], xs[i1]
        prev = runs[k - 1] if k else None
        nxt = runs[k + 1] if k + 1 < len(runs) else None
        if s[0] in "01":
            lvl = lvl_of(r)
            if prev is None:
                svg.line([(a, lvl), (b, lvl)])
            elif bus(prev):                          # a bus value closes into a level
                svg.line([(a, hi), (a + SLOPE, lvl), (b, lvl)])
                svg.line([(a, lo), (a + SLOPE, lvl)])
            else:
                svg.line([(a, lvl_of(prev)), (a + SLOPE, lvl), (b, lvl)])
            continue
        # bus-like run: unknown (hatched) or a data value (box), with slanted ends
        if prev is None:
            top, bot = [(a, hi)], [(a, lo)]
        elif bus(prev):
            top, bot = [(a + SLOPE / 2, mid), (a + SLOPE, hi)], [(a + SLOPE / 2, mid), (a + SLOPE, lo)]
        else:
            pl = lvl_of(prev)
            top, bot = [(a, pl), (a + SLOPE, hi)], [(a, pl), (a + SLOPE, lo)]
        if nxt is not None and bus(nxt):
            top += [(b, hi), (b + SLOPE / 2, mid)]
            bot += [(b, lo), (b + SLOPE / 2, mid)]
        else:
            top.append((b, hi))
            bot.append((b, lo))
        x0 = a + (SLOPE if prev is not None else 0)
        if s[0] == "d":
            svg.poly(top + list(reversed(bot)), fill=COLOURS.get(s[1], "#ffffff"))
        else:
            hatch(svg, x0, b, hi, lo)
        svg.line(top)
        svg.line(bot)
        if s[0] == "d":
            lab = s[2]
            # centre the label in the widest part of the box that no gap cuts
            parts, st = [], x0
            for g in range(i0, i1):
                if kinds[g] == "g":
                    parts.append((st, xs[g]))
                    st = xs[g + 1]
            parts.append((st, b))
            pa, pb = max(parts, key=lambda q: q[1] - q[0])
            cx = (pa + pb) / 2
            w = tw(lab)
            if w > b - x0 - 1.0 and tw(ABBREV.get(lab, lab)) <= b - x0 - 3.0:
                lab, w = ABBREV[lab], tw(ABBREV[lab])    # short form, explained in the chapter text
            for mx, my0, my1 in markers:                 # a dashed marker through the label: beside it
                if my0 < mid < my1 and abs(mx - cx) < w / 2 + 2.0 and pa < mx < pb:
                    side = max(((pa, mx), (mx, pb)), key=lambda q: q[1] - q[0])
                    if side[1] - side[0] >= w + 6.0:
                        cx = (side[0] + side[1]) / 2
                    else:
                        svg.blocks.append((cx - w / 2 - 1.0, mid - FS * 0.5, cx + w / 2 + 1.0, mid + FS * 0.5))
            labels.append((cx, lab, w > b - x0 - 1.0))
    for cx, lab, wide in labels:                     # last, so that no hatching of a neighbour covers them
        if wide:                                     # wider than its box: keep it readable over the neighbours
            w = tw(lab)
            svg.rect(cx - w / 2 - 0.8, mid - FS * 0.45, w + 1.6, FS * 0.9, fill="#ffffff")
        svg.text(cx, mid + FS * 0.35, lab, anchor="middle")
    # gap marks
    for i, k in enumerate(kinds):
        if k == "g":
            m = (xs[i] + xs[i + 1]) / 2
            d = 1.6
            svg.poly([(m - d - 1.5, lo + 2.5), (m - d + 1.5, hi - 2.5), (m + d + 1.5, hi - 2.5),
                      (m + d - 1.5, lo + 2.5)], fill="#ffffff")
            svg.line([(m - d - 1.5, lo + 2.5), (m - d + 1.5, hi - 2.5)], sw=0.5)
            svg.line([(m + d - 1.5, lo + 2.5), (m + d + 1.5, hi - 2.5)], sw=0.5)
    return nodes


def draw_edges(svg, doc, nodes, kinds, xs):
    """An edge 'a~>b label' is drawn as a measure: a dashed marker down from node a to the lane of node b, and an
    arrow along that lane from a to b, with the label on it."""
    for e in doc.get("edge", []):
        spec, _, label = e.partition(" ")
        a, b = spec[0], spec[-1]
        if a not in nodes or b not in nodes:
            raise SystemExit(f"edge {e}: node missing")
        (x0, y0), (x1, y1) = nodes[a], nodes[b]
        col = "#0041c4"
        if abs(y1 - y0) > 0.1:
            # broken around a value label that could not be moved off the marker (draw_lane)
            cuts = sorted((b0, b1) for bx0, b0, bx1, b1 in getattr(svg, "blocks", []) if bx0 < x0 < bx1
                          and min(y0, y1) < b0 and b1 < max(y0, y1))
            ya = min(y0, y1)
            for b0, b1 in cuts + [(max(y0, y1), None)]:
                svg.line([(x0, ya), (x0, b0)], colour=col, sw=0.5, dash="1.5,1.5")
                ya = b1
        ah = 5.5                     # arrowhead length, printed pt (rule 6.10: visible direction), 4.4 pt across
        svg.line([(x0, y1), (x1 - ah * 0.5, y1)], colour=col, sw=0.6)
        svg.poly([(x1, y1), (x1 - ah, y1 - ah * 0.4), (x1 - ah, y1 + ah * 0.4)], fill=col)
        if label:
            # in the widest stretch between a and b that no gap cuts
            parts, st = [], x0
            for g, k in enumerate(kinds):
                if k == "g" and x0 < xs[g] < x1:
                    parts.append((st, xs[g]))
                    st = xs[g + 1]
            parts.append((st, x1))
            pa, pb = max(parts, key=lambda q: q[1] - q[0])
            mx = (pa + pb) / 2
            w = tw(label)
            svg.rect(mx - w / 2 - 1.5, y1 - FS * 0.5, w + 3.0, FS * 1.0, fill="#ffffff")
            svg.text(mx, y1 + FS * 0.35, label, anchor="middle", colour=col)


def render(out, sources, page):
    docs = [json.load(open(os.path.join(FIG, s))) for s in sources]
    names = [s["name"] for d in docs for s in d["signal"]]
    ncol = max(tw(n) for n in names) + 8
    # cycle width: the widest row fills the page, at most CW_MAX
    units = max(sum(GAPF if k == "g" else 1 for k in slots_of(d)) for d in docs)
    avail = PAGE_W[page] - 2 * BORDER_GAP - 2 - ncol - 2
    cw = min(CW_MAX, avail / units)
    svg = Svg()
    y = 0.0
    for d in docs:
        kinds = slots_of(d)
        xs = xpos(kinds, ncol, cw)
        nl = len(d["signal"])
        # light grid at every clock edge, below the header lane
        top = y + LANE
        for i, k in enumerate(kinds):
            if k == "c":
                svg.line([(xs[i], top), (xs[i], y + nl * LANE)], colour=GRID, sw=0.4)
        svg.line([(xs[-1], top), (xs[-1], y + nl * LANE)], colour=GRID, sw=0.4)
        nodes = {}
        marks = markers_of(d, kinds, xs, y)
        svg.blocks = []
        for j, sig in enumerate(d["signal"]):
            ly = y + j * LANE
            svg.text(0, ly + LANE / 2 + FS * 0.35, sig["name"])
            nodes.update(draw_lane(svg, sig, kinds, xs, ly, cw, marks))
        draw_edges(svg, d, nodes, kinds, xs)
        y += nl * LANE + ROWGAP
    body = "\n".join(svg.items)
    w, h = ncol + cw * units + 2, y - ROWGAP
    raw = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{f(w)}" height="{f(h)}" viewBox="0 0 {f(w)} {f(h)}">\n'
           f'{body}\n</svg>\n')
    # measure the drawing in a browser (text included), then add the border and fit the canvas to it
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as t:
        t.write(raw)
    py = os.path.expanduser("~/.local/opt/pwc-doc-toolchain/env/bin/python")
    bb = subprocess.run([py, os.path.join(HERE, "svgbbox.py"), t.name], capture_output=True, text=True,
                        check=True).stdout.split()
    os.unlink(t.name)
    bx, by, bw, bh = (float(v) for v in bb)
    g = BORDER_GAP
    fx, fy, fw, fh = bx - g, by - g, bw + 2 * g, bh + 2 * g
    vx, vy, vw, vh = fx - 1, fy - 1, fw + 2, fh + 2
    path = os.path.join(FIG, out + ".svg")
    with open(path, "w") as o:
        o.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="{f(vw)}" height="{f(vh)}" '
                f'viewBox="{f(vx)} {f(vy)} {f(vw)} {f(vh)}">\n'
                f'<rect data-bg="1" x="{f(vx)}" y="{f(vy)}" width="{f(vw)}" height="{f(vh)}" fill="#ffffff"/>\n'
                f'{body}\n'
                f'<rect x="{f(fx)}" y="{f(fy)}" width="{f(fw)}" height="{f(fh)}" fill="none" '
                f'stroke="{BORDER_COLOUR}" stroke-width="1"/>\n</svg>\n')
    pct = 100.0 * vw / PAGE_W[page]
    print(f"wrote {path}: {vw:.0f} x {vh:.0f} pt, cycle {cw:.1f} pt, pdfwidth={pct:.0f}% ({page})")


if __name__ == "__main__":
    for out, sources, page in WAVES:
        render(out, sources, page)
