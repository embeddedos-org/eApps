"""
EoS eApps — Merge Validation Test Suite

Validates the marketplace, the catalogue and the trees that still live in
eApps (extensions, service-apps, shared code, CI, native apps).

eOffice, EoStudio, EoSim and eBrowser were moved to their own repositories
(#12; the eosim/eostudio skeletons were removed in #37), so their merge
checks were removed rather than skipped: they described a tree that is no
longer here.

Usage:
    python tests/test_merge_validation.py
    python -m pytest tests/test_merge_validation.py -v
"""

import json
import os
import unittest

EAPPS_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def count_files(path):
    total = 0
    for root, dirs, files in os.walk(path):
        total += len(files)
    return total


def list_dirs(path):
    return sorted(
        [d for d in os.listdir(path) if os.path.isdir(os.path.join(path, d))]
    )


def file_exists(rel_path):
    return os.path.isfile(os.path.join(EAPPS_ROOT, rel_path))


def dir_exists(rel_path):
    return os.path.isdir(os.path.join(EAPPS_ROOT, rel_path))


class TestMarketplaceStructure(unittest.TestCase):
    """Test that the marketplace website files exist and are valid."""

    def test_index_html_exists(self):
        self.assertTrue(file_exists("index.html"))

    def test_css_exists(self):
        self.assertTrue(file_exists("css/marketplace.css"))

    def test_js_exists(self):
        self.assertTrue(file_exists("js/marketplace.js"))

    def test_favicon_exists(self):
        self.assertTrue(file_exists("assets/favicon.svg"))


class TestAppsJson(unittest.TestCase):
    """Test that data/apps.json is valid and contains all expected apps."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(EAPPS_ROOT, "data", "apps.json"), "r", encoding="utf-8") as f:
            cls.data = json.load(f)
        cls.apps = cls.data["apps"]
        cls.categories = cls.data["categories"]

    def test_json_has_meta(self):
        self.assertIn("meta", self.data)
        self.assertIn("version", self.data["meta"])
        self.assertIn("lastUpdated", self.data["meta"])

    def test_json_has_categories(self):
        self.assertGreaterEqual(len(self.categories), 6)
        cat_ids = [c["id"] for c in self.categories]
        for expected in ["extensions", "desktop", "mobile", "service", "native", "web"]:
            self.assertIn(expected, cat_ids)

    def test_json_has_apps(self):
        self.assertGreater(len(self.apps), 40)

    def test_all_apps_have_required_fields(self):
        required = ["id", "name", "description", "category", "platform", "version"]
        for app in self.apps:
            for field in required:
                self.assertIn(
                    field, app, f"App '{app.get('id', 'UNKNOWN')}' missing '{field}'"
                )

    def test_all_app_ids_unique(self):
        ids = [a["id"] for a in self.apps]
        self.assertEqual(len(ids), len(set(ids)), "Duplicate app IDs found")

    def test_extension_apps_present(self):
        ext_ids = [a["id"] for a in self.apps if a["category"] == "extensions"]
        self.assertGreaterEqual(len(ext_ids), 10)
        for expected in ["eoffice-chrome", "eoffice-firefox", "eoffice-vscode"]:
            self.assertIn(expected, ext_ids)

    def test_desktop_apps_present(self):
        desk_ids = [a["id"] for a in self.apps if a["category"] == "desktop"]
        self.assertGreaterEqual(len(desk_ids), 4)
        for expected in [
            "eoffice-desktop",
            "eostudio-desktop",
            "ebrowser-desktop",
            "eosim-desktop",
        ]:
            self.assertIn(expected, desk_ids)

    def test_mobile_apps_present(self):
        mob_ids = [a["id"] for a in self.apps if a["category"] == "mobile"]
        self.assertGreaterEqual(len(mob_ids), 4)
        for expected in ["eride", "esocial", "etrack", "etravel"]:
            self.assertIn(expected, mob_ids)

    def test_service_apps_present(self):
        svc_ids = [a["id"] for a in self.apps if a["category"] == "service"]
        self.assertGreaterEqual(len(svc_ids), 1)

    def test_native_apps_present(self):
        native_ids = [a["id"] for a in self.apps if a["category"] == "native"]
        self.assertGreaterEqual(len(native_ids), 20)

    def test_eosim_in_catalog(self):
        eosim = [a for a in self.apps if a["id"] == "eosim-desktop"]
        self.assertEqual(len(eosim), 1)
        self.assertIn("simulator", eosim[0]["tags"])


class TestEOfficeExtensionsMerge(unittest.TestCase):
    """Validate eOffice extensions are fully merged."""

    EXPECTED_EXTENSIONS = [
        "browser",
        "github",
        "google-workspace",
        "jetbrains",
        "obsidian",
        "office365",
        "raycast",
        "safari",
        "slack",
        "vscode",
    ]

    def test_all_extension_dirs_exist(self):
        for ext in self.EXPECTED_EXTENSIONS:
            self.assertTrue(
                dir_exists(f"extensions/{ext}"),
                f"Missing extension: extensions/{ext}",
            )

    def test_browser_extension_has_manifest(self):
        self.assertTrue(file_exists("extensions/browser/manifest.json"))

    def test_vscode_extension_has_package(self):
        self.assertTrue(file_exists("extensions/vscode/package.json"))

    def test_vscode_extension_has_source(self):
        self.assertTrue(file_exists("extensions/vscode/src/extension.ts"))

    def test_jetbrains_has_build_gradle(self):
        self.assertTrue(file_exists("extensions/jetbrains/build.gradle.kts"))

    def test_obsidian_has_main(self):
        self.assertTrue(file_exists("extensions/obsidian/main.ts"))

    def test_slack_has_manifest(self):
        self.assertTrue(file_exists("extensions/slack/manifest.yaml"))

    def test_safari_has_info_plist(self):
        self.assertTrue(file_exists("extensions/safari/Info.plist"))

    def test_google_workspace_has_appsscript(self):
        self.assertTrue(
            file_exists("extensions/google-workspace/appsscript.json")
        )

    def test_office365_has_manifest(self):
        self.assertTrue(file_exists("extensions/office365/manifest.xml"))

    def test_github_has_app_yml(self):
        self.assertTrue(file_exists("extensions/github/app.yml"))

    def test_raycast_has_package(self):
        self.assertTrue(file_exists("extensions/raycast/package.json"))

    def test_extensions_file_count(self):
        count = count_files(os.path.join(EAPPS_ROOT, "extensions"))
        self.assertGreaterEqual(count, 65)


class TestEServiceAppsMerge(unittest.TestCase):
    """Validate eServiceApps is fully merged."""

    def test_lib_dir_exists(self):
        self.assertTrue(dir_exists("service-apps/lib"))

    def test_main_dart_exists(self):
        self.assertTrue(file_exists("service-apps/lib/main.dart"))

    def test_app_dart_exists(self):
        self.assertTrue(file_exists("service-apps/lib/app.dart"))

    def test_feature_modules_present(self):
        expected = [
            "eride", "esocial", "etrack", "etravel",
            "home", "auth", "wallet", "settings",
            "notifications", "onboarding", "admin",
        ]
        for feat in expected:
            self.assertTrue(
                dir_exists(f"service-apps/lib/features/{feat}"),
                f"Missing feature: {feat}",
            )

    def test_pubspec_exists(self):
        self.assertTrue(file_exists("service-apps/pubspec.yaml"))

    def test_firebase_config_exists(self):
        self.assertTrue(file_exists("service-apps/firebase.json"))
        self.assertTrue(file_exists("service-apps/firestore.rules"))
        self.assertTrue(file_exists("service-apps/firestore.indexes.json"))

    def test_tests_exist(self):
        self.assertTrue(dir_exists("service-apps/test"))
        test_count = count_files(
            os.path.join(EAPPS_ROOT, "service-apps/test")
        )
        self.assertGreaterEqual(test_count, 5)

    def test_lib_file_count(self):
        # 57 files: main.dart, app.dart and the 55 under lib/features/. The
        # old 80 was never met: service-apps/lib held at most 63 files in any
        # commit, and the Flutter app itself (with assets/) now lives in
        # mobile-apps/eserviceapps/.
        count = count_files(os.path.join(EAPPS_ROOT, "service-apps/lib"))
        self.assertGreaterEqual(count, 57)


class TestSharedCode(unittest.TestCase):
    """Validate shared code module exists."""

    def test_js_auth_exists(self):
        self.assertTrue(file_exists("shared/js/auth.js"))

    def test_js_api_exists(self):
        self.assertTrue(file_exists("shared/js/api.js"))

    def test_js_utils_exists(self):
        self.assertTrue(file_exists("shared/js/utils.js"))

    def test_shared_readme_exists(self):
        self.assertTrue(file_exists("shared/README.md"))


class TestCICD(unittest.TestCase):
    """Validate CI/CD workflows exist."""

    def test_deploy_marketplace_workflow(self):
        self.assertTrue(
            file_exists(".github/workflows/deploy-marketplace.yml")
        )

    def test_release_app_workflow(self):
        self.assertTrue(file_exists(".github/workflows/release-app.yml"))

    def test_ci_native_workflow(self):
        self.assertTrue(file_exists(".github/workflows/ci-native.yml"))


class TestNativeAppsIntact(unittest.TestCase):
    """Validate original eApps native apps are still intact."""

    EXPECTED_NATIVE_APPS = [
        "efiles", "emusic", "evideo", "egallery", "echat",
        "enote", "ecal", "eclock", "esettings", "ewifi",
        "evpn", "essh", "eftp", "epdf", "epaint",
        "econverter", "ezip", "eguard", "ecleaner", "eremote",
        "ebot", "etools", "eserial", "snake", "tetris",
        "minesweeper", "echess", "dice",
    ]

    def test_native_apps_dir_exists(self):
        self.assertTrue(dir_exists("apps"))

    def test_all_expected_native_apps_present(self):
        for app in self.EXPECTED_NATIVE_APPS:
            self.assertTrue(
                dir_exists(f"apps/{app}"), f"Missing native app: {app}"
            )

    def test_core_dir_exists(self):
        self.assertTrue(dir_exists("core"))

    def test_cmake_dir_exists(self):
        self.assertTrue(dir_exists("cmake"))

    def test_port_dir_exists(self):
        self.assertTrue(dir_exists("port"))

    def test_native_tests_exist(self):
        self.assertTrue(dir_exists("tests"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
