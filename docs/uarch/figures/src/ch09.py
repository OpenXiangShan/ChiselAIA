"""Figures of chapter 9 (APLIC Structure and Domains).

  fig-09-01-aplic.svg    APLIC Block Diagram (TLAPLIC)
  fig-09-02-domain.svg   APLIC Domain (one Domain instance, machine level shown)

Names and widths are those of the generated Verilog of the TileLink APLIC in the documented configuration (TLAPLIC.sv, APLIC.sv, Domain.sv,
Domain_1.sv). Each figure is written as SVG (used by the document) and as an editable .drawio file.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from svgdiag import Diagram, Box, LINE, TAG_FILL, TAG_STROKE          # noqa: E402
from svgdiag_v2 import DiagramV2                                       # noqa: E402
from keypanel import KeyMixin, build                                   # noqa: E402

OUT = os.path.join(HERE, "..", "ch09")
GRAY_FILL, GRAY_STROKE = "#f5f5f5", "#666666"


def lw(d, s, size=7):
    """Printed length of a wire label (canvas units), with the enlargement to the minimum printed size."""
    k = d.text_k(size) if hasattr(d, "text_k") else 1.0
    return len(s) * size * Diagram.FS * 0.47 * k


def tagr(d, x, y, w, h, name, wires_x, y0, y1, size=8.5):
    """Neighbour tag on the left: tag at (x, y), curly brace grouping wire ends at wires_x, y0..y1."""
    d.tag(x, y, w, h, name, size=size)
    tip = d.bracket(wires_x, y0, y1, opens="right", stub=12)
    d.line([tip, (x + w, tip[1])], arrow=None, sw=1.3)


def tagl(d, x, y, w, h, name, wires_x, y0, y1, size=8.5):
    """Neighbour tag on the right (brace on the left of the tag)."""
    d.tag(x, y, w, h, name, size=size)
    tip = d.bracket(wires_x, y0, y1, opens="left", stub=12)
    d.line([tip, (x, tip[1])], arrow=None, sw=1.3)


def helper(d, x, y, w, h, name, sub=None, size=8.5):
    """Glue logic of the wrapper (not a module of its own): dashed rounded gray box."""
    d.rect(x, y, w, h, fill=GRAY_FILL, stroke=GRAY_STROKE, rx=6, dash="4 3")
    lines = name.split("\n")
    extra = sub.split("\n") if sub else []
    F = Diagram.FS
    lh = size * F * 1.2
    n = len(lines) + len(extra)
    y0 = y + h / 2 - (n - 1) * lh / 2 + size * F * 0.35
    for i, ln in enumerate(lines):
        d._t(x + w / 2, y0 + i * lh, ln, size=size, weight="bold")
    for j, ln in enumerate(extra):
        d._t(x + w / 2, y0 + (len(lines) + j) * lh, ln, size=size - 1)
    return Box(x, y, w, h)


def gray(d, x, y, w, h, name, sub=None, size=9):
    """Sub-module detailed in another figure: gray rectangle."""
    return d.block(x, y, w, h, name, sub=sub, size=size, fill=GRAY_FILL, stroke=GRAY_STROKE)


def hbrace(d, x0, x1, y, tag_above=True, stub=12, gap=4):
    """Horizontal curly brace grouping vertical wire ends at y between x0 and x1; the tag is above
    (tag_above) or below. Returns the point where the stub to the tag ends."""
    s = 1 if tag_above else -1
    bw = max(5.0, stub - gap)
    yt = y - s * gap
    yc = yt - s * bw
    ym = (yt + yc) / 2
    xm = (x0 + x1) / 2
    r = min(bw / 2, (x1 - x0) / 4)
    pth = (f"M{x0:.1f},{yt:.1f} Q{x0:.1f},{ym:.1f} {x0 + r:.1f},{ym:.1f} L{xm - r:.1f},{ym:.1f} "
           f"Q{xm:.1f},{ym:.1f} {xm:.1f},{yc:.1f} Q{xm:.1f},{ym:.1f} {xm + r:.1f},{ym:.1f} "
           f"L{x1 - r:.1f},{ym:.1f} Q{x1:.1f},{ym:.1f} {x1:.1f},{yt:.1f}")
    d.items.append(f'<path d="{pth}" fill="none" stroke="{LINE}" stroke-width="1.3"/>')
    d._cell(x0, min(yt, yc), x1 - x0, bw, "",
            "shape=curlyBracket;whiteSpace=wrap;html=1;rounded=1;size=0.5;fillColor=none;"
            f"strokeColor={LINE};strokeWidth=1.3;direction={'south' if tag_above else 'north'};")
    tip = (xm, y - s * max(stub, gap + bw))
    if abs(tip[1] - yc) > 0.5:
        d.line([(xm, yc), tip], arrow=None, sw=1.3)
    return tip


class DK(KeyMixin, DiagramV2):
    """DiagramV2 with the key panel (call-outs explained inside the figure)."""


# ---------------------------------------------------------------------------------------------------
def aplic(path, W=860, H=640):
    d = DK(W, H)
    F = Diagram.FS
    P = 2 * 7 * F * 1.2            # pitch of parallel labelled wires
    m = 10                         # label margin
    WM = 26                        # room for the width slash at the consumer end

    # ---------------- columns
    xg1 = 14                                     # left gutter: the two wires from the bus master
    xT = xg1 + P + 14                            # TLAPLIC (outermost) left border
    xMux1 = xT + 16
    muxw = 26
    xGl = xMux1 + muxw + lw(d, "auto_out_0_d_*") + 2 * m + WM + 10
    glw = 96
    xA = xGl + glw + 14                          # APLIC region left border
    xD = xA + 8 + lw(d, "ios_0_regmapOut_ready") + 2 * m + WM + 16
    dw = 118
    xAr = xD + dw + lw(d, "ios_0_msi_bits_*") + 2 * m + WM + 16   # APLIC right border
    xMux2 = xAr + 14 + len("addr[31:0], data") * 6 * F * 0.52 + 70    # room for the address tap
    xTr = xMux2 + muxw + 14                      # TLAPLIC right border
    xg2 = xTr + 22                               # right gutter (room for the rotated name left of the first wire)
    right = xg2 + P + 14
    if abs(right - W) > 6:
        return aplic(path, round(right), H)

    # ---------------- rows
    ytag = 8
    yT = 70
    yA = yT + 14
    yM = yA + 16 + len("intSrcs_*") * 7 * F * 0.52 + 5 * F + 6 + 30   # intSrcs_* label below the APLIC border
    nreg = 4
    hM = 26 + (nreg - 1) * P + 26
    yS = yM + hM + lw(d, "intSrcsDelegated_*") + 2 * m + WM
    hS = hM
    yAb = yS + hS + 40
    yTb = yAb + 14

    d.region(xT, yT, xTr - xT, yTb - yT, "TLAPLIC", outer=True)
    d.region(xA, yA, xAr - xA, yAb - yA, "APLIC (aplic)")

    M = gray(d, xD, yM, dw, hM, "domains_0", sub="Domain\nmachine level")
    S = gray(d, xD, yS, dw, hS, "domains_1", sub="Domain_1\nsupervisor\nlevel")

    # fromCPU crossbar (1 -> 2), toIMSIC crossbar (2 -> 1)
    ym0, ym1 = yM + 4, yS + hS - 4
    mux1 = d.mux(xMux1, ym0, muxw, ym1 - ym0, "fromCPU (TLXbar_10)", out="right", size=8)
    mux2 = d.mux(xMux2, ym0, muxw, ym1 - ym0, "toIMSIC (TLXbar_11)", out="right", size=8)

    # glue: one RegMapper port per domain
    gl = []
    for k, D in enumerate((M, S)):
        y0 = D.y + 26 - 12
        gl.append(helper(d, xGl, y0, glw, (nreg - 1) * P + 24, "RegMapper\nport %d" % k,
                         sub="sourceReg,\nsizeReg"))

    # ---------------- config path: bus master above the left gutter
    ymid = (ym0 + ym1) / 2
    xa, xd = xg1 + P, xg1
    ya, yd = ymid - P / 2, ymid + P / 2
    yw0 = ytag + 26 + 18
    d.wire([(xa, yw0), (xa, ya), (mux1.x, ya)], "auto_fromCPU_in_a_*", width=79, num=1, bus=True, seg=0)
    d.wire([(mux1.x, yd), (xd, yd), (xd, yw0)], "auto_fromCPU_in_d_*", width=42, bus=True, seg=1)
    tip = hbrace(d, xd - 6, xa + 6, yw0, tag_above=True)
    d.tag(4, ytag, 100, 26, "Bus master")

    for k, (D, G) in enumerate(zip((M, S), gl)):
        y1, y2 = G.y + 12, G.y + 12 + P
        with d.align(f"ao{k}", **({"start_from": "ao0"} if k else {})):
            d.wire([(mux1.x + muxw, y1), (G.x, y1)], "auto_out_%d_a_*" % k, width=79, bus=True,
                   num=2 if k == 0 else None)
            d.wire([(G.x, y2), (mux1.x + muxw, y2)], "auto_out_%d_d_*" % k, width=42, bus=True, pos=0.4)
        ys = [D.y + 26 + i * P for i in range(nreg)]
        with d.align(f"rm{k}", **({"start_from": "rm0"} if k else {})):
            d.wire([(G.r, ys[0]), (D.x, ys[0])], "ios_%d_regmapIn_*" % k, width=49, bus=True,
                   num=3 if k == 0 else None)
            d.wire([(D.x, ys[1]), (G.r, ys[1])], "ios_%d_regmapIn_ready" % k, width=1, pos=0.42)
            d.wire([(D.x, ys[2]), (G.r, ys[2])], "ios_%d_regmapOut_*" % k, width=33, bus=True, pos=0.42)
            d.wire([(G.r, ys[3]), (D.x, ys[3])], "ios_%d_regmapOut_ready" % k, width=1)

    # ---------------- wired sources and delegation
    xs = M.x + 30
    d.tag(xs - 75, ytag, 150, 26, "Wired interrupt sources")
    d.wire([(xs, ytag + 26 + 18), (xs, yA + 12), (xs, M.y)], "intSrcs_*", width=127, num=4, bus=True, seg=1)
    hbrace(d, xs - 10, xs + 10, ytag + 26 + 18, tag_above=True)
    d.wire([(xs, M.b), (xs, S.y)], "intSrcsDelegated_*", width=127, num=5, bus=True, pos=0.36)

    # ---------------- MSI path (labels centred between the domain and the APLIC border)
    xlc = (M.r + xAr) / 2 + 6
    xt = (xAr + mux2.x) / 2           # the crossbar takes only addr[31:0] and the data: field tap
    tw = len("addr[31:0], data") * 6 * F * 0.52
    for k, D in enumerate((M, S)):
        ys = [D.y + 26 + i * P for i in range(4)]
        Lw = mux2.x - D.r
        fwd, back = (xlc - D.r) / Lw, (mux2.x - xlc) / Lw
        with d.align(f"ms{k}", widths=None, **({"start_from": "ms0"} if k else {})):
            d.wire([(D.r, ys[0]), (mux2.x, ys[0])], "ios_%d_msi_valid" % k, width=1, num=6 if k == 0 else None,
                   pos=fwd)
            d.wire([(D.r, ys[1]), (xt, ys[1])], "ios_%d_msi_bits_*" % k, width=96, bus=True, arrow=None,
                   width_at=tw / 2 + 34, pos=(xlc - D.r) / (xt - D.r))
        d.wire([(xt, ys[1]), (mux2.x, ys[1])], None, width=64, bus=True)
        d.tap(xt, ys[1], "addr[31:0], data")
        with d.align(f"ms{k}"):
            d.wire([(mux2.x, ys[2]), (D.r, ys[2])], "ios_%d_msi_ready" % k, width=1, pos=back)
            d.wire([(mux2.x, ys[3]), (D.r, ys[3])], "ios_%d_ack" % k, width=1, num=7 if k == 0 else None,
                   pos=back)

    # ---------------- toIMSIC output: the IMSICs (MSI targets) below the right gutter
    ya2, yd2 = ymid - P / 2, ymid + P / 2
    xa2, xd2 = xg2, xg2 + P
    ybot = yTb + 18
    d.wire([(mux2.x + muxw, ya2), (xa2, ya2), (xa2, ybot)], "auto_toIMSIC_out_a_*", width=75, num=8,
           bus=True, seg=1)
    d.wire([(xd2, ybot), (xd2, yd2), (mux2.x + muxw, yd2)], "auto_toIMSIC_out_d_*", width=11, bus=True, seg=0)
    hbrace(d, xa2 - 6, xd2 + 6, ybot, tag_above=False)
    tw2 = tagw_of("IMSICs (MSI targets)")
    d.tag(xd2 + 6 - tw2, ybot + 18, tw2, 26, "IMSICs (MSI targets)")
    d.key_panel([
        (1, "Configuration accesses", "A channel in (29-bit address), D channel out."),
        (2, "Register port of a domain", "Accesses to the control region of one domain."),
        (3, "Register request", "The 49-bit request and the 33-bit response."),
        (4, "Wired sources", "Inputs 1 to 127, into the M domain."),
        (5, "Delegated sources", "127 sources, from the M to the S domain."),
        (6, "MSI request", "Valid, 64-bit address and 32-bit data; ready."),
        (7, "Acknowledge", "Of an MSI write, to the domain that sent it."),
        (8, "MSI port", "A channel (lower 32 address bits) out, D channel in."),
    ], side="right", width_pt=150, min_width_pt=105, pt=8, num_size=8, max_lines=2)
    d.save(path)


# ---------------------------------------------------------------------------------------------------
class D(DiagramV2):
    """DiagramV2 with arc jumps (rule 3.7): every line is recorded; hops are the points where a horizontal
    segment jumps (arc) over a vertical one. domain() draws once to find the crossings, then again with them."""
    hops = ()

    def __init__(self, w, h):
        super().__init__(w, h)
        self.segs = []

    def line(self, pts, arrow="end", color=LINE, sw=0.8, dash=None, jump=True):
        if color == LINE:
            self.segs.append(list(pts))

        def on(a, b, h):
            return abs(a[1] - h[1]) < 0.1 and abs(b[1] - h[1]) < 0.1 and min(a[0], b[0]) < h[0] < max(a[0], b[0])
        hs = [h for h in self.hops if any(on(a, b, h) for a, b in zip(pts[:-1], pts[1:]))]
        if not hs or color != LINE:
            return super().line(pts, arrow, color, sw, dash, jump)
        if not self._mute:
            self._edge(pts, arrow, color, sw, dash, jump=jump)
        out = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
        for a, b in zip(pts[:-1], pts[1:]):
            for h in sorted([h for h in hs if on(a, b, h)], key=lambda h: h[0], reverse=b[0] < a[0]):
                sg = 1 if b[0] > a[0] else -1
                out += f" L{h[0] - sg * 4:.1f},{h[1]:.1f} A4,4 0 0 {1 if sg > 0 else 0} {h[0] + sg * 4:.1f},{h[1]:.1f}"
            out += f" L{b[0]:.1f},{b[1]:.1f}"
        ds = f' stroke-dasharray="{dash}"' if dash else ""
        self.items.append(f'<path d="{out}" fill="none" stroke="{color}" stroke-width="{sw}"{ds}/>')
        if arrow in ("end", "both"):
            self._head(pts[-2], pts[-1], color)
        if arrow in ("start", "both"):
            self._head(pts[1], pts[0], color)

    def crossings(self):
        hz, vt = [], []
        for pts in self.segs:
            for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
                if abs(ay - by) < 0.1 and abs(ax - bx) > 0.1:
                    hz.append((ay, min(ax, bx), max(ax, bx)))
                elif abs(ax - bx) < 0.1 and abs(ay - by) > 0.1:
                    vt.append((ax, min(ay, by), max(ay, by)))
        out = set()
        for y, x0, x1 in hz:
            for x, y0, y1 in vt:
                if x0 + 1 < x < x1 - 1 and y0 + 1 < y < y1 - 1:
                    out.add((round(x, 1), round(y, 1)))
        return sorted(out)


class DK2(KeyMixin, D):
    """D with the key panel (call-outs explained inside the figure)."""

    def wire(self, pts, name=None, width=None, *a, **k):
        # this figure prints small (large canvas arrowheads): keep every width mark clear of the arrowhead
        if width is not None:                  # slash, then the number (drawn after it), then the arrowhead
            (ax, ay), (bx, by) = pts[-2], pts[-1]
            seg = abs(bx - ax) + abs(by - ay)
            want = self._ahl() + 6 + (len(str(width)) * 6 * Diagram.FS * 0.56 if ay == by else 6)
            k["width_at"] = max(k.get("width_at", 14), min(want, seg - 10))
        return super().wire(pts, name, width, *a, **k)


def tagw_of(name, size=8.5):
    """Tag width sized from its text (rule 6.2)."""
    return max(len(l) for l in name.split("\n")) * size * Diagram.FS * 0.52 + 22


def domain(path, W=1060, H=700, it=0, hops=None):
    """One APLIC interrupt domain: Domain.sv (machine level). Domain_1.sv (supervisor level) has the same
    structure with a 3-bit GuestIndex in each target register (see the text). The wired input path and
    the MSI send logic are drawn as gray boxes; Figure 11-1 and Figures 12-1 / 12-2 show them in detail."""
    d = DK2(W, H)
    d.hops = hops or ()
    F = Diagram.FS
    P = 2 * 7 * F * 1.2
    WM = 26
    L = lambda t: lw(d, t)
    cs = lambda t: Diagram.cloud_size(t, 8.5)
    tagw = round(max(104, tagw_of("RegMapper port")))

    # ------------------------------------------------ geometry (no drawing yet)
    # Both ports enter from the sides (RegMapper port on the left, MSI port on the right), so that no
    # band of vertical wire labels is needed above the frame.
    xin = tagw + 20                                 # wire ends at the left braces
    fx = xin + L("io_regmapOut_ready") + 2 * WM + 20 + d._ahl()  # frame left: room for the width column and the head
    fy = 10                                         # frame top
    qb = Box(fx + 36, fy + 40, max(20 + 2 * P + 24, len("io_regmapOut_") * 8.5 * F * 0.55 + 14), 2 * P + 24)
    dw, dh = cs("read mux and\nwrite functions")
    db = Box(qb.x, qb.b + L("io_deq_*") + 16 + WM, dw, dh)
    ib = Box(qb.x + 18, db.b + L("intSrcsRectified_*") + 16 + WM, 126, 2 * P + 30)  # wired input path
    pwW, pwH = cs("pending-write\nrule")
    RW = round(len("127 \u00d7 {HartIndex 2, EIID 9}") * 8 * F * 0.5 + 16)
    xr_off, xw_off = 46, 22                         # read and write buses, left of the registers
    RX = max(ib.r + L("intSrcsTriggered_*") + 30 + WM - 10,
             db.r + L("io_deq_bits_data, _mask") + 30 + xr_off + 3 * WM)   # + 3 WM: aligned width columns
    h1, h2 = max(30, 8.5 * F * 1.2 + 12), max(44, 2 * 8.5 * F * 1.2 + 8)   # one- and two-line rows
    rows = [h1, h2, h2, h2, h2]
    ry = fy + 26 + 12 * F
    rb = []
    for h in rows:
        rb.append(Box(RX, ry, RW, h)); ry += h + 12
    ie_, tgt_, gen_, ies_, scf_ = rb
    ips_ = Box(RX, scf_.b + 12, RW, h2)
    ysm = ips_.b + 22                               # SM run (below the registers)
    y5 = ysm + 20                                   # register-write run to the rule
    pwb = Box(RX + 20, max(y5 + 34, ib.cy - pwH / 2), pwW, pwH)
    ib.y = max(ib.y, pwb.cy - ib.h / 2)
    xv = [RX + RW + 14 + i * 14 for i in range(3)]  # SM, actives, D verticals (right of the registers)
    MX = xv[2] + 26 + L("ips_bits_*") + WM
    tb = Box(MX, ies_.y - 6, 26, ips_.b - ies_.y + 12)
    sb = Box(tb.r + L("topi") + 24 + WM, ie_.y, 5 * P + 40, ips_.b - ie_.y)
    fr = sb.r + 22
    yb = max(ib.b, pwb.b) + 58                       # bottom track: delegation
    fb = yb + 28
    # MSI port: five wires down from the MSI send block, out through the frame bottom to the tag below;
    # their labels run in the free space under the block
    xm = [sb.x + 20 + (i + 1) * P for i in range(5)]
    yE = max(fb + 32, sb.b + L("io_msi_bits_addr") + 40 + WM)   # S-domain tag (44 high) clear of the frame
    tw_m = tagw_of("toIMSIC (TLAPLIC)")
    right = max(fr + 10, (xm[0] + xm[-1]) / 2 + tw_m / 2 + 6)
    bottom = yE + 18 + 28 + 8
    if it < 8 and (abs(right - W) > 8 or abs(bottom - H) > 8):
        return domain(path, round(right), round(bottom), it + 1, hops)

    # ------------------------------------------------ drawing
    d.frame(fx, fy, fr - fx, fb - fy)
    d.text(RX + 10, fy + 9 * F + 4, "Domain (domains_0)", size=10, weight="bold", anchor="start")
    q = d.store(qb.x, qb.y, qb.w, qb.h, "io_regmapOut_\nback_q", sub="Queue1, 1 \u00d7 49", size=8.5)
    d.cycle_cut(q.y + q.h * 0.64, q.x, q.r, vertical=False)            # 1-entry registered queue: enq -> deq
    dec = d.cloud(db.x, db.y, db.w, db.h, "read mux and\nwrite functions", size=8.5)
    ie = d.block(ie_.x, ie_.y, RW, ie_.h, "domaincfg_IE", size=8.5)
    tgt = d.store(tgt_.x, tgt_.y, RW, tgt_.h, "targets_regs_*", sub="127 \u00d7 {HartIndex 2, EIID 9}", size=8.5)
    gen = d.block(gen_.x, gen_.y, RW, gen_.h, "genmsi_*", sub="HartIndex 2, Busy 1, EIID 9", size=8.5)
    ies = d.store(ies_.x, ies_.y, RW, ies_.h, "ies_bits_*", sub="127 \u00d7 1", size=8.5)
    scf = d.store(scf_.x, scf_.y, RW, scf_.h, "sourcecfgs_regs_*", sub="127 \u00d7 {D 1, SM 3}", size=8.5)
    ips = d.store(ips_.x, ips_.y, RW, ips_.h, "ips_bits_*", sub="127 \u00d7 1", size=8.5)
    inp = gray(d, ib.x, ib.y, ib.w, ib.h, "wired input\npath", sub="(Figure 11-1)", size=8.5)
    pw = d.cloud(pwb.x, pwb.y, pwb.w, pwb.h, "pending-write\nrule", size=8.5)
    topi = d.mux(tb.x, tb.y, tb.w, tb.h, "topi tree", out="right", size=8)
    snd = gray(d, sb.x, sb.y, sb.w, sb.h, "MSI send",
               sub="state, io_msi_valid,\nMSI select and\naddress former\n(Figures 12-1 to 12-4)", size=8.5)
    xD = xv[2]
    gins, gout = d.lgate(xD + L("sourcecfgs_regs_*_D") + 40 + WM, yb - 15, "and", n=2, w=28, h=30)   # name + width + head

    # aligned groups (wirealign.py): call-outs, names and widths of parallel wires in common columns; the
    # groups are drawn by align_flush() before the crossings are collected, so they keep clear of everything
    PORT, RW_, TRG, MSI, MSIP = (d.align("port"), d.align("rw"), d.align("trg"), d.align("msi"),
                                 d.align("msip", wend="bottom"))
    # ------------------------------------------------ register access port (left of the frame)
    yq = [q.y + 12 + i * P for i in range(3)]
    PORT.__enter__()
    # label just clear of the frame-side end (rightward) or of the slash at the left end (leftward)
    p_in = lambda n, x1, k=0: (8 + k + L(n) / 2) / (x1 - xin)
    p_out = lambda n, x0: (x0 - (xin + WM + 18 + L(n) / 2)) / (x0 - xin)
    d.wire([(xin, yq[0]), (q.x, yq[0])], "io_regmapIn_*", width=49, bus=True, num=1,
           pos=p_in("io_regmapIn_*", q.x, 14))
    d.wire([(q.x, yq[1]), (xin, yq[1])], "io_regmapIn_ready", width=1, pos=p_out("io_regmapIn_ready", q.x))
    d.wire([(xin, yq[2]), (q.x, yq[2])], "io_regmapOut_ready", width=1, pos=p_in("io_regmapOut_ready", q.x))
    d.wire([(dec.x + 8, dec.cy), (xin, dec.cy)], "io_regmapOut_*", width=33, bus=True,
           pos=(dec.x + 8 - (xin + WM + 30 + L("io_regmapOut_*") / 2)) / (dec.x + 8 - xin))
    PORT.__exit__(None, None, None)
    tip = d.bracket(xin, yq[0] - 8, dec.cy + 8, opens="right", stub=12)
    d.tag(4, tip[1] - 14, tagw, 28, "RegMapper port", size=8.5)
    d.line([tip, (4 + tagw, tip[1])], arrow=None, sw=1.3)
    with d.align("one1"):                          # single wire: label clear of every line
        d.wire([(q.cx, q.b), (q.cx, dec.y + 6)], "io_deq_*", width=49, bus=True)

    # register writes (write bus with a tap into each register) and reads (read bus from each register)
    xw, xr = RX - xw_off, RX - xr_off
    yW = ies_.cy - 7                                 # the trunk runs straight into the ies tap
    yR = yW + P
    regs_w = [ie, tgt, gen, ies, scf]
    regs_r = [ie, tgt, gen, ies, scf, ips]
    with RW_:
        d.wire([(dec.r - 10, yW), (xw, yW)], "io_deq_bits_data, _mask", width=36, bus=True, arrow=None, num=2,
               width_at=xw - xr + 26)
    d.junction(xw, yW)
    xp5 = pw.cx - 24                                 # register writes to ips go through the rule
    d.wire([(xw, ie.cy - 7), (xw, y5), (xp5, y5), (xp5, pw.y + 6)], None, bus=True, num=5, seg=1)
    for r in regs_w:
        d.line([(xw, r.cy - 7), (RX, r.cy - 7)], sw=1.6)
        if r is not ie:
            d.junction(xw, r.cy - 7)
    with RW_:
        d.wire([(xr, yR), (dec.r - 10, yR)], "register words", width="n\u00d732", bus=True, seg=0)
    d.line([(xr, ie.cy + 7), (xr, ips.cy + 7)], arrow=None, sw=1.6)
    for r in regs_r:
        d.line([(RX, r.cy + 7), (xr, r.cy + 7)], arrow=None, sw=1.6)
        if r is not ie and r is not ips:
            d.junction(xr, r.cy + 7)
    d.junction(xr, yR)

    # ------------------------------------------------ wired input path (left, bottom)
    ysrc = inp.cy + 10
    xj = fx + 10
    with d.align("one6"):                          # single wire: label clear of every line
        d.wire([(xin, ysrc), (inp.x, ysrc)], "intSrcs_*", width=127, bus=True, num=3)
    d.junction(xj, ysrc)
    d.wire([(xj, ysrc), (xj, gins[1][1]), (gins[1][0], gins[1][1])], None, bus=True)
    tip = d.bracket(xin, ysrc - 8, ysrc + 8, opens="right", stub=12)
    d.tag(4, tip[1] - 34, tagw, 68, "wired sources\n(M domain)", size=8.5)     # two lines fit
    d.line([tip, (4 + tagw, tip[1])], arrow=None, sw=1.3)
    yt, yrr = pw.cy - P / 2 + 2, pw.cy + P / 2 - 2
    with TRG:
        d.wire([(inp.r, yt), (pw.x + 4, yt)], "intSrcsTriggered_*", width=127, bus=True, num=4,
               width_at=62)
        d.wire([(inp.r, yrr), (pw.x + 4, yrr)], "intSrcsRectified_*", width=127, bus=True, width_at=62)
    with d.align("one7"):                          # single wire: label clear of every line
        d.wire([(inp.cx - 24, inp.y), (inp.cx - 24, dec.b - 4)], "intSrcsRectified_*", width=127, bus=True)

    # ------------------------------------------------ sourcecfg outputs: SM, actives, D (right of the registers)
    ysc = [scf.cy + 10, scf.cy, scf.cy - 10]         # nearest vertical takes the lowest exit
    xsm_in = inp.cx + 30
    xpsm = pw.cx                                    # SM into the rule
    xr_ = RX - xr_off
    d.wire([(scf.r, ysc[0]), (xv[0], ysc[0]), (xv[0], ysm), (xsm_in, ysm), (xsm_in, inp.y)],
           "sourcecfgs_regs_*_SM", width="127\u00d73", sel=True, seg=2,
           pos=(xv[0] - (xsm_in + xr_) / 2) / (xv[0] - xsm_in))
    d.junction(xpsm, ysm)
    d.wire([(xpsm, ysm), (xpsm, pw.y + 2)], None, sel=True)
    ya_ = pw.b + 30
    with d.align("one2"):                          # single wire: label clear of every line
        d.wire([(scf.r, ysc[1]), (xv[1], ysc[1]), (xv[1], ya_), (pw.cx - 30, ya_), (pw.cx - 30, pw.b - 6)],
               "sourcecfgs_actives_*", width=127, seg=2,
               pos=(len("sourcecfgs_actives_*") * 7 * F * 0.26 + 10) / (xv[1] - pw.cx + 30))
    with d.align("one3"):                          # single wire: label clear of every line
        d.wire([(scf.r, ysc[2]), (xD, ysc[2]), (xD, gins[0][1]), (gins[0][0], gins[0][1])],
               "sourcecfgs_regs_*_D", width=127, seg=2)
    # the rule writes ips
    xpu = pw.cx + 26
    d.wire([(xpu, pw.y + 6), (xpu, ips.b)], None, bus=True)
    # delegation: down out of the frame bottom, then left to the S domain tag below the frame
    xdt = gout[0] + 14
    xdl = xdt - (L("intSrcsDelegated_*") + 70 + WM)
    with d.align("one4"):                          # single wire: label clear of every line
        d.wire([(gout[0], gout[1]), (xdt, gout[1]), (xdt, yE), (xdl, yE)], "intSrcsDelegated_*", width=127,
               bus=True, num=6, seg=2, pos=(10 + L("intSrcsDelegated_*") / 2) / (xdt - xdl))
    tip = d.bracket(xdl, yE - 8, yE + 8, opens="right", stub=12)
    d.tag(tip[0] - tagw, tip[1] - 34, tagw, 68, "domains_1\n(S domain)", size=8.5)

    # ------------------------------------------------ selection and send
    IES = d.align("ies", start_from="msi")              # names start on the line of the wires to MSI send
    with IES:
        d.wire([(ies.r, ies.cy), (topi.x, ies.cy)], "ies_bits_*", width=127, bus=True,
               pos=((xv[2] + topi.x) / 2 - ies.r) / (topi.x - ies.r))
        d.wire([(ips.r, ips.cy), (topi.x, ips.cy)], "ips_bits_*", width=127, bus=True,
               pos=((xv[2] + topi.x) / 2 - ips.r) / (topi.x - ips.r))
    with d.align("one5", widths=None):             # single wire: label clear of every line
        d.wire([(topi.r, topi.cy), (snd.x, topi.cy)], "topi", width=7, num=7, pos=0.33)   # starts on the mux edge
    with MSI:
        d.wire([(ie.r, ie.cy), (snd.x, ie.cy)], "domaincfg_IE", width=1)
        d.wire([(tgt.r, tgt.cy), (snd.x, tgt.cy)], "targets_regs_*", width="127\u00d711", bus=True, width_at=60)
        d.wire([(gen.r, gen.cy - 9), (snd.x, gen.cy - 9)], "genmsi_*", width=12, bus=True, pos=0.5)
        d.wire([(snd.x, gen.cy + 11), (gen.r, gen.cy + 11)], None, num=8, pos=0.8)
    d.wire([(snd.x + 20, snd.b), (snd.x + 20, pw.cy), (pw.r - 8, pw.cy)], None, num=9)
    # priority of the changes of a pending bit (p1 highest), written at the rule's inputs as "p1".."p3" so that
    # they cannot be read as red call-out numbers
    pr = dict(size=7, weight="bold", anchor="start")
    d.text(pw.r + 10, pw.cy - 5, "p1", **pr)                                 # clear of the arrowhead
    d.text(pw.x - 12, yt + 21, "p2", size=7, weight="bold", anchor="end")      # under the wire: clear of its width
    d.text(xp5 - 12, pw.y - 4, "p3", size=7, weight="bold", anchor="end")     # left of the wire: clear of the select
    # MSI port: down from the MSI send block, out through the frame bottom to toIMSIC below the frame
    names = [("io_msi_valid", 1, True), ("io_msi_bits_addr", 64, True), ("io_msi_bits_data", 32, True),
             ("io_msi_ready", 1, False), ("io_ack", 1, False)]
    pdn = ((snd.b + fb) / 2 - snd.b) / (yE - snd.b)          # label centre between the block and the frame
    for i, (n, wdt, out) in enumerate(names):
        pts = [(xm[i], snd.b), (xm[i], yE)] if out else [(xm[i], yE), (xm[i], snd.b)]
        with MSIP:
            d.wire(pts, n, width=wdt, bus=wdt > 1, num=10 if i == 0 else None, pos=pdn if out else 1 - pdn)
    hbrace(d, xm[0] - 6, xm[-1] + 6, yE, tag_above=False)
    d.tag((xm[0] + xm[-1]) / 2 - tw_m / 2, yE + 18, tw_m, 28, "toIMSIC (TLAPLIC)", size=8.5)
    d.align_flush()
    if hops is None:
        return domain(path, W, H, it, d.crossings())
    d.key_panel([
        (1, "Register port", "49-bit request into the queue, 33-bit response, and their readies."),
        (2, "Register writes and reads", "Data and mask to the registers; their 32-bit words back."),
        (3, "Wired sources", "The 127 wired inputs, into the wired input path."),
        (4, "Triggers", "Rising edges of the rectified inputs, with the rectified inputs."),
        (5, "Pending-bit writes", "Register writes to the pending bits."),
        (6, "Delegated sources", "The wired inputs ANDed with the D bits, to the S domain."),
        (7, "Top source", "The lowest-numbered pending and enabled source (7 bits)."),
        (8, "Busy clear", "Clears genmsi.Busy on the acknowledge of an extempore MSI."),
        (9, "Pending-bit clear", "Clears the pending bit on the acknowledge of its MSI."),
        (10, "MSI port", "Valid, 64-bit address and 32-bit data out; ready and acknowledge in."),
    ], side="bottom", cols=2, pt=8, num_size=8, max_lines=1)
    d.save(path)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    build(aplic, os.path.join(OUT, "fig-09-01-aplic.svg"), landscape=True)
    build(domain, os.path.join(OUT, "fig-09-02-domain.svg"), landscape=True)
