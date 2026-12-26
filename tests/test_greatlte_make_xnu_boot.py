import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


HELPER = Path(__file__).resolve().parents[1] / "tools/greatlte-make-xnu-boot.sh"


class GreatLTEBootCommandLineTests(unittest.TestCase):
    def run_helper(self, custom_cmdline=None):
        with tempfile.TemporaryDirectory(prefix="greatlte-boot-cmdline-") as temp:
            root = Path(temp)
            tools = root / "tools"
            tools.mkdir()
            shutil.copy2(HELPER, tools / HELPER.name)

            (root / "backup/greatlte").mkdir(parents=True)
            (root / "backup/greatlte/BOOT.img").touch()
            loader = root / "shim/greatlte/out"
            loader.mkdir(parents=True)
            (loader / "xnu_boot.Image").touch()

            kernel = root / "kernel"
            kernel.touch()
            capture = root / "python-args"
            fake_bin = root / "bin"
            fake_bin.mkdir()
            recorder = fake_bin / "python3"
            recorder.write_text(
                "#!/bin/sh\n"
                "printf '%s\\0' \"$@\" >> \"$CAPTURE\"\n"
                "printf '\\n' >> \"$CAPTURE\"\n"
            )
            recorder.chmod(0o755)

            env = os.environ.copy()
            env["PATH"] = str(fake_bin) + os.pathsep + env["PATH"]
            env["CAPTURE"] = str(capture)
            command = [
                "bash",
                str(tools / HELPER.name),
                str(kernel),
                str(root / "candidate.img"),
            ]
            if custom_cmdline is not None:
                command.append(custom_cmdline)

            subprocess.run(command, check=True, env=env, capture_output=True, text=True)
            calls = [
                [arg.decode() for arg in record.split(b"\0")[:-1]]
                for record in capture.read_bytes().splitlines()
                if record
            ]
            payload_args = next(args for args in calls if args[0] == "tools/mkpayload.py")
            return payload_args[payload_args.index("--cmdline") + 1]

    def test_default_selects_greatlte_userdata_root_without_enabling_writes(self):
        cmdline = self.run_helper()
        args = cmdline.split()
        self.assertIn("rd=ufsroot0", args)
        self.assertIn("ufsroot=USERDATA", args)
        self.assertIn("cs_enforcement_disable=1", args)
        self.assertIn("unentitled_ios_sim_launch=1", args)
        self.assertIn("ignition_level=1", args)
        self.assertIn("launchd_unsecure_cache=1", args)
        self.assertNotIn("ufsrw=1", args)
        self.assertNotIn("rootrw=1", args)

    def test_custom_cmdline_override_is_preserved(self):
        custom = "debug=0xc serial=3 rd=ufsroot0 ufsroot=USERDATA custom=1"
        self.assertEqual(self.run_helper(custom), custom)


if __name__ == "__main__":
    unittest.main()
