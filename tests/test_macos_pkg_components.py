import unittest

from scripts.prepare_macos_pkg_components import configure_components


class MacOSPackageComponentTests(unittest.TestCase):
    def test_disables_relocation_and_version_checks_for_game_doctor(self):
        components = [{
            "RootRelativeBundlePath": "GameDoctor.app",
            "BundleIsRelocatable": True,
            "BundleHasStrictIdentifier": True,
            "BundleIsVersionChecked": True,
            "BundleOverwriteAction": "upgrade",
        }]

        configured = configure_components(components)

        self.assertIs(configured[0]["BundleIsRelocatable"], False)
        self.assertIs(configured[0]["BundleHasStrictIdentifier"], False)
        self.assertIs(configured[0]["BundleIsVersionChecked"], False)
        self.assertEqual(configured[0]["BundleOverwriteAction"], "upgrade")

    def test_errors_when_expected_bundle_is_missing(self):
        with self.assertRaisesRegex(ValueError, "GameDoctor.app"):
            configure_components([{"RootRelativeBundlePath": "Another.app"}])


if __name__ == "__main__":
    unittest.main()
