{
  description = "CFB 27 Wine package API compatibility build for Linux x86-64";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/a349d4b3ce421fa2a68b233bf13609665ebf0884";
  outputs = { nixpkgs, ... }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      sources = builtins.fromJSON (builtins.readFile ./sources.json);
      wine = pkgs.fetchurl {
        name = "wine.tar.gz";
        url = "https://codeload.github.com/ValveSoftware/wine/tar.gz/${sources.wine.commit}";
        sha256 = sources.wine.sha256;
      };
      ge = pkgs.fetchzip {
        url = "https://github.com/GloriousEggroll/proton-ge-custom/releases/download/${sources.ge.tag}/${sources.ge.tag}-x86_64.tar.gz";
        hash = sources.ge.unpackedHash;
      };
      vcRuntime = pkgs.fetchurl {
        name = "vc_redist.x64.exe";
        inherit (sources.vc) url sha256;
      };
      buildSrc = builtins.path {
        path = ./.;
        name = "cfb27-src";
        filter = path: _: builtins.elem (baseNameOf path) [
          "scripts" "build.sh" "proton" "patches" "package-api.patch"
          "sources.json" "compatibilitytool.vdf"
        ];
      };
      tool = pkgs.stdenv.mkDerivation {
        pname = "cfb27-proton";
        version = "11-16.2";
        outputs = [ "out" "steamcompattool" ];
        meta = {
          description = "CFB 27 compatibility tool for programs.steam.extraCompatPackages";
          platforms = [ system ];
        };
        dontUnpack = true;
        dontConfigure = true;
        dontFixup = true;
        nativeBuildInputs = with pkgs; [
          autoconf automake bison flex perl python3 pkg-config
          llvmPackages.clang-unwrapped llvmPackages.lld llvmPackages.llvm
        ];
        buildPhase = ''
          export HOME="$TMPDIR"
          bash ${buildSrc}/scripts/build.sh ${wine} ${ge} "$steamcompattool"
        '';
        installPhase = ''
          ln -s ${vcRuntime} "$steamcompattool/vc_redist.x64.exe"
          mkdir -p "$out/share/steam/compatibilitytools.d"
          ln -s "$steamcompattool" "$out/share/steam/compatibilitytools.d/CFB27-GE-11-16-PackageAPI"
        '';
      };
      support = pkgs.lib.fileset.toSource {
        root = ./.;
        fileset = pkgs.lib.fileset.unions [
          ./scripts/proton ./tests/test_wrapper.py
        ];
      };
      probes = pkgs.runCommand "cfb27-probes" {
        nativeBuildInputs = with pkgs.llvmPackages; [ clang-unwrapped lld llvm ];
      } ''
        bash ${./tests}/build-probes.sh "$out"
      '';
    in {
      packages.${system} = {
        default = tool;
        cfb27-proton = tool;
        inherit probes;
      };
      checks.${system} = {
        inherit tool probes;
        steamRegistration = pkgs.runCommand "cfb27-steam-registration" { } ''
          tool=${tool.steamcompattool}
          test -x "$tool/proton"
          test -x "$tool/proton-ge"
          test -f "$tool/compatibilitytool.vdf"
          test -f "$tool/toolmanifest.vdf"
          test "$tool/vc_redist.x64.exe" -ef ${vcRuntime}
          test "${tool}/share/steam/compatibilitytools.d/CFB27-GE-11-16-PackageAPI" -ef "$tool"
          touch "$out"
        '';
        wrapper = pkgs.runCommand "cfb27-wrapper-tests" { } ''
          ${pkgs.python3}/bin/python3 ${support}/tests/test_wrapper.py
          touch "$out"
        '';
      };
    };
}
