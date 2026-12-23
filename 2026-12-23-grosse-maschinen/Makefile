CXX ?= c++
CXXFLAGS ?= -O3 -Wall -Wextra -Wpedantic
PYTHON ?= python3
SCORES := $(patsubst %.cpp,build/%.o,$(wildcard tracks/*.cpp))

PLAYER := build/player/index.html
PAGES := $(shell find player/src player/public player/index.html player/vite.config.js -type f) apartments/score.js apartments/clock.js

# Emscripten, from this machine or from its container.
EMXX ?= $(or $(shell command -v em++),docker run --rm -u $(shell id -u):$(shell id -g) -v "$(CURDIR)":/src -w /src emscripten/emsdk:7.0.5 em++)

.PHONY: ep mix play apartments film cover site preview check wav clean
ep preview wav: build/maschinen
	$(PYTHON) package.py $@

mix check: build/maschinen build/mix
	$(PYTHON) package.py $@

play: $(PLAYER)
	$(PYTHON) serve.py

apartments:
	$(PYTHON) serve.py apartments

# FILM takes the options of player/film.mjs, such as FILM="--from 60 --to 80".
film: $(PLAYER) build/mix.wav
	cd player && node film.mjs $(FILM)

cover: $(PLAYER) build/mix.wav
	cd player && node film.mjs --cover

# What GitHub Pages serves: both players beside the sound and the scores. This
# viewer brings the synthesizer along and makes the music in the browser.
site: build/foundry/foundry.js player/node_modules/.package-lock.json build/mix.wav
	rm -rf build/site
	mkdir -p build/site/audio
	cd player && npx vite build --mode site
	cp -R apartments build/site/viewer-old
	cp -R score build/site/score
	cp audio/0*.mp3 audio/*Nonstop*.mp3 build/site/audio/

$(PLAYER): player/node_modules/.package-lock.json $(PAGES)
	cd player && npm run build

player/node_modules/.package-lock.json: player/package-lock.json
	cd player && npm ci --no-audit --no-fund
	@touch $@

build/foundry/foundry.js: foundry/foundry.cpp dsp.h kit.h desk.h album.h set.h spectrum.h $(wildcard tracks/*.cpp)
	@mkdir -p $(@D)
	$(EMXX) -std=c++20 -O3 -Wall -Wextra $(filter %.cpp,$^) -o $@ -sMODULARIZE -sEXPORT_ES6 -sENVIRONMENT=worker \
	  -sALLOW_MEMORY_GROWTH -sMAXIMUM_MEMORY=4GB -sINITIAL_MEMORY=64MB -sSTACK_SIZE=1MB -sFILESYSTEM=0 -sEXPORTED_RUNTIME_METHODS=HEAPF32,HEAPU8

build/mix.wav:
	$(MAKE) ep mix

build/maschinen build/mix: build/%: build/%.o $(SCORES)
	$(CXX) $^ -o $@

build/%.o: %.cpp dsp.h kit.h desk.h album.h set.h spectrum.h
	@mkdir -p $(@D)
	$(CXX) $(CXXFLAGS) -std=c++20 -c $< -o $@

clean:
	rm -rf build
