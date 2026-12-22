# ChiselAIA micro-architecture specification
#   make figures   draw the figures (figures/src/*.py -> figures/chNN/*.svg and *.drawio)
#   make pdf       build build/ChiselAIA-uArch-Specification.pdf
#   make html      build build/ChiselAIA-uArch-Specification.html
PY ?= python3

.PHONY: all figures pdf html clean
all: pdf

figures:
	cd figures/src && $(PY) make_figures.py

pdf: figures
	$(PY) tools/build.py

html: pdf
	$(PY) tools/build_html.py

clean:
	rm -rf build
