#!/usr/bin/env bash
set -euo pipefail
tests=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$1"
cd "$1"
llvm-dlltool -m i386:x86-64 -d "$tests/probe.def" -l kernel32.lib
for name in probe mutex-test; do
    clang --target=x86_64-windows-msvc -fno-stack-protector -Os -c "$tests/$name.c" -o "$name.obj"
    lld-link -entry:start -subsystem:console -nodefaultlib "$name.obj" kernel32.lib "-out:$name.exe"
done
