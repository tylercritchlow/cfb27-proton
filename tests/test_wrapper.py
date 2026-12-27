"""Exercise prefix isolation and first-run behavior without starting Steam."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


class WrapperTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.data = self.home / ".local/share/cfb27-proton"
        self.data.mkdir(parents=True)
        self.prefix = self.data / "compatdata"
        self.wrapper = self.home / "proton"
        shutil.copy(Path(__file__).resolve().parents[1] / "scripts/proton", self.wrapper)
        self.vc = self.data / "vc_redist.x64.exe"
        self.vc.write_bytes(b"fixture")
        config = {"vc": {"version": "1", "sha256": hashlib.sha256(b"fixture").hexdigest()}}
        (self.home / "sources.json").write_text(json.dumps(config))
        stub = self.home / "proton-ge"
        stub.write_text(f"#!{sys.executable}\n" + """
import json, os, pathlib, sys
p = pathlib.Path(os.environ["STEAM_COMPAT_DATA_PATH"])
with (p / "calls").open("a") as f:
    print(json.dumps(sys.argv[1:]), file=f)
if "/install" in sys.argv:
    if os.getenv("FAIL_SETUP"):
        sys.exit(3)
    dll = p / "pfx/drive_c/windows/system32/msvcp140.dll"
    dll.parent.mkdir(parents=True, exist_ok=True)
    dll.touch()
""")
        stub.chmod(0o700)

    def invoke(self, *args, **env):
        values = dict(os.environ, HOME=str(self.home), SteamAppId="4032350",
                      STEAM_COMPAT_DATA_PATH=str(self.home / "original"))
        values.update(env)
        return subprocess.run([sys.executable, str(self.wrapper), *args], env=values,
                              capture_output=True, text=True)

    def test_once_and_passthrough(self):
        args = ["waitforexitandrun", "some file", "--test"]
        for _ in range(2):
            r = self.invoke(*args)
            self.assertEqual(r.returncode, 0, r.stderr)
        calls = list(map(json.loads, (self.prefix / "calls").read_text().splitlines()))
        self.assertIn("/install", calls[0])
        self.assertEqual(calls[1:], [args, args])
        self.assertFalse((self.home / "original").exists())

    def test_wrong_game(self):
        self.assertNotEqual(self.invoke("run", SteamAppId="42").returncode, 0)
        self.assertFalse(self.prefix.exists())

    def test_store_installer_without_user_download(self):
        store_file = self.home / "store-runtime"
        self.vc.rename(store_file)
        bundled = self.wrapper.parent / self.vc.name
        bundled.symlink_to(store_file)
        result = self.invoke("waitforexitandrun", "game.exe")
        self.assertEqual(result.returncode, 0, result.stderr)
        first = json.loads((self.prefix / "calls").read_text().splitlines()[0])
        self.assertEqual(first[1], str(bundled))
        self.assertFalse(self.vc.exists())

    def test_store_integrity_failure_does_not_fall_back(self):
        bundled = self.wrapper.parent / self.vc.name
        bundled.write_bytes(b"bad")
        self.assertNotEqual(self.invoke("run").returncode, 0)
        self.assertFalse((self.prefix / "calls").exists())

    def test_bad_download(self):
        self.vc.write_bytes(b"bad")
        self.assertNotEqual(self.invoke("run").returncode, 0)
        self.assertFalse((self.prefix / "calls").exists())

    def test_failed_install_retries(self):
        self.assertNotEqual(self.invoke("run", FAIL_SETUP="1").returncode, 0)
        self.assertFalse((self.prefix / "runtime-1").exists())
        self.assertEqual(self.invoke("run").returncode, 0)

    def test_path_conversion_skips_install(self):
        self.vc.unlink()
        self.assertEqual(self.invoke("getcompatpath", "/tmp/test").returncode, 0)
        self.assertFalse((self.prefix / "runtime-1").exists())


if __name__ == "__main__":
    unittest.main()
