#!/bin/sh
set -eu
cd "$(dirname "$0")"
out="${1:?output directory}"
libs="${2:?root lib directory}"
mkdir -p "$out"
clang="${ARM_CLANG:-/opt/homebrew/opt/llvm/bin/clang}"
ld="${ARM_LD:-/opt/homebrew/opt/lld/bin/ld.lld}"
"$clang" --target=arm-linux-gnueabi -march=armv7-a -mfloat-abi=soft -mthumb -ffreestanding -fno-builtin -fno-stack-protector -fno-unwind-tables -fno-asynchronous-unwind-tables -fno-pic -fno-pie -Os -Wall -Wextra -Werror -c callback.c -o "$out/callback.o"
"$clang" --target=arm-linux-gnueabi -march=armv7-a -marm -c callback.S -o "$out/blob.o"
"$clang" --target=arm-linux-gnueabi -march=armv7-a -marm -c ../e10_menu_runtime/start.S -o "$out/start.o"
"$ld" -m armelf_linux_eabi --hash-style=sysv -z noexecstack -z now -z max-page-size=32768 --dynamic-linker /lib/ld-linux.so.3 -e _start --no-undefined --allow-shlib-undefined -o "$out/e13_callback.elf" "$out/start.o" "$out/callback.o" "$out/blob.o" "$libs/libc-2.11.2.so"
