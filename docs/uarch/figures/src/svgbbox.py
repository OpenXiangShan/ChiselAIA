"""Print the bounding box (x y w h) of everything drawn in an SVG, measured in a real browser so that
text is included exactly. Used by svgdiag.Diagram.save to place the figure border."""
import sys
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
    pg = b.new_page()
    pg.goto("file://" + sys.argv[1])
    box = pg.evaluate("""() => {
        const s = document.querySelector('svg'); let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;
        for (const e of s.querySelectorAll('rect,path,line,polyline,polygon,circle,ellipse,text')) {
            if (e.getAttribute('data-bg') === '1') continue;
            const r = e.getBBox(); if (!r.width && !r.height) continue;
            const m = e.getCTM(); const pts = [[r.x,r.y],[r.x+r.width,r.y],[r.x,r.y+r.height],[r.x+r.width,r.y+r.height]];
            for (const [px,py] of pts) { const q = new DOMPoint(px,py).matrixTransform(m);
                const sm = s.getScreenCTM().inverse(); const t = new DOMPoint(q.x,q.y).matrixTransform(s.getCTM().inverse());
                x0=Math.min(x0,t.x); y0=Math.min(y0,t.y); x1=Math.max(x1,t.x); y1=Math.max(y1,t.y); }
        }
        return [x0,y0,x1-x0,y1-y0]; }""")
    print(*[round(v, 2) for v in box])
    b.close()
