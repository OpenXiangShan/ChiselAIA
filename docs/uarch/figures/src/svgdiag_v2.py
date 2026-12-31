"""v2 primitives for the uArch figure kit (pilot).

DiagramV2 extends the document's kit (docs/uarch/figures/src/svgdiag.py, imported read-only) with the
primitives the three pilot figures need. Every primitive writes the SVG and the editable draw.io cell
from the same call, keeps the border and neighbour-shadow behaviour of the kit (save() is inherited),
uses transparent labels and the kit's font factor FS. Nothing here changes an existing figure.

New primitives (rule ids of DIAGRAM_RULES_V2_DRAFT.md):
  select line .......... wire(..., sel=True): black dashed 4 3, filled head (16.0, D07)
  junction(x, y) ....... branch dot (3.8, D04)
  tap(x, y, text) ...... field-tap marker, filled 3 x 9 bar across the wire, range above (D19)
  bubble(x, y) ......... open inversion bubble (D53)
  nc(x, y, dir) ........ short stub ending in "NC" (D17)
  times(x, y, n) ....... "xN" replication mark (D51)
  const(x, y, text) .... quoted constant at a wire start, no box (D18)
  store(..., cells=5) .. FIFO / queue cell bar under the text of a lilac box (B2, D43)
  mux(..., inputs=[(c, "1"), ...], name_dx) input / priority numbers inside the wide side (D57, D58)
  dff / csr / srff ..... D flop, CSR field flop (register above, field below, access chip), set/reset
                         flop with its mandatory priority note (B1, D45 to D48)
  lgate(...) ........... AND / OR / XOR / NOT with n inputs, inverted inputs, reduction comb (D51 to D54)
  op(...) .............. operator box (==, +) (6.1, D63)
  outline(...) ......... dashed grouping / dash-dot configuration-only outline with title (16.0, D49)
  legend(x, y, lines) .. transparent encoding legend / note text, first line bold optional (D27)
"""
import math
import os
import sys
from xml.sax.saxutils import escape

KIT = os.path.dirname(os.path.abspath(__file__))
if KIT not in sys.path:
    sys.path.insert(0, KIT)

import svgdiag                                   # noqa: E402
from svgdiag import Diagram, Box, LINE, STORE_FILL, STORE_STROKE, TAG_FILL, TAG_STROKE, BLOCK_FILL  # noqa: E402,F401

SEL_DASH = "4 3"
REG_FILL, REG_STROKE = "#f5f5f5", "#666666"
OP_FILL, OP_STROKE = "#dae8fc", "#6c8ebf"


class DiagramV2(Diagram):
    # ------------------------------------------------------------------ draw.io dash pattern
    @staticmethod
    def _box_style(fill, stroke, sw, rx, dash, h):
        st = Diagram._box_style(fill, stroke, sw, rx, dash, h)
        if dash and isinstance(dash, str) and " " in dash:
            st += f"dashPattern={dash};"
        return st

    # ------------------------------------------------------------------ wires
    def wire(self, pts, name=None, width=None, num=None, arrow="end", bus=False, seg=None, pos=None,
             size=svgdiag.WIRE_LABEL, dash=None, color=LINE, width_at=14, sel=False):
        """Kit wire; sel=True draws a select / enable / grant line (black dashed 4 3)."""
        if sel:
            dash = SEL_DASH
        return super().wire(pts, name, width, num=num, arrow=arrow, bus=bus, seg=seg, pos=pos, size=size,
                            dash=dash, color=color, width_at=width_at)

    # ------------------------------------------------------------------ marks
    def junction(self, x, y, r=2.8):
        self._cell(x - r, y - r, 2 * r, 2 * r, "", f"ellipse;fillColor={LINE};strokeColor=none;")
        self._mute += 1
        self.items.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{LINE}"/>')
        self._mute -= 1

    def tap(self, x, y, text=None, vertical_wire=False, side=1):
        """Field-tap marker on a wire at (x, y): the wire beyond it carries only `text` ([hi:lo])."""
        if vertical_wire:
            bx, by, bw, bh = x - 4.5, y - 1.5, 9, 3
        else:
            bx, by, bw, bh = x - 1.5, y - 4.5, 3, 9
        self._cell(bx, by, bw, bh, "", f"rounded=0;html=1;fillColor={LINE};strokeColor=none;")
        self._mute += 1
        self.items.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw}" height="{bh}" fill="{LINE}"/>')
        self._mute -= 1
        if text:
            F = Diagram.FS
            if vertical_wire:
                self._t(x + side * (5 + 1.5 * F), y + 2 * F, text, size=6, anchor="start" if side > 0 else "end")
            else:
                self._t(x, y - 6 - 0.5 * F, text, size=6)

    def bubble(self, x, y, r=3.0):
        """Open inversion bubble centred on (x, y)."""
        self._cell(x - r, y - r, 2 * r, 2 * r, "", f"ellipse;fillColor=#ffffff;strokeColor={LINE};strokeWidth=1;")
        self._mute += 1
        self.items.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="#ffffff" stroke="{LINE}" stroke-width="1"/>')
        self._mute -= 1

    def nc(self, x, y, direction="down", length=10):
        """Port present but not connected: a short 1 px stub from (x, y) ending in 'NC'."""
        dx, dy = {"down": (0, 1), "up": (0, -1), "right": (1, 0), "left": (-1, 0)}[direction]
        ex, ey = x + dx * length, y + dy * length
        self.line([(x, y), (ex, ey)], arrow=None, sw=0.8)
        F = Diagram.FS
        if direction == "down":
            self._t(ex, ey + 6.5 * F, "NC", size=6.5)
        elif direction == "up":
            self._t(ex, ey - 2, "NC", size=6.5)
        elif direction == "right":
            self._t(ex + 2, ey + 2.2 * F, "NC", size=6.5, anchor="start")
        else:
            self._t(ex - 2, ey + 2.2 * F, "NC", size=6.5, anchor="end")

    def times(self, x, y, n):
        """'xN' replication mark (N identical copies) at width-number size, centred on (x, y)."""
        self._t(x, y, f"\u00d7{n}", size=6.5)

    def const(self, x, y, text, anchor="end"):
        """A tied-off input: the constant in quotes at the wire start, no box."""
        self._t(x, y + 2.2 * Diagram.FS, f"'{text}'" if not text.startswith("'") else text, size=7, anchor=anchor)

    def legend(self, x, y, lines, size=7, bold_first=False, style="normal", anchor="start"):
        """Transparent multi-line text in clear space (encoding legend, short note)."""
        f = size * Diagram.FS
        for i, ln in enumerate(lines):
            self._t(x, y + i * f * 1.2, ln, size=size, anchor=anchor, style=style,
                    weight="bold" if (bold_first and i == 0) else "normal")

    # ------------------------------------------------------------------ storage with a cell bar
    CELL_W, CELL_H = 9, 11

    def cellbar(self, cx, y, n=5, ellipsis=True):
        """Row of n queue cells centred on cx (write side left, read side right); with ellipsis the
        fourth cell is three small dots (the queue is deeper than drawn)."""
        cw, ch = self.CELL_W, self.CELL_H
        x0 = cx - n * cw / 2
        for i in range(n):
            if ellipsis and n >= 5 and i == n - 2:
                for k in range(3):
                    px = x0 + i * cw + cw / 2 + (k - 1) * 2.6
                    self._cell(px - 0.8, y + ch - 3.8, 1.6, 1.6, "", f"ellipse;fillColor={LINE};strokeColor=none;")
                    self._mute += 1
                    self.items.append(f'<circle cx="{px:.1f}" cy="{y + ch - 3:.1f}" r="0.8" fill="{LINE}"/>')
                    self._mute -= 1
                continue
            self.rect(x0 + i * cw, y, cw, ch, fill="#ffffff", stroke=STORE_STROKE, sw=0.6)

    def store(self, x, y, w, h, name, depth=None, sub=None, size=8.5, n=1, cells=0):
        """Lilac storage; cells > 0 adds the FIFO / queue cell bar under the text (B2)."""
        if not cells:
            return super().store(x, y, w, h, name, depth=depth, sub=sub, size=size, n=n)
        for i in range(n - 1, 0, -1):
            self.rect(x + i * 3, y - i * 3, w, h, fill=STORE_FILL, stroke=STORE_STROKE)
        pad = self.CELL_H + 5
        lines = name.split("\n")
        extra = ([f"({depth})"] if depth is not None else []) + (sub.split("\n") if sub else [])
        F = Diagram.FS
        lh = size * F * 1.2
        val = "<br>".join(f"<b>{escape(l)}</b>" for l in lines)
        if extra:
            val += "<br>" + "<br>".join(f'<font style="font-size:{size - 0.5}px">{escape(l)}</font>' for l in extra)
        k = len(lines) + len(extra)
        top = (h - pad) / 2 - k * lh / 2
        self._cell(x, y, w, h, val, self._box_style(STORE_FILL, STORE_STROKE, 0.75, 0, None, h)
                   + f"fontSize={size};verticalAlign=top;spacingTop={max(0.0, top / F):.1f};")
        self._mute += 1
        self.rect(x, y, w, h, fill=STORE_FILL, stroke=STORE_STROKE)
        y0 = y + (h - pad) / 2 - (k - 1) * lh / 2 + size * F * 0.35
        for i, ln in enumerate(lines):
            self._t(x + w / 2, y0 + i * lh, ln, size=size, weight="bold")
        for j, ln in enumerate(extra):
            self._t(x + w / 2, y0 + (len(lines) + j) * lh, ln, size=size - 0.5)
        self._mute -= 1
        self.cellbar(x + w / 2, y + h - self.CELL_H - 4, cells)
        return Box(x, y, w, h)

    # ------------------------------------------------------------------ mux with input numbers
    def mux(self, x, y, w, h, name="", out="right", size=7.5, inputs=None, name_dx=0):
        """Kit mux / arbiter (green trapezoid) with the input numbers (priority) written inside the
        wide side at each input: inputs = [(y_or_x, '1'), ...]. name_dx shifts the rotated name."""
        if not name_dx:
            b = super().mux(x, y, w, h, name, out=out, size=size)
        else:
            b = super().mux(x, y, w, h, "", out=out, size=size)
            self.cells[-1] = self.cells[-1][:5] + (escape(name),) + self.cells[-1][6:]
            cx, cy = x + w / 2 + name_dx, y + h / 2
            self.items.append(f'<text x="{cx:.1f}" y="{cy:.1f}" font-family="{svgdiag.FONT}" '
                              f'font-size="{size * Diagram.FS:.1f}" text-anchor="middle" dominant-baseline="middle" '
                              f'transform="rotate(-90 {cx:.1f} {cy:.1f})">{escape(name)}</text>')
        F = Diagram.FS
        for c, t in (inputs or []):
            if out == "right":
                self._t(x + 2.5 + 1.6 * F, c + 2.2 * F, t, size=6.5, weight="bold")
            elif out == "left":
                self._t(x + w - 2.5 - 1.6 * F, c + 2.2 * F, t, size=6.5, weight="bold")
            elif out == "down":
                self._t(c, y + 3 + 5 * F, t, size=6.5, weight="bold")
            else:
                self._t(c, y + h - 3, t, size=6.5, weight="bold")
        return b

    # ------------------------------------------------------------------ B1 symbols
    def _chev(self, x, y, w=8, h=5, color=LINE):
        """Clock chevron with its base on the bottom edge at y, centred on x (draw.io: open triangle)."""
        self._cell(x - w / 2, y - h, w, h, "", f"triangle;direction=north;html=1;fillColor=none;"
                   f"strokeColor={color};strokeWidth=0.8;")
        self.items.append(f'<polyline points="{x - w / 2:.1f},{y:.1f} {x:.1f},{y - h:.1f} {x + w / 2:.1f},{y:.1f}" '
                          f'fill="none" stroke="{color}" stroke-width="0.8"/>')

    def dff(self, x, y, w=30, h=36, fill="#ffffff", stroke=LINE, pins=("D", "Q"), en=False, title=None,
            sub=None, access=None, clk=True):
        """D flop: D (left), Q (right), clock chevron on the bottom edge; en=True adds an EN pin on the
        top edge. title is written above the box (bold, wire-name size), sub under the box.
        Returns dict of pin points: d, q, en, clk."""
        F = Diagram.FS
        val = (f"<b>{escape(title)}</b><br>" if False else "")
        self._cell(x, y, w, h, val, self._box_style(fill, stroke, 1, 0, None, h) + "fontSize=6;")
        self._mute += 1
        self.rect(x, y, w, h, fill=fill, stroke=stroke, sw=1)
        self._mute -= 1
        ps = 6
        self._t(x + 2.5, y + h / 2 + 2.2 * F, pins[0], size=ps, anchor="start")
        self._t(x + w - 2.5, y + h / 2 + 2.2 * F, pins[1], size=ps, anchor="end")
        if clk:
            self._chev(x + w / 2, y + h, w=8, h=5.5)
        if en:
            self._t(x + w / 2, y + 2 + 5.2 * F, "EN", size=5.5)
        if access:
            self._t(x + w - 2, y + 2 + 5.2 * F, access, size=5.5, anchor="end")
        if title:
            self.text(x + w / 2, y - 4 - (len(title.split("\n")) - 1) * 7 * F * 1.2, title, size=7, weight="bold")
        if sub:
            self.text(x + w / 2, y + h + 4 + 7 * F, sub, size=7)
        return {"d": (x, y + h / 2), "q": (x + w, y + h / 2), "en": (x + w / 2, y), "clk": (x + w / 2, y + h),
                "box": Box(x, y, w, h)}

    def csr(self, x, y, w, h, reg, field, access=None):
        """Configuration (CSR) field flop: gray flop, register name bold above, field under the box,
        access chip (RW, RO, W1C) as text in the top-right corner."""
        return self.dff(x, y, w, h, fill=REG_FILL, stroke=REG_STROKE, title=reg, sub=field, access=access)

    def srff(self, x, y, w=34, h=44, note=None, title=None):
        """Set / reset (sticky) flop: S (top-left), R (bottom-left), Q (right), clock chevron; the
        italic priority note ('set wins' / 'clear wins') under it is mandatory (B1)."""
        F = Diagram.FS
        self._cell(x, y, w, h, "", self._box_style("#ffffff", LINE, 1, 0, None, h))
        self._mute += 1
        self.rect(x, y, w, h, fill="#ffffff", stroke=LINE, sw=1)
        self._mute -= 1
        ys, yr = y + h * 0.27, y + h * 0.73
        self._t(x + 2.5, ys + 3.2 * F, "S", size=8, weight="bold", anchor="start")
        self._t(x + 2.5, yr + 3.2 * F, "R", size=8, weight="bold", anchor="start")
        self._t(x + w - 2.5, y + h / 2 + 3.2 * F, "Q", size=8, weight="bold", anchor="end")
        self._chev(x + w / 2, y + h, w=8, h=5.5)
        if title:
            self.text(x + w / 2, y - 4 - (len(title.split("\n")) - 1) * 7 * F * 1.2, title, size=7, weight="bold")
        if note:
            self.text(x + w / 2, y + h + 4 + 7 * F, note, size=7, style="italic")
        return {"s": (x, ys), "r": (x, yr), "q": (x + w, y + h / 2), "box": Box(x, y, w, h)}

    def lgate(self, x, y, kind="and", n=2, w=26, h=None, inv=(), comb=False, pitch=None, out_inv=False):
        """Gate (and, or, xor, not) with its input side at x and its top at y. Inputs are spread over
        the height (or placed every `pitch` units); inv lists the input indexes drawn with an open
        bubble (the wire then ends on the bubble). comb=True draws the reduction comb (3 stubs joined by
        a short vertical bar) and returns its entry point as the only input.
        Returns (inputs, output): lists of points where wires end / start."""
        F = 1.0
        if h is None:
            h = max(20, (n + 1) * (pitch or 8))
        if kind == "not":
            n = 1
        shape = {"and": "mxgraph.electrical.logic_gates.logic_gate;operation=and",
                 "or": "mxgraph.electrical.logic_gates.logic_gate;operation=or",
                 "xor": "mxgraph.electrical.logic_gates.logic_gate;operation=xor",
                 "not": "mxgraph.electrical.logic_gates.inverter_2"}[kind]
        self._cell(x, y, w, h, "", f"verticalLabelPosition=bottom;shadow=0;dashed=0;align=center;html=1;"
                   f"verticalAlign=top;shape={shape};fillColor=#ffffff;strokeColor={LINE};")
        self._mute += 1
        if kind == "and":
            d = f"M{x},{y} H{x + w / 2} A{w / 2},{h / 2} 0 0 1 {x + w / 2},{y + h} H{x} Z"
        elif kind in ("or", "xor"):
            d = (f"M{x},{y} Q{x + w * 0.6},{y} {x + w},{y + h / 2} Q{x + w * 0.6},{y + h} {x},{y + h} "
                 f"Q{x + w * 0.25},{y + h / 2} {x},{y} Z")
        else:
            d = f"M{x},{y} L{x + w - 6},{y + h / 2} L{x},{y + h} Z"
        self.items.append(f'<path d="{d}" fill="#ffffff" stroke="{LINE}" stroke-width="1"/>')
        if kind == "xor":
            self.items.append(f'<path d="M{x - 4},{y} Q{x + w * 0.25 - 4},{y + h / 2} {x - 4},{y + h}" '
                              f'fill="none" stroke="{LINE}" stroke-width="1"/>')
        self._mute -= 1
        if kind == "not":
            out = (x + w, y + h / 2)
            self.bubble(x + w - 3, y + h / 2)
            return [(x, y + h / 2)], out

        def edge_x(yy):
            if kind == "and":
                return x
            t = (yy - y) / h
            return x + 2 * t * (1 - t) * w * 0.25 - (4 if kind == "xor" else 0)

        if pitch:
            ys = [y + h / 2 + (i - (n - 1) / 2) * pitch for i in range(n)]
        else:
            ys = [y + h * (i + 1) / (n + 1) for i in range(n)]
        ins = []
        if comb:
            xc = x - 7
            for yy in ys:
                ex = edge_x(yy)
                self.line([(xc, yy), (ex, yy)], arrow=None, sw=0.8, jump=False)
            self.line([(xc, ys[0]), (xc, ys[-1])], arrow=None, sw=1.2, jump=False)
            ins = [(xc, y + h / 2)]
        else:
            for i, yy in enumerate(ys):
                ex = edge_x(yy)
                if i in inv:
                    self.bubble(ex - 3, yy)
                    ins.append((ex - 6, yy))
                else:
                    ins.append((ex, yy))
        out = (x + w, y + h / 2)
        if out_inv:
            self.bubble(x + w + 3, y + h / 2)
            out = (x + w + 6, y + h / 2)
        return ins, out

    def op(self, x, y, w, h, sym, size=8):
        """Operator box (compare, add): blue rectangle with the bold symbol."""
        return self.block(x, y, w, h, sym, size=size, weight="bold", fill=OP_FILL, stroke=OP_STROKE)

    def outline(self, x, y, w, h, title=None, dash="6 4", title_pos="topleft", size=8):
        """Dashed grouping outline (dash '6 4'; dash-dot '8 3 2 3' = exists only in some
        configurations) with a bold title inside its top-left corner. No fill, no shadow."""
        self._cell(x, y, w, h, "", self._box_style("none", LINE, 0.9, 0, dash, h))
        self._mute += 1
        self.rect(x, y, w, h, fill="none", stroke=LINE, sw=0.9, dash=dash)
        self._mute -= 1
        if title:
            F = Diagram.FS
            if title_pos == "topleft":
                self.text(x + 5, y + 4 + size * F * 0.9, title, size=size, weight="bold", anchor="start")
            else:
                self.text(x + w / 2, y + 4 + size * F * 0.9, title, size=size, weight="bold")

    # ------------------------------------------------------------------ overview additions (FIX1, block diagram)
    def hollow_arrow(self, x, y, w, h, direction="right", lines=(), size=7, head=14, fill="#ffffff"):
        """Wide hollow interface arrow (opt-in data-path style, B2 / D06): white body, 1 px black outline,
        the interface name written inside the body. (x, y, w, h) is the bounding box; direction is
        right / left / down / up (the side the head points to); head = length of the head; the body is
        60 % of the arrow's thickness."""
        horiz = direction in ("right", "left")
        T = h if horiz else w                     # thickness
        L = w if horiz else h                     # length
        b = T * 0.62                              # body thickness
        o = (T - b) / 2
        if direction == "right":
            pts = [(x, y + o), (x + L - head, y + o), (x + L - head, y), (x + L, y + T / 2), (x + L - head, y + T),
                   (x + L - head, y + T - o), (x, y + T - o)]
            bx, by, bw, bh = x, y + o, L - head, b
        elif direction == "left":
            pts = [(x + L, y + o), (x + head, y + o), (x + head, y), (x, y + T / 2), (x + head, y + T),
                   (x + head, y + T - o), (x + L, y + T - o)]
            bx, by, bw, bh = x + head, y + o, L - head, b
        elif direction == "down":
            pts = [(x + o, y), (x + o, y + L - head), (x, y + L - head), (x + T / 2, y + L), (x + T, y + L - head),
                   (x + T - o, y + L - head), (x + T - o, y)]
            bx, by, bw, bh = x + o, y, b, L - head
        else:
            pts = [(x + o, y + L), (x + o, y + head), (x, y + head), (x + T / 2, y), (x + T, y + head),
                   (x + T - o, y + head), (x + T - o, y + L)]
            bx, by, bw, bh = x + o, y + head, b, L - head
        dio = {"right": "east", "left": "west", "down": "south", "up": "north"}[direction]
        val = "<br>".join(escape(l) for l in lines)
        self._cell(x, y, w, h, val, f"shape=singleArrow;whiteSpace=wrap;html=1;direction={dio};"
                   f"arrowWidth={b / T:.2f};arrowSize={head / L:.2f};fillColor={fill};strokeColor={LINE};"
                   f"strokeWidth=1;fontSize={size};" + ("horizontal=1;" if not horiz else ""))
        self._mute += 1
        self.items.append('<polygon points="' + " ".join(f"{a:.1f},{c:.1f}" for a, c in pts)
                          + f'" fill="{fill}" stroke="{LINE}" stroke-width="1"/>')
        F = Diagram.FS
        lh = size * F * 1.2
        cx, cy = bx + bw / 2, by + bh / 2
        y0 = cy - (len(lines) - 1) * lh / 2 + size * F * 0.35
        for i, ln in enumerate(lines):
            self._t(cx, y0 + i * lh, ln, size=size, weight="bold" if i == 0 else "normal")
        self._mute -= 1
        return Box(x, y, w, h)

    def ram_marker(self, x, y, size=6):
        """Small 'RAM' marker (D70, adapted): the block holds SRAM macros. (x, y) = top-left corner."""
        F = Diagram.FS
        w, h = 3 * size * F * 0.62 + 6, size * F * 1.35
        self._cell(x, y, w, h, "<b>RAM</b>", self._box_style(OP_FILL, OP_STROKE, 0.8, 0, None, h)
                   + f"fontSize={size};spacing=0;")
        self._mute += 1
        self.rect(x, y, w, h, fill=OP_FILL, stroke=OP_STROKE, sw=0.8)
        self._t(x + w / 2, y + h / 2 + size * F * 0.35, "RAM", size=size, weight="bold")
        self._mute -= 1
        return Box(x, y, w, h)

    def hop_line(self, pts, hops=(), r=4, sw=0.8, arrow=None, dash=None):
        """Orthogonal polyline with arc jumps (rule 3.7) at the given crossing points, which must lie on
        its horizontal or vertical segments. The draw.io edge uses jumpStyle=arc."""
        if not self._mute:
            self._edge(pts, arrow, LINE, sw, dash, jump=True)
        d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
        for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
            on = []
            for hx, hy in hops:
                if abs(ay - by) < 0.5 and abs(hy - ay) < 0.5 and min(ax, bx) < hx < max(ax, bx):
                    on.append((abs(hx - ax), hx, hy, "h"))
                elif abs(ax - bx) < 0.5 and abs(hx - ax) < 0.5 and min(ay, by) < hy < max(ay, by):
                    on.append((abs(hy - ay), hx, hy, "v"))
            for _, hx, hy, k in sorted(on):
                if k == "h":
                    s = 1 if bx > ax else -1
                    d += f" L{hx - s * r:.1f},{hy:.1f} A{r},{r} 0 0 {1 if s > 0 else 0} {hx + s * r:.1f},{hy:.1f}"
                else:
                    s = 1 if by > ay else -1
                    d += f" L{hx:.1f},{hy - s * r:.1f} A{r},{r} 0 0 {0 if s > 0 else 1} {hx:.1f},{hy + s * r:.1f}"
            d += f" L{bx:.1f},{by:.1f}"
        ds = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(f'<path d="{d}" fill="none" stroke="{LINE}" stroke-width="{sw}"{ds}/>')
        if arrow in ("end", "both"):
            self._head(pts[-2], pts[-1], LINE)
        if arrow in ("start", "both"):
            self._head(pts[1], pts[0], LINE)
