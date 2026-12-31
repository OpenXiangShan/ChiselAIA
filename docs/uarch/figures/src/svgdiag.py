"""Small SVG drawing kit for the micro-architecture figures.

Drawing conventions (kept the same in every figure):
  * a light blue region groups the parts of one block, with the block name in bold at its top;
  * blocks and buffers are white rectangles with a thin black outline; a buffer shows its depth
    in parentheses under its name;
  * an arbiter or multiplexer is a narrow tall box with its name written vertically;
  * arrows show the direction in which data moves; lines are orthogonal;
  * red numbers on lines are call-outs, explained in the key list under the figure;
  * flowcharts: rounded start/end, rectangles for actions, diamonds for decisions (Y / N).

Coordinates are in points; every figure is drawn on its own canvas and scaled by the document.
Text uses the font family "Carlito" (metric-compatible with Calibri, SIL Open Font License).
"""
import os
import re
from xml.sax.saxutils import escape

FONT = "Carlito"
SHADOW = 2.5             # offset of the drop shadow of neighbour blocks
BORDER_GAP_PT = 12       # gap between the drawing and the figure border, in printed points
BORDER_COLOUR = "#002060"  # navy figure border
DRAWIO_FONT = "Calibri"   # Carlito is metric-compatible with Calibri
GROUP_FILL = "#dbeef4"
GROUP_STROKE = "#9cc3d5"
BLOCK_FILL = "#ffffff"
SHADE_FILL = "#dbe5f1"
CALLOUT = "#e00000"
LINE = "#000000"
# signal-level figures (block detail pages)
REGION_FILL = "#ffffff"      # sub-block region: white
REGION_STROKE = "#1f3864"    # dark blue outline of the OUTERMOST region of a figure (the "whole" block)
REGION_SW = 0.9              # its width
NESTED_STROKE = "#000000"    # a region nested inside another block: black outline ...
NESTED_SW = 1.25             # ... a little heavier than a plain line, clearly lighter than a bus
REGION_GAP = 8               # minimum gap between two region / frame borders (checked in save())
CHIP_FILL = "#1f3864"        # title label of a region: blackish blue
CHIP_TEXT = "#ffffff"        # with white text
CHIP_SIZE = 8.5              # a little smaller than block names
# Colour weight (user rule, reference Figure 14-2): blocks are mostly white with black lines; colour is a
# light accent only. The role colours are therefore kept pale.
LOGIC_FILL = "#fdf1e4"       # logic cloud: pale orange (was #fad7ac)
LOGIC_STROKE = "#b46504"
STORE_FILL = "#f5f0f8"       # flop or RAM storage (FIFO, buffer, table): pale lilac (was #e1d5e7)
STORE_STROKE = "#9673a6"
TAG_FILL = "#fff2cc"         # neighbouring block outside the figure
TAG_STROKE = "#d6b656"
def pale(c, k=0.6):
    """Colour c mixed with k parts of white: the light version of an identity or role colour."""
    c = c.lstrip("#")
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % tuple(round(v + (255 - v) * k) for v in (r, g, b))


WIRE_LABEL = 7               # font size of the name on a wire


class Diagram:
    # Printed text sizes: a figure is scaled to the text width of an A4 page (523 pt portrait,
    # 770 pt landscape for figures wider than LANDSCAPE_W). All text is enlarged by FS so that a
    # wire name prints at PRINT_WIRE pt whatever the canvas width.
    # Usable height under the caption: 700 pt portrait, 453 pt landscape. A figure taller than that is
    # shrunk to fit the height, so the scale takes both limits into account.
    PAGE_W, PAGE_W_LAND, LANDSCAPE_W, PRINT_WIRE = 523.0, 770.0, 700, 7.5
    PAGE_H, PAGE_H_LAND = 700.0, 453.0
    FS = 1.0

    @staticmethod
    def print_scale(w, h=None):
        land = w > Diagram.LANDSCAPE_W
        s = (Diagram.PAGE_W_LAND if land else Diagram.PAGE_W) / w
        if h:
            s = min(s, (Diagram.PAGE_H_LAND if land else Diagram.PAGE_H) / h)
        return min(1.0, s)

    def __init__(self, w, h, title=None):
        self.w, self.h = w, h
        Diagram.FS = max(1.0, Diagram.PRINT_WIRE / (WIRE_LABEL * Diagram.print_scale(w, h)))
        self.fs = Diagram.FS
        self.items = []
        self.title = title
        self.cells = []      # draw.io cells, built from the same calls as the SVG
        self._mute = 0       # >0 while a composite element emits its own draw.io cell
        self._fills = []     # filled surfaces, so a label can take the colour of what lies under it
        self._noshadow = 0   # >0 inside elements that use the tag colours but are not neighbours
        self._frames = []    # region and block-frame outlines, for the border-gap check in save()

    # ------------------------------------------------------------------ primitives
    def _t(self, x, y, s, size=9, weight="normal", anchor="middle", color="#000", style="normal",
           rotate=None):
        size = size * Diagram.FS
        if not self._mute:
            w = max(len(str(s)) * size * 0.52, 4)
            x0 = x - w / 2 if anchor == "middle" else (x - w if anchor == "end" else x)
            al = {"middle": "center", "end": "right", "start": "left"}[anchor]
            fs = (1 if weight == "bold" else 0) + (2 if style == "italic" else 0)
            self._cell(x0, y - size * 0.95, w, size * 1.25, str(s),
                       f"text;html=1;strokeColor=none;fillColor=none;align={al};verticalAlign=middle;"
                       f"fontSize={size};fontStyle={fs};fontColor={color if color.startswith('#') and len(color) == 7 else '#000000'};"
                       "spacing=0;", scaled=True)
        tr = f' transform="rotate({rotate} {x:.1f} {y:.1f})"' if rotate is not None else ""
        self.items.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" font-style="{style}" fill="{color}" '
            f'text-anchor="{anchor}"{tr}>{escape(str(s))}</text>')

    def text(self, x, y, s, **kw):
        lines = str(s).split("\n")
        size = kw.get("size", 9)
        for i, ln in enumerate(lines):
            self._t(x, y + i * size * Diagram.FS * 1.2, ln, **kw)

    def _bg(self, x, y):
        """Background of a wire label or call-out: always transparent (no patch behind the text)."""
        # User rule: every label background is transparent.
        return "none"

    def _is_neighbour(self, fill, stroke):
        """Blocks outside the figure (tags, port bars) carry a drop shadow."""
        return not self._noshadow and ((fill == TAG_FILL and stroke == TAG_STROKE) or fill == "#6d8764")

    def rect(self, x, y, w, h, fill=BLOCK_FILL, stroke=LINE, sw=0.75, rx=0, dash=None):
        if self._is_neighbour(fill, stroke):
            self.items.append(
                f'<rect x="{x + SHADOW:.1f}" y="{y + SHADOW:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
                f'fill="#000000" fill-opacity="0.25" stroke="none"/>')
        if fill not in (None, "none") and not (stroke == "none" and sw == 0):
            self._fills.append((x, y, w, h, fill))
        if not self._mute:
            self._cell(x, y, w, h, "", self._box_style(fill, stroke, sw, rx, dash, h))
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>')

    # ------------------------------------------------------------------ elements
    def group(self, x, y, w, h, name, name_pos="top", fill=GROUP_FILL, dash=None):
        al = "left" if name_pos == "topleft" else "center"
        va = "bottom" if name_pos == "bottom" else "top"
        self._cell(x, y, w, h, f"<b>{escape(name or '')}</b>",
                   self._box_style(fill, GROUP_STROKE, 0.9, 0, dash, h)
                   + f"verticalAlign={va};align={al};spacingLeft=4;spacingTop=2;spacingBottom=2;fontSize=10;container=0;")
        self._mute += 1
        self.rect(x, y, w, h, fill=fill, stroke=GROUP_STROKE, sw=0.9, dash=dash)
        if name:
            if name_pos == "top":
                self.text(x + w / 2, y + 13 * Diagram.FS, name, size=10, weight="bold")
            elif name_pos == "bottom":
                self.text(x + w / 2, y + h - 5, name, size=10, weight="bold")
            elif name_pos == "topleft":
                self.text(x + 6, y + 13 * Diagram.FS, name, size=10, weight="bold", anchor="start")
        self._mute -= 1
        return (x, y, w, h)

    def block(self, x, y, w, h, name, depth=None, size=9, weight="bold", fill=BLOCK_FILL,
              sub=None, dash=None, stroke=LINE):
        """A block or buffer. depth is printed in parentheses under the name."""
        val = "<br>".join((f"<b>{escape(l)}</b>" if weight == "bold" else escape(l)) for l in name.split("\n"))
        extra0 = ([f"({depth})"] if depth is not None else []) + (sub.split("\n") if sub else [])
        if extra0:
            val += "<br>" + "<br>".join(f'<font style="font-size:{size - 0.5}px">{escape(l)}</font>' for l in extra0)
        self._cell(x, y, w, h, val, self._box_style(fill, stroke, 0.75, 0, dash, h) + f"fontSize={size};")
        self._mute += 1
        self.rect(x, y, w, h, fill=fill, dash=dash, stroke=stroke)
        lines = name.split("\n")
        extra = [f"({depth})"] if depth is not None else []
        if sub:
            extra += sub.split("\n")
        n = len(lines) + len(extra)
        lh = size * Diagram.FS * 1.2
        y0 = y + h / 2 - (n - 1) * lh / 2 + size * Diagram.FS * 0.35
        for i, ln in enumerate(lines):
            self._t(x + w / 2, y0 + i * lh, ln, size=size, weight=weight)
        for j, ln in enumerate(extra):
            self._t(x + w / 2, y0 + (len(lines) + j) * lh, ln, size=size - 0.5)
        self._mute -= 1
        return Box(x, y, w, h)

    def stack(self, x, y, w, h, name, depth=None, n=3, step=3, **kw):
        """Several identical buffers drawn as a stack (instances 0..n-1)."""
        for i in range(n - 1, 0, -1):
            self.rect(x + i * step, y - i * step, w, h)
        return self.block(x, y, w, h, name, depth, **kw)

    def arbiter(self, x, y, w, h, name="ARBITER", size=8):
        self._cell(x, y, w, h, "<br>".join(f"<b>{escape(c)}</b>" if c != " " else "&nbsp;" for c in name),
                   self._box_style(BLOCK_FILL, LINE, 0.75, 0, None, h) + f"fontSize={size};spacing=0;")
        self._mute += 1
        self.rect(x, y, w, h)
        letters = list(name)
        lh = size * Diagram.FS * 1.15
        y0 = y + h / 2 - (len(letters) - 1) * lh / 2 + size * Diagram.FS * 0.35
        for i, c in enumerate(letters):
            self._t(x + w / 2, y0 + i * lh, c, size=size, weight="bold")
        self._mute -= 1
        return Box(x, y, w, h)

    def decision(self, cx, cy, w, h, label, fill="#ffffff", size=8.5):
        self._cell(cx - w / 2, cy - h / 2, w, h, "<br>".join(escape(l) for l in label.split("\n")),
                   f"rhombus;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={LINE};fontSize={size};")
        self._mute += 1
        pts = f"{cx},{cy - h/2} {cx + w/2},{cy} {cx},{cy + h/2} {cx - w/2},{cy}"
        self.items.append(f'<polygon points="{pts}" fill="{fill}" stroke="{LINE}" stroke-width="0.75"/>')
        lines = label.split("\n")
        y0 = cy - (len(lines) - 1) * size * Diagram.FS * 0.6 + size * Diagram.FS * 0.35
        for i, ln in enumerate(lines):
            self._t(cx, y0 + i * size * Diagram.FS * 1.2, ln, size=size)
        self._mute -= 1
        return Box(cx - w / 2, cy - h / 2, w, h)

    def terminal(self, cx, cy, w, h, label, fill="#c6e0b4", size=9):
        self._cell(cx - w / 2, cy - h / 2, w, h, f"<b>{escape(label)}</b>",
                   f"rounded=1;arcSize=50;whiteSpace=wrap;html=1;fillColor={fill};strokeColor={LINE};fontSize={size};")
        self._mute += 1
        self.rect(cx - w / 2, cy - h / 2, w, h, fill=fill, rx=h / 2)
        self._t(cx, cy + size * Diagram.FS * 0.35, label, size=size, weight="bold")
        self._mute -= 1
        return Box(cx - w / 2, cy - h / 2, w, h)

    def action(self, cx, cy, w, h, label, fill="#ffffff", size=8.5, weight="normal"):
        self._cell(cx - w / 2, cy - h / 2, w, h,
                   "<br>".join((f"<b>{escape(l)}</b>" if weight == "bold" else escape(l)) for l in label.split("\n")),
                   self._box_style(fill, LINE, 0.75, 0, None, h) + f"fontSize={size};")
        self._mute += 1
        self.rect(cx - w / 2, cy - h / 2, w, h, fill=fill)
        lines = label.split("\n")
        y0 = cy - (len(lines) - 1) * size * Diagram.FS * 0.6 + size * Diagram.FS * 0.35
        for i, ln in enumerate(lines):
            self._t(cx, y0 + i * size * Diagram.FS * 1.2, ln, size=size, weight=weight)
        self._mute -= 1
        return Box(cx - w / 2, cy - h / 2, w, h)


    # ------------------------------------------------------------------ signal-level elements
    def region(self, x, y, w, h, name, chip="top", at="left", fill=None, outer=False, dash=None):
        """A sub-block region: a white box (fill= for the few regions where a tint carries meaning) with
        its name on a dark label in white text. The label always sits at the top, flush with the top
        edge; `at` places it left, center or right, chosen per figure so that no wire enters through it.
        `chip` is kept for old calls; a label is never drawn at the bottom.
        outer=True marks the outermost region of a figure (the "whole" block, or a top-level region not
        inside any other block): thin dark-blue outline. Every other region is nested inside a block and
        gets a black outline of NESTED_SW; its border keeps a gap of REGION_GAP or more to any other
        region or frame border (save() warns otherwise)."""
        f = fill or REGION_FILL
        stroke, sw = (REGION_STROKE, REGION_SW) if outer else (NESTED_STROKE, NESTED_SW)
        self._frames.append((x, y, w, h, name))
        self._cell(x, y, w, h, "", self._box_style(f, stroke, sw, 0, dash, h))
        self._mute += 1
        self.rect(x, y, w, h, fill=f, stroke=stroke, sw=sw, dash=dash)
        self._mute -= 1
        if name:
            F = Diagram.FS
            cw = len(name) * CHIP_SIZE * F * 0.55 + 12
            ch = CHIP_SIZE * F * 1.55
            cx = {"left": x, "center": x + w / 2 - cw / 2, "right": x + w - cw}[at]
            cy = y
            self._cell(cx, cy, cw, ch, f"<b>{escape(name)}</b>",
                       f"text;html=1;strokeColor={REGION_STROKE};fillColor={CHIP_FILL};fontColor={CHIP_TEXT};"
                       f"align=center;verticalAlign=middle;fontSize={CHIP_SIZE};spacing=0;")
            self._mute += 1
            self.rect(cx, cy, cw, ch, fill=CHIP_FILL, stroke=stroke, sw=sw)
            self._t(cx + cw / 2, cy + ch / 2 + CHIP_SIZE * F * 0.35, name, size=CHIP_SIZE, weight="bold",
                    color=CHIP_TEXT)
            self._mute -= 1
        return Box(x, y, w, h)

    def store(self, x, y, w, h, name, depth=None, sub=None, size=8.5, n=1):
        """Storage (FIFO, buffer, RAM, table) in lilac; n > 1 draws a stack of n instances."""
        for i in range(n - 1, 0, -1):
            self.rect(x + i * 3, y - i * 3, w, h, fill=STORE_FILL, stroke=STORE_STROKE)
        return self.block(x, y, w, h, name, depth=depth, sub=sub, size=size, fill=STORE_FILL,
                          stroke=STORE_STROKE)

    @staticmethod
    def cloud_size(name, size=8.5):
        """Box size that fits a cloud tightly around its label (text width + 24, text height + 18)."""
        lines = name.split("\n")
        tw = max(len(l) for l in lines) * size * Diagram.FS * 0.56
        th = len(lines) * size * Diagram.FS * 1.2
        return round(tw + 24), round(th + 18)

    def cloud(self, x, y, w, h, name, size=8.5, weight="normal"):
        """Logic (control, checks, arbitration) as an orange cloud.
        Pass w or h as None to size the cloud to its label (see cloud_size)."""
        import math
        fw, fh = Diagram.cloud_size(name, size)
        w = fw if w is None else w
        h = fh if h is None else h
        self._cell(x, y, w, h, "<br>".join(escape(l) for l in name.split("\n")),
                   f"ellipse;shape=cloud;whiteSpace=wrap;html=1;fillColor={LOGIC_FILL};strokeColor={LOGIC_STROKE};fontSize={size};")
        self._mute += 1
        cx, cy, rx, ry = x + w / 2, y + h / 2, w / 2 / 1.12, h / 2 / 1.14
        n = 11
        pts = [(cx + rx * math.cos(2 * math.pi * k / n - math.pi / 2),
                cy + ry * math.sin(2 * math.pi * k / n - math.pi / 2)) for k in range(n)]
        d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
        for k in range(n):
            a, b = pts[k], pts[(k + 1) % n]
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            ox, oy = mx - cx, my - cy
            L = math.hypot(ox / rx, oy / ry) or 1
            c = (cx + ox / L * 1.32, cy + oy / L * 1.32)
            d += f" Q{c[0]:.1f},{c[1]:.1f} {b[0]:.1f},{b[1]:.1f}"
        self.items.append(f'<path d="{d} Z" fill="{LOGIC_FILL}" stroke="{LOGIC_STROKE}" stroke-width="0.8"/>')
        lines = name.split("\n")
        y0 = cy - (len(lines) - 1) * size * Diagram.FS * 0.6 + size * Diagram.FS * 0.35
        for i, ln in enumerate(lines):
            self._t(cx, y0 + i * size * Diagram.FS * 1.2, ln, size=size, weight=weight)
        self._mute -= 1
        return Box(x, y, w, h)

    # ---------------------------------------------------------------- reference-style symbols
    MUX_FILL, MUX_STROKE = "#e6f2e5", "#82b366"      # pale green (was #d5e8d4)
    MUX_FILL_LARGE, MUX_LARGE_AREA = "#f3f9f2", 10000  # muxes larger than this area: palest green
    REG_FILL, REG_STROKE = "#f5f5f5", "#666666"

    def mux(self, x, y, w, h, name="", out="right", size=7.5):
        """Multiplexer / arbiter as a green trapezoid; the wide side faces the inputs, the narrow side
        faces `out` ('right', 'left', 'down', 'up'). Name is written along the long side."""
        d = {"right": "east", "left": "west", "down": "south", "up": "north"}[out]
        # a large mux (a whole sender / receiver) would be a big green area: it gets the palest tint
        mf = self.MUX_FILL_LARGE if w * h > self.MUX_LARGE_AREA else self.MUX_FILL
        self._cell(x, y, w, h, escape(name),
                   f"shape=trapezoid;perimeter=trapezoidPerimeter;whiteSpace=wrap;html=1;fixedSize=1;size=8;"
                   f"direction={d};fillColor={mf};strokeColor={self.MUX_STROKE};fontSize={size};"
                   + ("horizontal=0;" if out in ("right", "left") else ""))
        self._mute += 1
        k = 8
        if out == "right":   pts = [(x, y), (x + w, y + k), (x + w, y + h - k), (x, y + h)]
        elif out == "left":  pts = [(x + w, y), (x, y + k), (x, y + h - k), (x + w, y + h)]
        elif out == "down":  pts = [(x, y), (x + w, y), (x + w - k, y + h), (x + k, y + h)]
        else:                pts = [(x + k, y), (x + w - k, y), (x + w, y + h), (x, y + h)]
        self.items.append('<polygon points="' + " ".join(f"{a:.1f},{b:.1f}" for a, b in pts)
                          + f'" fill="{mf}" stroke="{self.MUX_STROKE}" stroke-width="0.8"/>')
        if name:
            if out in ("right", "left"):
                cx, cy = x + w / 2, y + h / 2
                self.items.append(f'<text x="{cx:.1f}" y="{cy:.1f}" font-family="{FONT}" font-size="{size * Diagram.FS:.1f}" '
                                  f'text-anchor="middle" dominant-baseline="middle" '
                                  f'transform="rotate(-90 {cx:.1f} {cy:.1f})">{escape(name)}</text>')
            else:
                self._t(x + w / 2, y + h / 2 + size * Diagram.FS * 0.35, name, size=size)
        self._mute -= 1
        return Box(x, y, w, h)

    def gate(self, x, y, w, h, kind="and"):
        """AND / OR gate, inputs on the left, output on the right."""
        shape = "mxgraph.electrical.logic_gates.logic_gate;operation=" + kind
        self._cell(x, y, w, h, "", f"verticalLabelPosition=bottom;shadow=0;dashed=0;align=center;html=1;"
                   f"verticalAlign=top;shape={shape};fillColor=#ffffff;strokeColor={LINE};")
        self._mute += 1
        if kind == "and":
            d = f"M{x},{y} H{x + w / 2} A{w / 2},{h / 2} 0 0 1 {x + w / 2},{y + h} H{x} Z"
        else:
            d = (f"M{x},{y} Q{x + w * 0.6},{y} {x + w},{y + h / 2} Q{x + w * 0.6},{y + h} {x},{y + h} "
                 f"Q{x + w * 0.25},{y + h / 2} {x},{y} Z")
        self.items.append(f'<path d="{d}" fill="#ffffff" stroke="{LINE}" stroke-width="0.8"/>')
        self._mute -= 1
        return Box(x, y, w, h)

    def regcol(self, x, y, w, h, n, name=None, size=7):
        """Register column: gray rounded bar with n flop cells (chevron = clock input)."""
        self._cell(x, y, w, h, "", self._box_style(self.REG_FILL, self.REG_STROKE, 0.8, 6, None, h))
        self._mute += 1
        self.rect(x, y, w, h, fill=self.REG_FILL, stroke=self.REG_STROKE, rx=6)
        cells = []
        gap = h / n
        for i in range(n):
            cy0 = y + i * gap + 4
            ch = gap - 8
            cx0 = x + 4
            cw = w - 8
            self.rect(cx0, cy0, cw, ch, fill="#ffffff", stroke=LINE, sw=0.6)
            m = cy0 + ch / 2
            self.items.append(f'<polyline points="{cx0:.1f},{m - 4:.1f} {cx0 + 5:.1f},{m:.1f} {cx0:.1f},{m + 4:.1f}" '
                              f'fill="none" stroke="{LINE}" stroke-width="0.6"/>')
            cells.append(Box(cx0, cy0, cw, ch))
        if name:
            self._t(x + w / 2, y - 4, name, size=size)
        self._mute -= 1
        for b in cells:
            self._cell(b.x, b.y, b.w, b.h, "", self._box_style("#ffffff", LINE, 0.6, 0, None, b.h))
        return cells

    def dots(self, x, y, vertical=True, gap=7, r=1.8):
        """Elision mark (three dots) for replicated instances or wires."""
        for i in range(3):
            cx, cy = (x, y + i * gap) if vertical else (x + i * gap, y)
            self._cell(cx - r, cy - r, 2 * r, 2 * r, "", f"ellipse;fillColor={LINE};strokeColor=none;")
            self._mute += 1
            self.items.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="{LINE}"/>')
            self._mute -= 1

    def param_table(self, x, y, colw, rows, size=7.5, rowh=14):
        rowh = rowh * Diagram.FS
        """Parameter table (first row = header, bold, pale yellow; body rows white). colw: column widths;
        rows: list of lists."""
        W = sum(colw)
        H = rowh * len(rows)
        self._noshadow += 1
        self.rect(x - 4, y - 4, W + 8, H + 8, fill="#ffffff", stroke=TAG_STROKE)
        self._noshadow -= 1
        yy = y
        for r, row in enumerate(rows):
            xx = x
            cf = TAG_FILL if r == 0 else "#ffffff"
            for c, val in enumerate(row):
                self._cell(xx, yy, colw[c], rowh, (f"<b>{escape(str(val))}</b>" if r == 0 else escape(str(val))),
                           self._box_style(cf, LINE, 0.6, 0, None, rowh) + f"fontSize={size};")
                self._mute += 1
                self.rect(xx, yy, colw[c], rowh, fill=cf, sw=0.6)
                self._t(xx + colw[c] / 2, yy + rowh / 2 + size * Diagram.FS * 0.35, str(val), size=size,
                        weight="bold" if r == 0 else "normal")
                self._mute -= 1
                xx += colw[c]
            yy += rowh
        return Box(x - 4, y - 4, W + 8, H + 8)

    def frame(self, x, y, w, h, sw=1.0, stroke=LINE, fill="#ffffff"):
        """Plain outline of the block a figure shows (no label chip; its name is written beside it).
        Recorded for the border-gap check."""
        self._frames.append((x, y, w, h, "frame"))
        self.rect(x, y, w, h, fill=fill, stroke=stroke, sw=sw)
        return Box(x, y, w, h)

    def check_gaps(self, gap=None):
        """Pairs of region / frame borders that run closer than `gap` (parallel edges whose spans overlap)."""
        gap = REGION_GAP if gap is None else gap
        bad = []
        fr = self._frames
        for i in range(len(fr)):
            for j in range(i + 1, len(fr)):
                a, b = fr[i], fr[j]
                ax0, ay0, ax1, ay1 = a[0], a[1], a[0] + a[2], a[1] + a[3]
                bx0, by0, bx1, by1 = b[0], b[1], b[0] + b[2], b[1] + b[3]
                xov = min(ax1, bx1) - max(ax0, bx0) > 0
                yov = min(ay1, by1) - max(ay0, by0) > 0
                for ea in (ax0, ax1):
                    for eb in (bx0, bx1):
                        if yov and abs(ea - eb) < gap - 1e-6:
                            bad.append((a[4], b[4], "x", round(ea, 1), round(eb, 1)))
                for ea in (ay0, ay1):
                    for eb in (by0, by1):
                        if xov and abs(ea - eb) < gap - 1e-6:
                            bad.append((a[4], b[4], "y", round(ea, 1), round(eb, 1)))
        return bad

    def portbar(self, x, y, w, h, text, fill=TAG_FILL, stroke=TAG_STROKE, color="#000000", size=9):
        """Interface bar with stacked letters (e.g. 'FROM LINK'), as on the reference overview."""
        letters = [c for c in text]
        self._cell(x, y, w, h, "<br>".join(f"<b>{escape(c)}</b>" if c != " " else "&nbsp;" for c in letters),
                   self._box_style(fill, stroke, 1, 0, None, h) + f"fontSize={size};fontColor={color};spacing=0;")
        self._mute += 1
        self.rect(x, y, w, h, fill=fill, stroke=stroke)
        lh = size * Diagram.FS * 1.15
        y0 = y + h / 2 - (len(letters) - 1) * lh / 2 + size * Diagram.FS * 0.35
        for i, c in enumerate(letters):
            self._t(x + w / 2, y0 + i * lh, c, size=size, weight="bold", color=color)
        self._mute -= 1
        return Box(x, y, w, h)

    def counter(self, x, y, w, h, name="Counter", sub=None, size=8.5):
        """Counter as a green box with the brown state line, as on the reference credit pages."""
        b = self.block(x, y, w, h, name, sub=sub, size=size, weight="normal", fill="#e6f2e5", stroke="#82b366")   # pale green (was #d5e8d4)
        self.items.append(f'<line x1="{x + w / 2:.1f}" y1="{y:.1f}" x2="{x + w / 2:.1f}" y2="{y + 5:.1f}" '
                          f'stroke="#994c00" stroke-width="1.5"/>')
        self.items.append(f'<line x1="{x + w / 2:.1f}" y1="{y + h - 5:.1f}" x2="{x + w / 2:.1f}" y2="{y + h:.1f}" '
                          f'stroke="#994c00" stroke-width="1.5"/>')
        return b

    # ---------------------------------------------------------------- cycle (flop) boundaries
    CUT_COLOUR = "#00897B"   # teal: visible on every fill, distinct from wires (black) and call-outs (red)
    CUT_WIDTH = 1.25
    CUT_DASH = "6 4"

    def cycle_cut(self, x, y0, y1, label=None, vertical=True, ext=16):
        """Flop boundary: a thin teal dashed line (6 4, 1.25 px) through the registers of one stage.
        Everything before the line is one clock cycle, everything after it the next. The line runs
        from y0 - ext to y1 + ext (or along x for vertical=False: x is then the y position and y0..y1 the
        x range). label (optional) is written at the top end, e.g. "C1"."""
        if vertical:
            pts = [(x, y0 - ext), (x, y1 + ext)]
        else:
            pts = [(y0 - ext, x), (y1 + ext, x)]
        self._edge(pts, None, self.CUT_COLOUR, self.CUT_WIDTH, self.CUT_DASH, jump=False)
        self._mute += 1
        d = " ".join(("M" if i == 0 else "L") + f"{a:.1f},{b:.1f}" for i, (a, b) in enumerate(pts))
        self.items.append(f'<path d="{d}" fill="none" stroke="{self.CUT_COLOUR}" stroke-width="{self.CUT_WIDTH}" '
                          f'stroke-dasharray="{self.CUT_DASH}"/>')
        if label:
            if vertical:
                self._t(x, y0 - ext - 3, label, size=7.5, weight="bold", color=self.CUT_COLOUR)
            else:
                self._t(y0 - ext - 3, x + 3, label, size=7.5, weight="bold", color=self.CUT_COLOUR, anchor="end")
        self._mute -= 1

    def flop(self, cx, cy, w=10, h=16, horizontal_wire=True):
        """A single register on a wire: small white box with the clock chevron on its bottom edge
        (for a horizontal wire) or its left edge (vertical wire). Draw the wire through (cx, cy)."""
        x, y = cx - w / 2, cy - h / 2
        if not horizontal_wire:
            w, h = h, w
            x, y = cx - w / 2, cy - h / 2
        self._cell(x, y, w, h, "", self._box_style("#f5f5f5", "#666666", 0.8, 0, None, h))
        self._mute += 1
        self.rect(x, y, w, h, fill="#f5f5f5", stroke="#666666", sw=0.8)
        if horizontal_wire:
            pts = f"{x:.1f},{y + h:.1f} {cx:.1f},{y + h - 5:.1f} {x + w:.1f},{y + h:.1f}"
        else:
            pts = f"{x:.1f},{y:.1f} {x + 5:.1f},{cy:.1f} {x:.1f},{y + h:.1f}"
        self.items.append(f'<polyline points="{pts}" fill="none" stroke="#666666" stroke-width="0.8"/>')
        self._mute -= 1
        return Box(x, y, w, h)

    # ---------------------------------------------------------------- state diagrams (circle style)
    FSM_FILL = "#eef3f8"       # plain, light: states are not a block colour
    FSM_STROKE = "#000000"

    def fsm_radius(self, names, size=8.5, codes=()):
        """Radius that fits the longest state name on the upper half of a split circle."""
        import math
        f = size * Diagram.FS
        tw = max([len(n) * f * 0.56 for n in names] + [len(c) * f * 0.52 for c in codes])
        if not codes:                            # name alone, centred: the circle just encloses it
            return round(1.08 * math.hypot(tw / 2 + 6, 0.75 * f), 1)
        return round(1.06 * math.hypot(tw / 2 + 5, 1.05 * f), 1)

    def fsm_state(self, cx, cy, r, name, code=None, size=8.5, fill=None):
        """A state: circle split by a horizontal line, name (italic) above it, encoding below it."""
        fill = fill or self.FSM_FILL
        f = size * Diagram.FS
        val = f"<i>{escape(name)}</i>" + (f"<br><br>{escape(code)}" if code else "")
        self._cell(cx - r, cy - r, 2 * r, 2 * r, val,
                   ("shape=lineEllipse;line=horizontal;perimeter=ellipsePerimeter;" if code else "ellipse;")
                   + f"whiteSpace=wrap;html=1;fillColor={fill};strokeColor={self.FSM_STROKE};strokeWidth=1;"
                   f"fontSize={size};spacing=0;", )
        self._mute += 1
        self.items.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}" '
                          f'stroke="{self.FSM_STROKE}" stroke-width="1"/>')
        if code:
            self.items.append(f'<line x1="{cx - r:.1f}" y1="{cy:.1f}" x2="{cx + r:.1f}" y2="{cy:.1f}" '
                              f'stroke="{self.FSM_STROKE}" stroke-width="1"/>')
            self._t(cx, cy - 0.42 * f, name, size=size, style="italic")
            self._t(cx, cy + 1.12 * f, code, size=size)
        else:
            self._t(cx, cy + 0.35 * f, name, size=size, style="italic")
        self._mute -= 1
        return (cx, cy, r)

    def _rot_text(self, qx, qy, ang, lines, size):
        """Lines of text centred on (qx, qy), rotated by ang degrees (both SVG and draw.io)."""
        import math
        f = size * Diagram.FS
        lh = f * 1.18
        k = len(lines)
        tw = max(len(t) for t in lines) * f * 0.52 + 4
        th = k * lh
        val = "<br>".join(escape(t) for t in lines)
        self._cell(qx - tw / 2, qy - th / 2, tw, th, val,
                   f"text;html=1;strokeColor=none;fillColor=none;align=center;verticalAlign=middle;"
                   f"fontSize={size};spacing=0;rotation={ang:.1f};")
        self._mute += 1
        a = math.radians(ang)
        for i, t in enumerate(lines):
            yl = (i - (k - 1) / 2) * lh + 0.34 * f
            x, y = qx - yl * math.sin(a), qy + yl * math.cos(a)
            self._t(x, y, t, size=size, rotate=round(ang, 1))
        self._mute -= 1

    def fsm_arc(self, a, b, label=None, bend=0.2, size=7.5, t=0.5, side=1, gap=5, ea=None, eb=None, via=None):
        """Curved transition from state a to state b (a, b = (cx, cy, r)); bend is the sideways offset of
        the control point as a fraction of the distance (positive = left of the direction a -> b). The
        condition follows the curve, on its outer side (side=-1: inner side), centred at parameter t.
        ea / eb override the angle (degrees) at which the arc leaves a / enters b."""
        import math
        (ax, ay, ra), (bx, by, rb) = a, b
        dx, dy = bx - ax, by - ay
        L = math.hypot(dx, dy)
        nx, ny = dy / L, -dx / L                    # left normal (screen y points down)
        cx, cy = (ax + bx) / 2 + nx * bend * L, (ay + by) / 2 + ny * bend * L
        if via is not None:                         # the curve passes through via at its middle
            cx, cy = 2 * via[0] - (ax + bx) / 2, 2 * via[1] - (ay + by) / 2

        def onc(x0, y0, r, tx, ty, ang):
            if ang is not None:
                return x0 + r * math.cos(math.radians(ang)), y0 - r * math.sin(math.radians(ang))
            d = math.hypot(tx - x0, ty - y0)
            return x0 + (tx - x0) * r / d, y0 + (ty - y0) * r / d
        p0 = onc(ax, ay, ra, cx, cy, ea)
        p2 = onc(bx, by, rb, cx, cy, eb)
        self._curve([p0, (cx, cy), p2])
        if label:
            self._curve_label(p0, (cx, cy), p2, label, size, t, side, gap)

    def fsm_loop(self, a, ang, label=None, size=7.5, spread=28, reach=1.15, side=1, gap=3):
        """Self transition: a loop on state a at angle ang (degrees, 0 = right, 90 = up)."""
        import math
        cx0, cy0, r = a
        u = lambda d: (math.cos(math.radians(d)), -math.sin(math.radians(d)))
        p0 = (cx0 + r * u(ang + spread)[0], cy0 + r * u(ang + spread)[1])
        p3 = (cx0 + r * u(ang - spread)[0], cy0 + r * u(ang - spread)[1])
        R = r * (1 + reach)
        c1 = (cx0 + R * u(ang + spread * 1.6)[0], cy0 + R * u(ang + spread * 1.6)[1])
        c2 = (cx0 + R * u(ang - spread * 1.6)[0], cy0 + R * u(ang - spread * 1.6)[1])
        self._curve([p0, c1, c2, p3])
        if label:
            f = size * Diagram.FS
            lines = label.split("\n")
            apex = 0.25 * r * math.cos(math.radians(spread)) + 0.75 * R * math.cos(math.radians(spread * 1.6))
            k = len(lines); th = k * f * 1.18
            tw = max(len(t) for t in lines) * f * 0.52
            ux, uy = u(ang)
            dd = apex + gap + abs(ux) * tw / 2 + abs(uy) * th / 2
            self._rot_text(cx0 + ux * dd, cy0 + uy * dd, 0, lines, size)

    def fsm_start(self, a, ang=180, text="reset", length=34, size=8):
        """Entry arrow into the reset state, with its word at the tail."""
        import math
        cx0, cy0, r = a
        ux, uy = math.cos(math.radians(ang)), -math.sin(math.radians(ang))
        tip = (cx0 + ux * r, cy0 + uy * r)
        tail = (cx0 + ux * (r + length), cy0 + uy * (r + length))
        if length > 1:
            self.line([tail, tip], sw=1)
        f = size * Diagram.FS
        if abs(ux) > abs(uy):
            self._t(tail[0] - (3 if ux < 0 else -3), tail[1] + 0.35 * f, text, size=size,
                    anchor="end" if ux < 0 else "start")
        else:
            self._t(tail[0], tail[1] + (-4 if uy < 0 else f + 2), text, size=size)

    def _curve(self, P):
        """Quadratic (3 points) or cubic (4 points) curve with an arrow head at the end."""
        import math
        ex, ey = P[-1]
        px, py = P[-2]
        L = math.hypot(ex - px, ey - py) or 1
        ux, uy = (ex - px) / L, (ey - py) / L
        ah, aw = 7.0, 2.8
        bx, by = ex - ux * ah, ey - uy * ah
        if len(P) == 3:
            d = f"M{P[0][0]:.1f},{P[0][1]:.1f} Q{P[1][0]:.1f},{P[1][1]:.1f} {bx:.1f},{by:.1f}"
        else:
            d = (f"M{P[0][0]:.1f},{P[0][1]:.1f} C{P[1][0]:.1f},{P[1][1]:.1f} {P[2][0]:.1f},{P[2][1]:.1f} "
                 f"{bx:.1f},{by:.1f}")
        self.items.append(f'<path d="{d}" fill="none" stroke="{LINE}" stroke-width="1"/>')
        self.items.append(f'<polygon points="{ex:.1f},{ey:.1f} {bx - uy * aw:.1f},{by + ux * aw:.1f} '
                          f'{bx + uy * aw:.1f},{by - ux * aw:.1f}" fill="{LINE}"/>')
        st = ("edgeStyle=none;curved=1;html=1;rounded=0;endArrow=classic;endFill=1;endSize=6;"
              f"strokeColor={LINE};strokeWidth=1;")
        self.cells.append(("e", [(round(x, 1), round(y, 1)) for x, y in P], st + f"fontFamily={DRAWIO_FONT};", [], 7.5))

    def _curve_label(self, p0, c, p2, label, size, t, side, gap):
        import math
        q = lambda a0, a1, a2: (1 - t) ** 2 * a0 + 2 * t * (1 - t) * a1 + t * t * a2
        mx, my = q(p0[0], c[0], p2[0]), q(p0[1], c[1], p2[1])
        tx = 2 * (1 - t) * (c[0] - p0[0]) + 2 * t * (p2[0] - c[0])
        ty = 2 * (1 - t) * (c[1] - p0[1]) + 2 * t * (p2[1] - c[1])
        T = math.hypot(tx, ty) or 1
        tx, ty = tx / T, ty / T
        # outer side = away from the chord (towards the control point); straight arcs: left of travel
        ox, oy = c[0] - (p0[0] + p2[0]) / 2, c[1] - (p0[1] + p2[1]) / 2
        n1 = (ty, -tx)
        if math.hypot(ox, oy) < 1e-6:
            nx, ny = n1
        else:
            nx, ny = (n1 if n1[0] * ox + n1[1] * oy > 0 else (-n1[0], -n1[1]))
        nx, ny = nx * side, ny * side
        ang = math.degrees(math.atan2(ty, tx))
        if ang > 90:
            ang -= 180
        elif ang < -90:
            ang += 180
        lines = label.split("\n")
        f = size * Diagram.FS
        th = len(lines) * f * 1.18
        off = th / 2 + gap
        self._rot_text(mx + nx * off, my + ny * off, ang, lines, size)

    def tag(self, x, y, w, h, name, size=8.5):
        """A neighbouring block outside the figure, as a small yellow tag."""
        return self.block(x, y, w, h, name, size=size, weight="normal", fill=TAG_FILL, stroke=TAG_STROKE)

    def bracket(self, x, y0, y1, opens="right", stub=8, depth=6, gap=None):
        """A curly brace grouping wire ends at x between y0 and y1. The brace keeps a gap from the wire
        ends (its tips sit gap units away from x), its middle points towards the tag, and a stub runs from
        the middle point to (x - stub) on the tag side, which is returned."""
        s = 1 if opens == "right" else -1
        g = gap if gap is not None else (4 if stub >= 12 else 3)
        bw = max(5.0, stub - g)                 # brace width (tips to point)
        xt = x - s * g                          # tips, next to the wire ends
        xc = xt - s * bw                        # middle point, towards the tag
        xm = (xt + xc) / 2
        ym = (y0 + y1) / 2
        r = min(bw / 2, (y1 - y0) / 4)
        d = (f"M{xt:.1f},{y0:.1f} Q{xm:.1f},{y0:.1f} {xm:.1f},{y0 + r:.1f} L{xm:.1f},{ym - r:.1f} "
             f"Q{xm:.1f},{ym:.1f} {xc:.1f},{ym:.1f} Q{xm:.1f},{ym:.1f} {xm:.1f},{ym + r:.1f} "
             f"L{xm:.1f},{y1 - r:.1f} Q{xm:.1f},{y1:.1f} {xt:.1f},{y1:.1f}")
        self.items.append(f'<path d="{d}" fill="none" stroke="{LINE}" stroke-width="1.3"/>')
        bx0 = min(xt, xc)
        self._cell(bx0, y0, bw, y1 - y0, "",
                   "shape=curlyBracket;whiteSpace=wrap;html=1;rounded=1;size=0.5;fillColor=none;"
                   f"strokeColor={LINE};strokeWidth=1.3;" + ("" if s == 1 else "flipH=1;"))
        tip = x - s * max(stub, g + bw)
        if abs(tip - xc) > 0.5:
            self.line([(xc, ym), (tip, ym)], arrow=None, sw=1.3)
        return (tip, ym)

    def vbar(self, x, y, w, h, name, fill=BLOCK_FILL, stroke=LINE, size=8.5, weight="bold"):
        """A tall bar (interface, slice or arbiter) with its name written bottom-to-top."""
        self._cell(x, y, w, h, f"<b>{escape(name)}</b>" if weight == "bold" else escape(name),
                   self._box_style(fill, stroke, 0.75, 0, None, h) + f"horizontal=0;fontSize={size};")
        self._mute += 1
        self.rect(x, y, w, h, fill=fill, stroke=stroke)
        self._t(x + w / 2 + size * Diagram.FS * 0.35, y + h / 2, name, size=size, weight=weight, rotate=-90)
        self._mute -= 1
        return Box(x, y, w, h)

    def wire(self, pts, name=None, width=None, num=None, arrow="end", bus=False, seg=None, pos=None,
             size=WIRE_LABEL, dash=None, color=LINE, width_at=14):
        """A named connection: the name sits on the wire, breaking it (on segment seg, default the
        longest, at fraction pos, default the middle of the free part), with the red call-out number
        num in front of it, and the width as a slash near the arrow head."""
        import math
        sw = 1.6 if bus else 0.8
        segs = list(zip(pts[:-1], pts[1:]))
        lens = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in segs]
        self._mute += 1
        self.line(pts, arrow=arrow, color=color, sw=sw, dash=dash)
        self._mute -= 1
        label = None
        if name or num is not None:
            k = seg if seg is not None else max(range(len(segs)), key=lambda i: lens[i])
            (ax, ay), (bx, by) = segs[k]
            L = lens[k] or 1
            lo = 8 if k == 0 and arrow in ("start", "both") else 2
            hi = L - ((width_at + 8) if (width is not None and k == len(segs) - 1) else
                      (8 if k == len(segs) - 1 and arrow in ("end", "both") else 2))
            p = ((lo + hi) / 2) / L if pos is None else pos
            lx, ly = ax + (bx - ax) * p, ay + (by - ay) * p
            vert = abs(bx - ax) < 0.5
            txt = name or ""
            nw = (len(str(num)) * 5.0 * Diagram.FS + 3) if num is not None else 0
            tw = len(txt) * size * Diagram.FS * 0.52 + nw + 3
            bg = self._bg(lx, ly)
            self._mute += 1
            if vert:
                self.rect(lx - size * Diagram.FS * 0.65, ly - tw / 2, size * Diagram.FS * 1.3, tw, fill=bg, stroke="none", sw=0)
                y0 = ly + tw / 2 - 1.5
                # baseline clear of the wire (and of a 1.6 bus stroke) by the descent of the text, so the
                # name does not touch the wire in print
                vo = 2.5 + 0.16 * size * Diagram.FS
                if num is not None:
                    self._t(lx - vo, y0 - nw / 2, str(num), size=8, weight="bold", color=CALLOUT, rotate=-90)
                self._t(lx - vo, y0 - nw - (tw - 3 - nw) / 2, txt, size=size, rotate=-90)
            else:
                self.rect(lx - tw / 2, ly - size * Diagram.FS * 0.65, tw, size * Diagram.FS * 1.3, fill=bg, stroke="none", sw=0)
                x0 = lx - tw / 2 + 1.5
                if num is not None:
                    self._t(x0 + nw / 2, ly - 2.5, str(num), size=8, weight="bold", color=CALLOUT)
                self._t(x0 + nw + (tw - 3 - nw) / 2, ly - 2.5, txt, size=size)
            self._mute -= 1
            dist = sum(lens[:k]) + math.hypot(lx - ax, ly - ay)
            v = (f'<font color="{CALLOUT}"><b>{num}</b></font> ' if num is not None else "") + escape(txt)
            label = (dist / max(sum(lens), 1) * 2 - 1, v, vert, bg)
        if not self._mute:
            self._edge(pts, arrow, color, sw, dash, [label] if label else [])
        if width is not None:
            (ax, ay), (bx, by) = pts[-2], pts[-1]
            L = math.hypot(bx - ax, by - ay) or 1
            t = max(0.0, 1 - width_at / L)
            wx, wy = ax + (bx - ax) * t, ay + (by - ay) * t
            self.line([(wx - 3, wy + 4), (wx + 3, wy - 4)], arrow=None, sw=0.8, color=color, jump=False)
            if abs(bx - ax) < 0.5:
                self.text(wx + 4, wy + 6, str(width), size=6, anchor="start")
            else:
                self.text(wx + 1, wy - 5, str(width), size=6, anchor="start")

    # ------------------------------------------------------------------ connections
    def line(self, pts, arrow="end", color=LINE, sw=0.8, dash=None, jump=True):
        """Orthogonal polyline through pts; arrow in 'end', 'start', 'both' or None."""
        if not self._mute:
            self._edge(pts, arrow, color, sw, dash, jump=jump)
        d = " ".join(("M" if i == 0 else "L") + f"{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
        ds = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{sw}"{ds}/>')
        if arrow in ("end", "both"):
            self._head(pts[-2], pts[-1], color)
        if arrow in ("start", "both"):
            self._head(pts[1], pts[0], color)

    def _head(self, a, b, color):
        (x0, y0), (x1, y1) = a, b
        import math
        ang = math.atan2(y1 - y0, x1 - x0)
        L, W = 6.0, 2.6
        p1 = (x1 - L * math.cos(ang) + W * math.sin(ang), y1 - L * math.sin(ang) - W * math.cos(ang))
        p2 = (x1 - L * math.cos(ang) - W * math.sin(ang), y1 - L * math.sin(ang) + W * math.cos(ang))
        self.items.append(
            f'<polygon points="{x1:.1f},{y1:.1f} {p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}" fill="{color}"/>')

    def callout(self, x, y, n):
        """A red call-out number centred at (x, y), on a white patch so it reads over a line."""
        s = str(n)
        F = Diagram.FS
        w = 5.2 * F * len(s) + 3
        bg = self._bg(x, y)
        self._cell(x - w / 2, y - 6 * F, w, 11 * F, f"<b>{s}</b>",
                   f"text;html=1;strokeColor=none;fillColor={bg};align=center;verticalAlign=middle;"
                   f"fontSize=9;fontColor={CALLOUT};spacing=0;")
        self._mute += 1
        self.rect(x - w / 2, y - 6 * F, w, 11 * F, fill=bg, stroke="none", sw=0)
        self._t(x, y + 3.2 * F, s, size=9, weight="bold", color=CALLOUT)
        self._mute -= 1

    def label(self, x, y, s, size=8, anchor="middle", style="normal", color="#000", weight="normal"):
        self.text(x, y, s, size=size, anchor=anchor, style=style, color=color, weight=weight)

    def legend_box(self, x, y, entries, size=8):
        """entries: list of (fill, text)."""
        for i, (fill, t) in enumerate(entries):
            self.rect(x, y + i * 14, 14, 10, fill=fill)
            self._t(x + 20, y + i * 14 + 8.5, t, size=size, anchor="start")

    # ------------------------------------------------------------------ draw.io
    @staticmethod
    def _box_style(fill, stroke, sw, rx, dash, h):
        st = (f"rounded={1 if rx else 0};whiteSpace=wrap;html=1;fillColor={fill if fill != 'none' else 'none'};"
              f"strokeColor={stroke if stroke != 'none' else 'none'};strokeWidth={sw};")
        if rx:
            st += f"arcSize={min(50, int(100 * rx / max(h, 1)))};absoluteArcSize=0;"
        if dash:
            st += "dashed=1;"
        return st

    def _cell(self, x, y, w, h, value, style, scaled=False):
        m = re.search(r"fillColor=([^;]+);strokeColor=([^;]+);", style)
        if m and self._is_neighbour(m.group(1), m.group(2)) and "shadow=1" not in style:
            style += "shadow=1;"
        if not scaled:
            style = re.sub(r"fontSize=([0-9.]+)", lambda m: f"fontSize={float(m.group(1)) * Diagram.FS:.1f}", style)
        self.cells.append(("v", round(x, 1), round(y, 1), round(w, 1), round(h, 1), value,
                           style + f"fontFamily={DRAWIO_FONT};"))

    def _edge(self, pts, arrow, color, sw, dash, labels=(), size=WIRE_LABEL, jump=True):
        a = {"end": ("none", "block"), "start": ("block", "none"), "both": ("block", "block"),
             None: ("none", "none")}[arrow]
        st = (f"edgeStyle=none;html=1;rounded=0;jumpStyle={'arc' if jump else 'none'};endArrow={a[1]};startArrow={a[0]};"
              f"endFill=1;startFill=1;endSize=5;startSize=5;strokeColor={color};strokeWidth={sw};")
        if dash:
            st += "dashed=1;" + (f"dashPattern={dash};" if isinstance(dash, str) and " " in dash else "")
        self.cells.append(("e", pts, st + f"fontFamily={DRAWIO_FONT};", list(labels), size))

    def drawio(self, name="Page-1"):
        out = []
        for i, c in enumerate(self.cells, start=2):
            if c[0] == "v":
                _, x, y, w, h, val, st = c
                out.append(f'<mxCell id="c{i}" value="{escape(val, {chr(34): "&quot;"})}" style="{st}" vertex="1" parent="1">'
                           f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
            else:
                _, pts, st, labels, size = c
                (x0, y0), (x1, y1) = pts[0], pts[-1]
                mids = "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in pts[1:-1])
                arr = f'<Array as="points">{mids}</Array>' if mids else ""
                out.append(f'<mxCell id="c{i}" value="" style="{st}" edge="1" parent="1">'
                           f'<mxGeometry relative="1" as="geometry">'
                           f'<mxPoint x="{x0}" y="{y0}" as="sourcePoint"/><mxPoint x="{x1}" y="{y1}" as="targetPoint"/>'
                           f'{arr}</mxGeometry></mxCell>')
                for k, (rel, val, vert, bg) in enumerate(labels):
                    out.append(f'<mxCell id="c{i}l{k}" value="{escape(val, {chr(34): "&quot;"})}" '
                               f'style="edgeLabel;html=1;align=center;verticalAlign=middle;resizable=0;points=[];'
                               f'fontSize={size * Diagram.FS:.1f};fontFamily={DRAWIO_FONT};labelBackgroundColor={bg};'
                               f'{"horizontal=0;" if vert else ""}" vertex="1" connectable="0" parent="c{i}">'
                               f'<mxGeometry x="{rel:.3f}" relative="1" as="geometry">'
                               + (f'<mxPoint x="{-(size * Diagram.FS * 0.6 + 2.5):.1f}" y="0" as="offset"/>' if vert else
                                  f'<mxPoint x="0" y="{-(size * Diagram.FS * 0.6 + 2.5):.1f}" as="offset"/>')
                               + '</mxGeometry></mxCell>')
        body = "\n".join(out)
        return (f'<mxfile host="app.diagrams.net">\n<diagram id="p1" name="{escape(name)}">\n'
                f'<mxGraphModel dx="{self.w}" dy="{self.h}" grid="0" gridSize="10" guides="1" page="1" '
                f'pageWidth="{int(self.w) + 20}" pageHeight="{int(self.h) + 20}" math="0" shadow="0">\n<root>\n'
                f'<mxCell id="0"/>\n<mxCell id="1" parent="0"/>\n{body}\n</root>\n</mxGraphModel>\n</diagram>\n</mxfile>\n')

    # ------------------------------------------------------------------ output
    def svg(self):
        body = "\n".join(self.items)
        vx, vy, vw, vh = getattr(self, "_view", (0, 0, self.w, self.h))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{vw:.1f}" height="{vh:.1f}" '
                f'viewBox="{vx:.1f} {vy:.1f} {vw:.1f} {vh:.1f}">\n'
                f'<rect data-bg="1" x="{vx:.1f}" y="{vy:.1f}" width="{vw:.1f}" height="{vh:.1f}" fill="#ffffff"/>\n'
                f'{body}\n</svg>\n')

    def save(self, path):
        """Write the SVG (used by the document) and, next to it, the editable draw.io source. Every figure
        gets a thin border BORDER_GAP units outside its drawing; the canvas is fitted to the border."""
        import subprocess
        import tempfile
        for b in self.check_gaps():
            print(f"  GAP {os.path.basename(path)}: {b[0]!r} / {b[1]!r} {b[2]} {b[3]} vs {b[4]}")
        with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as t:
            t.write(self.svg())
        py = os.path.expanduser("~/.local/opt/pwc-doc-toolchain/env/bin/python")
        out = subprocess.run([py, os.path.join(os.path.dirname(os.path.abspath(__file__)), "svgbbox.py"), t.name],
                             capture_output=True, text=True, check=True).stdout.split()
        os.unlink(t.name)
        bx, by, bw, bh = (float(v) for v in out)
        g = BORDER_GAP_PT / Diagram.print_scale(self.w, self.h)
        fx, fy, fw, fh = bx - g, by - g, bw + 2 * g, bh + 2 * g
        self.items.append(f'<rect x="{fx:.1f}" y="{fy:.1f}" width="{fw:.1f}" height="{fh:.1f}" fill="none" '
                          f'stroke="{BORDER_COLOUR}" stroke-width="1"/>')
        self.cells.insert(0, ("v", round(fx, 1), round(fy, 1), round(fw, 1), round(fh, 1), "",
                              f"rounded=0;whiteSpace=wrap;html=1;fillColor=none;strokeColor={BORDER_COLOUR};strokeWidth=1;"
                              f"fontFamily={DRAWIO_FONT};"))
        self._view = (fx - 1, fy - 1, fw + 2, fh + 2)
        with open(path, "w") as f:
            f.write(self.svg())
        src = path[:-4] + ".drawio"
        with open(src, "w") as f:
            f.write(self.drawio(os.path.basename(path)[:-4]))


class Box:
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h

    @property
    def l(self): return self.x

    @property
    def r(self): return self.x + self.w

    @property
    def t(self): return self.y

    @property
    def b(self): return self.y + self.h

    @property
    def cx(self): return self.x + self.w / 2

    @property
    def cy(self): return self.y + self.h / 2

    def at(self, side, f=0.5):
        """Point on a side ('l','r','t','b') at fraction f along it."""
        if side == "l": return (self.l, self.y + f * self.h)
        if side == "r": return (self.r, self.y + f * self.h)
        if side == "t": return (self.x + f * self.w, self.t)
        if side == "b": return (self.x + f * self.w, self.b)
