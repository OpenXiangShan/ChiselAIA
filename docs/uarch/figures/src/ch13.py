"""Chapter 13 figures: performance.

Names and widths from the generated Verilog of the TileLink IPs (gen_tl: TLIMSIC.sv, TLRegIMSIC.sv, RegGen.sv,
Queue8_UInt13.sv, IMSIC.sv, IMSICGateWay.sv, IntFile.sv).

  fig-13-01-msi-path.svg   IMSIC MSI path trace: the blocks named by the steps of Table 13-2 (tab-msi-cycles)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from svgdiag_v2 import DiagramV2, REG_FILL, REG_STROKE        # noqa: E402
from keypanel import KeyMixin, build                         # noqa: E402

OUT = os.path.join(HERE, "..", "ch13")
DD = "8 3 2 3"                       # dash-dot: exists only with the async bridge


class D(KeyMixin, DiagramV2):
    """Kit diagram with the key panel; buses (width other than 1) 1.6 px."""

    def wire(self, pts, name=None, width=None, *a, **k):
        if width is not None:
            k.setdefault("bus", not (isinstance(width, int) and width == 1))
        return super().wire(pts, name, width, *a, **k)


def msi_path(path):
    """One MSI through the TileLink IMSIC. Bus side (axireg, soc_clock) top to bottom: bus port, write
    handler, FIFO, handshake state machine; CPU side (imsic, clock) bottom to top: request synchronizer,
    gateway, interrupt files. Red numbers: the rows of Table 13-2."""
    d = D(750, 700)
    # ---------------------------------------------------------------- neighbours and regions
    d.tag(0, 28, 52, 70, "Bus\nmaster", size=8)
    d.bracket(76, 44, 82, opens="right", stub=12)
    d.region(84, 10, 280, 666, "Bus clock: axireg (soc_clock)", at="left", outer=True)
    d.region(446, 10, 236, 666, "CPU clock: imsic (clock)", at="right", outer=True)
    d.tag(734, 56, 36, 100, "Hart\nCSR\nunit", size=8)                  # clear of the brace
    d.bracket(716, 84, 128, opens="left", stub=12)
    # ---------------------------------------------------------------- bus side, top to bottom
    BX, BW = 236, 112                    # block column of the bus side (room for the bus port names)
    T1, T2 = 278, 320                    # two vertical tracks (down, up)
    bp = d.block(BX, 36, BW, 52, "Bus port", sub="xbar (TLXbar_2)", size=8)
    with d.align("bp"):  # aligned group (rule 6.9)
        d.wire([(76, 50), (bp.l, 50)], "auto_axireg_xbar_in_a*", None, pos=0.47, bus=True)
        d.wire([(bp.l, 76), (76, 76)], "auto_axireg_xbar_in_d*", None, pos=0.53, num=1, bus=True)
    rg = d.block(BX, 196, BW, 58, "Window and\nwrite handler", sub="reggen (RegGen)", size=8)
    with d.align("v1"):  # aligned group (rule 6.9)
        d.wire([(T1, bp.b), (T1, rg.t)], "regmapIOs_*_1*", None, bus=True)
        d.wire([(T2, rg.t), (T2, bp.b)], "regmapIOs_*_2*", None, bus=True)
    ff = d.store(BX, 344, BW, 62, "fifo_sync", depth="8 × 13", cells=5, size=8)
    with d.align("v2"):  # aligned group (rule 6.9)
        d.wire([(T1, rg.b), (T1, ff.t)], "io_valid", 1)
        d.wire([(T2, rg.b), (T2, ff.t)], "io_seteipnum", 13)
    fs = d.block(BX - 10, 494, BW + 10, 82, "Handshake\nstate machine", sub="handshakeState,\nmsi_vld_req,\nmsi_id_data",
                 size=7.5, fill=REG_FILL, stroke=REG_STROKE)
    with d.align("v3"):  # aligned group (rule 6.9)
        d.wire([(T1, fs.t), (T1, ff.b)], "io_deq_ready", 1)
        d.wire([(T2, ff.b), (T2, fs.t)], "io_deq_bits", 13)
    d.callout(T1 - 26, fs.t - 12, 6)
    # acknowledge synchronizer of the bus side (async bridge only)
    YA = 636
    sa = d.block(BX - 6, 612, BW + 12, 46, "Ack synchronizer", sub="msi_vld_ack_soc_chain", size=7.5, dash=DD)
    with d.align("q1"):  # aligned group (rule 6.9)
        d.wire([(T1, sa.t), (T1, fs.b)], "io_q", None)
    d.callout(T1 - 26, fs.b + 14, 5)                 # clear of the io_q name
    # ---------------------------------------------------------------- MSI link (between the clock regions)
    YR, YD = 512, 540
    LINK = d.align("link")
    with LINK:  # aligned group (rule 6.9)
        d.wire([(fs.r, YR), (458, YR)], "msiio_vld_req", None, pos=0.42)
    d.callout(fs.r + 10, YR - 18, 2)
    # ---------------------------------------------------------------- CPU side, bottom to top
    CX, CW = 466, 116
    sr = d.block(CX - 8, 490, CW + 10, 46, "Request synchronizer", sub="msi_vld_req_cpu_chain", size=7.5, dash=DD)
    gw = d.block(CX, 330, CW + 20, 58, "Gateway", sub="imsicGateWay\n(IMSICGateWay)", size=8)
    XD = CX + CW + 16                    # msiio_data riser, right of the request synchronizer
    with LINK:  # aligned group (rule 6.9)
        d.wire([(fs.r, YD), (XD, YD), (XD, gw.b)], "msiio_data", 13, seg=0, pos=0.19, bus=True)
    with d.align("q2"):  # aligned group (rule 6.9)
        d.wire([(CX + 40, sr.t), (CX + 40, gw.b)], "io_q", None)
    # acknowledge: from the gateway, down the right edge of the CPU region, back under both regions
    XK = 620
    with d.align("ack"):  # aligned group (rule 6.9)
        d.wire([(gw.r, 372), (XK, 372), (XK, YA + 24), (390, YA + 24), (390, YA), (sa.r, YA)], "msiio_vld_ack",
               None, seg=2, pos=0.45)
    # interrupt files
    fl = d.stack(CX, 60, CW - 26, 84, "Interrupt\nfiles", sub="intFile …\nintFile_8", n=3, size=8)
    with d.align("gw"):  # aligned group (rule 6.9)
        d.wire([(CX + 30, gw.t), (CX + 30, fl.b)], "msi_valid_o", 9)
        d.wire([(CX + 72, gw.t), (CX + 72, fl.b)], "msi_data_o", 9)
    d.callout(CX + 30 - 14, gw.t - 12, 3)
    with d.align("csr"):  # aligned group (rule 6.9); names clear of the stacked files
        d.wire([(fl.r + 6, 94), (716, 94)], "toCSR_pendings", 9, pos=0.29, width_at=20)
        d.wire([(fl.r + 6, 124), (716, 124)], "toCSR_topeis_*", "3×32", pos=0.29, width_at=20)
    d.callout(fl.l - 12, fl.cy, 4)
    d.legend(96, 690, ["Dash-dot: only with the async bridge; without it the wire passes straight through."],
             size=7, style="italic")
    d.key_panel([
        (1, "Write response", "The bus port returns the write response of the MSI on the D channel."),
        (2, "Link request", "The handshake state machine takes the MSI from the FIFO and raises the request."),
        (3, "Gateway set pulse", "The gateway gives the identity to the target interrupt file for one cycle."),
        (4, "Pending set", "The eip bit of the identity is set; the pending signal and the top interrupt change."),
        (5, "Request lowered", "The acknowledge has reached the bus side; the state machine lowers the request."),
        (6, "Link idle", "The low acknowledge has reached the bus side; the state machine takes the next MSI."),
    ], side="bottom", cols=1, num_size=9, max_lines=1)
    d.save(path)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    build(msi_path, os.path.join(OUT, "fig-13-01-msi-path.svg"), landscape=False)
