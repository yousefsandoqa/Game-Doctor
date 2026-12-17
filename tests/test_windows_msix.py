import unittest
import xml.etree.ElementTree as ET

from scripts.build_windows_msix import (
    PACKAGE_NAME,
    PUBLISHER,
    render_manifest,
    resolve_store_version,
    store_package_version,
)


class WindowsMsixTests(unittest.TestCase):
    def test_maps_semver_to_store_version(self):
        self.assertEqual(store_package_version("v0.1.0"), "1.1.0.0")
        self.assertEqual(store_package_version("0.1.2"), "1.1.2.0")
        self.assertEqual(store_package_version("1.0.0"), "1.1000.0.0")

    def test_rejects_versions_outside_store_limits(self):
        with self.assertRaisesRegex(ValueError, "limits"):
            store_package_version("66.0.0")
        with self.assertRaisesRegex(ValueError, "limits"):
            store_package_version("0.1.65536")

    def test_manifest_contains_partner_center_identity_and_desktop_entrypoint(self):
        namespace = "http://schemas.microsoft.com/appx/manifest/foundation/windows10"
        root = ET.fromstring(render_manifest("1.1.0.0"))
        identity = root.find(f"{{{namespace}}}Identity")
        application = root.find(f"{{{namespace}}}Applications/{{{namespace}}}Application")

        self.assertIsNotNone(identity)
        self.assertEqual(identity.attrib["Name"], PACKAGE_NAME)
        self.assertEqual(identity.attrib["Publisher"], PUBLISHER)
        self.assertEqual(identity.attrib["ProcessorArchitecture"], "x64")
        self.assertIsNotNone(application)
        self.assertEqual(application.attrib["Executable"], "GameDoctor.exe")
        self.assertEqual(application.attrib["EntryPoint"], "Windows.FullTrustApplication")

    def test_branch_build_uses_project_version(self):
        from pathlib import Path

        root = Path(__file__).resolve().parents[1]
        self.assertEqual(resolve_store_version("main", root), "1.1.0.0")


if __name__ == "__main__":
    unittest.main()
