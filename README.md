CFB 27 on Linux

This GE-Proton build adds FindPackagesByPackageFamily to Wine and updates the Visual C++ runtime to fix a mutex crash. It does not change EA anti-cheat.

NixOS

Add the repo to your system flake inputs. Replace the path with your checkout.

    inputs.cfb27-proton.url = "path:/absolute/path/to/cfb27-proton";

In your NixOS module, add the package alongside your other Steam tools.

    programs.steam.extraCompatPackages = [
      inputs.cfb27-proton.packages.${pkgs.stdenv.hostPlatform.system}.default
    ];

Rebuild NixOS and restart Steam. In CFB 27 Properties, open Compatibility and select CFB 27 - GE 11-16 Package API. Clear any old launch wrapper.

Nix supplies the tool and Microsoft installer from the store. First launch installs the runtime under ~/.local/share/cfb27-proton/compatdata/pfx. This separate prefix does not import saves.

Ubuntu instructions are in INSTALL.md.
