#!/usr/bin/env python3
"""Build the ChiselAIA micro-architecture specification to PDF.

Each pass renders the document with Asciidoctor PDF and the extension tools/uarch-pdf.rb, which
numbers figures and tables per chapter and writes their ids and titles to build/captions.json.
The pass then reads, from the PDF, the page of chapter 1 and the page of every figure and table
(their named destinations) and
  * writes the Figures and Tables lists (chapters/front-figures.adoc, front-tables.adoc),
  * sets the body page numbering to start at chapter 1 (the front matter keeps roman numbers), and
  * plans the footnotes: each footnote is printed at the bottom of the page that holds its
    reference; the extension reserves the space on each page from build/footnote-plan.json
    (pages and heights of the footnotes, from the pass before).
Passes repeat until every footnote is on the page of its reference and the Figures and Tables
lists no longer change (at most 10).

Usage: python3 tools/build.py
"""
import json, os, re, subprocess, sys
import fitz  # PyMuPDF

HERE = os.path.dirname(os.path.abspath(__file__))
DOC = os.path.dirname(HERE)
MASTER = 'ChiselAIA-uArch-Specification.adoc'
OUT = os.path.join(DOC, 'build', 'ChiselAIA-uArch-Specification.pdf')
CAPS = os.path.join(DOC, 'build', 'captions.json')
FN_PLAN = os.path.join(DOC, 'build', 'footnote-plan.json')
FN_HEIGHTS = os.path.join(DOC, 'build', 'footnote-heights.json')
MAX_PASSES = 10


def render(start):
    cmd = ['bundle', 'exec', 'asciidoctor-pdf', '-r', os.path.join(HERE, 'uarch-pdf.rb'),
           '-a', f'body-start-page={start}', '-a', f'captions-file={CAPS}',
           '-a', f'uarch-footnote-plan={FN_PLAN}', '-a', f'uarch-footnote-heights={FN_HEIGHTS}',
           '-o', OUT, MASTER]
    r = subprocess.run(cmd, cwd=DOC, capture_output=True, text=True)
    sys.stderr.write(r.stderr)
    if r.returncode:
        sys.exit(r.returncode)


def dest_pages(pdf):
    d = fitz.open(pdf)
    names = d.resolve_names()
    return {k: v['page'] for k, v in names.items() if v.get('page', -1) >= 0}, len(d)


def write_lists(caps, pages, first):
    for kind, fname, anchor in (('Figure', 'front-figures.adoc', 'sec-list-figures'),
                                ('Table', 'front-tables.adoc', 'sec-list-tables')):
        rows = []
        for c in caps:
            if c['kind'] != kind:
                continue
            pg = pages.get(c['id'])
            folio = str(pg - first + 1) if pg is not None else '?'
            rows.append(f"|<<{c['id']},{kind} {c['num']}: {c['title']}>> >|{folio}")
        body = '\n'.join(rows) if rows else '2+|None.'
        text = (f'[[{anchor}]]\n== {kind}s\n\n'
                f'[cols="93,7",width=100%,frame=none,grid=none,role=front-list]\n|===\n{body}\n|===\n')
        with open(os.path.join(DOC, 'chapters', fname), 'w') as f:
            f.write(text)


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    write_lists([], {}, 0)          # placeholders, so that the first pass has the two lists
    for f in (FN_HEIGHTS,):
        if os.path.exists(f):
            os.remove(f)
    plan = {'pages': {}, 'hold': {}, 'heights': {}}
    json.dump(plan, open(FN_PLAN, 'w'))
    start, prev = 1, None
    history, pinned = {}, set()     # footnote -> pages of its reference, pass by pass; swapping ones
    unplaced = []
    for p in range(MAX_PASSES):
        used = plan
        render(start)
        caps = json.load(open(CAPS))
        pages, n = dest_pages(OUT)
        first = pages.get('sec-preface')
        listp = pages.get('sec-list-figures')
        if first is None or listp is None:
            sys.exit('anchors sec-preface / sec-list-figures not found in the PDF')
        missing = [c['num'] for c in caps if not c['id'] or c['id'] not in pages]
        state = (first - listp + 1, sorted((c['num'], pages.get(c['id'])) for c in caps))
        write_lists(caps, pages, first)

        # footnotes: physical page (from 1) of each reference
        heights = {str(k): v for k, v in json.load(open(FN_HEIGHTS)).items()} if os.path.exists(FN_HEIGHTS) else {}
        fn_page = {int(k[len('_footnoteref_'):]): v + 1 for k, v in pages.items() if k.startswith('_footnoteref_')}
        # A reference can swap between page q and q+1 forever: the space reserved on q pushes it to
        # q+1, and q then has room for it again. When seen (q, q+1, q), the space is kept on both.
        for i, q in fn_page.items():
            h = history.setdefault(i, [])
            h.append(q)
            if len(h) >= 3 and h[-1] == h[-3] and abs(h[-1] - h[-2]) == 1:
                pinned.add(i)
        fpages, hold = {}, {}
        for i, q in sorted(fn_page.items()):
            fpages.setdefault(str(q), []).append(i)
            if i in pinned:
                hold.setdefault(str(q - 1), []).append(i)
        reserved = lambda i, q: i in used['pages'].get(str(q), []) or i in used['hold'].get(str(q), [])
        unplaced = sorted(i for i, q in fn_page.items() if not reserved(i, q))
        measured = all(str(i) in used['heights'] for i in fn_page) and \
            all(json.dumps(used['heights'][k]) == json.dumps(v) for k, v in heights.items() if k in used['heights'])
        placed = not unplaced and measured
        # every reference is on a page that reserved its footnote: keep that plan (a new one could
        # move the references again); otherwise plan from where the references are now
        plan = used if placed else {'pages': fpages, 'hold': hold, 'heights': heights}
        json.dump(plan, open(FN_PLAN, 'w'), indent=1)

        print(f'pass {p + 1}: {n} pages, chapter 1 on physical page {first + 1}, '
              f'{sum(c["kind"] == "Figure" for c in caps)} figures, '
              f'{sum(c["kind"] == "Table" for c in caps)} tables, '
              f'{len(fn_page)} footnotes' + (f' ({len(unplaced)} not on their page yet)' if unplaced else '')
              + (f', swapping {sorted(pinned)}' if pinned else '')
              + (f', without anchor: {missing}' if missing else ''))
        if state == prev and placed:
            break
        prev = state
        start = first - listp + 1
    else:
        print(f'warning: not settled after {MAX_PASSES} passes'
              + (f'; footnotes not on the page of their reference: {unplaced}' if unplaced else ''))
    print('written', OUT)


if __name__ == '__main__':
    main()
