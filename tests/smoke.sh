#!/usr/bin/env bash
# Test the read-only Nix tool or a conventional build in a disposable prefix.
set -euo pipefail
if [ "$#" != 2 ]; then
    echo 'Usage: tests/smoke.sh TOOL_DIRECTORY PROBE_DIRECTORY' >&2
    exit 2
fi
tool=$(realpath "$1")
probes=$(realpath "$2")
if [[ -d "$tool/share/steam/compatibilitytools.d/CFB27-GE-11-16-PackageAPI" ]]; then
    tool=$(realpath "$tool/share/steam/compatibilitytools.d/CFB27-GE-11-16-PackageAPI")
fi
temp=$(mktemp -d "$HOME/.cfb27-test.XXXXXXXX")
trap 'rm -rf -- "$temp"' EXIT
mkdir -p "$temp/.local/share/cfb27-proton" "$temp/game"
if [[ ! -f "$tool/vc_redist.x64.exe" ]]; then
    cp "$HOME/.local/share/cfb27-proton/vc_redist.x64.exe" "$temp/.local/share/cfb27-proton/"
fi
export SteamAppId=4032350 SteamGameId=4032350
export STEAM_COMPAT_CLIENT_INSTALL_PATH="${STEAM_COMPAT_CLIENT_INSTALL_PATH:-$HOME/.local/share/Steam}"
export STEAM_COMPAT_INSTALL_PATH="$temp/game"
export STEAM_COMPAT_DATA_PATH="$temp/steamapps/compatdata/4032350"
runner=()
if command -v steam-run >/dev/null; then runner=(steam-run); fi
for probe in probe mutex-test; do
    "${runner[@]}" env HOME="$temp" "$tool/proton" run "$probes/$probe.exe"
    echo "$probe passed"
done
test ! -d "$temp/.local/share/cfb27-proton/compatdata/pfx"
cmp "$tool/files/lib/wine/x86_64-windows/kernel32.dll" \
    "$STEAM_COMPAT_DATA_PATH/pfx/drive_c/windows/system32/kernel32.dll"
