#!/usr/bin/env python3
"""Build on conventional Linux or install an already assembled Steam tool."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parent.parent
SOURCES = json.loads((ROOT / "sources.json").read_text())
TOOL = "CFB27-GE-11-16-PackageAPI"


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest()


def download(url, checksum, path):
    if path.is_file() and digest(path) == checksum:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as temp:
        partial = Path(temp) / "download"
        subprocess.run(["curl", "--fail", "--location", "--show-error", "--retry", "3",
                        "--proto", "=https", "--proto-redir", "=https",
                        "--output", str(partial), url], check=True)
        if digest(partial) != checksum:
            raise SystemExit(f"SHA-256 mismatch for {url}. Refusing to install.")
        partial.replace(path)


def build():
    tag = SOURCES["ge"]["tag"]
    commit = SOURCES["wine"]["commit"]
    cache = Path(os.getenv("XDG_CACHE_HOME") or Path.home() / ".cache") / "cfb27-proton"
    cache.mkdir(parents=True, exist_ok=True)
    wine = cache / f"wine-{commit}.tar.gz"
    ge = cache / f"{tag}-x86_64.tar.gz"
    download(f"https://codeload.github.com/ValveSoftware/wine/tar.gz/{commit}",
             SOURCES["wine"]["sha256"], wine)
    download(f"https://github.com/GloriousEggroll/proton-ge-custom/releases/download/{tag}/{ge.name}",
             SOURCES["ge"]["archiveSha256"], ge)
    dest = ROOT / "dist" / TOOL
    dest.parent.mkdir(exist_ok=True)
    if os.path.lexists(dest):
        raise SystemExit(f"Move the existing build before rebuilding: {dest}")
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        work = Path(tmp)
        (work / "ge").mkdir()
        subprocess.run(["tar", "-xzf", str(ge), "--strip-components=1",
                        "-C", str(work / "ge")], check=True)
        subprocess.run(["bash", str(ROOT / "scripts/build.sh"), str(wine),
                        str(work / "ge"), str(work / "output")], cwd=work, check=True)
        (work / "output").rename(dest)
    print(f"Built {dest}")


def install(args):
    src = args.build.resolve(strict=True)
    if not (src / "proton-ge").is_file() or json.loads((src / "sources.json").read_text()) != SOURCES:
        raise SystemExit("Expected a matching CFB 27 tool build.")
    steam = args.steam_root.resolve()
    if not (steam / "steamapps").is_dir():
        raise SystemExit("Steam library not found. Set --steam-root to the client directory containing steamapps.")
    dest = steam / "compatibilitytools.d" / TOOL
    if os.path.lexists(dest):
        raise SystemExit(f"Already installed. Move this tool outside compatibilitytools.d first: {dest}")
    vc = SOURCES["vc"]
    data = Path.home() / ".local/share/cfb27-proton"
    data.mkdir(mode=0o700, parents=True, exist_ok=True)
    download(vc["url"], vc["sha256"], data / "vc_redist.x64.exe")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "tool"
        subprocess.run(["cp", "-a", "--reflink=auto", str(src), str(stage)], check=True)
        # Nix outputs are read-only. Allow normal updates and removal by their owner.
        subprocess.run(["chmod", "-R", "u+w", str(stage)], check=True)
        stage.rename(dest)
    print(f"Installed {dest}. Restart Steam and select CFB 27 - GE 11-16 Package API.")


def main():
    os.umask(0o077)
    if platform.system() != "Linux" or platform.machine() != "x86_64" or os.geteuid() == 0:
        raise SystemExit("Run as your regular Steam user on x86-64 Linux.")
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("build")
    cmd = sub.add_parser("install")
    cmd.add_argument("build", type=Path)
    cmd.add_argument("--steam-root", type=Path, default=Path.home() / ".local/share/Steam")
    cmd.add_argument("--accept-vc-license", action="store_true", required=True,
                     help="Accept Microsoft's Visual C++ runtime terms and install it on first use")
    args = parser.parse_args()
    if args.action == "build":
        build()
    else:
        install(args)


if __name__ == "__main__":
    main()
