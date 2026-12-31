"""Known-issue tag: a small red "KI n" tag on a figure element that is drawn as the present design implements it
and that differs from the behaviour the document specifies (figure convention "Known issues", Section 1.4).

    from kitag import ki_tag
    ki_tag(d, x, y, 2)            # tag "KI 2" with its top-left corner at (x, y)
    ki_tag(d, x, y, (9, 10))      # tag "KI 9, 10"

The tag is a rounded box (transparent fill) with a thin red outline and red bold text, drawn into both the SVG and the .drawio
source (one editable cell). Its text prints at the size of the wire names (the kit font factor is applied).
Returns the Box of the tag so that a leader line can be drawn to the element.
"""
from svgdiag import Diagram, Box, CALLOUT, FONT

KI_SIZE = 7.0          # kit font size of the tag text (multiplied by Diagram.FS, as every kit text)


def ki_tag(d, x, y, n, size=KI_SIZE, anchor="start"):
    """Draw the tag "KI n" (n an int or a tuple of ints) at (x, y) = top-left (anchor "start"), top-centre
    ("middle") or top-right ("end"). Returns its Box."""
    nums = n if isinstance(n, (tuple, list)) else (n,)
    s = "KI " + ", ".join(str(v) for v in nums)
    k = getattr(d, "text_k", lambda _s: 1.0)(size)          # figures built with keypanel.build(): >= 7 pt printed
    fs = size * Diagram.FS * k
    w = len(s) * fs * 0.53 + fs * 0.9
    h = fs * 1.45
    x0 = x if anchor == "start" else (x - w / 2 if anchor == "middle" else x - w)
    d._cell(x0, y, w, h, f"<b>{s}</b>",
            f"rounded=1;arcSize=30;whiteSpace=wrap;html=1;fillColor=none;strokeColor={CALLOUT};strokeWidth=0.9;"
            f"fontSize={fs:.1f};fontColor={CALLOUT};spacing=0;", scaled=True)
    d.items.append(f'<rect x="{x0:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h * 0.3:.1f}" '
                   f'fill="none" stroke="{CALLOUT}" stroke-width="0.9"/>')
    d.items.append(f'<text x="{x0 + w / 2:.1f}" y="{y + h * 0.74:.1f}" font-family="{FONT}" font-size="{fs:.2f}" '
                   f'font-weight="bold" fill="{CALLOUT}" text-anchor="middle">{s}</text>')
    return Box(x0, y, w, h)


def ki_leader(d, pts):
    """Thin red leader line (no arrowhead) from a tag to the element it marks; pts as for d.line()."""
    d.line(pts, arrow=None, color=CALLOUT, sw=0.6, jump=False)
