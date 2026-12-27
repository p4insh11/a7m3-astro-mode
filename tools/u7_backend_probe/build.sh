#!/bin/sh
set -eu
src=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
out=${1:?output-directory}
mkdir -p "$out"
cc=${CC:-/opt/homebrew/opt/llvm/bin/clang}
lld=${LD:-/opt/homebrew/opt/lld/bin/ld.lld}
"$cc" --target=arm-linux-gnueabi -march=armv7-a -marm -mfloat-abi=soft -mfpu=none -mno-unaligned-access -fno-vectorize -fno-slp-vectorize -Os -ffreestanding -fno-builtin -fno-stack-protector -fno-unwind-tables -fno-asynchronous-unwind-tables -fno-pic -Wall -Wextra -Werror -c "$src/probe.c" -o "$out/probe.o"
"$cc" --target=arm-linux-gnueabi -march=armv7-a -marm -c "$src/start.S" -o "$out/start.o"
"$lld" -static -e _start "$out/start.o" "$out/probe.o" -o "$out/a7m3_u7b_scalar.elf"
shasum -a 256 "$out/a7m3_u7b_scalar.elf"
