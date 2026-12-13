SHELL = /bin/bash
APP = perihelion.app
CONTENTS = $(APP)/Contents
BIN = $(CONTENTS)/MacOS/perihelion
RES = $(CONTENTS)/Resources
SWIFT = $(wildcard Source/*.swift)

.PHONY: app run movie check
app: $(CONTENTS)/_CodeSignature/CodeResources

.build/breu: Source/Breu.cpp Source/Sound.hpp
	mkdir -p .build
	clang++ -std=c++17 -O3 -ffast-math $< -o $@

.build/Breu.bundle: .build/breu
	mkdir -p $(RES)
	set -o pipefail && $< .build/Breu.grid | ffmpeg -v error -y -f f32le -ar 48000 -ac 2 -i - -c:a pcm_s24le .build/Breu.wav
	touch $@

$(RES)/Breu.wav $(RES)/Breu.grid: .build/Breu.bundle
	mkdir -p $(RES)
	cp .build/$(@F) $@

$(BIN): .build/perihelion
	mkdir -p $(CONTENTS)/MacOS
	cp $< $@

.build/perihelion: $(SWIFT)
	mkdir -p .build
	swiftc -O -target arm64-apple-macos14.0 $(SWIFT) -o $@

$(CONTENTS)/Info.plist: Source/Info.plist
	mkdir -p $(CONTENTS)
	cp $< $@

$(RES)/%.metal: Source/%.metal
	mkdir -p $(RES)
	cp $< $@

$(RES)/Breu.icns: .build/perihelion $(RES)/Solar.metal $(RES)/Breu.metal $(RES)/Breu.wav $(RES)/Breu.grid $(CONTENTS)/Info.plist | $(BIN)
	mkdir -p .build/Breu.iconset
	set -o pipefail && $(BIN) --still 1024 1024 6 | ffmpeg -v error -y -f rawvideo -s 1024x1024 -pix_fmt bgra -i - -frames:v 1 .build/icon.png
	for px in 16 32 128 256 512; do \
	    for scale in 1 2; do \
	        size=$$((px*scale)); suffix=""; if [[ $$scale = 2 ]]; then suffix="@2x"; fi; \
	        sips -z $$size $$size .build/icon.png --out ".build/Breu.iconset/icon_$${px}x$${px}$$suffix.png" >/dev/null; \
	    done; \
	done
	iconutil -c icns .build/Breu.iconset -o $@

$(CONTENTS)/_CodeSignature/CodeResources: $(RES)/Breu.icns
	codesign --force --sign - $(APP)
	codesign --verify --strict $(APP)

run: app
	open $(APP)

.build/visual-check: Source/Renderer.swift Source/Soundtrack.swift Tests/main.swift
	mkdir -p .build
	swiftc -O -target arm64-apple-macos14.0 $^ -o $@

check: app .build/visual-check
	.build/visual-check $(RES)
	$(BIN) --check

movie: app
	./Source/movie.sh
