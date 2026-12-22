"""Chapter 4 figures (Overview): IMSIC context, APLIC context, IMSIC clock domains.

Facts: generated Verilog of the TileLink IPs in the documented configuration (TLAPLIC.sv, APLIC.sv,
TLIMSIC.sv, TLRegIMSIC.sv, IMSIC.sv, IMSICGateWay.sv); Scala sources IMSIC.scala, APLIC.scala. Wire names are the port names of the instance at one end of the
wire (a "*" stands for every signal with that prefix); the width written next to a bundle is the sum of the
widths of its payload signals (valid and ready are not counted). Arrows point from the driver to the
receiver (input/output declarations of the generated modules).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from svgdiag_v2 import DiagramV2, Diagram, LINE   # noqa: E402
from svgdiag import TAG_FILL, TAG_STROKE   # noqa: E402
from keypanel import KeyMixin, build   # noqa: E402
from xml.sax.saxutils import escape   # noqa: E402

OUT = os.path.join(HERE, "..", "ch04")
T, HD = 20, 9                 # hollow port arrow: thickness and head length


def tw(s, size):
    """Approximate printed width of a text in canvas units."""
    return len(s) * size * Diagram.FS * 0.52


class D(KeyMixin, DiagramV2):
    hops = ()        # crossing points (x, y) where a horizontal segment jumps (arc) over a vertical wire

    def line(self, pts, arrow="end", color=LINE, sw=0.8, dash=None, jump=True):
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

    def blk(self, x, y, w, h, name, sub=(), size=8.5, subsize=7.5, fill="#ffffff", stroke=LINE):
        """Block with a bold name and normal-weight sub lines, centred."""
        F = Diagram.FS
        nl = name.split("\n")
        val = "<br>".join(f"<b>{escape(l)}</b>" for l in nl)
        if sub:
            val += "<br>" + "<br>".join(f'<font style="font-size:{subsize}px">{escape(l)}</font>' for l in sub)
        self._cell(x, y, w, h, val, self._box_style(fill, stroke, 0.9, 0, None, h) + f"fontSize={size};")
        self._mute += 1
        self.rect(x, y, w, h, fill=fill, stroke=stroke, sw=0.9)
        lh, sh = size * F * 1.2, subsize * F * 1.2
        tot = len(nl) * lh + len(sub) * sh
        yy = y + h / 2 - tot / 2 + size * F * 0.95
        for l in nl:
            self._t(x + w / 2, yy, l, size=size, weight="bold")
            yy += lh
        yy += (subsize - size) * F * 0.2
        for l in sub:
            self._t(x + w / 2, yy, l, size=subsize)
            yy += sh
        self._mute -= 1
        from svgdiag import Box
        return Box(x, y, w, h)

    def W(self, pts, name, width, num=None, arrow="end", seg=None, pos=None, wa=None):
        """Named wire with its width; bundles of more than one bit are drawn as buses (as in every figure). On a horizontal last
        segment the label is kept clear of the width number, which is written to the right of its slash."""
        import math
        bus = not isinstance(width, int) or width > 1
        (ax, ay), (bx, by) = pts[-2], pts[-1]
        numw = len(str(width)) * 6 * Diagram.FS * 0.52
        if wa is None:
            wa = 10 + numw if (abs(ay - by) < 0.5 and bx > ax) else 10
        nsegs = len(pts) - 1
        k = seg if seg is not None else max(range(nsegs), key=lambda i: math.hypot(pts[i + 1][0] - pts[i][0],
                                                                                 pts[i + 1][1] - pts[i][1]))
        if pos is None and name and k == nsegs - 1 and abs(ay - by) < 0.5 and bx < ax:
            L = ax - bx
            nw = len(name) * 7 * Diagram.FS * 0.52 + (5.0 * Diagram.FS + 3 if num is not None else 0)
            lo, hi = 2, L - (wa + numw + 8)
            pos = max(0.05, min(0.95, ((lo + hi) / 2) / L))
        self.wire(pts, name=name, width=width, num=num, arrow=arrow, seg=seg, pos=pos, width_at=wa, bus=bus)

    def S(self, pts, name, seg=None, pos=None):
        """Named single-bit wire without a width number."""
        self.wire(pts, name=name, width=None, arrow="end", seg=seg, pos=pos, bus=False)

    def lh(self, size=6.5):
        """Line pitch of names() (to place a two-line name block above a port arrow)."""
        return size * self.text_k(size) * Diagram.FS * 1.4

    def names(self, x, y, lines, anchor="start", size=6.5, bold_first=True):
        """Text written beside a port arrow (never inside it). The line spacing grows with the text when
        KeyMixin enlarges it to print at 7 pt."""
        lh = size * self.text_k(size) * Diagram.FS * 1.4
        for i, ln in enumerate(lines):
            self._t(x, y + i * lh, ln, size=size, anchor=anchor, weight="bold" if (bold_first and i == 0) else "normal")

    def port(self, x, y, length, direction, num=None, numxy=None):
        """Small hollow port arrow (no text inside). (x, y) = tail centre."""
        if direction == "down":
            self.hollow_arrow(x - T / 2, y, T, length, "down", [], head=HD)
        elif direction == "up":
            self.hollow_arrow(x - T / 2, y - length, T, length, "up", [], head=HD)
        elif direction == "right":
            self.hollow_arrow(x, y - T / 2, length, T, "right", [], head=HD)
        else:
            self.hollow_arrow(x - length, y - T / 2, length, T, "left", [], head=HD)
        if num is not None:
            self.callout(numxy[0], numxy[1], num)


# ------------------------------------------------------------------------------------------- Figure 4-1
def imsic_context(path):
    """The IMSIC IP (TLIMSIC) and its neighbours, drawn as roles. Port names and widths of TLIMSIC.sv in
    the documented configuration; the two inner blocks and the MSI link between them (IMSIC.scala)."""
    d = D(600, 300)
    RX, RY, RW, RH = 120, 60, 360, 160          # IP region
    BY, BH = RY + 28, 104                       # inner blocks
    d.region(RX, RY, RW, RH, "IMSIC (TLIMSIC)", at="center", outer=True)
    bs = d.blk(RX + 16, BY, 110, BH, "Bus side", sub=["axireg", "bus clock"])
    cs = d.blk(RX + RW - 126, BY, 110, BH, "CPU side", sub=["imsic", "CPU clock"])
    # neighbours (roles)
    d.tag(RX + 16, 6, 110, 24, "Bus master", size=8.5)
    xl = RX + RW + 6                            # CSR port names: outside the IP region
    xt = xl + tw("fromCSR_*", 6.5) + 10         # hart tag, clear of the names
    d.tag(xt, BY + 30, 84, 44, "Hart\nCSR unit", size=8.5)
    d.tag(RX + 100, RY + RH + 44, 160, 24, "Clocks and resets", size=8.5)
    # 1: bus port (TileLink A in, D out)
    xa, xd = bs.x + 34, bs.x + 76
    d.port(xa, 30, BY - 30, "down")
    d.port(xd, BY, BY - 30, "up")
    d.names(xa - 16, 40, ["auto_axireg_xbar_in_a_*", "TileLink A, 69"], anchor="end")
    d.names(xd + 16, 40, ["auto_axireg_xbar_in_d_*", "TileLink D, 12"], anchor="start")
    d.callout(xa - 16 - tw("auto_axireg_xbar_in_a_*", 6.5) - 8, 40 - 3, 1)
    # 2: MSI link between the bus side and the CPU side (the only signals between the two clocks)
    with d.align():                             # one group: numbers, names and widths in columns (rule 6.9)
        d.W([(bs.r, BY + 24), (cs.x, BY + 24)], "msiio_vld_req", 1, num=2)
        d.W([(bs.r, BY + 52), (cs.x, BY + 52)], "msiio_data", 13)
        d.W([(cs.x, BY + 80), (bs.r, BY + 80)], "msiio_vld_ack", 1)
    # 3, 4: CSR ports
    d.port(cs.r, BY + 40, xt - cs.r, "right")
    d.port(xt, BY + 64, xt - cs.r, "left")
    d.names(xl, BY + 25 - d.lh(), ["toCSR_*", "172"], anchor="start")
    d.names(xl, BY + 87, ["fromCSR_*", "90"], anchor="start")
    d.callout(xl + tw("toCSR_*", 6.5) + 10, BY + 25 - d.lh() - 3, 3)
    d.callout(xl + tw("fromCSR_*", 6.5) + 10, BY + 87 - 3, 4)
    # 5: clocks and resets of the two sides
    yc = RY + RH + 44
    d.port(bs.cx, yc, yc - bs.b, "up")
    d.port(cs.cx, yc, yc - cs.b, "up")
    d.names(bs.cx + 16, RY + RH + 16, ["soc_clock, soc_reset", "1, 1"], anchor="start", bold_first=False)
    d.names(cs.cx - 16, RY + RH + 16, ["clock, reset", "1, 1"], anchor="end", bold_first=False)
    d.callout(bs.cx + 16 + tw("soc_clock, soc_reset", 6.5) + 10, RY + RH + 16 - 3, 5)
    d.key_panel([
        (1, "Bus port", "MSI writes from a bus master into the interrupt files: TileLink A channel in, "
                        "D channel out."),
        (2, "MSI link", "Request, 13-bit identity and file index, and acknowledge between the bus side and "
                        "the CPU side."),
        (3, "To the hart", "Pending signals, top interrupts and delivery selects of the interrupt files; "
                           "read data and illegal flag of the register accesses."),
        (4, "From the hart", "Indirect register accesses and claims of the top interrupts."),
        (5, "Clocks and resets", "Bus clock and reset of the bus side; CPU clock and reset of the CPU side."),
    ], side="bottom", cols=2, num_size=9)
    d.save(path)


# ------------------------------------------------------------------------------------------- Figure 4-2
def aplic_context(path):
    """The APLIC IP (TLAPLIC) and its neighbours, drawn as roles. Port names and widths of TLAPLIC.sv in
    the documented configuration."""
    d = D(600, 300)
    RX, RY, RW, RH = 150, 60, 250, 160
    BY, BH = RY + 28, 104
    d.region(RX, RY, RW, RH, "APLIC (TLAPLIC)", at="left", outer=True)
    c = d.blk(RX + 16, BY, RW - 32, BH, "APLIC core (aplic)",
              sub=["M domain (domains_0)", "S domain (domains_1)"])
    d.tag(c.cx - 70, 6, 140, 24, "Bus master", size=8.5)
    d.tag(4, BY + 30, 96, 44, "Wired interrupt\nsources", size=8.5)
    xl = RX + RW + 6                            # MSI port names: outside the IP region
    xt = xl + tw("auto_toIMSIC_out_a_*", 6.5) + 10
    d.tag(xt, BY + 30, 100, 44, "IMSICs\n(MSI targets)", size=8.5)
    d.tag(c.cx - 70, RY + RH + 44, 140, 24, "Clock and reset", size=8.5)
    # 1: register port
    xa, xd = c.cx - 22, c.cx + 22
    d.port(xa, 30, BY - 30, "down")
    d.port(xd, BY, BY - 30, "up")
    d.names(xa - 16, 40, ["auto_fromCPU_in_a_*", "TileLink A, 79"], anchor="end")
    d.names(xd + 16, 40, ["auto_fromCPU_in_d_*", "TileLink D, 42"], anchor="start")
    d.callout(xa - 16 - tw("auto_fromCPU_in_a_*", 6.5) - 8, 40 - 3, 1)
    # 2: wired inputs
    d.port(100, BY + 52, c.x - 100, "right")
    d.names(104, BY + 37 - d.lh(), ["intSrcs_1 …", "intSrcs_127"], anchor="start")
    d.names(104, BY + 76, ["127 × 1"], anchor="start", bold_first=False)
    d.callout(104 + tw("127 × 1", 6.5) + 10, BY + 76 - 3, 2)
    # 3: MSI port (TileLink A out, D in)
    d.port(c.r, BY + 40, xt - c.r, "right")
    d.port(xt, BY + 64, xt - c.r, "left")
    d.names(xl, BY + 25 - d.lh(), ["auto_toIMSIC_out_a_*", "75"], anchor="start")
    d.names(xl, BY + 87, ["auto_toIMSIC_out_d_*", "11"], anchor="start")
    d.callout(xl + tw("auto_toIMSIC_out_a_*", 6.5) + 10, BY + 25 - d.lh() - 3, 3)
    # 4: clock and reset
    yc = RY + RH + 44
    d.port(c.cx, yc, yc - c.b, "up")
    d.names(c.cx + 16, RY + RH + 16, ["clock, reset", "1, 1"], anchor="start", bold_first=False)
    d.callout(c.cx + 16 + tw("clock, reset", 6.5) + 10, RY + RH + 16 - 3, 4)
    d.key_panel([
        (1, "Register port", "Reads and writes of the registers of both domains by a bus master: TileLink A "
                             "channel in, D channel out."),
        (2, "Wired interrupt inputs", "127 single-bit inputs, one for each wired source."),
        (3, "MSI port", "MSI writes of both domains to the bus ports of the IMSICs, and their acknowledges."),
        (4, "Clock and reset", "The one clock and reset of the APLIC."),
    ], side="bottom", cols=2, num_size=9)
    d.save(path)


# ------------------------------------------------------------------------------------------- Figure 4-3
def clock_domains(path):
    """TLIMSIC clock domains: the bus clock (soc_clock, soc_reset) of the bus side (TLRegIMSIC_WRAP) and
    the CPU clock (clock, reset) of the CPU side (IMSIC_WRAP), and the only three signals between them
    (TLIMSIC.sv, TLRegIMSIC.sv, IMSICGateWay.sv). The two synchronizer chains exist only with the async bridge
    (EnableImsicAsyncBridge = true); without it msiio_vld_req and msiio_vld_ack pass directly
    (IMSIC.scala:180-184, 788-792): each chain in a dash-dot outline, the direct path as a dash-dot wire.
    The request chain is inside the gateway (IMSICGateWay.sv), the acknowledge chain beside the handshake
    state machine (TLRegIMSIC.sv)."""
    DD = "8 3 2 3"                          # dash-dot: present only in some configurations
    d = D(688, 452)
    F = Diagram.FS
    YQ, YD, YA = 150, 236, 301              # msiio_vld_req, msiio_data, msiio_vld_ack
    d.region(10, 20, 666, 376, "TLIMSIC", at="center", outer=True)
    d.region(24, 50, 256, 334, "Bus side (TLRegIMSIC_WRAP)", at="left")
    d.region(384, 50, 280, 334, "CPU side (IMSIC_WRAP)", at="right")
    # bus side: handshake state machine and the acknowledge chain
    hs = d.blk(120, 120, 134, 130, "Handshake\nstate machine",
               sub=["handshakeState,", "msi_vld_req,", "msi_id_data", "(Figures 6-1, 6-2)"])
    d.outline(142, 262, 116, 78, None, dash=DD)
    d._t(254, 274, "async bridge only", size=6.5, weight="bold", anchor="end")
    sy = d.blk(150, 280, 96, 44, "msi_vld_ack_", sub=["soc_chain (3 flops)"], size=7.5, subsize=6.5)
    with d.align("ioq1"):                       # single wire: label clear of every line
        d.S([(sy.x, YA), (134, YA), (134, hs.b)], "io_q", seg=1, pos=0.5)
    d.junction(268, YA)
    d.line([(268, YA), (268, 356), (134, 356), (134, YA)], arrow=None, dash=DD)
    d.junction(134, YA)
    d._t(201, 370, "without bridge", size=6.5, style="italic")
    # CPU side: the gateway, with the request chain inside it
    d.region(396, 80, 256, 290, "imsicGateWay", at="left")
    d.outline(416, 108, 92, 72, None, dash=DD)
    d._t(504, 120, "async bridge only", size=6.5, weight="bold", anchor="end")
    rq = d.blk(424, 128, 76, 44, "msi_vld_req_", sub=["cpu_chain", "(3 flops)"], size=7.5, subsize=6.5)
    lg = d.blk(560, 118, 84, 214, "Edge detect", sub=["msi_vld_ack_cpu,", "msi_data_catch,", "msi_intf_valids",
                                                    "(Figure 6-1)"], size=8, subsize=6.5)
    with d.align("ioq2"):                       # single wire: label clear of every line
        d.S([(rq.r, YQ), (lg.x, YQ)], "io_q", pos=0.75)
    d.junction(404, YQ)
    d.line([(404, YQ), (404, 196), (524, 196), (524, YQ)], arrow=None, dash=DD)
    d.junction(524, YQ)
    d._t(464, 210, "without bridge", size=6.5, style="italic")
    # the crossing: the only signals between the two clock domains
    with d.align("cross"):                      # the three crossing wires: names on one line (rule 6.9)
        d.S([(hs.r, YQ), (rq.x, YQ)], "msiio_vld_req", pos=0.48)
        d.W([(hs.r, YD), (lg.x, YD)], "msiio_data", 13, pos=0.27)
        d.S([(lg.x, YA), (sy.r, YA)], "msiio_vld_ack", pos=0.73)
    # clocks and resets of the two sides
    yc = 436
    d.port(60, yc, yc - 384, "up")
    d.port(420, yc, yc - 384, "up")
    d.names(76, 412, ["soc_clock, soc_reset", "1, 1"], anchor="start", bold_first=False)
    d.names(436, 412, ["clock, reset", "1, 1"], anchor="start", bold_first=False)
    d.save(path)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    build(imsic_context, os.path.join(OUT, "fig-04-01-imsic-context.svg"))
    build(aplic_context, os.path.join(OUT, "fig-04-02-aplic-context.svg"))
    build(clock_domains, os.path.join(OUT, "fig-04-03-clock-domains.svg"))
