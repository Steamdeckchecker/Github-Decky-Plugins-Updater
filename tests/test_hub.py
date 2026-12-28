import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import main

class HubTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.plugin = main.Plugin()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        env = patch.dict(os.environ, DECKY_HOME=tmp.name)
        env.start()
        self.addCleanup(env.stop)
        self.url = "https://github.com/mazillka/deckyhub-plugin/releases/download/v3.6.6/DeckyHub-v3.6.6.zip"
        self.asset = dict(name="DeckyHub-v3.6.6.zip", digest="sha256:"+"a"*64, browser_download_url=self.url)
        self.release = dict(tag_name="v3.6.6", assets=[self.asset])

    async def resolve(self):
        with patch.object(main, "_github_json", return_value=self.release):
            return await self.plugin.hub_release()

    async def test_stable(self):
        self.assertEqual(await self.resolve(), dict(version="3.6.6", digest="a"*64, url=self.url))

    async def test_bad_metadata(self):
        for key, value in (("digest", None), ("browser_download_url", "https://example.org/plugin.zip"),
                           ("name", "source.zip")):
            with patch.dict(self.asset, {key: value}), self.assertRaises(ValueError):
                await self.resolve()
        for key in ("draft", "prerelease"):
            with patch.dict(self.release, {key: True}), self.assertRaises(ValueError):
                await self.resolve()

    async def test_installed_in_renamed_folder(self):
        folder = self.home/"plugins"/"other"
        folder.mkdir(parents=True)
        (folder/"package.json").write_text('{"version":"3.6.6"}')
        (folder/"plugin.json").write_text('{"name":"DeckyHub"}')
        with self.assertRaisesRegex(ValueError, "already installed"):
            await self.resolve()

    def test_self_update(self):
        self.assertLess(main.version_key("1.9.3"), main.version_key("2.0.0-beta.1"))
        self.assertLess(main.version_key("2.0.0-beta.1"), main.version_key("2.0.0"))
