#!/bin/sh
# Builds the Ore compiler from a 226-byte hex seed. Needs only a shell and basic file tools (cat cp
# mv cmp cut mkdir chmod dirname sha256sum): no compiler, assembler, linker or library.
#
#   ./bootstrap.sh          build and check build/orec
#   ./bootstrap.sh --cross  also rebuild it through an unrelated route (Python + C compiler)
#                           and require the same bytes; a tampered toolchain on either side shows up
#   ./bootstrap.sh --hosts  also build the compiler for other machines: build/orec-arm64, build/orec-riscv64,
#                           build/orec.exe, build/orec-macos (Apple Silicon) and, for any system with Node or a WASI runtime, build/orec.wasm
set -e
cd "$(dirname "$0")"; b=build; mkdir -p $b
same() { cmp "$1" "$2" || { echo "bootstrap: $3" >&2; exit 1; }; echo "ok  $4"; }
sum256() { if command -v sha256sum > /dev/null 2>&1; then sha256sum; else shasum -a 256; fi; }
self() { { echo "target ${3:-x86_sse2 linux};"; echo "const HEAP_BYTES: i64 = 65536;"; cat lib/rt.ore lib/bare.ore lib/wasi.ore lib/windows.ore lib/darwin.ore compiler/*.ore; } | "$1" > "$2.tmp"; chmod +x "$2.tmp"; mv "$2.tmp" "$2"; }

cp boot/hex0.seed $b/hex0; chmod +x $b/hex0
$b/hex0 < boot/hex0.hex > $b/hex0.again
same $b/hex0 $b/hex0.again "the seed does not reproduce itself" "seed: hex0 rebuilds itself from its commented hex"

$b/hex0 < boot/stage1.hex > $b/stage1; chmod +x $b/stage1
$b/stage1 < boot/stage1.s > $b/stage1.again
same $b/stage1 $b/stage1.again "stage1 does not reproduce itself" "stage1: the assembler, from hex, assembles its own source"

$b/stage1 < boot/stage2.s > $b/stage2; chmod +x $b/stage2
cat compiler/*.ore | $b/stage2 > $b/orec0; chmod +x $b/orec0
echo "ok  stage2: the small compiler, from assembly, compiles the full compiler"

self $b/orec0 $b/orec1
self $b/orec1 $b/orec2
same $b/orec1 $b/orec2 "the compiler does not reproduce itself" "orec: the full compiler compiles itself to identical bytes"

if [ "$1" = --cross ]; then
  cat compiler/*.ore | python3 tools/ore0_to_c.py > $b/cross.c
  ${CC:-cc} -O1 -fwrapv -w -o $b/cross0 $b/cross.c
  self $b/cross0 $b/cross1
  same $b/orec2 $b/cross1 "the independent build differs" "cross-check: an unrelated build through C gives the same bytes"
fi
mv $b/orec2 $b/orec
if [ "$1" = --hosts ]; then
  self $b/orec $b/orec-arm64 "arm64 linux"; self $b/orec $b/orec-riscv64 "riscv64 linux"
  self $b/orec $b/orec.exe "x86_sse2 windows"; self $b/orec $b/orec.wasm "wasm wasi"
  self $b/orec $b/orec-macos "arm64 macos"
fi
echo "built build/orec  $(sum256 < $b/orec | cut -c1-64)"
