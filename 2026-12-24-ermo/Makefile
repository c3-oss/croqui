BINDGEN := $(shell sed -n '/^name = "wasm-bindgen"$$/{n;s/.*"\(.*\)"/\1/p;}' Cargo.lock)
TOOL := .build/tools/wasm-bindgen-$(BINDGEN)/bin/wasm-bindgen
WASM := target/wasm32-unknown-unknown/web/ermo.wasm
DRAWN := $(shell grep -lE "^(from|import) kit" maps/*.py)
# Cargo cannot use the job slots of make through another program.
HEAVY := MAKEFLAGS= tools/heavy
CRATES := rules econ world solo server paint ui sound client
CREDITS := $(sort $(wildcard design/credits/*.md)) $(sort $(wildcard art/fonts/OFL-*.txt))
# Whatever does not need another target runs beside it.
ifeq ($(MAKELEVEL),0)
MAKEFLAGS += -j4
endif

# With STILL=1 everything is built from the copy that `make still` took, and played on it.
STILL_COPY := $(CURDIR)/.build/still
ifdef STILL
export ERMO_CONTENT := $(STILL_COPY)/content
export MAPS := $(STILL_COPY)/maps
endif

.PHONY: run web site assets serve crates named native server maps check content test clippy play look webkit windows crowd clean still $(DRAWN)

run: web server
	target/release/ermo-server

server:
	$(HEAVY) cargo build --release -p ermo-server

native:
	$(HEAVY) cargo run --release -p ermo-client --bin ermo -- $(SERVER)

web: $(TOOL)
	$(HEAVY) cargo build -p ermo-client --lib --profile web --target wasm32-unknown-unknown
	mkdir -p .build/web
	$(TOOL) $(WASM) --target web --no-typescript --out-name ermo --out-dir .build/web
	cp web/* .build/web/
	cat /dev/null $(CREDITS) > .build/web/credits.txt

# The game as plain files in `.build/site`, for a host that runs no program of ours. ASSETS=https://... is another place for
# pictures, sounds and maps, and `make assets` writes what lies there to `.build/assets`.
site: web
	node tools/site.mjs site $(ASSETS)

assets:
	node tools/site.mjs assets $(ASSETS)

# As GitHub Pages would, on http://127.0.0.1:4242/2026-12-24-ermo/.
serve: site
	node check/host.mjs

# The list of code by others, from Cargo.lock.
crates:
	node tools/crates.mjs

# An interrupted make keeps it, and cargo puts it back when it is missing.
.PRECIOUS: $(TOOL)
$(TOOL):
	$(HEAVY) cargo install --force --root .build/tools/wasm-bindgen-$(BINDGEN) wasm-bindgen-cli --version $(BINDGEN) --locked

maps: $(DRAWN)
$(DRAWN):
	python3 $@ --no-look

# The last copy stays until a new one has passed. Each run has a folder of its own, so that two at once do no harm.
still:
	set -e; new=$(STILL_COPY).$$$$; trap 'rm -rf "$$new" "$$new.old"' EXIT; mkdir -p "$$new"; \
	cp -R content "$$new/content"; cp -R maps/out "$$new/maps"; \
	ERMO_CONTENT="$$new/content" MAPS="$$new/maps" $(HEAVY) cargo run --release -p ermo-rules --bin check; \
	if [ -d $(STILL_COPY) ]; then mv $(STILL_COPY) "$$new.old"; fi; mv "$$new" $(STILL_COPY)

# The machine is quiet before anything plays, so that time counts for what it is.
check: content named test clippy windows
	$(MAKE) play

content:
	$(HEAVY) cargo run -p ermo-rules --bin check

named:
	node tools/crates.mjs --check

test:
	$(HEAVY) cargo test $(addprefix -p ermo-,$(CRATES))

clippy:
	$(HEAVY) cargo clippy $(addprefix -p ermo-,$(CRATES)) --all-targets -- -D warnings

# Plays without a window: in Chrome with WebGPU and with WebGL 2, on a server and as plain files, and in the engine of Safari.
play: site server .build/webkit
	$(HEAVY) node check/play.mjs .build/look
	$(HEAVY) node check/play.mjs .build/look/webgl --webgl
	$(HEAVY) node check/site.mjs .build/look/site
	$(HEAVY) node check/webkit.mjs .build/look

# One of each class, in pictures.
look: web server
	$(HEAVY) node check/look.mjs .build/look

webkit: site server .build/webkit
	$(HEAVY) node check/webkit.mjs .build/look

.build/webkit: check/webkit.swift
	mkdir -p .build
	if [ "$$(uname)" = Darwin ]; then swiftc -O $< -o $@; else touch $@; fi

windows:
	rustup target add x86_64-pc-windows-msvc
	$(HEAVY) cargo check -p ermo-client --target x86_64-pc-windows-msvc

# People who are not there, for a server that runs already.
crowd:
	$(HEAVY) cargo run --release -p ermo-server --bin crowd

clean:
	rm -rf target .build/web .build/site .build/assets .build/look .build/webkit .build/still .build/tools/wasm-bindgen-*
