"""Figures of chapter 12 (APLIC MSI Generation).

  fig-12-01-send-states.svg    MSI Send State Machine (one per domain, Domain.sv `state`)
  fig-12-02-send-flow.svg      MSI Selection, Send and Acknowledge (flowchart)
  fig-12-03-msi-address.svg    MSI Address Layout (documented configuration)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from svgdiag import Diagram                           # noqa: E402
from svgdiag_v2 import DiagramV2                      # noqa: E402
from ch10 import bitrow                               # noqa: E402
from ch11 import sbox, lab, OK, ERR                   # noqa: E402
from kitag import ki_tag                              # noqa: E402
from keypanel import KeyMixin, build, ArrowMixin, ArrowDiagram, ArrowDiagramV2   # noqa: E402
from ch08 import D as D8                              # noqa: E402

OUT = os.path.join(HERE, "..", "ch12")


def send_states(path):
    d = ArrowDiagram(520, 230)
    names = ["idle", "waiting_ack"]
    r = d.fsm_radius(names)
    a = d.fsm_state(150, 120, r, "idle")
    b = d.fsm_state(390, 120, r, "waiting_ack")
    d.fsm_start(a, ang=180)
    d.fsm_arc(a, b, "io_msi_valid & io_msi_ready", bend=0.22)
    d.fsm_arc(b, a, "io_ack", bend=0.22)
    d.fsm_loop(a, 90, "no MSI offered,\nor not accepted", reach=0.9)
    d.fsm_loop(b, 90, "no acknowledge", reach=0.9)
    d.save(path)


def sdecision(d, cx, cy, w, h, text, state, size=8):
    """Flowchart decision with the state name small in italics on its first line (as sbox)."""
    from xml.sax.saxutils import escape
    from svgdiag import LINE
    F = Diagram.FS
    ss = 7.2
    lines = text.split("\n")
    val = f'<i><font style="font-size:{ss * F:.1f}px">{escape(state)}</font></i><br>' + "<br>".join(escape(l) for l in lines)
    d._cell(cx - w / 2, cy - h / 2, w, h, val, f"rhombus;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor={LINE};fontSize={size};")
    d._mute += 1
    pts = f"{cx},{cy - h/2} {cx + w/2},{cy} {cx},{cy + h/2} {cx - w/2},{cy}"
    d.items.append(f'<polygon points="{pts}" fill="#ffffff" stroke="{LINE}" stroke-width="0.75"/>')
    lh, sh = size * F * 1.2, ss * F * 1.2
    y = cy - (sh + lh * len(lines)) / 2
    d._t(cx, y + ss * F * 0.95, state, size=ss, style="italic")
    y += sh
    for ln in lines:
        d._t(cx, y + size * F * 0.95, ln, size=size)
        y += lh
    d._mute -= 1
    from svgdiag import Box
    return Box(cx - w / 2, cy - h / 2, w, h)


def send_flow(path):
    d = ArrowDiagramV2(560, 668)
    A, B, L = 250, 456, 52
    Y, N = "Y", "N"
    t0 = sbox(d, A, 20, 150, 30, "Each cycle", state="idle", fill=OK, size=8.5, term=True, bold=True)
    q1 = sdecision(d, A, 84, 170, 60, "genmsi_Busy = 1?", "idle")
    q2 = sdecision(d, A, 168, 200, 70, "domaincfg_IE = 1\nand topi \u2260 0?", "idle")
    a3 = sbox(d, A, 248, 210, 40, "Offer the MSI of source topi:\ntarget[topi] address and EIID",
              state="idle")
    a4 = sbox(d, B, 168, 150, 40, "Offer the extempore MSI:\ngenmsi address and EIID",
              state="idle")
    q5 = sdecision(d, A, 336, 170, 60, "io_msi_ready = 1?", "idle")
    q6 = sdecision(d, A, 424, 190, 68, "Acknowledge\n(io_ack = 1)?", "waiting_ack")
    q7 = sdecision(d, A, 508, 190, 70, "genmsi_Busy = 1\n(in this cycle)?", "waiting_ack")
    a8 = sbox(d, B, 508, 140, 34, "genmsi_Busy := 0", state="waiting_ack")
    a9 = sbox(d, A, 592, 210, 40, "Clear the pending bit of the\ntop source of this cycle (topi)",
              state="waiting_ack")
    te = sbox(d, A, 652, 110, 24, "idle", fill=OK, size=8.5, term=True, bold=True)

    d.line([(A, t0.b), (A, q1.t)])
    d.line([(A, q1.b), (A, q2.t)]); lab(d, A + 6, q1.b + 11, N)
    d.line([(A, q2.b), (A, a3.t)]); lab(d, A + 6, q2.b + 11, Y)
    d.line([(A, a3.b), (A, q5.t)])
    d.line([(A, q5.b), (A, q6.t)]); lab(d, A + 6, q5.b + 11, Y)
    d.line([(A, q6.b), (A, q7.t)]); lab(d, A + 6, q6.b + 11, Y)
    d.line([(A, q7.b), (A, a9.t)]); lab(d, A + 6, q7.b + 11, N)
    d.line([(A, a9.b), (A, te.t)])
    # extempore MSI on the right
    d.line([(q1.r, q1.cy), (B, q1.cy), (B, a4.t)]); lab(d, (q1.r + B) / 2, q1.cy - 5, Y, anchor="middle")
    d.line([(B, a4.b), (B, q5.cy), (q5.r, q5.cy)])
    d.line([(q7.r, q7.cy), (a8.x, q7.cy)]); lab(d, (q7.r + a8.x) / 2, q7.cy - 5, Y, anchor="middle")
    d.line([(B, a8.b), (B, te.cy), (te.r, te.cy)])
    # nothing to send: next cycle, from the start
    d.line([(q2.x, q2.cy), (L, q2.cy), (L, t0.cy), (t0.x, t0.cy)]); lab(d, (q2.x + L) / 2, q2.cy - 5, N,
                                                                      anchor="middle")
    lab(d, L - 8, (t0.cy + q2.cy) / 2, "next cycle", anchor="end")
    # not accepted: the same MSI is offered again in the next cycle
    # not accepted: the domain selects its MSI again in the next cycle (no hold register, known issue 8)
    d.line([(q5.x, q5.cy), (L, q5.cy), (L, q2.cy)], arrow=None)
    d.junction(L, q2.cy)
    lab(d, (q5.x + L) / 2 + 20, q5.cy - 5, N, anchor="middle")
    for k, ln in enumerate(("select again,", "next cycle")):
        lab(d, L + 6, q5.cy + 14 + k * 9 * Diagram.FS, ln)
    for q, qa, xl, txt in ((q6, q5, q6.x - 34, "wait,\nnext cycle"),):
        ym = (qa.b + q.t) / 2 + (0 if q is q5 else 3)
        d.line([(q.x, q.cy), (xl, q.cy), (xl, ym), (A, ym)], arrow=None)
        d.junction(A, ym)
        lab(d, (q.x + xl) / 2, q.cy - 5, N, anchor="middle")
        for k, ln in enumerate(txt.split("\n")):
            lab(d, xl - 8, (ym + q.cy) / 2 + k * 9 * Diagram.FS - 2, ln, anchor="end")
    for n, (x, y) in enumerate(((q1.x + 22, q1.cy - 18), (q2.x + 22, q2.cy - 20), (a3.x - 9, a3.cy),
                                (a4.x - 9, a4.cy - 14), (q5.x + 22, q5.cy - 18), (q6.x + 22, q6.cy - 18),
                                (q7.x + 22, q7.cy - 20), (a8.x + 9, a8.y - 10), (a9.x - 9, a9.cy)), start=1):
        d.callout(x, y, n)
    ki_tag(d, L + 6, q5.cy - 26, 8)
    ki_tag(d, q7.r - 30, q7.b - 16, 9)
    ki_tag(d, a9.r + 6, a9.cy - 8, (7, 10))
    d.save(path)


def msi_address(path):
    W = 640
    d = DiagramV2(W, 250)
    rows = [
        ("hartIndex", [(1, 1, "groupID", False), (0, 0, "memberID", False)]),
        ("M domain", [(63, 32, "0", True), (31, 17, "mBaseAddr[31:17]", True), (16, 16, "groupID", False),
                      (15, 13, "0", True), (12, 12, "memberID", False), (11, 0, "0", True)]),
        ("S domain", [(63, 32, "0", True), (31, 17, "sgBaseAddr[31:17]", True), (16, 16, "groupID", False),
                      (15, 15, "memberID", False), (14, 12, "guestID", False), (11, 0, "0", True)]),
    ]
    name_w = max(len(n) for n, _ in rows) * 8.5 * Diagram.FS * 0.5 + 18
    y = 24
    bitrow(d, 10, y, 10 + name_w + 150, rows[0][1], name=rows[0][0], name_w=name_w)
    y += 60
    for n, f in rows[1:]:
        bitrow(d, 10, y, W - 20, f, name=n, name_w=name_w)
        y += 60
    d.save(path)


# ============================================================================ new: MSI send datapath (flow review NF-1)
class DK(KeyMixin, D8):
    """Figure with the key panel (call-outs explained inside the figure) and arc-jump hops."""


def send_datapath(path):
    """MSI send logic of one domain (APLIC.scala:280-322; Domain.sv topi, io_msi_valid_0, io_msi_bits_*, state,
    genmsi_Busy): enabled-pending AND, priority select of topi, target read at topi, the genmsi_Busy mux of the
    fields, one address former, the valid, the send state and the acknowledge. No register holds the offered MSI."""
    d = DK(1070, 480)
    RX = 966                                      # wire ends at the MSI crossbar (room for the output names)
    SX, SW = 122, 96                              # storage column
    XT = 540                                      # topi rail
    YT, YG, YB, XBZ = 190, 262, 320, 160
    d.hops = [(420, 436), (XT, YT), (XT, YG), (XT, YB), (XBZ + 30, YB)]
    d.region(92, 8, RX - 112, 470, "domains_0 (Domain): MSI send", at="left", outer=True)
    BM, OUT = d.align("bm"), d.align("out")           # aligned groups (rule 6.9)
    # ---------------------------------------------------------------- top source (call-outs 1, 2)
    ip = d.store(SX, 40, SW, 36, "ips_bits", depth="127 × 1")
    ie = d.store(SX, 92, SW, 36, "ies_bits", depth="127 × 1")
    g = d.block(248, 46, 28, 76, "&", size=10)
    with d.align("and", widths=None):          # widths clear of the & box
        d.wire([(ip.r, ip.cy), (g.l, ip.cy)], None, 127, width_at=22, bus=True)
        d.wire([(ie.r, ie.cy), (g.l, ie.cy)], None, 127, width_at=22, bus=True)
    # clouds of this figure: text in 4 short lines and a roomy box, so no line reaches the cloud outline
    pr = d.cloud(318, 43, 150, 84, "lowest-numbered\nset bit of\n128 + 1 positions\n(position 128 = 1)", size=7.5)
    d.wire([(g.r, pr.cy), (pr.l + 6, pr.cy)], None, 127, width_at=22, bus=True)
    d.callout(g.r + 8, pr.cy - 24, 1)
    with d.align("topi"):
        d.wire([(pr.r - 6, pr.cy), (XT, pr.cy)], "topi", 7, pos=0.5, width_at=10, num=2)
    d.junction(XT, pr.cy)
    d.line([(XT, pr.cy), (XT, 380)], arrow=None)
    # ---------------------------------------------------------------- target read (call-out 3)
    tg = d.store(SX, YT - 20, SW + 10, 40, "targets_regs", depth="127 × (2 + 9)")
    rm = d.mux(580, YT - 26, 22, 52, "", out="right")
    d.wire([(tg.r, YT), (rm.l, YT)], None, "127×11", width_at=84, bus=True)
    d.junction(XT, 146)
    d.line([(XT, 146), (rm.cx, 146), (rm.cx, rm.t + 4)], dash="4 3")
    d.callout(rm.cx + 15, 140, 3)
    # ---------------------------------------------------------------- genmsi and the Busy mux (call-out 5)
    gm = d.store(SX, YG - 22, SW + 40, 44, "genmsi", depth="HartIndex, Busy, EIID")
    bm = d.mux(640, YT - 22, 22, YG - YT + 44, "", out="right")
    with BM:
        d.wire([(rm.r, YT), (bm.l, YT)], None, 11, width_at=16)
    d.text(bm.l + 5, YT - 3, "0", size=6.5, anchor="start")
    with BM:
        d.wire([(gm.r, YG), (bm.l, YG)], "genmsi_HartIndex, _EIID", 11, pos=0.3, width_at=16, size=6.5)
    d.text(bm.l + 5, YG - 3, "1", size=6.5, anchor="start")
    d.line([(XBZ, gm.b), (XBZ, YB), (670 + 6, YB)])
    d.junction(651, YB)
    d.line([(651, YB), (651, bm.b - 6)], dash="4 3")
    d.label(300, YB - 5, "genmsi_Busy", size=6.5, anchor="start")
    d.callout(666, bm.b + 6, 5)
    ki_tag(d, 676, bm.b - 4, 8)
    # ---------------------------------------------------------------- address former (call-out 4)
    af = d.cloud(684, 177, 126, 76, "mBaseAddr |\ngroupID << 16 |\nmemberID << 12", size=7.5)
    d.wire([(bm.r, af.cy), (af.l + 6, af.cy)], None, 11, width_at=20)
    d.callout(af.cx, af.t - 6, 4)
    with OUT:
        d.wire([(af.r - 6, af.cy - 10), (RX, af.cy - 10)], "io_msi_bits_addr", 64, pos=0.4, width_at=13, bus=True,
               size=6.5)
        d.wire([(af.r - 6, af.cy + 12), (RX, af.cy + 12)], "io_msi_bits_data", 32, pos=0.4, width_at=13, bus=True,
               size=6.5)
    # ---------------------------------------------------------------- valid (call-out 6)
    vc = d.cloud(670, 285, 150, 80, "~state &\n(genmsi_Busy |\ndomaincfg_IE &\ntopi ≠ 0)", size=7.5)
    d.junction(XT, 338)
    d.line([(XT, 338), (vc.l + 4, 338)])
    ieb = d.store(568, 380, 100, 30, "domaincfg_IE", depth="1")
    d.wire([(ieb.r, ieb.cy), (vc.l + 44, ieb.cy), (vc.l + 44, vc.b - 8)], None, None)
    with OUT:
        d.wire([(vc.r - 6, vc.cy), (RX, vc.cy)], "io_msi_valid", None, pos=0.6, size=6.5)
    d.callout(vc.cx + 10, vc.t - 4, 6)
    # ---------------------------------------------------------------- send state (call-out 7)
    st = d.block(724, 404, 100, 40, "state", sub="(Figure 12-2)", fill="#f5f5f5")
    d.junction(vc.r + 4, vc.cy)
    d.line([(vc.r + 4, vc.cy), (vc.r + 4, 414), (st.r, 414)])
    with OUT:
        d.wire([(RX, 428), (st.r, 428)], "io_msi_ready", None, pos=0.35, size=6.5)
    with d.align("state"):
        d.wire([(st.cx, st.t), (st.cx, vc.b - 4)], "state", None, pos=0.5, size=6.5)
    d.callout(st.cx + 14, st.t - 10, 7)
    # ---------------------------------------------------------------- acknowledge (call-out 8)
    ak = d.cloud(290, 336, 174, 86, "state & io_ack:\ngenmsi_Busy ?\nclear Busy :\nclear ips_bits[topi]",
                 size=7.5)
    d.junction(380, YB)
    d.line([(380, YB), (380, ak.t + 6)])
    d.junction(XT, 380)
    d.line([(XT, 380), (ak.r - 6, 380)])
    with OUT:
        d.wire([(RX, 458), (420, 458), (420, ak.b - 6)], "io_ack", None, seg=0, pos=0.85, size=6.5)
    d.line([(st.l, 436), (360, 436), (360, ak.b - 6)])
    d.callout(ak.l - 2, ak.cy - 22, 8)
    ki_tag(d, ak.l - 4, ak.b + 4, (9, 10), anchor="end")
    with d.align("clr"):
        d.wire([(ak.l + 8, ak.cy), (XBZ + 30, ak.cy), (XBZ + 30, gm.b)], "Busy clear", None, seg=0, pos=0.4,
               size=6.5)
        d.wire([(ak.l + 8, ak.cy + 18), (106, ak.cy + 18), (106, ip.cy), (ip.l, ip.cy)], "ip clear at topi", None,
               seg=0, pos=0.55, size=6.5)
    d.tag(RX + 22, 150, 62, 330, "MSI\ncrossbar\n(toIMSIC)", size=8)
    d.bracket(RX, 165, 466, opens="left", stub=12)
    d.key_panel([
        (1, "Enabled pending bits", "ips_bits AND ies_bits of the 127 sources."),
        (2, "Top source", "topi: the lowest-numbered enabled pending source, 0 if none."),
        (3, "Target read", "Hart index and EIID of target[topi], selected by topi."),
        (4, "Address former", "MSI address from the base and the hart index; data = EIID."),
        (5, "MSI select", "genmsi_Busy selects the extempore MSI; selected again in every cycle."),
        (6, "Valid", "Offered only in idle, when Busy, or when IE = 1 and topi ≠ 0."),
        (7, "Send state", "idle to waiting_ack on acceptance, back to idle on io_ack."),
        (8, "Acknowledge", "Clears Busy if Busy is 1, else the pending bit of the topi of that cycle."),
    ], side="bottom", cols=2, num_size=8, max_lines=2)
    d.save(path)


# ============================================================================ new: MSI crossbar (flow review NF-5)
def msi_crossbar(path):
    """toIMSIC crossbar of TLAPLIC (TLXbar_11.sv, TLAPLIC.sv:276-300): input 0 = M domain, input 1 = S domain;
    round-robin arbitration (readys_mask), the A fields of the granted input, source = {grant of input 0, 4'b0},
    and the D valid returned by bit 4 of the D source. Combinational except the arbitration state."""
    d = DK(774, 470)
    LX, RX = 84, 700                              # RX: room for the aligned output names
    XG = 458                                      # A mux
    d.region(98, 8, RX - 112, 452, "toIMSIC (TLXbar_11)", at="right", outer=True)
    d.tag(0, 30, 62, 420, "APLIC\ndomains", size=8)
    d.bracket(LX, 40, 430, opens="right", stub=12)
    d.tag(RX + 22, 30, 62, 420, "MSI\nport", size=8)
    d.bracket(RX, 40, 430, opens="left", stub=12)
    ar = d.cloud(196, 118, None, None, "round robin\n(readys_mask)", size=7.5)
    IN0, IN1, XO = d.align("in0"), d.align("in1", start_from="in0"), d.align("xo")   # aligned groups (rule 6.9)
    xs = [ar.l + ar.w * f for f in (0.22, 0.38, 0.62, 0.78)]
    YO, YR = 330, 352
    d.hops = [(xs[2], 244), (xs[3], 244), (400, 244)]
    with IN0:
        d.wire([(LX, 50), (XG, 50)], "auto_in_0_a_bits_*", 64, pos=0.3, width_at=10, bus=True, num=1, size=6.5)
        d.wire([(LX, 74), (xs[1], 74), (xs[1], ar.t + 8)], "auto_in_0_a_valid", None, seg=0, pos=0.45, num=1,
               size=6.5)
        d.wire([(xs[0], ar.t + 8), (xs[0], 98), (LX, 98)], "auto_in_0_a_ready", None, seg=1, pos=0.45, size=6.5)
    with IN1:
        d.wire([(xs[0], ar.b - 8), (xs[0], 196), (LX, 196)], "auto_in_1_a_ready", None, seg=1, pos=0.45, size=6.5)
        d.wire([(LX, 220), (xs[1], 220), (xs[1], ar.b - 8)], "auto_in_1_a_valid", None, seg=0, pos=0.45, num=2,
               size=6.5)
        d.wire([(LX, 244), (XG, 244)], "auto_in_1_a_bits_*", 64, pos=0.2, width_at=10, bus=True, num=2, size=6.5)
    mx = d.mux(XG, 36, 22, 222, "", out="right")
    d.text(XG + 5, 47, "0", size=6.5, anchor="start")
    d.text(XG + 5, 241, "1", size=6.5, anchor="start")
    with d.align("grant"):
        d.wire([(ar.r - 6, ar.cy), (400, ar.cy), (400, 280), (XG + 11, 280), (XG + 11, mx.b - 4)], "grant", None,
               seg=2, pos=0.5, sel=True, size=6.5)
    d.callout(XG + 26, 272, 3)
    with XO:
        d.wire([(mx.r, 147), (RX, 147)], "auto_out_a_bits_address, _data", 64, pos=0.44, width_at=10, bus=True,
               size=6.5)
    d.junction(400, 280)
    def roomy(x, y, text, kx=1.12, ky=1.25):         # a cloud a little larger than its text, same centre
        fw, fh = Diagram.cloud_size(text, 7.5)
        return d.cloud(x - fw * (kx - 1) / 2, y - fh * (ky - 1) / 2, fw * kx, fh * ky, text, size=7.5)
    sf = roomy(330, 290, "source = {grant 0, 4'b0},\nsize 2, mask 0xF")
    d.line([(400, 280), (400, sf.t + 6)])
    d.callout(sf.l + 2, sf.t + 4, 4)
    YS = 392 - 60
    with XO:
        d.wire([(sf.r - 6, sf.cy + 8), (RX, sf.cy + 8)], "auto_out_a_bits_source, _size, _mask", 11, pos=0.5,
               width_at=10, size=6.5)
        d.wire([(xs[2], ar.b - 6), (xs[2], 372), (RX, 372)], "auto_out_a_valid", None, seg=1, pos=0.6, size=6.5)
        d.wire([(RX, 392), (xs[3], 392), (xs[3], ar.b - 8)], "auto_out_a_ready", None, seg=0, pos=0.5, size=6.5)
    dm = roomy(220, 404, "d_valid & source[4] → in 0\nd_valid & ~source[4] → in 1")
    with XO:
        d.wire([(RX, 418), (dm.r - 6, 418)], "auto_out_d_valid", None, pos=0.5, size=6.5)
        d.wire([(RX, 440), (dm.r - 6, 440)], "auto_out_d_bits_*", 11, pos=0.5, width_at=10, size=6.5)
    with d.align("ind", start_from="in0"):
        d.wire([(dm.l + 6, 418), (LX, 418)], "auto_in_0_d_valid", None, pos=0.5, num=5, size=6.5)
        d.wire([(dm.l + 6, 440), (LX, 440)], "auto_in_1_d_valid", None, pos=0.5, num=5, size=6.5)
    d.key_panel([
        (1, "M domain (input 0)", "Address and data of the MSI of domains_0, its valid and its ready."),
        (2, "S domain (input 1)", "The same for domains_1."),
        (3, "Grant", "Round robin: the input granted last has the lower priority."),
        (4, "Source", "16 for the M domain, 0 for the S domain; size 2 and mask 0xF for both."),
        (5, "Acknowledge", "D valid to input 0 when bit 4 of the D source is 1, else to input 1."),
    ], side="bottom", cols=1, num_size=8, max_lines=2)
    d.save(path)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    send_states(os.path.join(OUT, "fig-12-01-send-states.svg"))
    send_flow(os.path.join(OUT, "fig-12-02-send-flow.svg"))
    msi_address(os.path.join(OUT, "fig-12-03-msi-address.svg"))
    build(send_datapath, os.path.join(OUT, "fig-12-04-send-datapath.svg"), landscape=False)
    build(msi_crossbar, os.path.join(OUT, "fig-12-05-msi-crossbar.svg"), landscape=False)
