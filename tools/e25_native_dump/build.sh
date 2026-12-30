#!/bin/sh
set -eu
out="${1:?output directory}"
libs="${2:?root lib directory}"
case "$out" in /*) ;; *) out="$PWD/$out" ;; esac
case "$libs" in /*) ;; *) libs="$PWD/$libs" ;; esac
cd "$(dirname "$0")"
mkdir -p "$out"
clang="${ARM_CLANG:-/opt/homebrew/opt/llvm/bin/clang}"
ld="${ARM_LD:-/opt/homebrew/opt/lld/bin/ld.lld}"
"$clang" --target=arm-linux-gnueabi -march=armv7-a -mthumb -mfloat-abi=soft -ffreestanding -fno-builtin -fno-stack-protector -fno-unwind-tables -fno-asynchronous-unwind-tables -fno-pic -fno-pie -Oz -Wall -Wextra -Werror -c probe.c -o "$out/probe.o"
"$clang" --target=arm-linux-gnueabi -march=armv7-a -marm -c ../e10_menu_runtime/start.S -o "$out/start.o"
"$ld" -m armelf_linux_eabi --hash-style=sysv -z noexecstack -z now -z max-page-size=32768 --dynamic-linker /lib/ld-linux.so.3 -e _start --no-undefined --allow-shlib-undefined -o "$out/e25_native_dump.elf" "$out/start.o" "$out/probe.o" "$libs/libc-2.11.2.so"
