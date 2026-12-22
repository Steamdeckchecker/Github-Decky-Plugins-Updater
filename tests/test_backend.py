"""Regression tests for the root installer and installed plugin inventory."""

import json
import os
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from main import Plugin


class PluginInstallTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.home = Path(self.temporary.name) / "homebrew"
        self.plugins = self.home / "plugins"
        self.plugins.mkdir(parents=True)
        self.runtime = Path(self.temporary.name) / "runtime"
        environment = patch.dict(os.environ, {
            "DECKY_HOME": str(self.home),
            "DECKY_PLUGIN_RUNTIME_DIR": str(self.runtime),
            "DECKY_USER": "deck",
        })
        environment.start()
        self.addCleanup(environment.stop)
        self.plugin = Plugin()
        self.plugin.settings = {"repo_plugin_map": {}}

    def archive(self, files):
        path = Path(self.temporary.name) / "release.zip"
        with zipfile.ZipFile(path, "w") as archive:
            for name, content in files.items():
                archive.writestr(name, content)
        return path

    def plugin_files(self):
        return {
            "Example/plugin.json": json.dumps({"name": "Example", "flags": []}),
            "Example/package.json": json.dumps({"name": "example", "version": "2.0.0"}),
            "Example/dist/index.js": "console.log('example');",
        }

    def test_frontend_only_plugin_installs_into_runtime_staging(self):
        archive = self.archive(self.plugin_files())
        with patch("main.os.geteuid", return_value=0), patch("main.os.chown"):
            result = self.plugin._install_zip("user/example", archive, None)
        self.assertEqual(result["version"], "2.0.0")
        self.assertTrue((self.plugins / "example" / "dist" / "index.js").is_file())
        self.assertTrue(self.runtime.is_dir())
        self.assertFalse((self.plugins / "example" / "main.py").exists())

    def test_rejects_archive_path_traversal_before_install(self):
        files = self.plugin_files()
        files["Example/../outside"] = "bad"
        archive = self.archive(files)
        with patch("main.os.geteuid", return_value=0), patch("main.os.chown"):
            with self.assertRaisesRegex(ValueError, "unsicheren Pfad"):
                self.plugin._install_zip("user/example", archive, None)
        self.assertEqual(list(self.plugins.iterdir()), [])

    def test_malformed_installed_metadata_does_not_break_inventory(self):
        for folder, manifest, package in (
            ("list", [], {"name": "list", "version": "1.0.0"}),
            ("wrong-name", {"name": 42}, {"name": "wrong", "version": "1.0.0"}),
            ("wrong-package", {"name": "Wrong"}, {"name": [], "version": "1.0.0"}),
            ("valid", {"name": "Valid"}, {"name": "valid", "version": "1.0.0"}),
        ):
            destination = self.plugins / folder
            destination.mkdir()
            (destination / "plugin.json").write_text(json.dumps(manifest), encoding="utf-8")
            (destination / "package.json").write_text(json.dumps(package), encoding="utf-8")
        self.assertEqual([item["folder"] for item in self.plugin._installed_plugins()], ["valid"])

    def test_self_update_replaces_plugin_and_keeps_previous_version(self):
        target = self.plugins / "github-plugin-updater"
        target.mkdir()
        (target / "plugin.json").write_text(json.dumps({"name": "Github Plugin Updater", "flags": ["root"]}), encoding="utf-8")
        (target / "package.json").write_text(json.dumps({"name": "github-plugin-updater", "version": "1.9.2"}), encoding="utf-8")
        (target / "main.py").write_text("# previous version", encoding="utf-8")
        files = {
            "github-plugin-updater/plugin.json": json.dumps({"name": "Github Plugin Updater", "flags": ["root"]}),
            "github-plugin-updater/package.json": json.dumps({"name": "github-plugin-updater", "version": "1.9.3"}),
            "github-plugin-updater/main.py": "# new version",
            "github-plugin-updater/dist/index.js": "console.log('new version');",
        }
        archive = self.archive(files)
        installed = self.plugin._installed_plugins()[0]
        with patch("main.os.geteuid", return_value=0), patch("main.os.chown"):
            result = self.plugin._install_zip("Steamdeckchecker/Github-Decky-Plugins-Updater", archive, installed)
        self.assertEqual(result["folder"], "github-plugin-updater")
        self.assertEqual((target / "main.py").read_text(encoding="utf-8"), "# new version")
        self.assertEqual((self.runtime / "backups" / "github-plugin-updater" / "main.py").read_text(encoding="utf-8"),
                         "# previous version")


if __name__ == "__main__":
    unittest.main()
