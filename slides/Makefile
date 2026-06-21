# Compiles slides.md to PDF using pandoc + Beamer.
# Usage:  make            -> builds slides.pdf
#         make clean      -> removes generated files
#         make watch      -> rebuilds on change (requires entr)
#
# Uses pdflatex (default). If you have xelatex installed, run:
#   make PDF_ENGINE=xelatex

PANDOC ?= pandoc
PDF_ENGINE ?= pdflatex
THEME ?= Madrid
SRC := slides.md
OUT := slides.pdf

.PHONY: all clean watch

all: $(OUT)

$(OUT): $(SRC)
	$(PANDOC) $(SRC) -t beamer \
		--pdf-engine=$(PDF_ENGINE) \
		--highlight-style=tango \
		-V theme=$(THEME) \
		-V lang=pt-BR \
		-o $(OUT)

clean:
	rm -f $(OUT) *.aux *.log *.nav *.out *.snm *.toc *.vrb

watch:
	@command -v entr >/dev/null || { echo "install entr (apt install entr)"; exit 1; }
	ls $(SRC) | entr -c make
