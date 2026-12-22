"""Figures of chapter 11 (APLIC Interrupt Sources and Pending Bits).

  fig-11-01-input-path.svg     Wired Input Path of One Source (source i of the machine-level domain)
  fig-11-02-pending-flow.svg   Pending-Bit Update (flowchart)

Names are those of Domain.sv (TileLink APLIC): intSrcsSynced_REG_i, intSrcsSynced_REG_1_i, intSrcsSynced_i,
intSrcsRectified_i, intSrcsTriggered_i_REG, intSrcsTriggered_i, ips_bits_i, sourcecfgs_regs_i_*,
intSrcsDelegated_i.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from svgdiag import Diagram, Box, LINE                # noqa: E402
from svgdiag_v2 import DiagramV2                      # noqa: E402
from keypanel import KeyMixin, build, ArrowMixin, ArrowDiagram, ArrowDiagramV2   # noqa: E402
from kitag import ki_tag                             # noqa: E402
from xml.sax.saxutils import escape                  # noqa: E402

OUT = os.path.join(HERE, "..", "ch11")
OK = "#e6f2e5"       # terminals and normal outcomes (flowcharts)
ERR = "#fff3e6"      # ignored / no-effect outcomes


def sbox(d, cx, cy, w, h, text, state=None, fill="#ffffff", size=8, term=False, bold=False):
    """Flowchart action box (rounded terminal with term=True); with `state`, the state name is written
    small in italics on the first line (as the state diagram)."""
    F = Diagram.FS
    lines = text.split("\n")
    ss = 7.2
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


def lab(d, x, y, s, anchor="start", size=7.7):
    d.label(x, y, s, size=size, anchor=anchor)


class DK(KeyMixin, DiagramV2):
    """DiagramV2 with the key panel (call-outs explained inside the figure)."""


def input_path(path):
    W, H = 1200, 404
    d = DK(W, H)
    F = Diagram.FS
    yM = 120                                    # main line
    yA = 30                                     # rectified value to the in_clrip read
    XL, XR = 118, 1084                          # block frame (the domain logic of source i)
    XT = 1104                                   # left edge of the neighbour tags on the right
    TW = 90
    d.frame(XL, 8, XR - XL, H - 18)
    d.text(XL + 6, 8 + 4 + 8 * F * 0.9, "Domain (source i)", size=8, weight="bold", anchor="start")

    def rtag(cy, h, text, xw=XT - 12):
        """Neighbour tag on the right, behind a curly brace; returns the wire end point."""
        tip = d.bracket(xw, cy - 8, cy + 8, opens="left", stub=12)
        d.tag(tip[0], cy - h / 2, TW, h, text, size=8.5)
        return (xw, cy)

    # neighbour: the wired source
    d.tag(6, yM - 20, 92, 40, "wired\nsource i", size=8.5)
    x0 = 110
    tip = d.bracket(x0, yM - 8, yM + 8, opens="right", stub=12)

    # synchronizer: three flops (no reset)
    fl = []
    for x, nm in ((240, "intSrcsSynced_REG_i"), (380, "intSrcsSynced_REG_1_i"), (520, "intSrcsSynced_i")):
        p = d.dff(x, yM - 20, w=34, h=40)
        d.text(x + 17 + 6, yM - 28, nm, size=7, weight="bold", anchor="start")
        fl.append(p)
    xj0 = 140
    with d.align("in"):
        d.wire([(x0, yM), (fl[0]["d"][0], yM)], "intSrcs_i", width=1, num=1, pos=0.62)
    d.junction(xj0, yM)
    d.line([fl[0]["q"], fl[1]["d"]])
    d.line([fl[1]["q"], fl[2]["d"]])
    for p in fl:
        d.cycle_cut(p["box"].cx, p["box"].y, p["box"].b)

    # rectifier: 3-input mux selected by SM
    mx = 680
    mux = d.mux(mx, yM - 52, 28, 104, "", out="right", inputs=[(yM - 26, "1"), (yM, "2"), (yM + 26, "3")])
    xj1 = 576
    d.junction(xj1, yM)
    d.line([fl[2]["q"], (xj1, yM), (xj1, yM - 26), (mx, yM - 26)])
    gi, go = d.lgate(610, yM - 10, "not", w=24, h=20)
    d.line([(xj1, yM), gi[0]], arrow=None)
    d.line([go, (mx, yM)])
    d.const(mx - 9, yM + 26, "0")
    d.line([(mx - 7, yM + 26), (mx, yM + 26)], arrow=None)

    # pending-write rule and the pending bit
    pcw, pch = Diagram.cloud_size("pending-write\nrule", 8.5)
    pw = d.cloud(880 - pcw / 2, 240, pcw, pch, "pending-write\nrule", size=8.5)
    yr, ys, ya = pw.cy - 16, pw.cy, pw.cy + 16            # left inputs: rectified, SM, active
    ips = d.dff(pw.r + 22, pw.cy - 20, w=34, h=40)
    d.text(ips["box"].cx, ips["box"].y - 6, "ips_bits_i", size=7, weight="bold")
    d.line([(pw.r - 4, pw.cy), ips["d"]])
    with d.align("ips"):
        d.wire([ips["q"], rtag(pw.cy, 36, "topi tree,\nread mux")], "ips_bits_i", width=1)

    # rectified value: to the edge detect, the trigger delay, the pending-write rule and the in_clrip read
    J = 740
    with d.align("rect"):
        d.wire([(mux.r, yM), (J, yM), (J, yr), (pw.x + 6, yr)], "intSrcsRectified_i", width=1, num=3, seg=1, pos=0.55,
               width_at=62)
    d.junction(J, yM)
    ai, ao = d.lgate(840, yM - 24, "and", n=2, w=28, h=36, inv=(0,))
    d.line([(J, yM), ai[1]])
    reg = d.dff(760, 44, w=34, h=40)
    d.text(reg["box"].r + 6, 54, "intSrcsTriggered_i_REG", size=7, weight="bold", anchor="start")
    d.line([(J, yM), (J, yA), rtag(yA, 36, "read mux\n(in_clrip)")])
    d.junction(J, reg["d"][1])
    d.line([(J, reg["d"][1]), reg["d"]])
    xq = 812
    d.line([reg["q"], (xq, reg["q"][1]), (xq, ai[0][1]), ai[0]])
    d.cycle_cut(reg["box"].cx, reg["box"].y, reg["box"].b, ext=10)

    # trigger into the pending-write rule
    xt = pw.cx + 16
    with d.align("trg"):
        d.wire([ao, (xt, ao[1]), (xt, pw.y + 4)], "intSrcsTriggered_i", width=1, num=4, seg=1, pos=0.3)

    # sourcecfg register of the source
    SCF = d.align("scf", widths=None)                  # aligned groups (rule 6.9); widths stay where they are
    scf = d.block(300, 214, 190, 44, "sourcecfgs_regs_i", sub="D 1, SM 3", size=8.5, fill="#f5f5f5",
                  stroke="#666666")
    xs = mux.cx
    with SCF:
        d.wire([(scf.r, scf.y + 12), (xs, scf.y + 12), (xs, ys), (pw.x + 6, ys)], "sourcecfgs_regs_i_SM", width=3,
               num=2, seg=0, width_at=42, bus=True)
    d.junction(xs, scf.y + 12)
    d.wire([(xs, scf.y + 12), (xs, mux.b - 4)], None, width=3, sel=True, width_at=10, bus=True)
    xa = 680
    with SCF:
        d.wire([(scf.r, scf.b - 10), (xa, scf.b - 10), (xa, ya), (pw.x + 8, ya)], "sourcecfgs_actives_i", width=1,
               seg=0, width_at=22)

    # register writes and the MSI acknowledge (from the right, into the bottom of the rule)
    yw, yk = 302, 330
    with d.align("rt"):
        d.wire([rtag(yw, 24, "regmap"), (pw.cx + 18, yw), (pw.cx + 18, pw.b - 4)], "io_regmapIn_*",
               num=5, seg=0, pos=0.6, bus=True)
        d.wire([rtag(yk, 24, "MSI port"), (pw.cx - 18, yk), (pw.cx - 18, pw.b - 4)], "io_ack", width=1, num=6,
               seg=0)

    # delegation of the raw input
    yd = 366
    gi2, go2 = d.lgate(300, yd - 18, "and", n=2, w=28, h=36)
    d.wire([(xj0, yM), (xj0, gi2[1][1]), gi2[1]], None)
    with d.align("dd"):
        d.wire([(scf.x, scf.cy), (260, scf.cy), (260, gi2[0][1]), gi2[0]], "sourcecfgs_regs_i_D", width=1, seg=1,
               pos=0.5)
    with d.align("del"):
        d.wire([go2, rtag(yd, 36, "domains_1\n(S domain)")], "intSrcsDelegated_i", width=1, num=7, pos=0.3)
    d.key_panel([
        (1, "Wired input", "The input of source i, into the first of the three synchronizer stages."),
        (2, "Source mode", "The 3-bit SM of sourcecfg[i], to the select of the rectifier and to the "
                           "pending-write rule."),
        (3, "Rectified input", "One signal to the edge detection, the trigger delay register, the "
                               "pending-write rule and the read logic of in_clrip."),
        (4, "Trigger", "1 in the cycle in which the rectified input is 1 and the trigger delay register holds "
                       "0: on each rising edge of the rectified input."),
        (5, "Register writes", "The register accesses of the domain (valid, read, index, data and mask) that "
                               "set or clear the pending bit."),
        (6, "MSI acknowledge", "The acknowledge of an MSI write; it clears the pending bit when the MSI was "
                               "the MSI of source i."),
        (7, "Delegated source", "The wired input ANDed with the D bit of sourcecfg[i], to the S domain."),
    ], side="bottom", cols=2, num_size=8)
    d.save(path)


def pending_flow(path):
    """Pending-bit update of source i as the RTL does it (APLIC.scala:175-183 ips.wBitUI, 220-279 triggers and
    register writes, 315-321 acknowledge; last when-block wins: acknowledge, then trigger, then register write).
    Diamond 2: the acknowledge clears the bit of the top source of the acknowledge cycle, only when genmsi.Busy = 0
    (KI 9, 10). Diamond 4: a Level1 / Level0 source is written only while its rectified input is 1 (KI 7)."""
    d = ArrowDiagramV2(560, 610)
    A, B, XJ = 200, 440, 532                 # main column, outcome column, outcome join line
    Y, N = "Y", "N"
    BW, BH = 140, 26                         # outcome boxes: one size
    t0 = sbox(d, A, 20, 176, 24, "Each cycle, source i", fill=OK, size=8.5, term=True, bold=True)
    q1 = d.decision(A, 76, 170, 54, "Source active\n(sourcecfgs_actives_i)?", size=8)
    q2 = d.decision(A, 162, 224, 72, "io_ack (waiting_ack),\ngenmsi.Busy = 0 and\ntopi = i in that cycle?", size=8)
    q3 = d.decision(A, 256, 170, 50, "Rising edge\n(intSrcsTriggered_i)?", size=8)
    q4 = d.decision(A, 342, 196, 60, "Level1 or Level0 and\nintSrcsRectified_i = 0?", size=8)
    q5 = d.decision(A, 432, 196, 64, "Register write to\nbit i of the pending\nbits?", size=8)
    aw = sbox(d, A, 514, 150, 30, "Write the value into\nips_bits_i")
    te = sbox(d, A, 584, 110, 24, "Next cycle", fill=OK, size=8.5, term=True, bold=True)
    nc = sbox(d, B, 76, BW, BH, "ips_bits_i not changed", fill=ERR)
    c2 = sbox(d, B, 162, BW, 40, "Clear ips_bits_i (Level1,\nLevel0: only if\nintSrcsRectified_i = 1)")
    s3 = sbox(d, B, 256, BW, BH, "Set ips_bits_i")
    c4 = sbox(d, B, 342, BW, BH, "ips_bits_i not changed", fill=ERR)
    n5 = sbox(d, B, 432, BW, BH, "ips_bits_i not changed", fill=ERR)

    d.line([(A, t0.b), (A, q1.t)])
    for qa, qb in ((q1, q2), (q2, q3), (q3, q4), (q4, q5), (q5, aw)):
        d.line([(A, qa.b), (A, qb.t)])
        lab(d, A + 6, qa.b + 11, Y if qa is q1 or qa is q5 else N)
    for q, bx in ((q1, nc), (q2, c2), (q3, s3), (q4, c4), (q5, n5)):
        d.line([(q.r, q.cy), (bx.x, q.cy)])
        lab(d, (q.r + bx.x) / 2, q.cy - 5, N if q in (q1, q5) else Y, anchor="middle")
    # every outcome ends the update of this cycle
    d.line([(A, aw.b), (A, te.t)])
    for bx in (nc, c2, s3, c4):
        d.line([(bx.r, bx.cy), (XJ, bx.cy)], arrow=None)
    d.line([(n5.r, n5.cy), (XJ, n5.cy)], arrow=None)
    d.line([(XJ, nc.cy), (XJ, te.cy), (te.r, te.cy)])
    for bx in (c2, s3, c4, n5):
        d.junction(XJ, bx.cy)
    for n, q in enumerate((q1, q2, q3, q4, q5), start=1):
        d.callout(q.x + 22, q.cy - 22, n)
    d.callout(aw.x - 9, aw.cy, 6)
    # known issues: the present design differs from the behaviour the document specifies
    for q, n in ((q2, (9, 10)), (q4, 7)):
        ki_tag(d, q.x - 6, q.cy - 7.0 * Diagram.FS * 1.45 / 2, n, anchor="end")
    d.save(path)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    build(input_path, os.path.join(OUT, "fig-11-01-input-path.svg"), landscape=True)
    pending_flow(os.path.join(OUT, "fig-11-02-pending-flow.svg"))
