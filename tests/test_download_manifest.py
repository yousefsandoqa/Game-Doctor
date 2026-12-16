import hashlib
import tempfile
import unittest
from pathlib import Path

from scripts.create_download_manifest import ASSETS, make_manifest


class DownloadManifestTests(unittest.TestCase):
    def test_manifest_points_to_public_versioned_assets_with_checksums(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            directory = Path(temp_dir)
            payloads = {}
            for key, filename in ASSETS.items():
                content = f"test installer for {key}".encode()
                (directory / filename).write_bytes(content)
                payloads[key] = hashlib.sha256(content).hexdigest()

            manifest = make_manifest(directory, "v1.2.3", "https://downloads.example.test/")

        self.assertEqual(manifest["version"], "v1.2.3")
        self.assertEqual(set(manifest["assets"]), set(ASSETS))
        for key, filename in ASSETS.items():
            self.assertEqual(
                manifest["assets"][key]["url"],
                f"https://downloads.example.test/releases/v1.2.3/{filename}",
            )
            self.assertEqual(manifest["assets"][key]["sha256"], payloads[key])

    def test_manifest_fails_if_a_platform_installer_is_missing(self):
        with tempfile.TemporaryDirectory() as temp_dir, self.assertRaises(FileNotFoundError):
            make_manifest(temp_dir, "v1.2.3", "https://downloads.example.test")


if __name__ == "__main__":
    unittest.main()
