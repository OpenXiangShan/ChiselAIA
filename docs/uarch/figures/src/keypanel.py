"""Key panel: the meaning of a figure's numbered red call-outs, drawn inside the figure frame.

One helper for every structural figure whose call-outs used to be explained by a numbered list under the
figure. It adds, from the same call, the SVG used by the document and editable cells of the .drawio source.

  * KeyMixin ............ mixed into a figure's Diagram class (class D(KeyMixin, DiagramV2)). It knows the
                          real printed scale of the figure (set by build()) and
                            - keeps every text of the figure at MIN_PT printed points or more, and
                            - draws the key panel: key_panel(entries, side="bottom" | "right", ...).
  * build(fn, path, ...)  draws a figure, reads the size of the saved SVG, computes the scale at which the
                          document prints it (pdfwidth=100 %, page height limit) and draws it again at that
                          scale until the scale no longer changes. The panel text is therefore sized in
                          printed points, whatever the canvas size.

The panel is a nested region (white box, black 1.25 px outline) with the house label chip "Key". It sits
under the drawing (side="bottom", entries in 1 to 3 columns, numbered down each column) or to its right
(side="right", one column, for figures limited by the page height; the narrowest column whose entries,
packed from the top, fit the height of the drawing). Each entry is the red call-out number,
in the style of the call-outs on the wires, then the short name in bold and a one-line or two-line
description, wrapped by measuring the text with the Carlito font (the font of the document).
"""
import os
import re
import subprocess
import tempfile
from xml.sax.saxutils import escape

from PIL import ImageFont

import svgdiag
from wirealign import AlignMixin   # aligned labels of parallel wires: with d.align(): ...
from svgdiag import Diagram, CALLOUT, FONT, LINE, CHIP_SIZE

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "fonts"))
PY = os.path.expanduser("~/.local/opt/pwc-doc-toolchain/env/bin/python")

MIN_PT = 7.0          # smallest printed text size anywhere in a figure built with build()
TEXT_PT = 8.0         # printed size of the panel text (name and description)
GAP_PT = 10.0         # printed gap between the drawing and the panel border
PAD_PT = 6.0          # printed inner padding of the panel
# Printed area of a figure (A4, 18 mm margins): text width, and the height under the caption.
PAGE = {False: (523.0, 700.0), True: (770.0, 448.0)}

NBSP = "\u00a0"         # keeps two words on one line of the panel; printed as a plain space
_state = {"scale": None, "active": False}   # real printed scale of the figure being drawn by build()
_fonts = {}


def _font(bold):
    if bold not in _fonts:
        _fonts[bold] = ImageFont.truetype(os.path.join(FONT_DIR, "Carlito-Bold.ttf" if bold else
                                                       "Carlito-Regular.ttf"), 1000)
    return _fonts[bold]


def text_width(s, size, bold=False):
    """Width of s set in Carlito at font size `size` (same units as the result). Measured without kerning: the
    PDF renderer sets the text unkerned, so a kerned width (e.g. "To") is too short and eats the space after a
    bold name in the key."""
    return _font(bold).getlength(s, features=["-kern"]) * size / 1000.0


def wrap(name, desc, width, size):
    """Greedy wrap of the bold name (with a colon) followed by the normal description into lines of at most `width`.
    Only plain spaces break a line: write a no-break space (\u00a0) to keep words together.
    Returns a list of lines; each line is a list of (text, bold) runs."""
    # the colon carries an extra (no-break) space: one Carlito space after a bold colon reads as no gap in print
    words = [(w, True) for w in (name + ":" + NBSP).split(" ") if w] + [(w, False) for w in desc.split(" ") if w]
    lines, cur, curw = [], [], 0.0
    for w, b in words:
        add = text_width(w, size, b) + (text_width(" ", size, b) if cur else 0.0)
        if cur and curw + add > width:
            lines.append(cur)
            cur, curw = [], 0.0
            add = text_width(w, size, b)
        cur.append((w, b))
        curw += add
    if cur:
        lines.append(cur)
    out = []
    for ln in lines:                              # join words of the same weight into runs
        runs = []
        for i, (w, b) in enumerate(ln):
            if runs and runs[-1][1] == b:
                runs[-1] = (runs[-1][0] + " " + w, b)
            else:
                runs.append(((" " if i else "") + w, b))
        out.append(runs)
    return out


def svg_bbox(svg_text):
    """Bounding box (x, y, w, h) of everything drawn in an SVG text, measured in a browser (svgbbox.py)."""
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as t:
        t.write(svg_text)
    try:
        out = subprocess.run([PY, os.path.join(HERE, "svgbbox.py"), t.name], capture_output=True, text=True,
                             check=True).stdout.split()
    finally:
        os.unlink(t.name)
    return tuple(float(v) for v in out)


# ---------------------------------------------------------------------------------------------- arrowheads
# Rule 6.10 [USER 2026-12-21]: "in some figures the arrows are too small, and sometimes hard to notice the
# direction". The kit draws every arrowhead 6 x 5.2 canvas units, so a figure printed at scale 0.4 got 2.4 pt
# heads. ArrowMixin sizes the heads in PRINTED points (like the text): ARROW_LEN_PT long, 2 x ARROW_HW_PT wide,
# never smaller than the kit size, wider for buses; the wire stops inside the head so that a thick line does not
# blunt its tip. The .drawio heads (endSize / startSize) get the same length.
ARROW_LEN_PT = 5.5     # printed length of an arrowhead
ARROW_HW_PT = 2.1      # printed half-width of an arrowhead (4.2 pt across)
ARROW_LEN_MIN, ARROW_HW_MIN = 7.0, 2.8   # canvas minimum (figures printed at scale 1)


class ArrowMixin:
    """Visible arrowheads (rule 6.10). Mix in first: class D(ArrowMixin, DiagramV2); KeyMixin includes it.
    PRINT_SCALE: the real printed scale of a figure not built by build() (e.g. pdfwidth=80 % of a narrow
    figure); default: build()'s scale, else the kit page estimate."""

    PRINT_SCALE = None

    def _arrow_scale(self):
        s = getattr(self, "real_scale", None) if getattr(self, "keyed", False) else None
        return s or self.PRINT_SCALE or _state["scale"] or Diagram.print_scale(self.w, self.h)

    def _ahl(self):
        """Canvas length of an arrowhead (wirealign keeps labels and width marks clear of it)."""
        return max(ARROW_LEN_MIN, ARROW_LEN_PT / self._arrow_scale())

    def _ahw(self, sw=0.8):
        return max(ARROW_HW_MIN, ARROW_HW_PT / self._arrow_scale(), 1.9 * sw)

    def line(self, pts, arrow="end", color=LINE, sw=0.8, dash=None, jump=True):
        self.__dict__["_arrow_sw"] = sw
        return super().line(pts, arrow, color, sw, dash, jump)

    def hop_line(self, pts, hops=(), r=4, sw=0.8, arrow=None, dash=None):
        self.__dict__["_arrow_sw"] = sw
        return super().hop_line(pts, hops, r, sw, arrow, dash)

    def _head(self, a, b, color):
        import math
        (x0, y0), (x1, y1) = a, b
        ang = math.atan2(y1 - y0, x1 - x0)
        L, W = self._ahl(), self._ahw(self.__dict__.get("_arrow_sw", 0.8))
        c, s_ = math.cos(ang), math.sin(ang)
        p1 = (x1 - L * c + W * s_, y1 - L * s_ - W * c)
        p2 = (x1 - L * c - W * s_, y1 - L * s_ + W * c)
        # the wire stops half-way into the head (a thick line would blunt the tip); the path is the last one drawn
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg > 0.6 * L:
            bx, by = x1 - 0.5 * L * c, y1 - 0.5 * L * s_
            tip = f"{x1:.1f},{y1:.1f}"
            for i in range(len(self.items) - 1, max(-1, len(self.items) - 4), -1):
                it = self.items[i]
                if not it.startswith("<path"):
                    continue
                m = re.search(r'd="([^"]*)"', it)
                dd = m.group(1)
                if dd.endswith("L" + tip):
                    dd = dd[:-len(tip)] + f"{bx:.1f},{by:.1f}"
                elif dd.startswith("M" + tip + " "):
                    dd = f"M{bx:.1f},{by:.1f}" + dd[len(tip) + 1:]
                else:
                    continue
                self.items[i] = it[:m.start(1)] + dd + it[m.end(1):]
                break
        self.items.append(
            f'<polygon points="{x1:.1f},{y1:.1f} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="{color}"/>')

    def _curve(self, P):
        """Kit curve (quadratic or cubic, head at the end) with a head of the printed size."""
        import math
        ex, ey = P[-1]
        px, py = P[-2]
        Lc = math.hypot(ex - px, ey - py) or 1
        ux, uy = (ex - px) / Lc, (ey - py) / Lc
        ah, aw = self._ahl(), self._ahw(1.0)
        bx, by = ex - ux * ah, ey - uy * ah
        if len(P) == 3:
            d = f"M{P[0][0]:.1f},{P[0][1]:.1f} Q{P[1][0]:.1f},{P[1][1]:.1f} {bx:.1f},{by:.1f}"
        else:
            d = (f"M{P[0][0]:.1f},{P[0][1]:.1f} C{P[1][0]:.1f},{P[1][1]:.1f} {P[2][0]:.1f},{P[2][1]:.1f} "
                 f"{bx:.1f},{by:.1f}")
        self.items.append(f'<path d="{d}" fill="none" stroke="{LINE}" stroke-width="1"/>')
        self.items.append(f'<polygon points="{ex:.1f},{ey:.1f} {bx - uy * aw:.1f},{by + ux * aw:.1f} '
                          f'{bx + uy * aw:.1f},{by - ux * aw:.1f}" fill="{LINE}"/>')
        st = ("edgeStyle=none;curved=1;html=1;rounded=0;endArrow=classic;endFill=1;"
              f"endSize={ah:.0f};strokeColor={LINE};strokeWidth=1;")
        self.cells.append(("e", [(round(x, 1), round(y, 1)) for x, y in P], st + f"fontFamily={svgdiag.DRAWIO_FONT};",
                           [], 7.5))

    def _edge(self, pts, arrow, color, sw, dash, *a, **k):
        n = len(self.cells)
        r = super()._edge(pts, arrow, color, sw, dash, *a, **k)
        L = f"{self._ahl():.0f}"
        for i in range(n, len(self.cells)):
            c = self.cells[i]
            if c[0] == "e":
                st = c[2].replace("endSize=5;", f"endSize={L};").replace("startSize=5;", f"startSize={L};")
                self.cells[i] = (c[0], c[1], st) + tuple(c[3:])
        return r


class KeyMixin(ArrowMixin, AlignMixin):
    """Mix into a Diagram subclass: class D(KeyMixin, DiagramV2)."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.real_scale = _state["scale"] or Diagram.print_scale(self.w, self.h)
        self.keyed = _state["active"]             # only figures drawn by build() are changed

    def text_k(self, size):
        """Factor by which a text of kit size `size` is enlarged to print at MIN_PT (1 if it already does);
        figure scripts multiply their label-length estimates by it."""
        if not self.keyed:
            return 1.0
        return max(1.0, MIN_PT / (size * Diagram.FS * self.real_scale))

    # every text of a figure drawn by build() prints at MIN_PT or more
    def _t(self, x, y, s, size=9, *a, **k):
        if self.keyed:
            size = max(size, MIN_PT * 1.006 / (Diagram.FS * self.real_scale))   # margin: build() stops within 0.2 %
        return super()._t(x, y, s, size, *a, **k)

    def mux(self, x, y, w, h, name="", out="right", size=7.5, *a, **k):
        """Kit mux whose rotated name (written without _t) also prints at MIN_PT or more."""
        if self.keyed:
            size = max(size, MIN_PT * 1.006 / (Diagram.FS * self.real_scale))
        return super().mux(x, y, w, h, name, out, size, *a, **k)

    def wire(self, pts, name=None, width=None, num=None, *a, **k):
        """Kit wire whose label (call-out number, name and the patch behind them) is laid out for the real
        printed size of its text: the kit places the number and the name with its own scale estimate, and a
        name enlarged afterwards to MIN_PT would run into its call-out number."""
        fs0 = Diagram.FS
        if self.keyed:
            Diagram.FS = max(fs0, Diagram.PRINT_WIRE / (svgdiag.WIRE_LABEL * self.real_scale))
        try:
            return super().wire(pts, name, width, num, *a, **k)
        finally:
            Diagram.FS = fs0

    def key_panel(self, entries, side="bottom", cols=2, width_pt=150.0, pt=TEXT_PT, num_size=8,
                  max_lines=2, gap_pt=GAP_PT, chip_at="left", min_width_pt=110.0, balance="count"):
        """Draw the key. entries: list of (number, name, description). side="bottom": a band under the
        drawing spanning its width, entries in `cols` columns (numbered down each column); side="right":
        one column to the right of the drawing, at most width_pt printed points wide. On the right the
        panel takes the smallest width (not under min_width_pt) at which its entries fit the height of
        the drawing; it then spans that height. Entries are always packed from the top with the uniform
        spacing of the bottom bands (no spreading). balance="count": the same number of entries in each
        column (the first columns take one more); balance="lines": the split with the least tallest column.
        num_size is the font size of the call-outs on the wires (8 for wire() call-outs, 9 for callout())."""
        self.align_flush()                             # wires of open alignment groups are drawn first
        s, F = self.real_scale, Diagram.FS
        bx, by, bw, bh = svg_bbox(self.svg())
        cs = pt / s                                    # canvas font size of the panel text
        fw = max(F, Diagram.PRINT_WIRE / (svgdiag.WIRE_LABEL * s)) if self.keyed else F
        ns = num_size * fw                             # canvas font size of the numbers (as on the wires)
        lh = cs * 1.22
        pad, gap = PAD_PT / s, gap_pt / s
        chip_h = CHIP_SIZE * F * 1.55
        numw = max(text_width(str(n), ns, True) for n, _, _ in entries) + 0.55 * cs
        egap = 0.45 * cs                               # extra space between two entries
        cgap = 1.6 * cs
        top = chip_h + pad
        W0 = bw                                        # width of a bottom band

        def layout(W, ncols):
            colw = (W - 2 * pad - (ncols - 1) * cgap) / ncols
            tw = colw - numw
            laid = [(n, nm, ds, wrap(nm, ds, tw, cs)) for n, nm, ds in entries]
            q, r = divmod(len(laid), ncols)            # entries per column, as even as possible
            cuts = [0]
            for i in range(ncols):
                cuts.append(cuts[-1] + q + (1 if i < r else 0))
            if cuts_fixed and ncols == cols:
                cuts = list(cuts_fixed)
            columns = [laid[cuts[i]:cuts[i + 1]] for i in range(ncols)]
            body = max(sum(len(e[3]) * lh for e in c) + egap * (len(c) - 1) for c in columns)
            return colw, tw, laid, columns, top + body + pad

        if balance == "lines" and side != "right":     # contiguous columns with the least tallest column
            colw0 = (W0 - 2 * pad - (cols - 1) * cgap) / cols
            hs = [len(wrap(nm, ds, colw0 - numw, cs)) * lh + egap for _, nm, ds in entries]
            best = None
            import itertools
            for cut in itertools.combinations(range(1, len(entries)), cols - 1):
                b_ = (0,) + cut + (len(entries),)
                c_ = [sum(hs[b_[i]:b_[i + 1]]) for i in range(cols)]
                key = (round(max(c_), 3), round(sum(v * v for v in c_), 3))   # tallest column, then evenness
                if best is None or key < best[0]:
                    best = (key, b_)
            cuts_fixed = best[1]
        else:
            cuts_fixed = None
        if side == "right":
            cols = 1
            X, Y = bx + bw + gap, by
            lo, hi = min_width_pt / s, width_pt / s
            if layout(lo, 1)[4] <= bh:
                W = lo
            elif layout(hi, 1)[4] > bh:
                W = hi
            else:                                       # smallest width whose entries fit the drawing height
                for _ in range(30):
                    mid = (lo + hi) / 2
                    if layout(mid, 1)[4] <= bh:
                        hi = mid
                    else:
                        lo = mid
                W = hi
        else:
            X, Y, W = bx, by + bh + gap, bw
        colw, tw, laid, columns, H = layout(W, cols)
        for n, nm, ds, ls in laid:
            if len(ls) > max_lines:
                print(f"  KEY: entry {n} takes {len(ls)} lines (max {max_lines})")
        if side == "right":
            print(f"  KEY: right panel {W * s:.0f} pt wide, entries {H * s:.0f} pt of drawing height {bh * s:.0f} pt")
            H = max(H, bh)                             # span the drawing height; entries stay packed at the top
        self.region(X, Y, W, H, "Key", at=chip_at)
        for c, col in enumerate(columns):
            x0 = X + pad + c * (colw + cgap)
            y = Y + top
            for n, nm, ds, ls in col:
                base = y + cs * 0.9                    # first baseline
                # draw.io: the number and the text as two editable cells
                self._cell(x0, y - 0.1 * cs, numw, lh, f"<b>{n}</b>",
                           f"text;html=1;strokeColor=none;fillColor=none;align=left;verticalAlign=top;"
                           f"fontSize={ns:.1f};fontColor={CALLOUT};spacing=0;", scaled=True)
                self._cell(x0 + numw, y - 0.1 * cs, tw, len(ls) * lh,
                           f"<b>{escape(nm)}:</b> {escape(ds.replace(NBSP, ' '))}",
                           f"text;html=1;whiteSpace=wrap;strokeColor=none;fillColor=none;align=left;"
                           f"verticalAlign=top;fontSize={cs:.1f};fontColor=#000000;spacing=0;", scaled=True)
                self.items.append(f'<text x="{x0:.1f}" y="{base + (cs - ns) * 0.0:.1f}" font-family="{FONT}" '
                                  f'font-size="{ns:.2f}" font-weight="bold" fill="{CALLOUT}">{n}</text>')
                for i, runs in enumerate(ls):
                    xx = x0 + numw
                    yy = base + i * lh
                    for txt, b in runs:
                        lead = len(txt) - len(txt.lstrip(" "))
                        if lead:
                            xx += text_width(" ", cs, b)
                            txt = txt.lstrip(" ")
                        self.items.append(f'<text x="{xx:.2f}" y="{yy:.1f}" font-family="{FONT}" '
                                          f'font-size="{cs:.2f}" font-weight="{"bold" if b else "normal"}" '
                                          f'fill="#000">{escape(txt.replace(NBSP, " "))}</text>')
                        xx += text_width(txt, cs, b)
                y += len(ls) * lh + egap
        self.w = max(self.w, X + W + 1)
        self.h = max(self.h, Y + H + 1)
        return svgdiag.Box(X, Y, W, H)


def _viewbox(path):
    with open(path) as f:
        m = re.search(r'viewBox="([-0-9.]+) ([-0-9.]+) ([0-9.]+) ([0-9.]+)"', f.read(400))
    return float(m.group(3)), float(m.group(4))


def build(fn, path, *a, landscape=False, **k):
    """Draw fn(path, *a, **k) until the printed scale of the saved SVG is stable; returns that scale."""
    pw, ph = PAGE[landscape]
    s = None
    for _ in range(5):
        _state.update(scale=s, active=True)
        try:
            fn(path, *a, **k)
        finally:
            _state.update(scale=None, active=False)
        vw, vh = _viewbox(path)
        sn = min(pw / vw, ph / vh, 1.0)
        if s is not None and abs(sn - s) / s < 0.002:
            break
        s = sn
    print(f"  {os.path.basename(path)}: printed scale {s:.4f} ({vw * s:.0f} x {vh * s:.0f} pt)")
    return s


# Figures without a key panel (flowcharts, state diagrams): the kit classes with visible arrowheads (rule 6.10).
from svgdiag_v2 import DiagramV2 as _DiagramV2   # noqa: E402


class ArrowDiagram(ArrowMixin, Diagram):
    """svgdiag.Diagram with arrowheads of the printed size."""


class ArrowDiagramV2(ArrowMixin, _DiagramV2):
    """svgdiag_v2.DiagramV2 with arrowheads of the printed size."""
