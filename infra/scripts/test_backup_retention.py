"""Disposable fixture tests: no real backup removal or environment writes."""
import gzip
import io
import json
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "apps" / "aintrix_os"))
from aintrix_os.backup_retention import inventory, preserve, seal, verify


class RetentionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / "native-rotating"
        self.source.mkdir()
        with gzip.open(self.source / "fixture-database.sql.gz", "wb") as stream:
            stream.write(b"-- Synthetic SQL fixture\n")
        for name in ("files", "private-files"):
            with tarfile.open(self.source / f"fixture-{name}.tar", "w") as archive:
                info = tarfile.TarInfo("synthetic.txt")
                info.size = 8
                archive.addfile(info, io.BytesIO(b"fixture\n"))
        (self.source / "fixture-site_config_backup.json").write_text(json.dumps({"synthetic": True}))

    def test_rotation_cannot_remove_retained_recovery_points(self):
        first, second = self.root / "retained-one", self.root / "retained-two"
        a, b = preserve(self.source, first), preserve(self.source, second)
        for path in self.source.iterdir():
            path.unlink()  # Simulate native rotation ONLY inside this disposable fixture.
        self.assertEqual(verify(first)["files"], a["files"])
        self.assertEqual(verify(second)["files"], b["files"])
        self.assertEqual(len(a["files"]), 4)

    def test_corruption_is_detected_and_never_overwrites_copy(self):
        target = self.root / "retained"
        preserve(self.source, target)
        with self.assertRaises(FileExistsError):
            preserve(self.source, target)
        (target / "fixture-site_config_backup.json").write_text('{"synthetic": false}')
        with self.assertRaises(ValueError):
            verify(target)

    def test_invalid_gzip_is_rejected_before_copy(self):
        (self.source / "fixture-database.sql.gz").write_bytes(b"invalid")
        with self.assertRaises(OSError):
            preserve(self.source, self.root / "retained")
        self.assertFalse((self.root / "retained").exists())

    def test_nested_target_and_symlinks_are_denied(self):
        with self.assertRaises(ValueError):
            preserve(self.source, self.source / "nested")
        if sys.platform != "win32":
            (self.source / "linked").symlink_to(self.source / "fixture-site_config_backup.json")
            with self.assertRaises(ValueError):
                inventory(self.source)

    def test_manifest_cannot_be_overwritten_and_missing_file_is_detected(self):
        seal(self.source)
        with self.assertRaises(FileExistsError):
            seal(self.source)
        (self.source / "fixture-files.tar").unlink()
        with self.assertRaises(ValueError):
            verify(self.source)


if __name__ == "__main__":
    unittest.main()
