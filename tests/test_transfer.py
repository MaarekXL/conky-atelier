"""Move the fan project between two installations with nothing else in common."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from PyQt6.QtGui import QImage

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = ("DATA_HOME", "CONFIG_HOME", "CACHE_HOME", "STATE_HOME", "RUNTIME_DIR")


class TransferTests(unittest.TestCase):
    def step(self, name, home, shared):
        env = {**os.environ, "HOME": str(home)}
        for key in FOLDERS:
            folder = home / key
            folder.mkdir(mode=0o700, parents=True, exist_ok=True)
            env["XDG_" + key] = str(folder)
        result = subprocess.run(["/usr/bin/python3", "-B", str(ROOT / "tools/transfer.py"), name, str(shared)],
                                env=env, capture_output=True, text=True, timeout=90)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_fan_travels_between_two_installations_and_back(self):
        with tempfile.TemporaryDirectory() as work:
            first, second, shared = (Path(work) / name for name in ("first", "second", "shared"))
            shared.mkdir()
            self.step("create", first, shared)
            # Nothing of the first installation is left when the project is opened.
            shutil.rmtree(first)
            self.step("receive", second, shared)
            before, after = (QImage(str(shared / name)).convertToFormat(QImage.Format.Format_RGB32) for name in ("origine.png", "reçu.png"))
            self.assertFalse(before.isNull())
            self.assertEqual(before.size(), after.size())
            # The renderer sometimes rounds a few pixels of an edge differently, by two levels out of 255.
            gaps = [abs(a - b) for a, b in zip(*(bytes(image.constBits().asarray(image.sizeInBytes())) for image in (before, after))) if a != b]
            self.assertLessEqual(max(gaps, default=0), 3)
            self.assertLess(len(gaps), 60)
            shutil.rmtree(second)
            self.step("return", first, shared)


if __name__ == "__main__":
    unittest.main()
