"""Chapter 8 figures: CSR interface of the IMSIC (CPU side).

Names and widths from the generated Verilog of the TileLink IPs (gen_tl: IMSIC.sv, IntFile.sv, IntFile_2.sv) and
IMSIC.scala:344-472.

  fig-08-01-csr-path.svg      CSR access path: file select, per-file access, read register, merge, illegal
  fig-08-02-csr-check.svg     CSR access check (flowchart)
  fig-08-03-topei-layout.svg  *topei value layout
"""
import os
import sys
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from svgdiag import Diagram, Box, LINE                         # noqa: E402
from svgdiag_v2 import DiagramV2, REG_FILL, REG_STROKE          # noqa: E402
from keypanel import KeyMixin, build, ArrowMixin, ArrowDiagram, ArrowDiagramV2   # noqa: E402
from kitag import ki_tag                                       # noqa: E402

OUT = os.path.join(HERE, "..", "ch08")
OK = "#e6f2e5"
ERR = "#fff3e6"


class D(DiagramV2):
    """Buses 1.6 px; hops: crossing points (x, y) where a horizontal segment jumps (arc) over a vertical wire."""
    hops = ()

    def wire(self, pts, name=None, width=None, *a, **k):
        if width is not None:
            k.setdefault("bus", not (isinstance(width, int) and width == 1))
        return super().wire(pts, name, width, *a, **k)

    def line(self, pts, arrow="end", color="#000000", sw=0.8, dash=None, jump=True):
        def on(a, b, h):
            return abs(a[1] - h[1]) < 0.1 and abs(b[1] - h[1]) < 0.1 and min(a[0], b[0]) < h[0] < max(a[0], b[0])
        hs = [h for h in self.hops if any(on(a, b, h) for a, b in zip(pts[:-1], pts[1:]))]
        if not hs:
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


def sbox(d, cx, cy, w, h, text, fill="#ffffff", size=8, term=False, bold=False):
    F = Diagram.FS
    lines = text.split("\n")
    rx = h / 2 if term else 0
    d._cell(cx - w / 2, cy - h / 2, w, h, "<br>".join((f"<b>{escape(l)}</b>" if bold else escape(l)) for l in lines),
            d._box_style(fill, LINE, 0.75, rx, None, h) + f"fontSize={size};")
    d._mute += 1
    d.rect(cx - w / 2, cy - h / 2, w, h, fill=fill, rx=rx)
    lh = size * F * 1.2
    y = cy - lh * len(lines) / 2
    for ln in lines:
        d._t(cx, y + size * F * 0.95, ln, size=size, weight="bold" if bold else "normal")
        y += lh
    d._mute -= 1
    return Box(cx - w / 2, cy - h / 2, w, h)


def lab(d, x, y, s, anchor="start", size=7.5):
    d.label(x, y, s, size=size, anchor=anchor)


def nlab(d, x, y, n, text, size=6.5):
    """Wire name with its call-out number, left-aligned at x above a horizontal wire at y (used where the kit's
    width estimate of a long name would leave the number detached from the name)."""
    from svgdiag import CALLOUT
    d._t(x, y - 2.5, str(n), size=8, weight="bold", color=CALLOUT, anchor="start")
    d._t(x + 5.0 * Diagram.FS * len(str(n)) + 3, y - 2.5, text, size=size, anchor="start")


# ============================================================================ Figure 8-1
class DA(ArrowMixin, D):
    """D with arrowheads of the printed size (rule 6.10), for the figures without a key panel."""


class DK(KeyMixin, D):
    """D with the key panel (call-outs explained inside the figure)."""


def csr_path(path):
    """IMSIC CSR side (IMSIC.sv:77-100, 157-162, 195-382): privilege check and file select, valid gating of
    the 9 files, guest-claim select, registered read data and illegal flag, read-data OR, topei outputs."""
    d = DK(1100, 528)
    DW, DH = 28, 34
    # input rows: rails to the illegal check (top), privilege-check rows, register-access rows, claims
    Y_AV, Y_WV, Y_OP, Y_PV, Y_VG, Y_AD, Y_WD, Y_CL = 44, 62, 80, 122, 144, 196, 218, 364
    XV = 238                                     # vgein vertical
    PX0, PX1, PX2 = 276, 294, 312                # rail drops into the privilege check
    GX = 472                                     # valid & select block
    GD = (482, 496, 510)                         # rail drops into the valid & select block
    XQ = 340                                     # illegal_priv drop from the privilege check
    Y_IP = 262                                   # illegal_priv row into the file stack
    FX, FW = 664, 76
    XR = 452                                     # illegal_priv riser to the illegal check
    Y_G = 220                                    # file-access bus
    d.hops = [(PX0, Y_WV), (PX0, Y_OP), (PX1, Y_OP),
              (GD[0], Y_WV), (GD[0], Y_OP), (GD[1], Y_OP),
              (XV, Y_AD), (XV, Y_WD), (XV, Y_CL), (XQ, Y_AD), (XQ, Y_WD), (XR, Y_AD), (XR, Y_WD), (XR, 116), (XR, 138),
              (GD[0], 96), (GD[1], 96), (GD[2], 96)]
    d.tag(0, 30, 56, 350, "Hart\nCSR\nunit", size=8)
    d.bracket(78, 36, 372, opens="right", stub=12)
    d.tag(1044, 40, 56, 410, "Hart\nCSR\nunit", size=8)
    d.bracket(1022, 56, 440, opens="left", stub=12)
    d.region(92, 8, 920, 512, "imsic (IMSIC, clock)", at="right", outer=True)
    # ------------------------------------------------------------- privilege check and file select
    ck = d.cloud(262, 104, 98, 58, "privilege check\nand file select", size=7.5)
    RAILS = d.align("rails")
    d.wire([(78, Y_PV), (ck.l + 5, Y_PV)], None, 3, width_at=10)
    # names written with nlab() are placed by hand at the common start of the input names (x = 108.9)
    nlab(d, 108.9, Y_PV, 1, "fromCSR_addr_bits_priv, _virt")
    with d.align("pv", start_from="rails", widths=None):   # aligned groups (rule 6.9); width as priv above
        d.wire([(78, Y_VG), (ck.l + 6, Y_VG)], "fromCSR_vgein", 6, pos=0.35, width_at=11, num=1, bus=False)
    d.junction(XV, Y_VG)
    # rails: addr_valid, wdata_valid, op to the privilege check, the valid gates and the illegal check
    ic = d.cloud(600, 26, 152, 84, "(addr.valid | wdata.valid) &\n(file illegal |\nwdata.valid & op = 0 |\n"
                 "illegal_priv)", size=7)
    with RAILS:
        d.wire([(78, Y_AV), (ic.l + 6, Y_AV)], "fromCSR_addr_valid", None, seg=0, pos=0.17, num=1)
        d.wire([(78, Y_WV), (ic.l + 5, Y_WV)], "fromCSR_wdata_valid", None, seg=0, pos=0.17, num=3)
        d.wire([(78, Y_OP), (ic.l + 4, Y_OP)], "fromCSR_wdata_bits_op", 2, seg=0, pos=0.18, width_at=8, num=3,
               size=6.5)
    for x, y in ((PX0, Y_AV), (PX1, Y_WV), (PX2, Y_OP)):
        d.junction(x, y)
        d.line([(x, y), (x, ck.t + 6)])
    # select outputs and the valid gates of the 9 files
    g = d.block(GX, 112, 46, 118, "valid &\nselect", size=7.5)
    with d.align("sel"):                                 # widths in one column; names by nlab (long names)
        d.wire([(ck.r - 4, 116), (GX, 116)], None, 9, width_at=8)
        d.wire([(ck.r - 4, 138), (GX, 138)], None, 9, width_at=8)
    nlab(d, ck.r + 4, 116, 2, "intFilesSelOH_r", size=6)
    nlab(d, ck.r + 4, 138, 2, "intFilesSelOH_w", size=6)
    for x, y in zip(GD, (Y_AV, Y_WV, Y_OP)):
        d.junction(x, y)
        d.line([(x, y), (x, g.t)])
    with d.align("ad", start_from="rails"):
        d.wire([(78, Y_AD), (GX, Y_AD)], "fromCSR_addr_bits_addr", 12, pos=0.2, width_at=10, num=3, size=6.5)
        d.wire([(78, Y_WD), (GX, Y_WD)], "fromCSR_wdata_bits_data", 64, pos=0.2, width_at=10, num=3, size=6.5)
    f = d.stack(FX, 200, FW, 150, "intFile,\nintFile_1 …\nintFile_8", depth="Figure 7-1", n=3, size=8)
    with d.align("acc", widths=None):          # width clear of the file stack
        d.wire([(g.r, Y_G), (FX, Y_G)], "fromCSR_addr*, _wdata*", "9×78", pos=0.40, width_at=24, size=6)
    # illegal_priv: to every file and to the illegal check
    d.wire([(XQ, ck.b - 4), (XQ, Y_IP), (FX, Y_IP)], None, None)
    nlab(d, XR + 10, Y_IP, 2, "illegal_priv (illegal_io_illegal_priv)")
    d.junction(XR, Y_IP)
    d.line([(XR, Y_IP), (XR, 96), (ic.l + 8, 96)])
    with d.align("til"):
        d.wire([(FX + 60, f.t), (FX + 60, ic.b - 6)], "toCSR_illegal", 9, pos=0.5, width_at=8, size=6.5)
    # claims: claims_0 / _1 to files 0 / 1, claims_2 to the guest file i with vgein + 1 = i
    cs = d.cloud(400, 340, None, None, "claims_2 & (i = vgein + 1)\nfor file i = 2…8", size=7)
    with d.align("cl", start_from="rails"):
        d.wire([(78, Y_CL), (cs.l + 4, Y_CL)], "fromCSR_claims_0…2", 3, pos=0.2, width_at=10, num=5, size=6.5)
    d.junction(XV, cs.cy + 12)
    d.line([(XV, cs.cy + 12), (cs.l + 4, cs.cy + 12)])
    with d.align("fc"):
        d.wire([(cs.r - 4, cs.cy), (FX + 20, cs.cy), (FX + 20, f.b)], "fromCSR_claim", 9, seg=0, pos=0.5, width_at=8,
               size=6.5)
    # ------------------------------------------------------------- read and illegal registers
    RX = 800
    OUT = d.align("out")
    il = d.dff(RX, Y_OP - 17 - 6, DW, DH)
    rd = d.dff(RX, 214 - DH / 2, DW, DH)
    d.times(RX + DW + 9, rd["box"].t - 4, 9)
    d.label(RX + DW / 2 + 6, il["box"].t - 6, "toCSR_illegal_d", size=7, weight="bold", anchor="start")
    d.label(RX + DW / 2 + 6, rd["box"].b + 14, "intfile_rdata_d", size=7, weight="bold", anchor="start")
    d.cycle_cut(RX + DW / 2, il["box"].t, rd["box"].b, ext=10)
    d.wire([(ic.r - 4, il["d"][1]), il["d"]], None, None)
    with OUT:
        d.wire([il["q"], (1018, il["q"][1])], "toCSR_illegal", None, pos=0.5, num=4)
    with d.align("rd"):
        d.wire([(FX + FW, 214), rd["d"]], "rdata", "9×64", pos=0.3, width_at=30, size=6.5)
    om = d.block(844, 194, 32, 40, "OR\nof 9", size=7.5)
    d.wire([rd["q"], (om.l, 214)], None, None, bus=True)
    with OUT:
        d.wire([(om.r, 214), (1018, 214)], "toCSR_rdata*", 64, pos=0.47, width_at=8, num=4)
    with OUT:
        d.wire([(FX + FW, 268), (1018, 268)], "toCSR_platSel_0, _1", 2, pos=0.66, width_at=12, num=6)
        d.wire([(FX + FW, 290), (1018, 290)], "toCSR_pendings", 9, pos=0.66, width_at=12, num=6)
    # ------------------------------------------------------------- topei outputs (combinational)
    PM = 740
    pm = d.mux(PM, 392, 22, 70, "ParallelMux", out="right")
    with d.align("gt"):
        d.wire([(FX + 50, f.b), (FX + 50, 426), (PM, 426)], "guest topeis", "7×9", seg=0, pos=0.5, width_at=22,
               size=6.5)
    oh = d.block(560, 468, 124, 34, "one-hot of\n(vgein − 1)[2:0]", size=7)
    ki_tag(d, oh.r + 6, oh.cy + 5, 3)
    d.line([(XV, Y_VG), (XV, 485), (oh.l, 485)])
    d.wire([(oh.r, 485), (PM + 11, 485), (PM + 11, 456)], None, 7, sel=True, width_at=8)
    wr = d.block(784, 392, 78, 70, "{7'b0, topei,\n7'b0, topei}", size=7)
    d.wire([(PM + 22, 427), (wr.l, 427)], None, 9, width_at=8)
    with d.align("tms"):
        d.wire([(FX + FW, 310), (823, 310), (823, wr.t)], "topei of M, S", "2×9", seg=0, pos=0.45, width_at=8,
               size=6.5)
    with OUT:
        d.wire([(wr.r, 427), (1018, 427)], "toCSR_topeis_0…2", "3×32", pos=0.36, width_at=40, num=6, size=6.5)
    d.legend(250, 450, ["MSI set inputs of the files", "not shown (Figures 6-1, 7-1)."], size=7, style="italic")
    d.key_panel([
        (1, "Access and privilege", "Access valid, privilege, virtualization mode and the 6-bit vgein."),
        (2, "File selects and illegal privilege", "9-bit one-hot read and write selects, illegal-privilege flag."),
        (3, "Register access", "Register number, operation and write data (78 bits) with their valids, to each file."),
        (4, "Illegal flag and read data", "Both registered; the 64-bit read data of the 9 files is ORed."),
        (5, "Claims", "The claims of the M file, of the S file and of the selected guest file."),
        (6, "Interrupt signals", "Platform-delivery selects, 9 pending signals, 3 top-interrupt values."),
    ], side="bottom", cols=2, num_size=8, max_lines=1)
    d.save(path)


# ============================================================================ Figure 8-2
def csr_check(path):
    """Privilege check, file selection and illegal reporting of one CSR access (IMSIC.scala:349-386, 463-468,
    file: 287-295)."""
    d = DA(560, 640)
    A, R = 230, 450
    t0 = sbox(d, A, 20, 220, 26, "CSR access (addr.valid)", fill=OK, size=8.5, term=True, bold=True)
    q1 = d.decision(A, 78, 150, 46, "virt = 1?", size=8)
    q2 = d.decision(A, 150, 200, 56, "priv = S and\n1 ≤ vgein ≤ 7?", size=8)
    q3 = d.decision(R, 150, 150, 56, "priv = M\nor S?", size=8)
    e4 = sbox(d, R + 10, 232, 150, 36, "illegal_priv = 1: no file\nselected; rdata = 0", fill=ERR)
    a5 = sbox(d, A, 232, 230, 36, "Select file: M → 0, S → 1,\nS with virt → 1 + vgein")
    q6 = d.decision(A, 306, 200, 56, "wdata.valid and\nop ≠ ILLEGAL?", size=8)
    a7 = sbox(d, A, 380, 220, 36, "Write the selected file at the\nnext clock edge")
    a8 = sbox(d, A, 446, 230, 36, "Read the selected file; rdata\nregistered (intfile_rdata_d)")
    q9 = d.decision(A, 520, 280, 66, "Odd iselect in 0x80…0xFF,\nop = ILLEGAL with wdata.valid,\nor illegal_priv?", size=7.5)
    e10 = sbox(d, R + 10, 520, 140, 26, "illegal = 1 (next cycle)", fill=ERR)
    dn = sbox(d, A, 606, 220, 26, "rdata valid in the next cycle", fill=OK, size=8.5, term=True, bold=True)
    d.hops = [(348, 196)]
    d.line([(A, t0.b), (A, q1.t)])
    d.line([(A, q1.b), (A, q2.t)]); lab(d, A + 6, q1.b + 11, "Y")
    d.line([(q1.r, 78), (R, 78), (R, q3.t)]); lab(d, q1.r + 8, 73, "N")
    d.line([(A, q2.b), (A, a5.t)]); lab(d, A + 6, q2.b + 11, "Y")
    d.line([(q2.r, 150), (348, 150), (348, 232), (e4.l, 232)]); lab(d, q2.r + 6, 145, "N")
    d.line([(R, q3.b), (R, 196), (A, 196)], arrow=None); lab(d, R + 6, q3.b + 11, "Y")
    d.junction(A, 196)
    d.line([(q3.r, 150), (548, 150), (548, 232), (e4.r, 232)]); lab(d, q3.r + 6, 145, "N")
    d.line([(A, a5.b), (A, q6.t)])
    d.line([(A, q6.b), (A, a7.t)]); lab(d, A + 6, q6.b + 11, "Y")
    d.line([(A, a7.b), (A, a8.t)])
    d.line([(q6.l, 306), (70, 306), (70, 446), (a8.l, 446)]); lab(d, q6.l - 10, 301, "N", anchor="middle")
    d.line([(A, a8.b), (A, q9.t)])
    d.line([(R + 10, e4.b), (R + 10, e10.t)])
    d.line([(q9.r, 520), (e10.l, 520)]); lab(d, (q9.r + e10.l) / 2, 515, "Y", anchor="middle")
    d.line([(A, q9.b), (A, dn.t)]); lab(d, A + 6, q9.b + 11, "N")
    d.line([(R + 10, e10.b), (R + 10, 606), (dn.r, 606)])
    pts = ((q1.l + 22, q1.cy - 20), (q2.l + 30, q2.cy - 24), (q3.l + 22, q3.cy - 24), (a5.l - 9, a5.cy),
           (q6.l + 30, q6.cy - 24), (a7.l - 9, a7.cy), (a8.l - 9, a8.t + 5), (q9.l + 34, q9.cy - 25))
    for n, (x, y) in enumerate(pts, start=1):
        d.callout(x, y, n)
    d.save(path)


# ============================================================================ Figure 8-3
def topei_layout(path):
    d = Diagram(560, 110)
    fields = [("31", "25", "0", 1.4), ("24", "16", "interrupt identity (topei)", 3.0),
              ("15", "9", "0", 1.4), ("8", "0", "interrupt priority (topei)", 3.0)]
    x0, y0, W, H = 20, 40, 520, 34
    tot = sum(f[3] for f in fields)
    x = x0
    for hi, lo, name, w in fields:
        ww = W * w / tot
        d.rect(x, y0, ww, H, fill=REG_FILL if name != "0" else "#ffffff", stroke=LINE)
        d.text(x + ww / 2, y0 + H / 2 + 3, name, size=8)
        d.text(x + 6, y0 - 6, hi, size=7.5, anchor="start")
        d.text(x + ww - 6, y0 - 6, lo, size=7.5, anchor="end")
        x += ww
    d.text(x0 + W / 2, y0 + H + 22, "toCSR_topeis_0 (M), toCSR_topeis_1 (S), toCSR_topeis_2 (VS): 32 bits each",
           size=7.5)
    d.save(path)


# ============================================================================ Figure 8-2 (new): file selection
def file_select(path):
    """Which interrupt file each hart-side signal reaches (IMSIC.scala:344-462, IMSIC.sv): the window file select
    of the CSR accesses, the claims, the top-interrupt outputs (guest output through a one-hot of bits 2:0 of
    vgein - 1, known issue 3), the pending and platform-delivery outputs. All combinational."""
    d = DK(1060, 440)
    LX, XR, XB = 78, 140, 480
    FX, FW = 534, 90
    F0, F1, FG, FH = 40, 150, 262, 84
    RX = 980
    Y_PV, Y_VG = 56, 88
    Y_C0, Y_C1 = F0 + 66, F1 + 66
    Y_C2, Y_CV = 346, 368
    Y_DEC = 410
    d.hops = [(XR, Y_C0), (XR, Y_C1), (XR, Y_C2), (XB, Y_C0), (XB, Y_C1)]
    d.tag(0, 30, 56, 400, "Hart\nCSR\nunit", size=8)
    d.bracket(LX, 46, Y_DEC + 8, opens="right", stub=12)
    d.tag(RX + 22, 30, 56, 330, "Hart\nCSR\nunit", size=8)
    d.bracket(RX, 48, FG + 66, opens="left", stub=12)
    d.region(92, 8, 874, 432, "imsic (IMSIC, clock)", at="right", outer=True)
    CL, OUT, TP = d.align("cl", start_from="in"), d.align("out"), d.align("tp")
    ck = d.cloud(250, 40, None, None, "privilege check\nand file select", size=7.5)
    with d.align("in"):                                   # aligned groups (rule 6.9)
        d.wire([(LX, Y_PV), (ck.l + 4, Y_PV)], "fromCSR_addr_bits_priv, _virt", 3, pos=0.52, width_at=12, size=6.5)
        d.wire([(LX, Y_VG), (ck.l + 14, Y_VG)], "fromCSR_vgein", 6, pos=0.66, width_at=12, num=1, size=6.5)
    d.junction(XR, Y_VG)
    d.line([(XR, Y_VG), (XR, Y_DEC)], arrow=None)
    ys = (F0 + 20, F1 + 20, FG + 20)
    d.wire([(ck.r - 6, ck.cy), (XB, ck.cy), (XB, ys[0])], "intFilesSelOH_r, _w", None, seg=0, pos=0.5, num=1,
           size=6.5, arrow=None, bus=True)
    d.junction(XB, ys[0])
    d.line([(XB, ys[0]), (XB, ys[2])], arrow=None, sw=1.6)
    d.junction(XB, ys[1])
    with d.align("fan"):
        for y, w_, t in ((ys[0], "2×1", "[0]"), (ys[1], "2×1", "[1]"), (ys[2], "2×7", "[8:2]")):
            d.wire([(XB, y), (FX, y)], t, w_, pos=0.3, width_at=20, size=6.5, bus=w_ == "2×7")
    f0 = d.block(FX, F0, FW, FH, "intFile", sub="file 0, M")
    f1 = d.block(FX, F1, FW, FH, "intFile_1", sub="file 1, S")
    fg = d.stack(FX, FG, FW, FH, "intFile_2 …\nintFile_8", sub="files 2…8,\nguests 1…7", n=3)
    with CL:
        d.wire([(LX, Y_C0), (FX, Y_C0)], "fromCSR_claims_0", None, pos=0.5, num=2, size=6.5)
        d.wire([(LX, Y_C1), (FX, Y_C1)], "fromCSR_claims_1", None, pos=0.5, num=2, size=6.5)
    cs = d.cloud(300, 322, None, None, "claims_2 &\n(i = vgein + 1)\nfor file i = 2…8", size=7)
    with CL:
        d.wire([(LX, Y_C2), (cs.l + 6, Y_C2)], "fromCSR_claims_2", None, pos=0.6, num=3, size=6.5)
    d.junction(XR, Y_CV)
    d.line([(XR, Y_CV), (cs.l + 6, Y_CV)])
    yc = FG + 66
    with d.align("fc"):
        d.wire([(cs.r - 6, cs.cy), (FX - 20, cs.cy), (FX - 20, yc), (FX, yc)], "fromCSR_claim", 7, seg=0, pos=0.5,
               width_at=10, size=6.5)
    OX = FX + FW
    FM = 776
    for f, k in ((f0, 0), (f1, 1)):
        with OUT:
            d.wire([(OX, f.t + 14), (RX, f.t + 14)], f"toCSR_pendings[{k}]", None, pos=0.62, num=6, size=6.5)
            d.wire([(OX, f.t + 34), (RX, f.t + 34)], f"toCSR_platSel_{k}", None, pos=0.62, num=6, size=6.5)
        fm = d.block(FM, f.t + 46, 84, 32, "{7'b0, topei,\n7'b0, topei}", size=7)
        with TP:
            d.wire([(OX, fm.cy), (FM, fm.cy)], "toCSR_topei", 9, pos=0.35, width_at=10, size=6.5)
        with OUT:
            d.wire([(fm.r, fm.cy), (RX, fm.cy)], f"toCSR_topeis_{k}", 32, pos=0.4, width_at=10, num=5, size=6.5)
    with OUT:
        d.wire([(OX, fg.t + 14), (RX, fg.t + 14)], "toCSR_pendings[8:2]", 7, pos=0.62, width_at=10, num=6, size=6.5)
    PM = 724
    pm = d.mux(PM, fg.t + 23, 22, 78, "ParallelMux", out="right")    # tall enough for its name
    with TP:
        d.wire([(OX, pm.cy), (PM, pm.cy)], "toCSR_topei", "7×9", pos=0.42, width_at=20, size=6.5, bus=True)
    fm2 = d.block(FM, pm.cy - 16, 84, 32, "{7'b0, topei,\n7'b0, topei}", size=7)
    d.wire([(pm.r, pm.cy), (FM, pm.cy)], None, 9, width_at=10)
    with OUT:
        d.wire([(fm2.r, pm.cy), (RX, pm.cy)], "toCSR_topeis_2", 32, pos=0.4, width_at=10, num=5, size=6.5)
    oh = d.block(PM - 140, Y_DEC - 16, 112, 32, "one-hot of\n(vgein − 1)[2:0]", size=7.5)
    d.wire([(XR, Y_DEC), (oh.l, Y_DEC)], None, None)
    d.wire([(oh.r, Y_DEC), (PM + 11, Y_DEC), (PM + 11, pm.b - 4)], None, 7, sel=True, width_at=10)
    d.callout(PM + 26, Y_DEC - 12, 4)
    ki_tag(d, oh.r + 6, Y_DEC + 6, 3)
    d.key_panel([
        (1, "Window file select", "Privilege, virtualization mode and vgein give one-hot read and write selects "
            "of file 0, file 1 or file 1 + vgein."),
        (2, "M and S claims", "claims_0 clears in file 0, claims_1 in file 1."),
        (3, "Guest claim", "claims_2 reaches file i only when i = vgein + 1 (whole vgein compared)."),
        (4, "Guest top-interrupt select", "One-hot of bits 2:0 of vgein − 1 over the topei of files 2…8."),
        (5, "Top-interrupt outputs", "Identity in bits 24:16 and 8:0: file 0, file 1, the selected guest file."),
        (6, "Pending and platform delivery", "One pending bit per file in file order; platSel of files 0 and 1."),
    ], side="bottom", cols=2, num_size=8, max_lines=2)
    d.save(path)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    build(csr_path, os.path.join(OUT, "fig-08-01-csr-path.svg"), landscape=True)
    build(file_select, os.path.join(OUT, "fig-08-04-file-select.svg"), landscape=True)
    csr_check(os.path.join(OUT, "fig-08-02-csr-check.svg"))
    topei_layout(os.path.join(OUT, "fig-08-03-topei-layout.svg"))
