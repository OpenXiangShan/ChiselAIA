"""Chapter 5 figures: IMSIC bus side (MSI receive path).

Names and widths are those of the generated Verilog of the TileLink IPs (gen_tl: TLIMSIC.sv, TLRegIMSIC.sv, RegGen.sv,
RRArbiterInit.sv, Queue8_UInt13.sv, IMSIC.sv, IMSICGateWay.sv, IntFile.sv) and of the AXI4 IPs for the AXI4 parts
(gen_axi: AXI4ToLite.sv). A wire name that ends in * is a bundle: valid and payload in the direction of the
arrow, ready (where it has one) back.

  fig-05-01-imsic.svg          IMSIC block diagram (bus side + CPU side)
  fig-05-02-bus-side.svg       IMSIC bus side (TLRegIMSIC) in detail
  fig-05-03-write-flow.svg     seteipnum_le write handling (flowchart)
  fig-05-04-axi4tolite.svg     AXI4ToLite write state machine
"""
import os
import sys
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from svgdiag import Diagram, Box, LINE                     # noqa: E402
from svgdiag_v2 import DiagramV2, REG_FILL, REG_STROKE      # noqa: E402
from keypanel import KeyMixin, build, ArrowMixin, ArrowDiagram, ArrowDiagramV2   # noqa: E402

OUT = os.path.join(HERE, "..", "ch05")
OK = "#e6f2e5"       # terminals and good outcomes of flowcharts
ERR = "#fff3e6"      # dropped / error outcomes


class D(DiagramV2):
    """Buses (more than one bit) 1.6 px with a width slash."""

    def wire(self, pts, name=None, width=None, *a, **k):
        if isinstance(width, int):
            k.setdefault("bus", width > 1)
        elif width is not None:
            k.setdefault("bus", True)
        return super().wire(pts, name, width, *a, **k)


class DK(KeyMixin, D):
    """D with the key panel (figures whose call-outs are explained inside the figure)."""


def sbox(d, cx, cy, w, h, text, state=None, fill="#ffffff", size=8, term=False, bold=False):
    """Flowchart action box (or rounded terminal with term=True); `state` is written small in italics on
    the first line (the state of the state machine the box belongs to)."""
    F = Diagram.FS
    lines = text.split("\n")
    ss = 7
    val = (f'<i><font style="font-size:{ss * F:.1f}px">{escape(state)}</font></i><br>' if state else "")
    val += "<br>".join((f"<b>{escape(l)}</b>" if bold else escape(l)) for l in lines)
    rx = h / 2 if term else 0
    st = d._box_style(fill, LINE, 0.75, rx, None, h) + f"fontSize={size};"
    d._cell(cx - w / 2, cy - h / 2, w, h, val, st)
    d._mute += 1
    d.rect(cx - w / 2, cy - h / 2, w, h, fill=fill, rx=rx)
    lh = size * F * 1.2
    sh = ss * F * 1.2 if state else 0
    tot = sh + lh * len(lines)
    y = cy - tot / 2
    if state:
        d._t(cx, y + ss * F * 0.95, state, size=ss, style="italic")
        y += sh
    for ln in lines:
        d._t(cx, y + size * F * 0.95, ln, size=size, weight="bold" if bold else "normal")
        y += lh
    d._mute -= 1
    return Box(cx - w / 2, cy - h / 2, w, h)


def lab(d, x, y, s, anchor="start", size=7.5):
    d.label(x, y, s, size=size, anchor=anchor)


# ============================================================================ Figure 5-1
def imsic_blocks(path):
    """TLIMSIC: bus side (axireg = TLRegIMSIC_WRAP / TLRegIMSIC, soc_clock) and CPU side
    (imsic = IMSIC_WRAP / IMSIC, clock). Widths from TLIMSIC.sv, TLRegIMSIC.sv, IMSIC.sv, IntFile.sv,
    IntFile_2.sv. The two synchronizer chains of the MSI link exist only with the async bridge
    (EnableImsicAsyncBridge = true); without it msiio_vld_req and msiio_vld_ack pass
    directly (IMSIC.scala:180-184, 788-792): chain in a dash-dot outline, bypass as a dash-dot wire."""
    DD = "8 3 2 3"
    d = DK(700, 820)                          # <= 700: the kit sizes its text for a portrait page
    CY = 24                                   # CPU side: offset of its rows (link names stay above its border)
    # Portrait layout (rule 6.8): the bus side on top, the CPU side under it; the MSI link runs down the right
    # edge of the bus side. CPU side: request chain and gateway on the right, interrupt files in the middle,
    # CSR select above them; the hart CSR unit on the left, under the bus master.
    # ---------------------------------------------------------------- neighbours and regions
    d.tag(0, 68, 50, 44, "Bus\nmaster", size=8)
    d.region(88, 12, 636, 838 + CY - 12, "TLIMSIC", at="right", outer=True)
    d.region(100, 48, 416, 362, "Bus side (TLRegIMSIC_WRAP)", at="left")
    d.region(100, 430 + CY, 612, 330 + CY + 30, "CPU side (IMSIC_WRAP)", at="left")
    # ---------------------------------------------------------------- bus side
    XB = 246
    d.bracket(74, 82, 106, opens="right", stub=16)
    with d.align("bm"):                                   # aligned groups (rule 6.9)
        d.wire([(74, 86), (XB, 86)], "auto_axireg_xbar_in_a*", 69, pos=0.549, size=6.5, width_at=10)
        d.wire([(XB, 102), (74, 102)], "auto_axireg_xbar_in_d*", 12, pos=0.451, size=6.5, width_at=34)   # width clear of the TLIMSIC border
    d.mux(XB, 72, 20, 104, "xbar", out="left")
    d.block(412, 62, 86, 128, "reggen", sub="RegGen: two\nRegMappers,\n9 write\nhandlers,\narbiter\n(Figure 5-1)",
            size=8.5, fill=REG_FILL, stroke=REG_STROKE)
    RG = d.align("rg")
    with RG:
        d.wire([(XB + 20, 84), (412, 84)], "regmapIOs_0_1*", 47, pos=0.45, num=1, width_at=10)
        d.wire([(412, 104), (XB + 20, 104)], "regmapIOs_0_2*", 1, pos=0.42, width_at=10)
    with d.align("rg1", start_from="rg"):
        d.wire([(XB + 20, 146), (412, 146)], "regmapIOs_1_1*", 50, pos=0.45, num=1, width_at=10)
        d.wire([(412, 166), (XB + 20, 166)], "regmapIOs_1_2*", 1, pos=0.42, width_at=10)
    ff = d.store(154, 224, 80, 60, "fifo_sync", depth="8 × 13", cells=5, size=8)
    fsm = d.block(406, 210, 92, 66, "Handshake\nstate machine", sub="(Figures 6-1, 6-2)", size=8, fill=REG_FILL,
                  stroke=REG_STROKE)
    with d.align("sp"):
        d.wire([(434, 190), (434, 200), (194, 200), (194, 224)], "io_seteipnum", 13, seg=1, pos=0.5, num=2,
               width_at=10)
    with d.align("deq"):
        d.wire([(ff.r, 236), (fsm.l, 236)], "io_deq*", 13, pos=0.4, width_at=10)
        d.wire([(fsm.l, 262), (ff.r, 262)], "io_deq_ready", None, pos=0.5)
    # acknowledge synchronizer (async bridge only) and its bypass
    d.outline(388, 328, 112, 72, None, dash=DD)
    d.text(496, 338, "async bridge only", size=6, weight="bold", anchor="end")
    sy = d.block(396, 346, 96, 44, "msi_vld_ack_\nsoc_chain", sub="(3 flops)", size=7, fill=REG_FILL,
                 stroke=REG_STROKE)
    with d.align("ioq"):
        d.wire([(413, sy.t), (413, fsm.b)], "io_q", None, pos=0.5)
    d.junction(506, 368)
    d.line([(506, 368), (506, 292), (413, 292)], arrow=None, dash=DD)
    d.junction(413, 292)
    d.text(460, 306, "without bridge", size=6, style="italic")
    # ---------------------------------------------------------------- link to the CPU side (down the right edge)
    XA, XD, XQ = 540, 566, 600                # verticals: acknowledge, data, request
    d.outline(XQ - 24, 452 + CY, 112, 72, None, dash=DD)
    d.text(XQ + 84, 464 + CY, "async bridge only", size=6, weight="bold", anchor="end")
    rq = d.block(XQ - 16, 472 + CY, 96, 44, "msi_vld_req_\ncpu_chain", sub="(3 flops)", size=7, fill=REG_FILL,
                 stroke=REG_STROKE)
    gw = d.block(520, 660 + CY, 150, 116, "imsicGateWay", sub="(Figure 6-1)", size=8, fill=REG_FILL, stroke=REG_STROKE)
    LINK = d.align("link", start=426 + CY)          # names end just above the CPU side border
    with LINK:
        d.wire([(fsm.r, 226), (XQ, 226), (XQ, rq.t)], "msiio_vld_req", None, num=3, seg=1)
        d.wire([(fsm.r, 268), (XD, 268), (XD, gw.t)], "msiio_data", 13, seg=1, bus=True)
        d.wire([(XA, gw.t), (XA, 368), (sy.r, 368)], "msiio_vld_ack", None, seg=0)
    d.junction(XQ, 442 + CY)
    d.line([(XQ, 442 + CY), (XQ + 96, 442 + CY), (XQ + 96, 534 + CY), (XQ, 534 + CY)], arrow=None, dash=DD)
    d.junction(XQ, 534 + CY)
    d.line([(XQ, rq.b), (XQ, gw.t)])
    d.text(XQ + 6, 556 + CY, "without bridge", size=6, style="italic", anchor="start")
    # ---------------------------------------------------------------- interrupt files and CSR path
    FX = 290
    cs = d.block(FX - 14, 456 + CY, 110, 64, "CSR select\nand merge", sub="(Figure 8-1)", size=8.5, fill=REG_FILL,
                 stroke=REG_STROKE)
    fl = d.stack(FX, 660 + CY, 110, 116, "intFile,\nintFile_1 …\nintFile_8", n=3, step=4,
                 sub="9 interrupt\nfiles: M, S,\nguest 1 … 7\n(Figure 7-1)", size=8)
    with d.align("set"):
        d.wire([(gw.l, 700 + CY), (fl.r + 8, 700 + CY)], "msi_data_o", 9, pos=0.4, width_at=12, num=4, size=6.5)
        d.wire([(gw.l, 732 + CY), (fl.r + 8, 732 + CY)], "msi_valid_o", 9, pos=0.4, width_at=12, size=6.5)
    d.text(fl.r + 14, 754 + CY, "+ repeat", size=6, style="italic", anchor="start")
    d.text(fl.r + 14, 767 + CY, "(Figure 6-1)", size=6, style="italic", anchor="start")
    # per file: register access (fromCSR_addr_bits 12 + fromCSR_wdata_bits_op 2 + _data 64 = 78) and claim
    XT = FX + 76
    with d.align("file"):
        d.wire([(FX + 12, cs.b), (FX + 12, fl.t)], "fromCSR_addr*, _wdata*", "9×78", pos=0.47, width_at=20)
        d.wire([(FX + 44, cs.b), (FX + 44, fl.t)], "fromCSR_claim", "9×1", pos=0.36, width_at=20, bus=False, num=5)
        # toCSR_*: its width (2×76 + 7×75) is written on two lines below
        d.wire([(XT, fl.t), (XT, cs.b)], "toCSR_*", None, pos=0.36, bus=True)
    wy = fl.t - 14
    d.line([(XT - 3, wy + 4), (XT + 3, wy - 4)], arrow=None, sw=0.8, jump=False)
    lh = 6 * d.text_k(6) * Diagram.FS * 1.2
    d.text(XT + 4, wy - lh, "2×76 +", size=6, anchor="start")
    d.text(XT + 4, wy, "7×75", size=6, anchor="start")
    d.tag(0, 462 + CY, 50, 52, "Hart\nCSR\nunit", size=8)
    d.bracket(74, 466 + CY, 502 + CY, opens="right", stub=16)
    with d.align("csr"):
        d.wire([(74, 474 + CY), (cs.l, 474 + CY)], "fromCSR_*", 90, num=6, width_at=18)
        d.wire([(cs.l, 502 + CY), (74, 502 + CY)], "toCSR_*", 172, width_at=18)
    d.key_panel([
        (1, "Register requests", "Accesses of the M window (47 bits) and of the S/VS window (50 bits), from "
                                 "the local crossbar to RegGen."),
        (2, "MSI to the FIFO", "Each valid MSI as 13 bits: the 4-bit file index and the 9-bit identity."),
        (3, "MSI link", "Request, 13-bit data and acknowledge between the handshake state machine and the "
                        "gateway."),
        (4, "Set pulses", "A 9-bit identity, and a set pulse for each of the 9 interrupt files."),
        (5, "File accesses", "Register accesses of the hart to each of the 9 interrupt files (78 bits) and "
                             "their claims, and the responses of the files."),
        (6, "CSR ports", "The 90-bit request bundle from the CSR unit of the hart and the 172-bit response "
                         "bundle to it."),
    ], side="bottom", cols=2, num_size=8)
    d.save(path)


# ============================================================================ Figure 5-2
def bus_side(path):
    """TLRegIMSIC (bus side) in detail: crossbar, D-channel source / size registers, RegGen (RegMappers,
    write handlers with their respValid_o set / clear flags, arbiter), MSI FIFO, handshake state machine
    (detailed in Figures 6-1, 6-2) and the acknowledge synchronizer, which exists only with the async bridge
    (EnableImsicAsyncBridge = true); without it msiio_vld_ack reaches the state machine
    directly (IMSIC.scala:788-792): chain in a dash-dot outline, bypass as a dash-dot wire."""
    DD = "8 3 2 3"
    F = Diagram.FS
    d = DK(1296, 590)
    XB = 172                          # crossbar (room for the register-port labels and their widths)
    X0 = XB + 24
    # ---------------------------------------------------------------- left neighbour
    YA, YD = 234, 264                 # 30 apart: the width of each wire clears the name on the other
    d.tag(-38, YA - 12, 50, 44, "Bus\nmaster", size=8)
    d.bracket(36, YA - 6, YD + 6, opens="right", stub=16)
    with d.align("bm"):                    # aligned groups (rule 6.9)
        d.wire([(36, YA), (XB, YA)], "auto_xbar_in_a*", 79, pos=0.42, width_at=16)
        d.wire([(XB, YD), (36, YD)], "auto_xbar_in_d*", 22, pos=0.36, width_at=12)
    # port widths at TLRegIMSIC: the wrapper widens the 6-bit source to 16 bits (TLRegIMSIC_WRAP.sv)
    lh = 7 * d.text_k(7) * F * 1.25
    for i, ln in enumerate(("Source widened from 6 to", "16 bits by TLRegIMSIC_WRAP:",
                            "69 / 12 bits at TLIMSIC.")):
        d.text(-36, 300 + i * lh, ln, size=7, anchor="start", style="italic")
    d.mux(XB, 8, 24, 474, "xbar (TLXbar_2)", out="left")
    # ---------------------------------------------------------------- D-channel source / size registers
    gm = d.block(420, 12, 120, 36, "sourceReg, sizeReg", sub="(16 + 2)", size=7.5, fill=REG_FILL,
                 stroke=REG_STROKE)
    with d.align("sr0"):
        d.wire([(X0, 22), (gm.l, 22)], "auto_out_0_a_bits_s*", 18, pos=0.45, size=6.5)
        d.wire([(gm.l, 40), (X0, 40)], "auto_out_0_d_bits_s*", 18, pos=0.45, size=6.5)
    gs = d.block(420, 432, 150, 36, "sourceReg_1, sizeReg_1", sub="(16 + 2)", size=7.5, fill=REG_FILL,
                 stroke=REG_STROKE)
    with d.align("sr1", start_from="sr0"):
        d.wire([(X0, 442), (gs.l, 442)], "auto_out_1_a_bits_s*", 18, pos=0.45, size=6.5)
        d.wire([(gs.l, 460), (X0, 460)], "auto_out_1_d_bits_s*", 18, pos=0.45, size=6.5)
    # ---------------------------------------------------------------- RegGen
    AX, MW = 818, 52                  # arbiter (wide enough for its name clear of the input numbers)
    d.region(356, 62, 522, 356, "reggen (RegGen)", at="left")
    HX = 640
    for k, (y0, depth) in enumerate(((96, 47), (264, 50))):
        mp = d.store(380, y0, 88, 144, "RegMapper", sub=f"back_q 1 × {depth}", size=8)
        with d.align(f"rm{k}", **({"start_from": "rm0"} if k else {})):
            d.wire([(X0, y0 + 12), (mp.l, y0 + 12)], f"regmapIOs_{k}_1*", depth, num=1, pos=0.38, width_at=18)
            d.wire([(mp.l, y0 + 36), (X0, y0 + 36)], f"regmapIOs_{k}_2*", 1, num=4, pos=0.5, width_at=8)
        if k == 0:
            hb = d.block(HX, y0, 64, 104, "write\nhandler 0", size=8)
        else:
            hb = d.stack(HX, y0, 64, 104, "write\nhandlers\n1 … 8", size=8)
            d.times(hb.r + 12, hb.t - 10, 8)
        with d.align(f"hs{k}"):
            d.wire([(mp.r, y0 + 16), (hb.l, y0 + 16)], "f_wivalid, data", 32, pos=0.42, width_at=16)
            d.wire([(hb.l, y0 + 36), (mp.r, y0 + 36)], "f_wiready", None, pos=0.45)
        # respValid_o: set on an accepted write, cleared when the RegMapper's response is taken
        sr = d.srff(506, y0 + 64, 30, 40, note="set wins")
        with d.align(f"set{k}"):
            d.wire([(hb.l, y0 + 58), (492, y0 + 58), (492, sr["s"][1]), sr["s"]], "f_wivalid & f_wiready", None,
                   seg=0, pos=0.5)
        with d.align(f"clr{k}"):
            d.wire([(mp.r, sr["r"][1]), sr["r"]], "clear", None, pos=0.36, size=6.5)   # clear of the arrowhead
        qy = sr["q"][1]
        with d.align(f"rv{k}"):
            d.wire([sr["q"], (hb.l, qy)], "respValid_o", None, pos=0.62)
        d.junction(556, qy)
        d.line([(556, qy), (556, y0 + 136), (mp.r, y0 + 136)])
        if k:
            # left of the flop, clear of its "set wins" note
            d.times(sr["box"].l - 22, sr["box"].b + 4 + 7 * F, 8)
        # handler -> arbiter
        nm, wd = ("io_in_0*", 13) if k == 0 else ("io_in_1…8*", "8×13")
        with d.align(f"in{k}"):
            d.wire([(hb.r + (0 if k == 0 else 8), y0 + 36), (AX, y0 + 36)], nm, wd, width_at=30, pos=0.3)
    # arbiter (input numbers drawn left, name shifted right)
    d.mux(AX, 72, MW, 336, "events (RRArbiterInit, round robin)", out="right", name_dx=13)
    for yy, t in ((132, "0"), (300, "1…8")):
        d._t(AX + 3, yy + 9, t, size=6.5, weight="bold", anchor="start")
    # grant rule of the arbiter (RRArbiterInit.sv: ctrl_validMask_grantMask_lastGrant)
    lh = 7 * d.text_k(7) * F * 1.25
    for i, ln in enumerate(("events grant rule (round robin): the lowest requesting",
                            "input above lastGrant, else the lowest requesting input;",
                            "lastGrant is updated when the FIFO takes the output.")):
        d.text(AX + MW / 2 - 38, 442 + i * lh, ln, size=7, anchor="middle")
    # ---------------------------------------------------------------- FIFO and handshake state machine
    FX = 1006
    ff = d.store(FX, 216, 70, 62, "fifo_sync", depth="8 × 13", cells=5, size=8)
    with d.align("ff", widths=None):             # width placed by width_at, clear of the FIFO box
        d.wire([(AX + MW, 232), (ff.l, 232)], "io_seteipnum", 13, num=2, width_at=16, pos=0.4)
        d.wire([(ff.l, 262), (AX + MW, 262)], "io_ready", None, pos=0.45)
    fsm = d.block(FX - 40, 372, 150, 96, "Handshake\nstate machine",
                  sub="handshakeState,\nmsi_vld_req, msi_id_data\n(Figures 6-1, 6-2)", size=8,
                  fill=REG_FILL, stroke=REG_STROKE)
    with d.align("deq"):
        d.wire([(FX + 48, ff.b), (FX + 48, fsm.t)], "io_deq*", 13, pos=0.45, width_at=8)
        d.wire([(FX + 14, fsm.t), (FX + 14, ff.b)], "io_deq_ready", None, pos=0.5)
    # right neighbour: the CPU side
    TX = 1246
    LINK = d.align("link")
    d.tag(TX, 374, 46, 150, "CPU\nside", size=8)
    d.bracket(TX - 14, 380, 530, opens="left", stub=12)
    with LINK:
        d.wire([(fsm.r, 388), (TX - 18, 388)], "msiio_vld_req", None, num=3, pos=0.45)
        d.wire([(fsm.r, 414), (TX - 18, 414)], "msiio_data", 13, pos=0.45)
    # acknowledge synchronizer (async bridge only) and its bypass
    d.outline(1028, 482, 104, 76, None, dash=DD)
    d.text(1128, 492, "async bridge only", size=6, weight="bold", anchor="end")
    sy = d.block(1036, 500, 88, 46, "msi_vld_ack_\nsoc_chain", sub="(3 flops)", size=7, fill=REG_FILL,
                 stroke=REG_STROKE)
    with LINK:
        d.wire([(TX - 18, 523), (1146, 523), (sy.r, 523)], "msiio_vld_ack", None, seg=0, pos=0.5)
    d.junction(1146, 523)
    with d.align("ioq"):
        d.wire([(sy.l, 523), (984, 523), (984, fsm.b)], "io_q", None, seg=0, pos=0.5)
    d.line([(1146, 523), (1146, 568), (984, 568), (984, 523)], arrow=None, dash=DD)
    d.junction(984, 523)
    d.text(1065, 580, "without bridge", size=6, style="italic")
    d.key_panel([
        (1, "Register requests", "The accepted bus request of each window, to its RegMapper in RegGen: 47 bits "
                                 "for the M window, 50 bits for the S/VS window."),
        (2, "MSI to the FIFO", "The 13-bit MSI from the arbiter, file index and identity, taken when the FIFO "
                               "has room."),
        (3, "MSI link", "Request, 13-bit data and acknowledge between the handshake state machine and the "
                        "CPU side."),
        (4, "Register responses", "The response of each RegMapper to its window, which answers on the D channel "
                                  "with the source and size kept for the request."),
    ], side="bottom", cols=2, num_size=8)
    d.save(path)


# ============================================================================ Figure 5-3
def write_flow(path):
    """Write to seteipnum_le: RegMapper front (rocket-chip RegMapper.scala) and the write handler of RegGen
    (IMSIC.scala:947-963): reqReady = (!idValid | arbiter in.ready) & !respValid_o."""
    d = ArrowDiagramV2(540, 560)
    A, R, L = 250, 448, 48                      # main column, right outcome column, left wait lane
    t0 = sbox(d, A, 20, 228, 26, "Write on the bus port of the window", fill=OK, size=8.5, term=True, bold=True)
    q1 = d.decision(A, 78, 170, 50, "1-entry queue of\nthe window free?", size=8)
    q2 = d.decision(A, 150, 190, 58, "Offset 0 of a file page\nand all 4 byte-mask\nbits set?", size=8)
    q3 = d.decision(A, 226, 170, 50, "Response of the same\nfile still waiting?", size=8)
    q4 = d.decision(A, 300, 170, 56, "Identity valid:\n0 < data < 512?", size=8)
    q5 = d.decision(A, 378, 184, 58, "Arbiter grants the\nfile and the FIFO\nhas room?", size=8)
    a6 = sbox(d, A, 446, 210, 36, "Enqueue {file, identity} into\nthe FIFO; set respValid_o")
    a7 = sbox(d, A, 506, 238, 36, "Response on the bus in the next cycle;\nrespValid_o cleared when it is taken")
    dn = sbox(d, A, 548, 90, 22, "Done", fill=OK, size=8.5, term=True, bold=True)
    o2 = sbox(d, R, 150, 140, 36, "Acknowledged,\nno effect", fill=ERR)
    o4 = sbox(d, R, 300, 140, 46, "Accepted and\ndropped; set\nrespValid_o", fill=ERR)
    d.line([(A, t0.b), (A, q1.t)])
    for qa, qb in ((q1, q2), (q2, q3), (q3, q4), (q4, q5)):
        d.line([(A, qa.b), (A, qb.t)])
    for q, t in ((q1, "Y"), (q2, "Y"), (q3, "N"), (q4, "Y"), (q5, "Y")):
        lab(d, A + 6, q.b + 11, t)
    d.line([(A, q5.b), (A, a6.t)])
    d.line([(A, a6.b), (A, a7.t)])
    d.line([(A, a7.b), (A, dn.t)])
    d.line([(q2.r, q2.cy), (o2.l, q2.cy)]); lab(d, (q2.r + o2.l) / 2, q2.cy - 5, "N", anchor="middle")
    d.line([(q4.r, q4.cy), (o4.l, q4.cy)]); lab(d, (q4.r + o4.l) / 2, q4.cy - 5, "N", anchor="middle")
    XR = R + 82
    d.line([(o2.r, o2.cy), (XR, o2.cy), (XR, a7.cy), (a7.r, a7.cy)])
    d.line([(o4.r, o4.cy), (XR, o4.cy)], arrow=None)
    d.junction(XR, o4.cy)
    # waits: back to the top of the same check in the next cycle
    d.line([(q1.l, q1.cy), (L, q1.cy), (L, 50), (A, 50)], arrow=None)
    d.line([(A - 0.01, 50), (A, 52)]) if False else None
    lab(d, (q1.l + L) / 2, q1.cy - 5, "N: wait", anchor="middle")
    d.line([(q3.l, q3.cy), (L, q3.cy), (L, q1.cy)], arrow=None)
    lab(d, (q3.l + L) / 2 + 4, q3.cy - 5, "Y: wait", anchor="middle")
    d.line([(q5.l, q5.cy), (L, q5.cy), (L, q3.cy)], arrow=None)
    lab(d, (q5.l + L) / 2 + 4, q5.cy - 5, "N: wait", anchor="middle")
    d.junction(L, q1.cy)
    d.junction(L, q3.cy)
    d.junction(A, 50)
    pts = ((q1.l + 26, q1.cy - 22), (q2.l + 30, q2.cy - 24), (q3.l + 26, q3.cy - 22), (q4.l + 26, q4.cy - 24),
           (q5.l + 28, q5.cy - 25), (a6.l - 9, a6.cy), (a7.l - 9, a7.cy))
    for n, (x, y) in enumerate(pts, start=1):
        d.callout(x, y, n)
    d.save(path)


# ============================================================================ Figure 5-4
def axi4tolite_fsm(path):
    """AXI4ToLite write state machine (common.scala:59-163, state 2 bits). Each state holds while its exit
    condition is false (next_state := state, common.scala:145): drawn as self-loops."""
    d = ArrowDiagram(470, 250)
    names = ["sIDLE", "sWCH", "sBCH"]
    r = d.fsm_radius(names)
    S = {"sIDLE": d.fsm_state(100, 150, r, "sIDLE"), "sWCH": d.fsm_state(235, 78, r, "sWCH"),
         "sBCH": d.fsm_state(370, 150, r, "sBCH")}
    d.fsm_start(S["sIDLE"], ang=180, length=26)
    d.fsm_arc(S["sIDLE"], S["sWCH"], "AWVALID & WVALID\n(AW and W latched)", via=(140, 92))
    d.fsm_arc(S["sWCH"], S["sBCH"], "AW and last W taken, and\n(illegal or downstream BVALID)", via=(335, 92))
    d.fsm_arc(S["sBCH"], S["sIDLE"], "BREADY", via=(235, 200))
    d.fsm_loop(S["sIDLE"], 270, "!(AWVALID & WVALID)")
    d.fsm_loop(S["sWCH"], 90, "otherwise")
    d.fsm_loop(S["sBCH"], 270, "!BREADY")
    d.save(path)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    build(imsic_blocks, os.path.join(OUT, "fig-05-01-imsic.svg"), landscape=False)
    build(bus_side, os.path.join(OUT, "fig-05-02-bus-side.svg"), landscape=True)
    write_flow(os.path.join(OUT, "fig-05-03-write-flow.svg"))
    axi4tolite_fsm(os.path.join(OUT, "fig-05-04-axi4tolite.svg"))
