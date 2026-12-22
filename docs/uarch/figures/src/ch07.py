"""Chapter 7 figures: interrupt files.

Names and widths from the generated Verilog of the TileLink IPs (gen_tl: IntFile.sv = M and S files, IntFile_2.sv =
guest files) and IMSIC.scala:207-341.

  fig-07-01-intfile.svg       one interrupt file (IntFile; the guest file differs as listed in the text)
  fig-07-02-topei-flow.svg    top interrupt selection (flowchart)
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

OUT = os.path.join(HERE, "..", "ch07")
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


def sbox(d, cx, cy, w, h, text, state=None, fill="#ffffff", size=8, term=False, bold=False):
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


# ============================================================================ Figure 7-1
class DK(KeyMixin, D):
    """D with the key panel (call-outs explained inside the figure)."""


def intfile(path):
    """IntFile (IMSIC.scala:207-341): indirect registers, write former, MSI set, claim clear, read mux,
    top interrupt selection, pending, platSel, illegal_csr. The eip word update is drawn as the RTL does it
    (last when-block wins, IMSIC.scala:267-289, 297-304, 334-339): a priority mux per word with claim clear
    (priority 1), MSI set of the old word (2) and register write (3); an MSI set drops a register write to the
    same word in that cycle (tag KI 2)."""
    d = DK(960, 470)
    XO2 = 956                                  # output wire ends (room for the aligned output labels)
    XA, XB, RX = 168, 314, 390                 # addr junction, CSR write bus, register column
    VD, VP, VE, VT = 498, 510, 522, 534        # verticals: eidelivery, eips, eies, eithreshold
    Y_ED, Y_ET, Y_EP, Y_EE, Y_IP, Y_LD = 50, 92, 174, 246, 122, 296
    Y_CL = 230                                 # claim clear row
    d.hops = [(XB, Y_IP), (XB, Y_EP), (XB, Y_CL),
              (VD, Y_ET), (VD, Y_IP), (VD, Y_EP), (VD, Y_EE),
              (VP, Y_ET), (VP, Y_IP), (VP, Y_EE), (VP, Y_LD),
              (VE, Y_ET), (VE, Y_IP), (VE, Y_LD),
              (VT, Y_IP), (VT, Y_EP), (VT, Y_EE), (VT, Y_LD)]
    # ---------------------------------------------------------------- neighbours
    d.tag(-40, 34, 54, 100, "IMSIC:\nCSR\nselect", size=8)
    d.bracket(38, 44, 128, opens="right", stub=14)
    d.tag(-40, 156, 54, 36, "IMSIC:\nMSI set", size=8)
    d.bracket(38, 168, 180, opens="right", stub=14)
    d.tag(-40, Y_CL - 18, 54, 36, "IMSIC:\nclaim", size=8)
    d.bracket(38, Y_CL - 6, Y_CL + 6, opens="right", stub=14)
    d.tag(XO2 + 20, 30, 44, 352, "IMSIC", size=8)
    d.bracket(XO2 + 4, 48, 372, opens="left", stub=12)
    d.region(52, 6, 852, 458, "IntFile", at="right", outer=True)
    # aligned groups (wirealign.py, rule 6.9): inputs from the IMSIC, outputs to the IMSIC
    IN, OUT = d.align("in"), d.align("out", start=816)    # names clear of the IntFile border
    # ---------------------------------------------------------------- inputs and write path
    wc = d.cloud(182, 36, None, None, "write former and\ndecode (RegMapDV)", size=7.5)
    with IN:
        d.wire([(38, 52), (wc.l + 6, 52)], "fromCSR_addr*", 12, pos=0.41, width_at=38, num=1)
    d.junction(XA, 52)
    with IN:
        d.wire([(38, 74), (wc.l + 4, 74)], "fromCSR_wdata*", 66, pos=0.41, width_at=36, num=1)
    with IN:
        d.wire([(38, Y_IP), (240, Y_IP), (240, wc.b - 4)], "illegal_io_illegal_priv", None, seg=0, pos=0.44, size=6.5)
    d.junction(240, Y_IP)
    YW = 58
    BUS = 1.6
    d.line([(wc.r - 4, YW), (XB, YW)], arrow=None, sw=BUS)
    d.junction(XB, YW)
    d.line([(XB, YW), (XB, Y_ED), (RX, Y_ED)], sw=BUS)
    d.line([(XB, YW), (XB, Y_EE), (RX, Y_EE)], sw=BUS)
    d.junction(XB, Y_ET)
    with d.align():
        d.wire([(XB, Y_ET), (RX, Y_ET)], "wdata, wmask", None, pos=0.5, size=6.5)
    d.line([(XB - 3, 110), (XB + 3, 102)], arrow=None, sw=0.8, jump=False)       # width of the write bus
    d.text(XB + 4, 112, "2×64", size=6, anchor="start")
    d.junction(XB, 152)
    # registers
    ed = d.block(RX, Y_ED - 17, 96, 34, "eidelivery", depth="write filter", size=8, fill=REG_FILL, stroke=REG_STROKE)
    et = d.block(RX, Y_ET - 14, 96, 28, "eithreshold", size=8, fill=REG_FILL, stroke=REG_STROKE)
    ep = d.store(RX, Y_EP - 24, 96, 48, "eips", depth="8 × 64", size=8)
    ee = d.store(RX, Y_EE - 24, 96, 48, "eies", depth="8 × 64", size=8)
    # eips word update as the RTL does it (Section 7.7; last when-block wins): priority 1 claim clear,
    # 2 MSI set of the old word, 3 register write; the MSI set drops a register write to the same word (KI 2)
    MX = 354
    d.mux(MX, 138, 18, 72, "", out="right", inputs=[(152, "3"), (Y_EP, "2"), (196, "1")])
    d.line([(XB, 152), (MX, 152)], sw=BUS)
    d.line([(MX + 18, Y_EP), (RX, Y_EP)], sw=BUS)
    ki_tag(d, MX + 4, 213, 2)
    ms = d.cloud(200, 154, None, None, "set bit id[5:0]\nof word id[8:6]", size=7.5)
    cl = d.cloud(176, Y_CL - 27, None, None, "clear bit\ntopei[5:0] of\nword topei[8:6]", size=7.5)
    with IN:
        d.wire([(38, Y_EP), (ms.l + 4, Y_EP)], "fromCSR_seteipnum*", 9, pos=0.46, width_at=20, num=2, size=6.5)
    d.line([(ms.r - 4, Y_EP), (MX, Y_EP)], sw=BUS)
    with IN:
        d.wire([(38, Y_CL), (cl.l + 4, Y_CL)], "fromCSR_claim", None, pos=0.44, num=3)
    d.line([(cl.r - 4, Y_CL), (MX - 6, Y_CL), (MX - 6, 196), (MX, 196)], sw=BUS)
    d.legend(262, 318, ["Register write: old & ~wmask | wdata & wmask.",
                        "MSI set and claim clear change one bit of the old word.",
                        "eip word update priority: 1 claim, 2 MSI set, 3 register write."],
             size=7, style="italic")
    # ---------------------------------------------------------------- read path
    RMX = 640
    d.mux(RMX, 37, 22, 240, "rdata: LookupTreeDefault(iselect)", out="right")
    for y in (Y_ED, Y_ET, Y_EP, Y_EE):
        d.line([(RX + 96, y), (RMX, y)])
    d.line([(240, Y_IP), (RMX, Y_IP)])
    XV = 678                                    # fromCSR_addr_valid drop
    with d.align("top"):
        d.wire([(XA, 52), (XA, 18), (XV, 18)], "fromCSR_addr* (iselect, valid)", None, seg=1, pos=0.42, arrow=None)
    d.junction(RMX + 11, 18)
    d.wire([(RMX + 11, 18), (RMX + 11, 41)], None, 12, width_at=8, sel=True)
    ic = d.cloud(704, 32, None, None, "illegal_csr:\nodd iselect\nin 0x80…0xFF", size=7)
    d.junction(XV, 18)
    d.line([(XV, 18), (ic.cx, 18), (ic.cx, ic.t + 4)])
    with OUT:
        d.wire([(ic.r - 4, 58), (XO2, 58)], "toCSR_illegal", None, num=6)
    g_in, g_out = d.lgate(692, 136, "and", n=2, pitch=14, h=28)
    with d.align("av"):
        d.wire([(XV, 18), (XV, g_in[0][1]), g_in[0]], "fromCSR_addr_valid", None, seg=0, pos=0.55, size=6.5)
    d.line([(RMX + 22, 157), g_in[1]], sw=BUS)
    with OUT:
        d.wire([g_out, (XO2, 150)], "toCSR_rdata*", 64, pos=0.5, width_at=10, num=4)
    # ---------------------------------------------------------------- eidelivery decodes
    for v, y0 in ((VD, Y_ED), (VP, Y_EP), (VE, Y_EE), (VT, Y_ET)):
        d.junction(v, y0)
    XL, XO = 680, 694                           # eidelivery decode vertical, decode blocks
    d.line([(VD, Y_ED), (VD, Y_LD), (XL, Y_LD), (XL, 214), (XO, 214)])
    d.junction(XL, 262)
    o_pl = d.op(XO, 204, 96, 20, "== 0x4000_0000", size=7)
    with OUT:
        d.wire([(o_pl.r, 214), (XO2, 214)], "toCSR_platSel", None, num=5)
    pc = d.cloud(XO, 242, None, None, "eidelivery = 1\n& topei ≠ 0", size=7)
    d.line([(XL, 262), (pc.l + 4, 262)])
    with OUT:
        d.wire([(pc.r - 4, 262), (XO2, 262)], "toCSR_pending", None, num=5)
    # ---------------------------------------------------------------- top interrupt selection
    a_in, a_out = d.lgate(546, 330, "and", n=2, pitch=14, h=30)
    d.line([(VP, Y_EP), (VP, a_in[0][1]), a_in[0]])
    d.line([(VE, Y_EE), (VE, a_in[1][1]), a_in[1]])
    PX = 646
    d.mux(PX, 300, 22, 116, "ParallelPriorityMux", out="right", inputs=[(345, ""), (402, "")])
    with d.align("ee"):
        d.wire([a_out, (PX, 345)], "eip & eie", 512, pos=0.36, width_at=20, size=6.5)
    d.const(PX - 4, 400, "1")
    J8 = (674, 358)
    d.line([(PX + 22, 358), J8], arrow=None)
    d.junction(*J8)
    TM = 776
    d.mux(TM, 340, 18, 44, "", out="right")
    with d.align("xt"):
        d.wire([J8, (674, 350), (TM, 350)], "xtopei", 10, seg=1, pos=0.4, width_at=16)
    d.const(TM - 4, 374, "0")
    o_th = d.op(684, 412, 92, 22, "≤ eithreshold − 1", size=7)
    d.line([J8, (674, 423), (o_th.l, 423)])
    d.line([(VT, Y_ET), (VT, 446), (752, 446), (752, o_th.b)])
    d.wire([(o_th.r, 423), (TM + 9, 423), (TM + 9, 380)], None, None, sel=True)
    J9 = (806, 362)
    d.line([(TM + 18, 362), J9], arrow=None)
    d.junction(*J9)
    with OUT:
        d.wire([J9, (XO2, 362)], "toCSR_topei", 9, pos=0.45, width_at=8, num=5)
    d.line([J9, (J9[0], 304), (pc.cx, 304), (pc.cx, pc.b - 3)])
    d.line([J9, (J9[0], 456), (246, 456), (246, cl.b - 4)])
    d.key_panel([
        (1, "Register access", "The 12-bit register number (iselect), operation and 64-bit write data "
                               "of a hart access, after the file selection."),
        (2, "MSI set", "The 9-bit identity and the set pulse: the pulse of the gateway and its repeat one "
                       "cycle later."),
        (3, "Claim", "The claim of the top interrupt of the file."),
        (4, "Read data", "The register selected by iselect; 0 for an unmapped register number and when no "
                         "register access is valid."),
        (5, "Interrupt signals", "The platform-delivery select, the pending signal and the 9-bit top "
                                 "interrupt of the file."),
        (6, "Illegal register number", "Raised for an odd register number in 0x80…0xFF."),
    ], side="bottom", cols=3, num_size=8)
    d.save(path)


# ============================================================================ Figure 7-2
def topei_flow(path):
    """Top interrupt selection of one file (IMSIC.scala:306-332). Combinational."""
    d = ArrowDiagramV2(520, 470)
    A, R = 210, 420
    t0 = sbox(d, A, 20, 270, 26, "eips, eies, eithreshold or eidelivery changes", fill=OK, size=8.5, term=True, bold=True)
    q1 = d.decision(A, 84, 190, 56, "Any identity i with\neip[i] & eie[i] = 1?", size=8)
    a2 = sbox(d, A, 160, 220, 36, "xtopei = lowest such i\n(priority tree over 512 + 1 positions)")
    q3 = d.decision(A, 238, 190, 56, "xtopei ≤ eithreshold − 1\n(64-bit arithmetic)?", size=8)
    a4 = sbox(d, A, 312, 150, 26, "topei = xtopei")
    a5 = sbox(d, R, 238, 140, 26, "topei = 0", fill=ERR)
    a1 = sbox(d, R, 84, 140, 36, "xtopei = 512, which\ntruncates to 0")
    q6 = d.decision(A, 380, 190, 56, "eidelivery = 1 and\ntopei ≠ 0?", size=8)
    a7 = sbox(d, A, 448, 150, 26, "pending = 1", fill=OK)
    a8 = sbox(d, R, 380, 140, 26, "pending = 0", fill=ERR)
    d.line([(A, t0.b), (A, q1.t)])
    d.line([(A, q1.b), (A, a2.t)]); lab(d, A + 6, q1.b + 11, "Y")
    d.line([(A, a2.b), (A, q3.t)])
    d.line([(A, q3.b), (A, a4.t)]); lab(d, A + 6, q3.b + 11, "Y")
    d.line([(A, a4.b), (A, q6.t)])
    d.line([(A, q6.b), (A, a7.t)]); lab(d, A + 6, q6.b + 11, "Y")
    d.line([(q1.r, 84), (a1.l, 84)]); lab(d, (q1.r + a1.l) / 2, 79, "N", anchor="middle")
    d.line([(q3.r, 238), (a5.l, 238)]); lab(d, (q3.r + a5.l) / 2, 233, "N", anchor="middle")
    d.line([(q6.r, 380), (a8.l, 380)]); lab(d, (q6.r + a8.l) / 2, 375, "N", anchor="middle")
    d.line([(R, a1.b), (R, a5.t)])
    d.line([(R, a5.b), (R, 340), (A, 340)], arrow=None)
    d.junction(A, 340)
    pts = ((q1.l + 30, q1.cy - 22), (a2.l - 9, a2.cy), (q3.l + 30, q3.cy - 22), (q6.l + 30, q6.cy - 22))
    for n, (x, y) in enumerate(pts, start=1):
        d.callout(x, y, n)
    d.save(path)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    build(intfile, os.path.join(OUT, "fig-07-01-intfile.svg"), landscape=True)
    topei_flow(os.path.join(OUT, "fig-07-02-topei-flow.svg"))
