#!/usr/bin/env bash
# Run from an empty working directory with a verified Wine tarball and GE tree.
set -euo pipefail
export LC_ALL=C
root=$(cd "$(dirname "$0")/.." && pwd)
wine_archive=$1
ge=$2
out=$3
target=files/lib/wine/x86_64-windows/kernel32.dll
test ! -e "$out"
mkdir wine build
tar -xzf "$wine_archive" --strip-components=1 -C wine
(
    cd wine
    patch -p1 --fuzz=0 < "$root/patches/package-api.patch"
    python3 dlls/winevulkan/make_vulkan -x vk.xml -X video.xml
    perl tools/make_requests
    perl tools/make_specfiles
    autoreconf -f
)
(
    cd build
    bash ../wine/configure --enable-win64 --without-x --without-wayland --disable-tests \
        --disable-win16 --without-freetype --without-vulkan --without-alsa --without-pulse \
        --without-gstreamer
    make -j"${NIX_BUILD_CORES:-${JOBS:-4}}" dlls/kernel32/x86_64-windows/kernel32.dll
)
dll=build/dlls/kernel32/x86_64-windows/kernel32.dll
exports() { llvm-readobj --coff-exports "$1" | awk '/Name:/{print $2}' | sort; }
exports "$ge/$target" > upstream.exports
exports "$dll" > patched.exports
grep -Fx FindPackagesByPackageFamily patched.exports
grep -Fvx FindPackagesByPackageFamily patched.exports > retained.exports
diff -u upstream.exports retained.exports
mkdir -p "$out"
cp -a --reflink=auto "$ge/." "$out/"
chmod u+w "$out" "$(dirname "$out/$target")"
install -m755 "$dll" "$out/$target"
install -m644 "$root/compatibilitytool.vdf" "$out/compatibilitytool.vdf"
mv "$out/proton" "$out/proton-ge"
install -m755 "$root/scripts/proton" "$out/proton"
install -m644 "$root/sources.json" "$out/sources.json"
cmp "$out/$target" "$out/files/share/default_pfx/drive_c/windows/system32/kernel32.dll"
