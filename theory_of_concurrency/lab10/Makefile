PYTHON ?= python3 -I
LATEX  ?= tectonic
GEN     = raport/gen
CASES   = zad1 zad1_I zad2 zad2_I niezalezne

.PHONY: all test run report zip clean

all: test run report zip

test:
	mkdir -p $(GEN)
	$(PYTHON) -m unittest discover -s tests -v 2>&1 | tee $(GEN)/tests.txt

# wyniki programu dla czterech zestawów danych + grafy DOT i TikZ
run:
	mkdir -p $(GEN)
	for c in $(CASES); do \
	  $(PYTHON) src/traces.py data/$$c.txt --dot $(GEN)/$$c.dot --tikz $(GEN)/$$c.tex > $(GEN)/$$c.txt || exit 1; \
	done
	$(PYTHON) src/traces.py data/zad1.txt --stacks > $(GEN)/zad1_stosy.txt
	$(PYTHON) src/traces.py data/zad2.txt --stacks > $(GEN)/zad2_stosy.txt
	$(PYTHON) scripts/extract_listings.py
	diff $(GEN)/zad1.dot $(GEN)/zad1_I.dot && diff $(GEN)/zad2.dot $(GEN)/zad2_I.dot

report: run
	cd raport && $(LATEX) sprawozdanie.tex && mv sprawozdanie.pdf Iwaniuk_TW_lab10.pdf

zip:
	rm -f raport.zip && zip -qr raport.zip Makefile .gitignore src tests data scripts raport/sprawozdanie.tex raport/Iwaniuk_TW_lab10.pdf raport/img raport/gen -x '*.DS_Store' '*__pycache__*'

clean:
	rm -rf $(GEN) raport/sprawozdanie.pdf
