"""Aligned labels for groups of parallel wires (shared by the OpenIOMMU and ChiselAIA uArch figure kits).

User request (2026-12-21): "in all figures of IOMMU and AIA, can we have some alignment in signals in diagrams".

A group is a set of parallel wires drawn next to each other: a bundle, a request / acknowledge pair, a stack of
rows. In a group
  * the red call-out numbers stand in one column,
  * the signal names start on one common line (horizontal wires: one x; vertical wires, whose names read
    bottom-to-top: one y, so the rotated names share one baseline height),
  * the width marks (45 degree slash and width) stand in one column, by one rule:
      widths="column" (default): one column at the end of the group where its FIRST wire is consumed (draw
          the request of a request / acknowledge pair first; the acknowledge then carries its width at its
          source end, in the same column),
      widths="consumer": near the consumer of each wire, one column per direction (rule 3.4 as before),
      widths=None: where the figure script put them.
    When the names of the group do not all fit beside the width column chosen by "column", the column is tried
    at the other end of the group, then near the consumers ("consumer"); the first plan in which every name
    finds the common start is kept (fallback=False keeps the first plan).

Use: the script's wire calls stay as they are; a "with" is put around the wires of one group.

    with d.align():                       # drawn together when the block is left
        wire(d, [...], "translate_req_*", 105, num=1, bus=True)
        wire(d, [...], "translate_ack_*", 119, num=1, bus=True)

    with d.align("cfg"):                  # a named group stays open (wires can join it later) and is drawn
        ...                               # by align_flush(), which key_panel() and save() call themselves

Options of align(): widths ("column" | "consumer" | None); wend ("left" | "right" | "top" | "bottom": the end
of the group that holds the width column, instead of the consumer end of its first wire); start (fix the common start of the names: x of
horizontal wires, y of the lower end of vertical ones); start_from (key of a group drawn before: its start
is the preferred start of this group, for two groups whose names should start on one line: the names, not the
call-outs, are lined up); wat (fix the coordinate of the width column);
fallback (default True, see above); pad (clearance of the names from other lines, default PAD); npad (clearance of the width numbers,
default 0.2 em); report (print the pitch of a group whose
wires are not evenly spaced); debug (print the free places found).
Extra wire() keyword inside a group: wseg=k puts the width mark on segment k (default: the last one), for a
wire whose width is drawn on another segment than the one that reaches the consumer.

Placement. The labels are laid out from the real width of their text (Carlito metrics, at the size the figure
prints it), so the columns are exact. Every label and width mark keeps clear of everything already drawn
(lines, arrowheads, block and region edges, title chips, texts) and of the other wires of the group: the
common start is the free position nearest to the median of the positions the script asked for; the width
column is the free position nearest to the consumer end. Draw a group after the lines that cross it (named
groups are drawn at the end) so that it sees them. Wire coordinates are never changed (nothing is re-routed).
A name sits above its horizontal wire / left of its vertical wire, with its descenders clear of the wire.
The .drawio gets the labels as text cells (number, name, width) and the wires as edges.

Mixed in under KeyMixin (class KeyMixin(AlignMixin)), so the text sizing of KeyMixin and of the figure scripts
applies unchanged: a recorded wire keeps the kit text factor that was active when the script drew it, and is
drawn again under that factor.
"""
import contextlib
import math
import os
import re
import statistics

from PIL import ImageFont

import svgdiag
from svgdiag import Diagram, CALLOUT, LINE

HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.normpath(os.path.join(HERE, "..", "..", "fonts"))
NBSP = "\u00a0"
PAD = 1.5               # clearance (canvas units) between a label and anything else
_fonts = {}


# ---------------------------------------------------------------------- upright call-outs (rule 6.13)
# User (2026-12-21): the red call-out number on a vertical wire was rotated with the wire name, so "8" read like
# an infinity sign and "6" / "9" were ambiguous. A call-out number is always printed upright. On a vertical wire
# it stands where the rotated number stood (at the lower end of the rotated name), centred on that slot along the
# wire, its right edge on the name's baseline (the wire side), so it keeps the clearance of the name from the
# wire. The kit's rotated call-out (Diagram.wire) is turned upright here (Diagram._t) and gets its own draw.io
# text cell; the wire's draw.io label then keeps only the name. Aligned groups place their numbers themselves
# (_align_label): upright, one row at the common start of the group.
_kit_t = Diagram._t


def _callout_t(self, x, y, s, size=9, weight="normal", anchor="middle", color="#000", style="normal",
               rotate=None):
    if rotate != -90 or color != CALLOUT:
        return _kit_t(self, x, y, s, size, weight, anchor, color, style, rotate)
    fsz = size * Diagram.FS
    w, asc, _ = _ext(str(s), fsz, weight == "bold")
    c = {"start": y - w / 2, "end": y + w / 2}.get(anchor, y)      # centre of the rotated slot along the wire
    # The upright digit is taller than the rotated one was long: where the slot ends at a line or a label (a corner
    # of the wire, a crossing, a block edge), the number moves along the wire to the nearest free place, within
    # 0.4 em; where the name fills its segment and leaves no such place, the number stands beside the start of the
    # name (left of it, the name between the number and the wire, nothing else between them).
    obs = _obstacles(self.items)

    def free(xr, cc):
        b = (xr - w - PAD, cc - asc / 2 - PAD, x + 0.5, cc + asc / 2 + PAD)
        return not any(o[2] > b[0] and o[0] < b[2] and o[3] > b[1] and o[1] < b[3] for o in obs)
    n4 = int(0.4 * fsz / 0.25)
    cands = [(x, c)] + [(x, c + d) for k in range(1, n4 + 1) for d in (-k * 0.25, k * 0.25)]
    xb = x - 1.05 * fsz                             # beside the name: past its band (about 0.8 em) and a gap
    cands += [(xb, c - k * 0.25) for k in range(0, int(1.2 * fsz / 0.25) + 1)] + \
             [(xb, c + k * 0.25) for k in range(1, n4 + 1)]
    x, c = next((q for q in cands if free(*q)), (x, c))
    m = self._mute
    self._mute = 0                                  # the upright number is its own draw.io text cell
    try:
        _kit_t(self, x, c + asc / 2, s, size, weight, "end", color, style, None)
    finally:
        self._mute = m


_CALLOUT_LABEL = re.compile(r'^<font color="' + re.escape(CALLOUT) + r'"><b>[^<]*</b></font>\s*')
_kit_edge_co = Diagram._edge


def _callout_edge(self, pts, arrow, color, sw, dash, labels=(), *a, **k):
    """The draw.io label of a vertical wire without its call-out (drawn upright as a text cell by _callout_t)."""
    out = []
    for lb in labels or ():
        if lb and lb[2] and _CALLOUT_LABEL.match(lb[1]):
            v = _CALLOUT_LABEL.sub("", lb[1])
            if not v:
                continue
            lb = (lb[0], v, *lb[2:])
        out.append(lb)
    return _kit_edge_co(self, pts, arrow, color, sw, dash, out, *a, **k)


if not getattr(Diagram, "_callout_installed", False):
    Diagram._t = _callout_t
    Diagram._edge = _callout_edge
    Diagram._callout_installed = True


def _font(bold):
    if bold not in _fonts:
        _fonts[bold] = ImageFont.truetype(os.path.join(FONT_DIR, "Carlito-Bold.ttf" if bold else
                                                       "Carlito-Regular.ttf"), 1000)
    return _fonts[bold]


def _ext(s, size, bold=False):
    """(width, ascent, descent) of s set at `size` (ascent and descent from the baseline, both >= 0)."""
    x0, y0, x1, y1 = _font(bold).getbbox(s, anchor="ls")
    return _font(bold).getlength(s) * size / 1000.0, max(0, -y0) * size / 1000.0, max(0, y1) * size / 1000.0


# ---------------------------------------------------------------------- obstacles (what is already drawn)
_A = lambda tag, n: (re.search(r'\b' + n + r'="([^"]*)"', tag) or [None, None])[1]


def _path_points(d, runs=False):
    """Points of an SVG path (absolute and relative M L H V Q C S T A Z): end points, control points, and for an
    arc the corners of the box of its radii around the chord (a safe outline). With runs: the list of the
    point runs of a path of straight segments (one run per M), or None if the path has curves."""
    if runs and re.search(r"[QCSTAqcsta]", d):
        return None
    out_runs = []
    toks = re.findall(r"[MLHVQCSTAZmlhvqcstaz]|-?(?:[0-9]*\.[0-9]+|[0-9]+)(?:e-?[0-9]+)?", d)
    npar = dict(M=2, L=2, H=1, V=1, Q=4, C=6, S=4, T=2, A=7, Z=0)
    pts, cx, cy, i, cmd = [], 0.0, 0.0, 0, None
    while i < len(toks):
        t = toks[i]
        if t.isalpha():
            cmd, i = t, i + 1
            if cmd in "Zz":
                if out_runs and out_runs[-1]:           # close: back to the start of the run
                    cx, cy = out_runs[-1][0]
                    out_runs[-1].append((cx, cy))
                continue
        if cmd is None or cmd in "Zz":
            i += 1
            continue
        n = npar[cmd.upper()]
        try:
            v = [float(x) for x in toks[i:i + n]]
        except ValueError:
            break
        if len(v) < n:
            break
        i += n
        rel = cmd.islower()
        C = cmd.upper()
        ox, oy = (cx, cy) if rel else (0.0, 0.0)
        if C == "H":
            cx = v[0] + (cx if rel else 0.0)
        elif C == "V":
            cy = v[0] + (cy if rel else 0.0)
        elif C == "A":
            rx, ry = abs(v[0]), abs(v[1])
            nx, ny = v[5] + ox, v[6] + oy
            mx, my = (cx + nx) / 2, (cy + ny) / 2
            pts += [(mx - rx, my - ry), (mx + rx, my + ry)]
            cx, cy = nx, ny
        else:
            for k in range(0, n, 2):
                pts.append((v[k] + ox, v[k + 1] + oy))
            cx, cy = v[n - 2] + ox, v[n - 1] + oy
            if C == "M":
                cmd = "l" if rel else "L"
                out_runs.append([])
        if C in "HV":
            pts.append((cx, cy))
        if runs:
            if not out_runs:
                out_runs.append([])
            out_runs[-1].append((cx, cy))
    return out_runs if runs else pts


def _obstacles(items):
    """Boxes (x0, y0, x1, y1) of everything drawn: line segments (thin boxes), arrowheads, dots, chips, texts."""
    out = []
    for it in items:
        tag = it[1:it.find(" ")] if it.startswith("<") else ""
        try:
            if tag == "path":
                if _A(it, "stroke") in (None, "none") and _A(it, "fill") in (None, "none"):
                    continue
                d = _A(it, "d")
                rs = _path_points(d, runs=True)
                if rs is not None:                      # straight segments: one thin box each
                    for pts in rs:
                        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                            out.append((min(ax, bx) - .4, min(ay, by) - .4, max(ax, bx) + .4, max(ay, by) + .4))
                else:                                   # curves, arcs: their outline as one box per path
                    pts = _path_points(d)
                    if pts:
                        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                        out.append((min(xs), min(ys), max(xs), max(ys)))
            elif tag == "line":
                x1, y1, x2, y2 = (float(_A(it, k)) for k in ("x1", "y1", "x2", "y2"))
                out.append((min(x1, x2) - .4, min(y1, y2) - .4, max(x1, x2) + .4, max(y1, y2) + .4))
            elif tag in ("polygon", "polyline"):
                v = [float(t) for t in re.findall(r"-?[0-9.]+", _A(it, "points"))]
                out.append((min(v[0::2]), min(v[1::2]), max(v[0::2]), max(v[1::2])))
            elif tag == "circle":
                cx, cy, r = (float(_A(it, k)) for k in ("cx", "cy", "r"))
                out.append((cx - r, cy - r, cx + r, cy + r))
            elif tag == "rect":
                if _A(it, "data-bg"):
                    continue
                x, y, w, h = (float(_A(it, k)) for k in ("x", "y", "width", "height"))
                st, fl = _A(it, "stroke"), _A(it, "fill")
                if st not in (None, "none"):            # outline: four thin boxes
                    out += [(x - .4, y - .4, x + w + .4, y + .4), (x - .4, y + h - .4, x + w + .4, y + h + .4),
                            (x - .4, y - .4, x + .4, y + h + .4), (x + w - .4, y - .4, x + w + .4, y + h + .4)]
                elif fl not in (None, "none") and w < 400 and h < 400:   # chip, patch
                    out.append((x, y, x + w, y + h))
            elif tag == "text":
                t = re.sub(r"<[^>]+>", "", it[it.find(">") + 1:]).replace("&amp;", "&").replace("&lt;", "<") \
                    .replace("&gt;", ">").strip()
                if not t:
                    continue
                x, y, fs = float(_A(it, "x")), float(_A(it, "y")), float(_A(it, "font-size"))
                w, asc, des = _ext(t, fs, _A(it, "font-weight") == "bold")
                anc = _A(it, "text-anchor") or "start"
                x0 = x - w / 2 if anc == "middle" else (x - w if anc == "end" else x)
                b = [x0, y - asc, x0 + w, y + des]
                if _A(it, "dominant-baseline") == "middle":
                    b[1] += asc / 2; b[3] += asc / 2
                tr = _A(it, "transform") or ""
                if "rotate(-90" in tr:                  # (dx, dy) -> (dy, -dx) about (x, y)
                    b = [x + (b[1] - y), y - (b[2] - x), x + (b[3] - y), y - (b[0] - x)]
                out.append(tuple(b))
        except (TypeError, ValueError):
            continue
    return out


def _free(lo, hi, L, boxes, band, vert, pad=None):
    """Free intervals of the start s of a run [s, s + L] (along x, or along y for vert) in [lo, hi], given the
    obstacle boxes and the band (c0, c1) the run occupies across the wire."""
    if hi < lo:
        return []
    cuts = []
    for x0, y0, x1, y1 in boxes:
        a0, a1, c0, c1 = (y0, y1, x0, x1) if vert else (x0, x1, y0, y1)
        pd = PAD if pad is None else pad
        if c1 <= band[0] - pd or c0 >= band[1] + pd:
            continue
        cuts.append((a0 - L - pd, a1 + pd))
    iv = [(lo, hi)]
    for c0, c1 in cuts:
        nxt = []
        for a, b in iv:
            if c1 <= a or c0 >= b:
                nxt.append((a, b))
                continue
            if c0 > a:
                nxt.append((a, c0))
            if c1 < b:
                nxt.append((c1, b))
        iv = nxt
    return iv


def _meet(a, b):
    out = []
    for p0, p1 in a:
        for q0, q1 in b:
            lo, hi = max(p0, q0), min(p1, q1)
            if lo <= hi:
                out.append((lo, hi))
    return out


def _union(a, b):
    iv = sorted(a + b)
    out = []
    for p, q in iv:
        if out and p <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], q))
        else:
            out.append((p, q))
    return out


def _nearest(iv, v):
    best = None
    for a, b in iv:
        c = min(max(v, a), b)
        if best is None or abs(c - v) < abs(best - v):
            best = c
    return best


def _numbox(r, p, side, c, vert):
    """Box of the width number of r for a slash at p on its wire at c (across), on side +1 / -1."""
    if not vert:
        x0 = p + 1 if side > 0 else p - 1 - r.ww
        return (x0, c - 5 - r.wasc, x0 + r.ww, c - 5 + r.wdes)
    x0 = c + 4 if side > 0 else c - 4 - r.ww
    return (x0, p + 6 - r.wasc, x0 + r.ww, p + 6 + r.wdes)


class _Rec:
    """One recorded wire call."""

    def __init__(self, d, pts, name, width, num, arrow, bus, seg, pos, size, dash, color, width_at, wseg, kw):
        self.pts = [tuple(p) for p in pts]
        self.name = name or ""
        self.num = None if num is None else str(num).replace(NBSP, "")
        self.width, self.arrow, self.bus, self.seg, self.pos = width, arrow, bus, seg, pos
        self.size, self.dash, self.color, self.width_at, self.kw = size, dash, color, width_at, kw
        self.fs = Diagram.FS                       # kit text factor active when the script drew the wire
        self.line = d.__dict__.get("line")         # an instance override of line() (arc jumps), if any
        self.segs = list(zip(self.pts[:-1], self.pts[1:]))
        lens = [abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in self.segs]
        self.k = seg if seg is not None else max(range(len(self.segs)), key=lambda i: lens[i])
        self.wk = (wseg % len(self.segs)) if wseg is not None else len(self.segs) - 1
        self.vert = self._isv(self.k)
        self.labelled = bool(self.name) or self.num is not None

    def buskw(self):
        """bus= only when the script gave it, so the figure's own wire() default applies otherwise."""
        return {} if self.bus is None else {"bus": self.bus}

    def _isv(self, i):
        (ax, ay), (bx, by) = self.segs[i]
        return abs(bx - ax) < 0.5

    def ends(self, i):
        """(lo, hi, arrow at lo, arrow at hi, lo is a wire end, hi is a wire end) of segment i along its axis."""
        (ax, ay), (bx, by) = self.segs[i]
        v = self._isv(i)
        a, b = (ay, by) if v else (ax, bx)
        arr_a = i == 0 and self.arrow in ("start", "both")
        arr_b = i == len(self.segs) - 1 and self.arrow in ("end", "both")
        end_a, end_b = i == 0, i == len(self.segs) - 1
        if a <= b:
            return a, b, arr_a, arr_b, end_a, end_b
        return b, a, arr_b, arr_a, end_b, end_a


class _Group:
    """Context object of one group; can be entered several times."""

    def __init__(self, d, key, g, anon):
        self.d, self.key, self.g, self.anon = d, key, g, anon

    def __enter__(self):
        self.d.__dict__.setdefault("_align_stack", []).append(self.key)
        return self

    def __exit__(self, *exc):
        self.d._align_stack.pop()
        if self.anon:
            self.d._align_draw(self.d._align_groups.pop(self.key), self.key)
        return False


class AlignMixin:
    """Groups of aligned wire labels; see the module text."""

    _ALIGN_DEFAULTS = dict(widths="column", wend=None, start=None, wat=None, pad=None, npad=None, start_from=None,
                           fallback=True, report=False, debug=False)

    # ------------------------------------------------------------------ API
    def align(self, key=None, **opts):
        """A group (see the module text). Anonymous: drawn when its "with" block is left. Named (key): the
        returned object can be entered again ("with G:" several times, or G.__enter__() / G.__exit__()) and
        the group is drawn by align_flush()."""
        groups = self.__dict__.setdefault("_align_groups", {})
        if key is None:
            key = ("anon", id(opts), len(groups))
        g = groups.setdefault(key, {"recs": [], "opts": dict(self._ALIGN_DEFAULTS)})
        g["opts"].update(opts)
        return _Group(self, key, g, anon=key[0] == "anon" if isinstance(key, tuple) else False)

    def _ahl(self):
        """Canvas length of an arrowhead (the kit's 6; ArrowMixin in keypanel.py gives the printed size)."""
        return 6.0

    def align_flush(self):
        groups = self.__dict__.get("_align_groups", {})
        for key in list(groups):
            self._align_draw(groups.pop(key), key)

    def save(self, path):
        self.align_flush()
        return super().save(path)

    def wire(self, pts, name=None, width=None, num=None, arrow="end", bus=None, seg=None, pos=None,
             size=svgdiag.WIRE_LABEL, dash=None, color=LINE, width_at=14, wseg=None, **kw):
        # bus=None: not given by the script, so the figure's own wire() (next in the MRO) keeps its bus default
        # (e.g. "more than one bit is a bus"); passing bus=False here would override it.
        if bus is not None:
            kw["bus"] = bus
        stack = self.__dict__.get("_align_stack")
        if not stack:
            if wseg is not None:
                print(f"  ALIGN: wseg of {name!r} is used only inside a group")
            return super().wire(pts, name, width, num, arrow=arrow, seg=seg, pos=pos, size=size,
                                dash=dash, color=color, width_at=width_at, **kw)
        self._align_groups[stack[-1]]["recs"].append(
            _Rec(self, pts, name, width, num, arrow, kw.pop("bus", None), seg, pos, size, dash, color, width_at, wseg, kw))

    # ------------------------------------------------------------------ helpers
    @contextlib.contextmanager
    def _align_ctx(self, r):
        fs0, had = Diagram.FS, "line" in self.__dict__
        old = self.__dict__.get("line")
        Diagram.FS = r.fs
        if r.line is not None:
            self.line = r.line
        elif had:
            del self.line
        try:
            yield
        finally:
            Diagram.FS = fs0
            if had:
                self.line = old
            elif "line" in self.__dict__:
                del self.line

    def _align_size(self, s, size, bold=False):
        """Font size at which this figure prints s (every text-size override applied)."""
        n = len(self.items)
        self._mute += 1
        try:
            self._t(0, 0, s, size, weight="bold" if bold else "normal")
        finally:
            self._mute -= 1
        item = self.items[n:]
        del self.items[n:]
        return float(re.search(r'font-size="([0-9.]+)"', item[-1]).group(1))

    # ------------------------------------------------------------------ layout of one group
    @staticmethod
    def _align_try(rs, v, dirn, sides, nrows, vert, across):
        """Place the width marks of rs at v (rows: v, v - step, ... towards the inside); True if they fit."""
        boxes = []
        for r in sorted(rs, key=lambda q: across(q, q.wk)):
            c = across(r, r.wk)
            step = (r.wasc + r.wdes + 0.5 * r.wfs + 4) if vert else (r.ww + 10)
            done = False
            for k in range(nrows):
                p = v - k * step * dirn
                for sd in sides:
                    if not any(a_ - 1e-6 <= p <= b_ + 1e-6 for a_, b_ in r.wf[sd]):
                        continue
                    nb = _numbox(r, p, sd, c, vert)
                    sl = (c - 3, p - 4, c + 3, p + 4) if vert else (p - 3, c - 4, p + 3, c + 4)
                    def hit(bb, q, g):
                        return not (bb[2] + g <= q[0] or q[2] + g <= bb[0] or bb[3] + g <= q[1] or q[3] + g <= bb[1])
                    if any(hit(bb, q, 0.3 * r.wfs if (kb == kq == "n") else PAD)
                           for kq, q in boxes for kb, bb in (("n", nb), ("s", sl))):
                        continue
                    r.wside, r.wp = sd, p
                    boxes += [("n", nb), ("s", sl)]
                    done = True
                    break
                if done:
                    break
            if not done:
                return False
        return True

    def _align_draw(self, g, key=None):
        recs, o = g["recs"], g["opts"]
        if not recs:
            return
        lab = [r for r in recs if r.labelled]
        vert = statistics.mode([r.vert for r in (lab or recs)])
        odd = [r for r in lab if r.vert != vert]
        for r in odd:
            print(f"  ALIGN: {r.name or r.num!r} is not parallel to its group; drawn on its own")
        lab = [r for r in lab if r.vert == vert]
        odd0 = list(odd)

        # ---- text sizes and extents
        for r in recs:
            with self._align_ctx(r):
                r.nfs = self._align_size(r.num, 8, True) if r.num is not None else 0.0
                r.mfs = self._align_size(r.name, r.size) if r.name else 0.0
                r.wfs = self._align_size(str(r.width), 6) if r.width is not None else 0.0
            r.nw, r.nasc, r.ndes = _ext(r.num, r.nfs, True) if r.num is not None else (0.0, 0.0, 0.0)
            r.mw, r.masc, r.mdes = _ext(r.name, r.mfs) if r.name else (0.0, 0.0, 0.0)
            r.ww, r.wasc, r.wdes = _ext(str(r.width), r.wfs) if r.width is not None else (0.0, 0.0, 0.0)
        fsl = max([r.mfs for r in lab] + [r.nfs for r in lab] + [1.0])
        des = max([max(r.ndes, r.mdes) for r in lab] + [0.0])
        asc = max([max(r.nasc, r.masc) for r in lab] + [0.0])
        off = max(2.5, des + 1.8)                    # baseline of a name from its wire: descenders stay clear
        # the call-out column along the wire: the number's width (horizontal wires) or, as it stands upright on a
        # vertical wire (rule 6.13), its height
        numcol = max([(r.nasc if vert else r.nw) for r in lab if r.num is not None] + [0.0])
        # one space between the number column and the names (an upright number on a vertical wire is measured by
        # its ink height, without side bearings: a slightly smaller gap reads the same)
        ngap = ((0.25 if vert else 0.3) * fsl) if numcol else 0.0
        for r in lab:
            r.L = (numcol + ngap + r.mw) if r.name else (r.nasc if vert else r.nw)
            r.off = off if r.name else max(2.5, r.ndes + 1.8)   # a call-out alone has no descenders
            r.vasc, r.vdes = (asc, des) if r.name else (r.nasc, 0.0)   # across band of the names (vertical)

        # ---- obstacles: everything drawn so far, and the segments of the group's own wires
        base = _obstacles(self.items)
        for g2 in self.__dict__.get("_align_groups", {}).values():   # wires of groups not drawn yet
            for q in g2["recs"]:
                for (ax, ay), (bx, by) in q.segs:
                    base.append((min(ax, bx) - .4, min(ay, by) - .4, max(ax, bx) + .4, max(ay, by) + .4))
        own = {}
        for r in recs:
            own[id(r)] = []
            for i, ((ax, ay), (bx, by)) in enumerate(r.segs):
                own[id(r)].append((i, (min(ax, bx) - .4, min(ay, by) - .4, max(ax, bx) + .4, max(ay, by) + .4)))

        def others(r, skip_seg=None):
            """Obstacles for a mark on wire r: drawn items, other wires of the group, r's other segments."""
            out = list(base)
            for q in recs:
                for i, b in own[id(q)]:
                    if q is r and i == skip_seg:
                        continue
                    out.append(b)
            return out

        def across(r, i):
            (ax, ay), (bx, by) = r.segs[i]
            return ax if r._isv(i) else ay

        # ---- plans for the width marks, tried in turn until every name of the group finds one common start:
        #   the rule asked for; for "column": the column at the other end of the group, then one column per
        #   direction near the consumers (rule 3.4). The last plan is kept even if some names do not fit.
        mode0 = o.get("widths")
        plans = [(mode0, o.get("wend"), False)]
        if mode0 == "column" and o.get("fallback", True):
            plans += [("column", o.get("wend"), True), ("consumer", None, False)]
        for attempt, (mode, wend_opt, flip) in enumerate(plans):
            final = attempt == len(plans) - 1
            for r in recs:
                r.wdir, r.own_start = None, None
            odd = list(odd0)
            # ---- width column
            wcol, wset, wfail = {}, [], False
            if mode:
                for r in recs:
                    if r.width is None:
                        continue
                    if r._isv(r.wk) != vert:
                        print(f"  ALIGN: width of {r.name or r.num!r} is on a segment not parallel to the group; kept")
                        continue
                    wset.append(r)
                if wset:
                    def fwd(r):
                        (ax, ay), (bx, by) = r.segs[r.wk]
                        a, b = (ay, by) if vert else (ax, bx)
                        return 1 if b > a else -1         # +1: the segment runs towards the larger coordinate
                    we = wend_opt                        # "left"/"top" = smaller coordinate, "right"/"bottom" = larger
                    lead = fwd(wset[0]) if we is None else (1 if we in ("right", "bottom") else -1)
                    if flip:
                        lead = -lead
                    for r in wset:
                        r.wdir = lead if mode == "column" else fwd(r)
                    for dirn in sorted({r.wdir for r in wset}):
                        rs = [r for r in wset if r.wdir == dirn]
                        iv = None
                        for r in rs:
                            lo, hi, arr_lo, arr_hi, _, _ = r.ends(r.wk)
                            c = across(r, r.wk)
                            # the mark at position p: slash p +- e along the wire (across: +-4 / +-3);
                            #   horizontal: number from p + 1 to p + 1 + ww, baseline 5 above the wire
                            #   vertical:   number right of the wire from x + 4, baseline at p + 6
                            AH = self._ahl() + 1          # clear of the arrowhead (ArrowMixin: printed size)
                            hl, hh = (AH if arr_lo else 3), (AH if arr_hi else 3)
                            obs = others(r, r.wk)
                            if not vert:
                                e = 3.0
                                band_s = (c - 4, c + 4)
                                band_n = (c - 5 - r.wasc, c - 5 + r.wdes)
                                pmin, pmax = lo + e + hl, hi - e - hh
                                # the number keeps clear of the arrowhead too (not only the slash)
                                sides = {1: (1.0, r.ww, band_n, pmin, min(pmax, hi - 1 - r.ww - hh)),
                                         -1: (-1.0 - r.ww, r.ww, band_n, max(pmin, lo + 1 + r.ww + hl), pmax)}
                            else:
                                e = 4.0
                                band_s = (c - 3, c + 3)
                                n0, nL = 6 - r.wasc, r.wasc + r.wdes
                                pmin = max(lo + e + hl, lo + r.wasc - 6 + hl)
                                pmax = min(hi - e - hh, hi - 6 - r.wdes - hh)
                                sides = {1: (n0, nL, (c + 4, c + 4 + r.ww), pmin, pmax),
                                         -1: (n0, nL, (c - 4 - r.ww, c - 4), pmin, pmax)}
                            f1 = [(a_ + e, b_ + e) for a_, b_ in _free(pmin - e, pmax - e, 2 * e, obs, band_s, vert)]
                            r.wf = {}
                            for sd, (n0_, nL_, band_, p0, p1) in sides.items():
                                f2 = [(a_ - n0_, b_ - n0_) for a_, b_ in _free(p0 + n0_, p1 + n0_, nL_, obs, band_, vert,
                                                                               o.get("npad") or max(PAD, 0.2 * r.wfs))]
                                r.wf[sd] = _meet(f1, f2)
                            if o.get("debug"):
                                print(f"  ALIGN debug width {r.name!r}: p in [{pmin:.1f}, {pmax:.1f}] right {r.wf[1]} "
                                      f"left {r.wf[-1]}")
                            fr = _union(r.wf[1], r.wf[-1])
                            iv = fr if iv is None else _meet(iv, fr)
                        want = o.get("wat")
                        if want is None:
                            want = 1e9 if dirn > 0 else -1e9
                        # candidates: the free places nearest to the wanted end first; the numbers of the group
                        # must not touch each other either (greedy choice of the side of each number)
                        cands = []
                        for a_, b_ in iv or []:
                            v = b_ if dirn > 0 else a_
                            while a_ - 1e-6 <= v <= b_ + 1e-6 and len(cands) < 4000:
                                cands.append(v)
                                v += -1.0 if dirn > 0 else 1.0
                        if o.get("wat") is not None:
                            cands.sort(key=lambda v: abs(v - want))
                        else:
                            cands.sort(key=lambda v: -v * dirn)
                        pick = None
                        # pass 1: every number on its usual side (right of the slash / of the wire), one row;
                        # pass 2: the other side where the usual one is taken; pass 3: every number on the other
                        # side; pass 4: up to three rows (when the wires are too close for one row of numbers)
                        for sides, nrows in (((1,), 1), ((1, -1), 1), ((-1,), 1), ((1, -1), 3)):
                            for v in cands:
                                got = self._align_try(rs, v, dirn, sides, nrows, vert, across)
                                if got:
                                    pick = v
                                    break
                            if pick is not None:
                                break
                        if pick is None:
                            wfail = True
                            if final:
                                print(f"  ALIGN: no common free place for the widths of "
                                      f"{[r.name or r.num for r in rs]}; kept where the script put them")
                            for r in rs:
                                r.wdir = None
                        else:
                            wcol[dirn] = pick
                            if final and len({round(r.wp, 1) for r in rs}) > 1:
                                print(f"  ALIGN: widths of {[r.name or r.num for r in rs]} in "
                                      f"{len({round(r.wp, 1) for r in rs})} rows (wires too close for one)")

            # ---- common start of the labels
            start, alone = None, []
            if lab:
                iv, prefs = None, []
                for r in lab:
                    lo, hi, arr_lo, arr_hi, end_lo, end_hi = r.ends(r.k)
                    lo += (self._ahl() + 3) if arr_lo else (3 if end_lo else 2)
                    hi -= (self._ahl() + 3) if arr_hi else (3 if end_hi else 2)
                    c = across(r, r.k)
                    ra, rd = max(r.nasc, r.masc), max(r.ndes, r.mdes)   # this wire's own text height
                    band = (c - r.off - ra, c - r.off + rd)
                    if vert and r.num is not None:       # the upright call-out may be wider than the band
                        band = (min(band[0], self._align_numx(r, c) - r.nw / 2), band[1])
                    obs = others(r, r.k)
                    for q in wset:                       # width marks of the group, where they will be drawn
                        if getattr(q, "wdir", None) is None:
                            continue
                        p, cq = q.wp, across(q, q.wk)
                        side = getattr(q, "wside", 1)
                        nb = _numbox(q, p, side, cq, vert)
                        tg = 0.45 * fsl                  # a name keeps a wider gap from a width number (along the wire)
                        obs.append((nb[0] - tg, nb[1], nb[2] + tg, nb[3]) if not vert else
                                   (nb[0], nb[1] - tg, nb[2], nb[3] + tg))
                        if not vert:                     # slash: lower-left and upper-right halves
                            obs += [(p - 3, cq, p, cq + 4), (p, cq - 4, p + 3, cq)]
                        else:
                            obs += [(cq - 3, p, cq, p + 4), (cq, p - 4, cq + 3, p)]
                    if not vert:
                        fr = _free(lo, hi - r.L, r.L, obs, band, False, o.get("pad"))
                    else:                                # start = lower end: run [s - L, s]
                        fr = [(a + r.L, b + r.L) for a, b in _free(lo, hi - r.L, r.L, obs, band, True, o.get("pad"))]
                    r.free = fr
                    iv = fr if iv is None else _meet(iv, fr)
                    if o.get("debug"):
                        print(f"  ALIGN debug name {r.name!r}: free starts {[(round(a_, 1), round(b_, 1)) for a_, b_ in fr]}")
                    # the start the script asked for (kit estimate of the centred label)
                    (ax, ay), (bx, by) = r.segs[r.k]
                    a, b = (ay, by) if vert else (ax, bx)
                    Ls = abs(b - a) or 1
                    F = r.fs
                    est = len(r.name) * r.size * F * 0.52 + ((len(r.num) * 5.0 * F + 3) if r.num else 0) + 3
                    if r.pos is not None:
                        p = r.pos
                    else:
                        last, first = r.k == len(r.segs) - 1, r.k == 0
                        lo0 = 8 if (first and r.arrow in ("start", "both")) else 2
                        hi0 = Ls - ((r.width_at + 8) if (r.width is not None and last) else
                                    (8 if last and r.arrow in ("end", "both") else 2))
                        p = ((lo0 + hi0) / 2) / Ls
                    cc = a + (b - a) * p
                    prefs.append((cc + est / 2) if vert else (cc - est / 2))
                want = o.get("start")
                if want is None and o.get("start_from") is not None:
                    nm = self.__dict__.get("_align_starts", {}).get(o["start_from"])
                    if nm is not None:               # the names (not the call-outs) start on one line
                        want = nm + (numcol + ngap) * (1 if vert else -1)
                if want is None:
                    want = statistics.median(prefs)
                start = _nearest(iv or [], want)
                if start is None:
                    # the start that suits the most wires (then the one nearest to the asked start); the other
                    # wires keep the label placement of the script
                    cands = sorted({v for r in lab for a_, b_ in r.free for v in (a_, b_)} | {want})
                    def fits(r, v):
                        return any(a_ - 1e-6 <= v <= b_ + 1e-6 for a_, b_ in r.free)
                    best = None
                    for v in cands:
                        n = sum(fits(r, v) for r in lab)
                        key = (n, -abs(v - want))
                        if n and (best is None or key > best[0]):
                            best = (key, v)
                    start = best[1] if best else None
                    alone = [r for r in lab if start is None or not fits(r, start)]
            if start is not None and not alone and not wfail:
                break
            if not final:
                if o.get("debug"):
                    print(f"  ALIGN debug: plan {mode}{' flipped' if flip else ''} does not fit")
                continue
            if alone:
                # a name with no place at the common start: at its own free place nearest to the start (widths
                # stay in their column); a name with no free place at all: the kit places it (and its width)
                own = []
                for r in alone:
                    r.own_start = _nearest(r.free, start if start is not None else want)
                    (own if r.own_start is not None else odd).append(r)
                print(f"  ALIGN: no common place for all names of {[r.name or r.num for r in lab]}; "
                      f"own place: {[r.name or r.num for r in own]}; kit: "
                      f"{[r.name or r.num for r in alone if r not in own]}")

        if start is not None:
            # the line on which the names start (after the call-out column), for start_from of a later group
            self.__dict__.setdefault("_align_starts", {})[key] = start + (numcol + ngap) * (-1 if vert else 1)
        # ---- pitch report
        if o.get("report") and len(lab) > 2:
            acr = sorted({round(across(r, r.k), 1) for r in lab})
            dif = [round(b - a, 1) for a, b in zip(acr, acr[1:])]
            if dif and max(dif) - min(dif) > 1.0:
                print(f"  ALIGN: pitch of {[r.name or r.num for r in lab]}: {dif}")

        # ---- draw
        for r in recs:
            with self._align_ctx(r):
                aligned_w = r.width is not None and getattr(r, "wdir", None) is not None
                if r in odd:
                    wa = r.width_at                  # the kit places name and width as the script asked
                    aligned_w = False
                    super().wire(r.pts, r.name or None, None if aligned_w else r.width, r.num, arrow=r.arrow,
                                 **r.buskw(), seg=r.seg, pos=r.pos, size=r.size, dash=r.dash, color=r.color,
                                 width_at=wa, **r.kw)
                else:
                    super().wire(r.pts, None, None if aligned_w else r.width, None, arrow=r.arrow, **r.buskw(),
                                 size=r.size, dash=r.dash, color=r.color, width_at=r.width_at, **r.kw)
                    if r.labelled:
                        s0 = getattr(r, "own_start", None)
                        self._align_label(r, start if s0 is None else s0, numcol, ngap, r.off)
                if aligned_w:
                    self._align_width(r, r.wp)

    def _align_width(self, r, p):
        """Width mark of r at coordinate p of its segment wk: 45 degree slash and the width (kit style)."""
        (ax, ay), (bx, by) = r.segs[r.wk]
        if r._isv(r.wk):
            wx, wy = ax, p
        else:
            wx, wy = p, ay
        self.line([(wx - 3, wy + 4), (wx + 3, wy - 4)], arrow=None, sw=0.8, color=r.color, jump=False)
        side = getattr(r, "wside", 1)
        if r._isv(r.wk):
            self.text(wx + 4 if side > 0 else wx - 4, wy + 6, str(r.width), size=6,
                      anchor="start" if side > 0 else "end")
        else:
            self.text(wx + 1 if side > 0 else wx - 1, wy - 5, str(r.width), size=6,
                      anchor="start" if side > 0 else "end")

    def _align_numx(self, r, ax):
        """Centre (x) of the upright call-out of vertical wire r at x = ax: centred across the band of the rotated
        names, its right edge never nearer to the wire than the names' descenders."""
        xc = ax - r.off - (r.vasc - r.vdes) / 2
        return min(xc, ax - r.off + r.vdes - r.nw / 2)

    def _align_label(self, r, start, numcol, ngap, off):
        """Number and name of r: number at the common start, name after the number column. On a vertical wire
        the number stands upright (rule 6.13), its foot on the common start, so the numbers of a group are one row."""
        (ax, ay), (bx, by) = r.segs[r.k]
        if r.num is not None:
            if not r.vert:
                self._t(start, ay - off, r.num, 8, weight="bold", anchor="start", color=CALLOUT)
            else:
                self._t(self._align_numx(r, ax), start, r.num, 8, weight="bold", anchor="middle", color=CALLOUT)
        if not r.name:
            return
        d0, txt, size, col, fs, w = (numcol + ngap) if numcol else 0.0, r.name, r.size, "#000", r.mfs, r.mw
        if not r.vert:
            self._t(start + d0, ay - off, txt, size, weight="normal", anchor="start", color=col)
        else:
            x, y = ax - off, start - d0
            self._mute += 1
            try:
                self._t(x, y, txt, size, weight="normal", anchor="start", color=col, rotate=-90)
            finally:
                self._mute -= 1
            val = txt.replace("&", "&amp;").replace("<", "&lt;")
            self._cell(x - fs * 0.9, y - w - 1, fs * 1.2, w + 2, val,
                       "text;html=1;strokeColor=none;fillColor=none;align=left;verticalAlign=middle;"
                       f"horizontal=0;fontSize={fs:.1f};fontColor={col};"
                       "spacing=0;", scaled=True)
