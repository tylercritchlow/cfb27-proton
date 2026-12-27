Ubuntu 26.04 (untested)

Quit Steam. Run these commands from the project folder.

    sudo apt update
    sudo apt install build-essential autoconf automake bison flex perl python3 pkg-config patch curl ca-certificates clang-21 llvm-21 lld-21
    export PATH="/usr/lib/llvm-21/bin:$PATH"
    python3 scripts/setup.py build
    python3 scripts/setup.py install dist/CFB27-GE-11-16-PackageAPI --accept-vc-license

Restart Steam. In CFB 27 Properties, open Compatibility and select CFB 27 - GE 11-16 Package API.
