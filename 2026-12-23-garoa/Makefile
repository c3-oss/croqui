SHELL = /bin/bash
MAKEFLAGS += -j3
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
CLIP = $(if $(FROM),--from $(FROM)) $(if $(TO),--to $(TO)) $(if $(CLEAN),--clean) $(if $(CITY),--city $(CITY)) $(if $(STYLE),--style $(STYLE)) $(if $(filter 0,$(TUBE)),--no-tube) $(if $(MUTE),--mute)

# The web edition is compiled in a container. WEBC=web/build.sh takes the compiler of this machine.
WEB_SWIFT = 6.4.4
WEB_SUM = 01e9c7af493f398d545050d5279901fff0fd9f3d0bd2fb345fd5ea862063a734
WEB_NAME = swift-$(WEB_SWIFT)-RELEASE_wasm
WEB_SDK = .build/sdk/$(WEB_NAME).artifactbundle/$(WEB_NAME)/wasm32-unknown-wasip1
WEB_URL = https://download.swift.org/swift-$(WEB_SWIFT)-release/wasm-sdk/swift-$(WEB_SWIFT)-RELEASE/$(WEB_NAME).artifactbundle.tar.gz
WEBC ?= docker run --rm -u $(shell id -u):$(shell id -g) -e HOME=/tmp -v "$(CURDIR)":/src -w /src swift:$(WEB_SWIFT)-noble web/build.sh
SITE = .build/site

# The checks run side by side.
CHECKS = cities pictures live controls sound movie

# The iPhone edition is signed by the team of this Mac's development certificate and goes to the iPhone on its cable.
TEAM ?= $(shell security find-certificate -c "Apple Development" -p 2>/dev/null | openssl x509 -noout -subject -nameopt multiline 2>/dev/null | awk '/organizationalUnitName/ {print $$3}')
PHONE ?= $(shell xcrun xcdevice list 2>/dev/null | python3 -c 'import json, sys; print(next((d["identifier"] for d in json.load(sys.stdin) if d["platform"].endswith("iphoneos") and d["available"]), ""))')
IOS = .build/ios
XCODE = xcodebuild -quiet -project ios/garoa.xcodeproj -scheme garoa -derivedDataPath $(IOS)/build

.PHONY: app run check $(addprefix check-,$(CHECKS)) movie teaser cues site serve check-web ios-files phone
app: $(CONTENTS)/_CodeSignature/CodeResources

.build/garoa: $(SWIFT)
	mkdir -p .build
	$(SWIFTC) $(SWIFT) -o $@

.build/checks: $(filter-out Source/main.swift,$(SWIFT)) ios/Source/Fingers.swift $(wildcard Tests/*.swift)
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

check: $(addprefix check-,$(CHECKS))

$(addprefix check-,$(CHECKS)): check-%: app .build/checks
	.build/checks $(RES) $*

movie: app
	$(BIN) --movie $(OUT) --size $(SIZE) --fps $(FPS) $(CLIP)

teaser: OUT = garoa-teaser.mp4
teaser: app
	$(BIN) --teaser $(OUT) --size $(SIZE) --fps $(FPS) $(CLIP)

cues: app
	$(BIN) --cues $(if $(CITY),--city $(CITY))

$(WEB_SDK):
	mkdir -p .build/sdk
	curl -fL --retry 3 -o .build/sdk/sdk.tar.gz $(WEB_URL)
	echo "$(WEB_SUM)  .build/sdk/sdk.tar.gz" | shasum -a 256 -c -
	tar -xzf .build/sdk/sdk.tar.gz -C .build/sdk

.build/web/garoa.wasm: $(SWIFT) $(wildcard web/Source/* web/Shims/* web/Bridge/*) web/build.sh | $(WEB_SDK)
	mkdir -p $(@D)
	$(WEBC) $(WEB_SDK) $(@D)

# What GitHub Pages serves. The folder of the code is named after its contents, so a new edition never meets old files in a cache.
site: .build/web/garoa.wasm
	mark=$$(cat web/page/* $< | shasum -a 256 | cut -c1-10) && \
	mkdir -p $(SITE)/$$mark && \
	cp web/page/*.js web/page/*.css web/page/*.glsl $< $(SITE)/$$mark/ && \
	sed -e "s|page/|$$mark/|g" -e "s|id=\"garoa\"|& data-weight=\"$$(wc -c < $< | tr -d ' ')\"|" web/page/index.html > $(SITE)/index.html
	cp web/page/icon.png art/cover.jpg $(SITE)/

serve: site
	python3 -m http.server -b 127.0.0.1 -d $(SITE) 8023

# São Paulo in every style, and the other cities where each one starts.
WEB_STYLES = maquete garoa masmorra parque metropole neon ermo hotel espectro portatil nanquim
WEB_CITIES = jundiai rio brasilia salvador
WEB_STILLS = $(patsubst %,.build/web/stills/%.png,$(WEB_STYLES) $(WEB_CITIES))
VIEW = $(if $(filter $*,$(WEB_CITIES)),--city $* --style 1,--style $(if $(filter maquete,$*),0,$*))

.build/web/stills/%.png: .build/garoa Source/Garoa.metal
	mkdir -p $(@D)
	$< --resources Source --still $@ --size 1280x720 $(VIEW) --clean

# Plays the site in a Chrome without a window and compares it with the app.
check-web: site $(WEB_STILLS)
	node web/Tests/main.mjs $(SITE) .build/web/stills

# What the Xcode project takes from the build: the loops and the icon.
ios-files: .build/sound/done .build/icon.png
	mkdir -p $(IOS)/Sound
	cp .build/sound/*.m4a $(IOS)/Sound/
	cp -R ios/Assets.xcassets $(IOS)/
	cp .build/icon.png $(IOS)/Assets.xcassets/AppIcon.appiconset/icon.png

phone: ios-files
	@test -n "$(PHONE)" || { echo "Connect an unlocked iPhone with Developer Mode on."; exit 1; }
	@$(XCODE) -destination "id=$(PHONE)" -allowProvisioningUpdates -allowProvisioningDeviceRegistration DEVELOPMENT_TEAM=$(TEAM) build
	@xcrun devicectl device install app --device $(PHONE) $(IOS)/build/Build/Products/Release-iphoneos/garoa.app
