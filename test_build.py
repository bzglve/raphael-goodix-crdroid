"""Offline checks. Optional full build uses the user's local inputs."""
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

import build

INPUTS = build.ROOT / "inputs"
ZIP = INPUTS / "raphael-fingerprint-calibration-v0.1.0.zip"
XML = INPUTS / "original.xml"


class BuildTest(unittest.TestCase):
    def test_bad_manifest(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            xml = folder / "test.xml"
            xml.write_bytes(b"<manifest/>")
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                build.build(ZIP, xml, folder / "out")
            self.assertFalse((folder / "out").exists())

    @unittest.skipUnless(XML.is_file(), "provide original.xml")
    def test_bad_release(self):
        with tempfile.TemporaryDirectory() as work:
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                build.build(XML, XML, Path(work))

    @unittest.skipUnless(XML.is_file() and ZIP.is_file(), "provide both inputs")
    def test_real_inputs(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            build.build(ZIP, XML, folder)
            with ZipFile(folder / "raphael-goodix-once.zip") as archive:
                self.assertIsNone(archive.testzip())
                self.assertCountEqual(archive.namelist(), [
                    "module.prop", "post-fs-data.sh", "customize.sh",
                    "skip_mount", "combined.xml", "interface.so"])
                build.check(archive.read("post-fs-data.sh"),
                            "fc12984cd9faf58612ac9d385b68554f847eb957a70dc0079d887487b6f86cbc",
                            "boot script")


if __name__ == "__main__":
    unittest.main()
