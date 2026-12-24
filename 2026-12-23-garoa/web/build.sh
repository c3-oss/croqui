#!/bin/bash
# Compiles the city for the browser: build.sh <Swift SDK for WebAssembly> <folder>
set -euo pipefail
sdk=$1 out=$2
static=$sdk/swift.xctoolchain/usr/lib/swift_static
flags=(-target wasm32-unknown-wasip1 -sdk "$sdk/WASI.sdk" -resource-dir "$static" -static-stdlib -O -wmo -num-threads 8 -parse-as-library -Xcc -msimd128 -I web/Bridge -I "$out")

objects=()
for module in Foundation simd CoreGraphics Metal; do
    swiftc "${flags[@]}" -module-name $module -emit-module -emit-module-path "$out/$module.swiftmodule" -c web/Shims/$module.swift -o "$out/$module.o"
    objects+=("$out/$module.o")
done

# Windows, movies and the sound of the apps stay out.
sources=()
for file in Source/*.swift; do
    case $(basename "$file" .swift) in
        Plate | Stage | Desk | Panes | Sound | Movie | Projector | Soundtrack | Teaser | Library | main) ;;
        *) sources+=("$file") ;;
    esac
done

swiftc "${flags[@]}" -module-name garoa "${sources[@]}" web/Source/*.swift "${objects[@]}" \
    -Xclang-linker -mexec-model=reactor -Xclang-linker -resource-dir -Xclang-linker "$static/clang" -Xlinker --strip-all -o "$out/garoa.wasm"
