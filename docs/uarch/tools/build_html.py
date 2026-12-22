#!/usr/bin/env python3
"""Build the HTML edition of the ChiselAIA uArch specification.

  * runs Asciidoctor with the HTML theme in theme/html (left contents panel, full-width document,
    figures embedded so the file stands alone), and
  * numbers figures and tables per chapter (Figure 6-1, Table 6-2 ...) exactly as in the PDF, using
    build/captions.json, which tools/build.py writes. Build the PDF first.
"""
import json
import os
import re
import subprocess
import sys

DOC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER = os.path.join(DOC, 'ChiselAIA-uArch-Specification.adoc')
OUT = os.path.join(DOC, 'build', 'ChiselAIA-uArch-Specification.html')
CAPS = os.path.join(DOC, 'build', 'captions.json')


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    subprocess.run(['bundle', 'exec', 'asciidoctor', '-a', 'toc=left', '-a', 'data-uri',
                    '-a', 'docinfo=shared', '-a', f'docinfodir={os.path.join(DOC, "theme", "html")}',
                    '-o', OUT, MASTER], check=True, cwd=DOC)
    if not os.path.exists(CAPS):
        print('note: build/captions.json not found (build the PDF first); numbering left as is')
        return
    html = open(OUT, encoding='utf-8').read()
    caps = json.load(open(CAPS))
    n = 0
    for c in caps:
        cid, kind, num = c['id'], c['kind'], c['num']
        label = f'{kind} {num}'
        # the caption of the block itself
        if kind == 'Figure':
            pat = re.compile(r'(<div id="%s" class="imageblock[^"]*">.*?<div class="title">)Figure \d+\.' % re.escape(cid), re.S)
        else:
            pat = re.compile(r'(<table id="%s" class="tableblock[^"]*">\s*<caption class="title">)Table \d+\.' % re.escape(cid), re.S)
        html, k = pat.subn(lambda m: m.group(1) + label + ':', html, count=1)
        n += k
        # every cross reference to it
        html = re.sub(r'(<a href="#%s">)%s \d+(</a>)' % (re.escape(cid), kind), lambda m: m.group(1) + label + m.group(2), html)
    open(OUT, 'w', encoding='utf-8').write(html)
    print(f'written {OUT} ({n} of {len(caps)} captions numbered per chapter)')


if __name__ == '__main__':
    sys.exit(main())
