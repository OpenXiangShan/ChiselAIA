"""Figures of chapter 10 (APLIC Domain Registers).

  fig-10-01-registers.svg   APLIC Register Layouts (domaincfg, sourcecfg, genmsi, target)

Bit positions are those of the documented configuration ( 2-bit hart index, 9-bit EIID,
3-bit guest index in the supervisor-level domain), read from Domain.sv / Domain_1.sv.
The helper bitrow() is also used by ch12.py (MSI address layout).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from svgdiag import Diagram, LINE                    # noqa: E402
from svgdiag_v2 import DiagramV2                     # noqa: E402

OUT = os.path.join(HERE, "..", "ch10")
CONST_FILL = "#f5f5f5"      # bits that read a constant (0 or a fixed value)
FIELD_FILL = "#ffffff"      # stored, software-visible field
STATUS_FILL = "#e3edf8"     # status bit: set and cleared by the hardware, read-only to software (genmsi.Busy)


def text_w(s, size):
    return len(s) * size * Diagram.FS * 0.5


def bitrow(d, x, y, W, fields, name=None, h=30, size=8, name_w=0, edge=3):
    """One register (or address) as a row of field boxes.
    fields: list of (msb, lsb, text, const) from the most significant field down; const is True (reads a
    constant), False (stored field) or "status" (read-only status bit).
    edge: distance of the bit numbers from the field edges.
    The row is W wide; each field gets at least its text width, the rest is shared by bit count.
    Bit numbers are written above the field edges (msb left, lsb right; one number for a 1-bit field).
    Returns the list of field boxes (x0, x1)."""
    F = Diagram.FS
    if name:
        d.text(x, y + h / 2 + size * F * 0.35, name, size=8.5, weight="bold", anchor="start")
    x += name_w
    W -= name_w
    mins = [max(text_w(t, size) + 10, (16 if m == l else 34) * F) for (m, l, t, _) in fields]
    bits = [m - l + 1 for (m, l, _, _) in fields]
    # share the width: give each field max(min, proportional share), iterate to meet W
    k = W / sum(bits)
    for _ in range(20):
        ws = [max(mn, b * k) for mn, b in zip(mins, bits)]
        over = sum(ws) - W
        if abs(over) < 0.5:
            break
        free = sum(b for mn, b in zip(mins, bits) if b * k > mn) or 1
        k -= over / free
    out = []
    xx = x
    for (msb, lsb, t, const), w in zip(fields, ws):
        fill = STATUS_FILL if const == "status" else (CONST_FILL if const else FIELD_FILL)
        d.block(xx, y, w, h, t, size=size, weight="normal", fill=fill)
        ny = y - 4
        if msb == lsb:
            d.text(xx + w / 2, ny, str(msb), size=7)
        else:
            d.text(xx + edge, ny, str(msb), size=7, anchor="start")
            d.text(xx + w - edge, ny, str(lsb), size=7, anchor="end")
        out.append((xx, xx + w))
        xx += w
    return out


def registers(path):
    W, H = 640, 470
    d = DiagramV2(W, H)
    F = Diagram.FS
    rows = [
        ("domaincfg", [(31, 24, "0x80", True), (23, 9, "0", True), (8, 8, "IE", False), (7, 3, "0", True),
                       (2, 2, "DM = 1", True), (1, 1, "0", True), (0, 0, "BE = 0", True)]),
        ("sourcecfg[i], D = 0", [(31, 11, "0", True), (10, 10, "D = 0", False), (9, 3, "0", True),
                                 (2, 0, "SM", False)]),
        ("sourcecfg[i], D = 1", [(31, 11, "0", True), (10, 10, "D = 1", False),
                                 (9, 0, "Child Index (reads 0)", True)]),
        ("genmsi", [(31, 20, "0", True), (19, 18, "Hart Index", False), (17, 13, "0", True),
                    (12, 12, "Busy", "status"), (11, 9, "0", True), (8, 0, "EIID", False)]),
        ("target[i], M domain", [(31, 20, "0", True), (19, 18, "Hart Index", False), (17, 9, "0", True),
                                 (8, 0, "EIID", False)]),
        ("target[i], S domain", [(31, 20, "0", True), (19, 18, "Hart Index", False), (17, 15, "0", True),
                                 (14, 12, "Guest Index", False), (11, 9, "0", True), (8, 0, "EIID", False)]),
    ]
    name_w = max(text_w(n, 8.5) for n, _ in rows) + 18
    y = 24
    h = 30
    for n, f in rows:
        bitrow(d, 10, y, W - 20, f, name=n, h=h, name_w=name_w, edge=6)
        y += h + 30
    # legend
    lx, ly = 10 + name_w, y - 6
    d.rect(lx, ly, 16, 12, fill=FIELD_FILL)
    d.text(lx + 22, ly + 10, "stored field", size=7.5, anchor="start")
    d.rect(lx + 120, ly, 16, 12, fill=CONST_FILL)
    d.text(lx + 142, ly + 10, "reads a constant; writes ignored", size=7.5, anchor="start")
    sx = lx + 142 + len("reads a constant; writes ignored") * 7.5 * F * 0.5 + 24
    d.rect(sx, ly, 16, 12, fill=STATUS_FILL)
    d.text(sx + 22, ly + 10, "status: set by a write, cleared by the hardware", size=7.5, anchor="start")
    d.save(path)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    registers(os.path.join(OUT, "fig-10-01-registers.svg"))
