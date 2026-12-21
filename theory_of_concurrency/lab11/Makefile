PYTHON ?= python3
PDF = raport/Iwaniuk_TW_lab11.pdf

.PHONY: all analyze report zip pages clean

all: analyze report zip pages

# analizator: liczy własności i generuje raport/gen/*.tex
analyze:
	$(PYTHON) src/analyze.py | tee analysis.log

report: analyze
	cd raport && tectonic sprawozdanie.tex && mv sprawozdanie.pdf Iwaniuk_TW_lab11.pdf

zip: report
	rm -f raport.zip
	cd raport && zip -qr ../raport.zip sprawozdanie.tex Iwaniuk_TW_lab11.pdf img gen -x '*.DS_Store'
	zip -qr raport.zip src Makefile -x '*.DS_Store' -x '*__pycache__*'

# liczba stron musi mieścić się w przedziale 12-15
pages: report
	@uv run --no-project --with pymupdf python -I -c "import pymupdf,sys;n=len(pymupdf.open(sys.argv[1]));print('stron:',n);sys.exit(0 if 12<=n<=15 else 1)" $(PDF)

clean:
	rm -rf src/__pycache__ analysis.log
