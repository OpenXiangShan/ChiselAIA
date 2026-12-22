# ChiselAIA Micro-Architecture Specification

AsciiDoc source of the micro-architecture specification of ChiselAIA (IMSIC and APLIC). The document
describes the design at the micro-architecture level: blocks, buffers, message formats, state machines,
flows and policies.

## Rendered document

The rendered document is kept in `build/`:

* `build/ChiselAIA-uArch-Specification.pdf`
* `build/ChiselAIA-uArch-Specification.html` (single self-contained file, figures embedded)

Both files are linked from the "uArch Specification" page of the ChiselAIA book (`docs/uarch.md`),
so the existing GitHub Pages workflow publishes them with the book.

## Layout

| Path | Contents |
|---|---|
| `ChiselAIA-uArch-Specification.adoc` | Master document (attributes and chapter includes) |
| `chapters/` | One file per chapter; `front-figures.adoc` and `front-tables.adoc` are generated |
| `figures/src/` | Figure scripts: `svgdiag.py` (drawing kit), `chNN.py` (figures of chapter NN), `waves.py` (waveforms), `make_figures.py` |
| `figures/chNN/` | Generated figures: `*.svg` (used by the document), `*.drawio` (editable source) and `wave-*.json` (WaveJSON source of each waveform) |
| `theme/` | PDF theme (`uarch-theme.yml`), cover background (`cover.svg`) and HTML style |
| `fonts/` | Carlito and DejaVu fonts, with their licences |
| `tools/` | `uarch-pdf.rb` (Asciidoctor extension), `build.py` (multi-pass PDF build) and `build_html.py` (HTML build) |
| `build/` | Rendered PDF and HTML |

## Figures

Every figure is drawn once, in Python, and written in two forms from the same drawing calls:

* `figures/chNN/<name>.svg` - included in the document;
* `figures/chNN/<name>.drawio` - editable source; open it in draw.io (diagrams.net).

Run `make figures` after changing a `chNN.py` script. If a figure is edited in draw.io instead,
export it to SVG under the same name, and note that `make figures` would overwrite it.

## Building

Requirements: Ruby with Bundler, Python 3 with PyMuPDF (`requirements.txt`), and the gems in the
`Gemfile` (Asciidoctor 2 and Asciidoctor PDF 2.3).

```sh
bundle install
pip install -r requirements.txt
make pdf     # build/ChiselAIA-uArch-Specification.pdf
make html    # build/ChiselAIA-uArch-Specification.html
```

Commit the rebuilt `build/*.pdf` and `build/*.html` together with the source change.

## Licences

The fonts keep their own licences: Carlito (SIL Open Font License, `fonts/LICENSE-Carlito-OFL.txt`)
and DejaVu (`fonts/LICENSE-DejaVu.txt`).
