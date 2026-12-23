SHELL = /bin/bash
MAKEFLAGS += -j2
APP = garoa.app
CONTENTS = $(APP)/Contents
BIN = $(CONTENTS)/MacOS/garoa
RES = $(CONTENTS)/Resources
SWIFT = $(wildcard Source/*.swift)
SCORE = $(addprefix Source/,Synth.swift Voices.swift Song.swift Songs.swift Airs.swift Score.swift Support.swift) Score/main.swift
SWIFTC = swiftc -O -j4 -target arm64-apple-macos14.0

SIZE ?= 3840x2160
FPS ?= 60
OUT ?= garoa.mp4
CLIP = $(if $(FROM),--from $(FROM)) $(if $(TO),--to $(TO)) $(if $(CLEAN),--clean) $(if $(STYLE),--style $(STYLE)) $(if $(filter 0,$(TUBE)),--no-tube) $(if $(MUTE),--mute)

.PHONY: app run check movie teaser cues
app: $(CONTENTS)/_CodeSignature/CodeResources

.build/garoa: $(SWIFT)
	mkdir -p .build
	$(SWIFTC) $(SWIFT) -o $@

.build/checks: $(filter-out Source/main.swift,$(SWIFT)) Tests/main.swift
	mkdir -p .build
	$(SWIFTC) $^ -o $@

.build/score: $(SCORE)
	mkdir -p .build
	$(SWIFTC) $^ -o $@

.build/sound/done: .build/score
	$< $(@D)
	touch $@

.build/icon.png: .build/garoa Source/Garoa.metal
	$< --resources Source --still $@ --size 1024x1024 --view 1,-12,31 --hour 17.6 --clean --no-tube

$(RES)/Garoa.icns: .build/icon.png
	mkdir -p $(RES) .build/Garoa.iconset
	for px in 16 32 128 256 512; do \
	    sips -z $$px $$px $< --out .build/Garoa.iconset/icon_$${px}x$${px}.png >/dev/null; \
	    sips -z $$((px*2)) $$((px*2)) $< --out .build/Garoa.iconset/icon_$${px}x$${px}@2x.png >/dev/null; \
	done
	iconutil -c icns .build/Garoa.iconset -o $@

# A fresh file keeps an open copy of the app running.
$(BIN): .build/garoa
	mkdir -p $(@D)
	rm -f $@
	cp $< $@

$(CONTENTS)/Info.plist: Source/Info.plist
	mkdir -p $(@D)
	cp $< $@

$(RES)/Garoa.metal: Source/Garoa.metal
	mkdir -p $(@D)
	cp $< $@

$(RES)/Sound/rain.m4a: .build/sound/done
	mkdir -p $(@D)
	cp .build/sound/*.m4a $(@D)

$(CONTENTS)/_CodeSignature/CodeResources: $(BIN) $(CONTENTS)/Info.plist $(RES)/Garoa.metal $(RES)/Garoa.icns $(RES)/Sound/rain.m4a
	codesign --force --sign - $(APP)
	codesign --verify --strict $(APP)

run: app
	open $(APP)

check: app .build/checks
	.build/checks $(RES)

movie: app
	$(BIN) --movie $(OUT) --size $(SIZE) --fps $(FPS) $(CLIP)

teaser: OUT = garoa-teaser.mp4
teaser: app
	$(BIN) --teaser $(OUT) --size $(SIZE) --fps $(FPS) $(CLIP)

cues: app
	$(BIN) --cues
