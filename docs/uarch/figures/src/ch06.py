"""Chapter 6 figures: MSI link between the IMSIC bus side and the CPU side.

Names and widths from the generated Verilog of the TileLink IPs (gen_tl: TLRegIMSIC.sv, IMSICGateWay.sv, IMSIC.sv,
AsyncResetSynchronizerShiftReg_w1_d3_i0.sv). Every register drawn is a flop of these modules.

  fig-06-01-msi-link.svg      MSI link: handshake registers, synchronizers, gateway, file set pulses
  fig-06-02-handshake-fsm.svg handshake state machine of the bus side (handshakeState)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from svgdiag import Diagram                                  # noqa: E402
from svgdiag_v2 import DiagramV2, REG_FILL, REG_STROKE        # noqa: E402
from keypanel import KeyMixin, build, ArrowMixin, ArrowDiagram, ArrowDiagramV2   # noqa: E402

OUT = os.path.join(HERE, "..", "ch06")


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
        if not hs or dash:
            return super().line(pts, arrow, color, sw, dash, jump)
        if not self._mute:
            self._edge(pts, arrow, color, sw, dash, jump=jump)
        out = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
        for a, b in zip(pts[:-1], pts[1:]):
            for h in sorted([h for h in hs if on(a, b, h)], key=lambda h: h[0], reverse=b[0] < a[0]):
                sg = 1 if b[0] > a[0] else -1
                out += f" L{h[0] - sg * 4:.1f},{h[1]:.1f} A4,4 0 0 {1 if sg > 0 else 0} {h[0] + sg * 4:.1f},{h[1]:.1f}"
            out += f" L{b[0]:.1f},{b[1]:.1f}"
        self.items.append(f'<path d="{out}" fill="none" stroke="{color}" stroke-width="{sw}"/>')
        if arrow in ("end", "both"):
            self._head(pts[-2], pts[-1], color)
        if arrow in ("start", "both"):
            self._head(pts[1], pts[0], color)


class DK(KeyMixin, D):
    """D with the key panel (call-outs explained inside the figure)."""


def msi_link(path):
    """MSI link. The two 3-flop synchronizer chains exist only with the async bridge
    (EnableImsicAsyncBridge = true); without it msiio_vld_req and msiio_vld_ack pass
    directly (IMSIC.scala:180-184, 788-792): each chain in a dash-dot outline, its bypass as a dash-dot wire."""
    DD = "8 3 2 3"
    d = DK(1252, 400)
    DW, DH = 28, 34                       # flop size
    XE = 790 + DW / 2                     # msi_vld_ris_cpu column
    d.hops = [(XE, 144), (628, 187), (650, 187), (906, 187), (906, 247), (628, 242), (650, 242)]
    # ---------------------------------------------------------------- regions
    d.region(6, 14, 334, 372, "axireg (soc_clock)", at="left", outer=True)
    d.region(450, 14, 792, 372, "imsic (clock)", at="right", outer=True)
    d.region(462, 40, 460, 322, "imsicGateWay", at="right")
    # ---------------------------------------------------------------- bus side
    DHE = 40                              # flop with an enable: taller, so that EN clears D and Q
    ff = d.store(34, 156, 66, 58, "fifo_sync", depth="8 × 13", cells=5, size=8)
    fsm = d.block(150, 50, 96, 50, "Handshake\nstate machine", sub="handshakeState", size=7.5,
                  fill=REG_FILL, stroke=REG_STROKE)
    rq = d.dff(290, 58, DW, DH, title="msi_vld_req")
    dt = d.dff(290, 187 - DHE / 2, DW, DHE, en=True, sub="msi_id_data")
    d.wire([(fsm.r, 75), rq["d"]], None, None)
    with d.align("deqb"):                      # aligned groups (rule 6.9)
        d.wire([(ff.r, 187), dt["d"]], "io_deq_bits", 13, pos=0.4, width_at=26)
    # dequeue: io_deq_ready (state machine idle) AND io_deq_valid
    with d.align("deqr"):
        d.wire([(fsm.l, 70), (66, 70), (66, ff.t)], "io_deq_ready", None, seg=1, pos=0.5, size=6.5)   # long enough for the name
    d.junction(112, 70)
    g_in, g_out = d.lgate(222, 114, "and", n=2, pitch=12, h=28)
    d.line([(112, 70), (112, g_in[0][1]), g_in[0]])
    with d.align("deqv"):
        d.wire([(ff.r, 162), (196, 162), (196, g_in[1][1]), g_in[1]], "io_deq_valid", None, seg=0, pos=0.5,
               size=6.5)
    JF = (270, g_out[1])
    d.line([g_out, JF], arrow=None)
    d.junction(*JF)
    d.line([JF, (dt["en"][0], JF[1]), dt["en"]])
    d.line([JF, (270, 110), (226, 110), (226, fsm.b)])
    # acknowledge synchronizer of the bus side (data flows right to left; async bridge only)
    YA = 307
    d.outline(134, 272, 170, 74, None, dash=DD)
    d.text(140, 283, "async bridge only", size=6.5, weight="bold", anchor="start")
    sx = [262, 210, 158]
    for k, x in enumerate(sx):
        d.dff(x, YA - DH / 2, DW, DH, pins=("Q", "D"))
        d.cycle_cut(x + DW / 2, YA - DH / 2, YA + DH / 2, ext=5)
        if k:
            d.line([(sx[k - 1], YA), (x + DW, YA)])
    d.text(224, 340, "msi_vld_ack_soc_chain", size=7, weight="bold")
    with d.align("ioq"):
        d.wire([(158, YA), (26, YA), (26, 62), (fsm.l, 62)], "io_q", None, seg=1, pos=0.3, num=4)   # name clear of the region border
    d.junction(96, YA)
    d.junction(316, YA)
    d.line([(316, YA), (316, 362), (96, 362), (96, YA)], arrow=None, dash=DD)
    d.text(206, 375, "without bridge", size=6.5, style="italic")
    # ---------------------------------------------------------------- link wires (names in the gap between the sides)
    YR = 75
    with d.align("link"):
        d.wire([rq["q"], (470, YR)], "msiio_vld_req", None, pos=0.51, num=1, arrow=None)
        d.wire([dt["q"], (506, 187)], "msiio_data", 13, pos=0.40, num=1, arrow=None, width_at=30)
    # ---------------------------------------------------------------- CPU side: request synchronizer (async bridge only)
    cx = [482, 524, 566]
    d.outline(472, 46, 140, 88, None, dash=DD)
    for k, x in enumerate(cx):
        d.dff(x, YR - DH / 2, DW, DH)
        d.cycle_cut(x + DW / 2, YR - DH / 2, YR + DH / 2, ext=5)
        if k:
            d.line([(cx[k - 1] + DW, YR), (x, YR)])
    d.line([(470, YR), (cx[0], YR)])
    d.junction(470, YR)
    d.text(542, 114, "msi_vld_req_cpu_chain", size=7, weight="bold")
    d.text(542, 126, "async bridge only", size=6.5, weight="bold")
    d.line([(cx[2] + DW, YR), (618, YR)], arrow=None)
    d.line([(470, YR), (470, 142), (618, 142), (618, YR)], arrow=None, dash=DD)
    d.junction(618, YR)
    d.text(542, 154, "without bridge", size=6.5, style="italic")
    J1 = (628, YR)
    d.line([(618, YR), J1], arrow=None)
    d.junction(*J1)
    a_in, a_out = d.lgate(652, YR - 12, "and", n=2, pitch=10, h=24, inv=(1,))
    d.line([J1, (a_in[0][0], YR), a_in[0]] if abs(a_in[0][1] - YR) > 0.1 else [J1, a_in[0]], arrow=None)
    # column of the gateway registers (one cycle after the synchronized request)
    CX = 790
    # msi_data_catch: wider to the left, EN pin on its left part, so the cycle line (through the column centre)
    # clears the EN pin and its enable wire
    CW = DW + 14
    cat = d.dff(CX - 14, 187 - DHE / 2, CW, DHE, clk=False)
    d._chev(CX + DW / 2, 187 + DHE / 2, w=8, h=5.5)      # clock on the cycle line, as in the column below
    XE = CX - 2                                 # enable pin of msi_data_catch
    d._t(XE, 187 - DHE / 2 + 2 + 5.2 * D.FS, "EN", size=5.5)
    val = d.dff(CX, 230, DW, DH)
    ack = d.dff(CX, 290, DW, DH)
    d.label(CX + DW - 3, 163, "msi_data_catch", size=7, anchor="start", weight="bold")
    d.label(CX + DW - 3, 226, "msi_intf_valids", size=7, anchor="start", weight="bold")
    d.label(CX + DW - 3, 286, "msi_vld_ack_cpu", size=7, anchor="start", weight="bold")
    d.cycle_cut(CX + DW / 2, 187 - DHE / 2, 290 + DH, ext=9)
    d.line([J1, (628, 307), ack["d"]])
    # ris
    with d.align("ris"):
        d.wire([a_out, (XE, a_out[1]), (XE, 187 - DHE / 2)], "msi_vld_ris_cpu", None, seg=0, pos=0.5, num=2)
    d.junction(XE, 160)
    # data: msiio_data split into [8:0] and [12:9]
    d.junction(506, 187)
    d.wire([(506, 187), cat["d"]], None, 9, width_at=20)
    d.tap(680, 187, "[8:0]")
    oh = d.block(526, 229, 66, 26, "UIntToOH", size=7.5)
    d.line([(506, 187), (506, 242), (oh.l, 242)])
    d.tap(506, 220, "[12:9]", vertical_wire=True, side=-1)
    g2_in, g2_out = d.lgate(674, 235, "and", n=2, pitch=12, h=26)
    d.wire([(oh.r, 242), g2_in[0]], None, 9, width_at=10)
    d.line([(XE, 160), (650, 160), (650, 254), g2_in[1]])
    d.wire([g2_out, val["d"]], None, 9, width_at=10)
    # ack feedback into the AND and back to the bus side
    J3 = (906, 307)
    d.line([ack["q"], J3], arrow=None)
    d.junction(*J3)
    d.line([J3, (906, 144), (640, 144), (640, a_in[1][1]), a_in[1]])
    with d.align("ack"):
        d.wire([J3, (906, 352), (326, 352), (326, YA), (sx[0] + DW, YA)], "msiio_vld_ack", None, seg=1, pos=0.879,
               num=3)
    # ---------------------------------------------------------------- IMSIC: set pulses to the interrupt files
    FB = 1198
    OUT = d.align("out")
    with OUT:
        d.wire([cat["q"], (FB, 187)], "msi_data_o", 9, pos=0.4, width_at=12)
    J4 = (936, 247)
    d.line([val["q"], J4], arrow=None)
    d.junction(*J4)
    o_in, o_out = d.lgate(1022, 240, "or", n=2, pitch=12, h=26)
    with d.align("vo"):
        d.wire([J4, (1004, 247), (1004, o_in[0][1]), o_in[0]], "msi_valid_o", 9, seg=0, pos=0.45, width_at=8)
    dl = d.dff(958, 274, DW, DH)
    d.label(958 + DW / 2, 326, "msi_valid_delayed", size=7, weight="bold")   # clear of the cycle line
    d.line([J4, (J4[0], 291), dl["d"]])
    d.line([dl["q"], (1010, 291), (1010, o_in[1][1]), o_in[1]])
    d.cycle_cut(958 + DW / 2, 274, 274 + DH, ext=7)
    with OUT:
        d.wire([o_out, (FB, o_out[1])], "fromCSR_seteipnum_valid", 9, pos=0.45, width_at=10, size=6.5)
    d.vbar(FB, 150, 32, 130, "intFile … intFile_8", fill=REG_FILL, stroke=REG_STROKE, size=7.5)
    d.key_panel([
        (1, "Request and data", "The request and the 13-bit MSI, file index and identity, driven by the "
                                "registers msi_vld_req and msi_id_data of the bus side."),
        (2, "Rising edge of the request", "High in the first cycle in which the request, synchronized when the "
                                          "async bridge is present, is high and the acknowledge is still low; "
                                          "the gateway captures the MSI in this cycle."),
        (3, "Acknowledge", "The synchronized request, one cycle later, returned by the gateway to the bus "
                           "side."),
        (4, "Synchronized acknowledge", "The acknowledge after the 3 synchronizer flops (directly without the "
                                        "async bridge), to the handshake state machine."),
    ], side="bottom", cols=2, num_size=8)
    d.save(path)


def handshake_fsm(path):
    """handshakeState of TLRegIMSIC / AXIRegIMSIC (IMSIC.scala:793-825). Each state holds while its condition
    is false: drawn as self-loops."""
    d = ArrowDiagram(500, 260)
    names = ["s_idle", "s_waitAckSet", "s_waitAckClr"]
    r = d.fsm_radius(names)
    S = {"s_idle": d.fsm_state(95, 160, r, "s_idle"), "s_waitAckSet": d.fsm_state(250, 76, r, "s_waitAckSet"),
         "s_waitAckClr": d.fsm_state(405, 160, r, "s_waitAckClr")}
    d.fsm_start(S["s_idle"], ang=180, length=24)
    d.fsm_arc(S["s_idle"], S["s_waitAckSet"], "FIFO dequeue\n(msi_vld_req := 1,\nmsi_id_data := FIFO entry)",
              via=(132, 86))
    d.fsm_arc(S["s_waitAckSet"], S["s_waitAckClr"], "synchronized ack = 1\n(msi_vld_req := 0)", via=(368, 86))
    d.fsm_arc(S["s_waitAckClr"], S["s_idle"], "synchronized ack = 0", via=(250, 226))
    d.fsm_loop(S["s_idle"], 270, "no dequeue")
    d.fsm_loop(S["s_waitAckSet"], 90, "synchronized ack = 0")
    d.fsm_loop(S["s_waitAckClr"], 270, "synchronized ack = 1")
    d.save(path)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    build(msi_link, os.path.join(OUT, "fig-06-01-msi-link.svg"), landscape=True)
    handshake_fsm(os.path.join(OUT, "fig-06-02-handshake-fsm.svg"))
