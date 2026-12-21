# Laboratorium 9 TW: przetwarzanie asynchroniczne w Node.js.
NODE_BIN ?= $(HOME)/.nvm/versions/node/v24.21.0/bin
export PATH := $(NODE_BIN):$(PATH)
PYTHON ?= uv run python  # matplotlib i numpy pochodzą z projektu uv w repozytorium
M ?= 3
TREE = data/tree/PAM08
DATA_URL = http://home.agh.edu.pl/~funika/tw/lab-js/pam08.zip

.PHONY: all install data demo loops count verify bench plot report clean

all: install data demo loops count verify bench plot report

install: node_modules
node_modules: package.json
	npm install
	touch node_modules

data: data/tree/PAM08
data/tree/PAM08: data/pam08.zip
	mkdir -p data/tree && unzip -q -o data/pam08.zip -d data/tree
data/pam08.zip:
	mkdir -p data && curl -fsSL -o $@ $(DATA_URL)

demo:
	sh scripts/demo.sh

loops:
	mkdir -p logs
	node src/loop_promise.js $(M) | tee logs/loop_promise.txt
	node src/loop_waterfall.js $(M) | tee logs/loop_waterfall.txt

count: data
	mkdir -p logs
	node src/count_lines.js $(TREE) --mode seq   > logs/count_seq.txt
	node src/count_lines.js $(TREE) --mode par   > logs/count_par.txt
	tail -n 1 logs/count_seq.txt logs/count_par.txt

verify: count
	$(PYTHON) scripts/verify.py $(TREE) logs/count_seq.txt logs/count_par.txt | tee logs/verify.txt
	cd data/tree && find PAM08 -type f -print0 | xargs -0 wc -l | awk '$$2=="total"{s+=$$1} END{print s}' | tee ../../logs/wc_total.txt
	cd data/tree && find PAM08 -type f -print0 | xargs -0 cat | wc -c | tee ../../logs/bytes.txt
	cd data/tree && find PAM08 -type f -print0 | xargs -0 stat -f %z | sort -n | sed -n '1p;$$p' | tee ../../logs/size_minmax.txt
	cd data/tree && find PAM08 -mindepth 1 -type d | wc -l | tee ../../logs/dirs.txt
	grep -c ' 0$$' logs/count_seq.txt | tee logs/zero_files.txt || true

bench: data
	mkdir -p csv
	node src/bench.js $(TREE) csv/times.csv | tee bench.log

plot:
	$(PYTHON) scripts/plot.py | tee logs/plot.txt

report: plot
	$(PYTHON) scripts/report/gen.py
	mkdir -p raport/img
	cp plots/*.png raport/img/
	cd raport && tectonic sprawozdanie.tex && mv sprawozdanie.pdf Iwaniuk_TW_lab9.pdf
	cd raport && rm -f ../raport.zip && zip -qr ../raport.zip sprawozdanie.tex Iwaniuk_TW_lab9.pdf img -x '*.DS_Store'

clean:
	rm -rf logs plots bench.log
