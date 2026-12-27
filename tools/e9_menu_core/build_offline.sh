#!/bin/sh
# Builds an offline model, NOT a deployable camera payload.
set -eu
cd "$(dirname "$0")"
out="${1:?absolute output directory required}"
mkdir -p "$out"
cc -std=c99 -Wall -Wextra -Werror menu_core.c test_core.c -o "$out/test_core"
"$out/test_core"
clang="${ARM_CLANG:-/opt/homebrew/opt/llvm/bin/clang}"
ld="${ARM_LD:-/opt/homebrew/opt/lld/bin/ld.lld}"
"$clang" --target=arm-linux-gnueabi -march=armv7-a -mthumb -mfloat-abi=soft -fPIC -ffreestanding -fno-builtin -fno-stack-protector -fno-unwind-tables -fno-asynchronous-unwind-tables -Os -Wall -Wextra -Werror -c menu_core.c -o "$out/menu_core.o"
"$ld" -shared --hash-style=sysv -z noexecstack --no-undefined -o "$out/menu_core.offline.so" "$out/menu_core.o"
