import asyncio
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
import main


class Stability(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        env = patch.dict(os.environ, DECKY_HOME=tmp.name, DECKY_USER_HOME=tmp.name,
                         DECKY_PLUGIN_SETTINGS_DIR=tmp.name)
        env.start()
        self.addCleanup(env.stop)
        self.path = self.root / "settings.json"
        self.p = main.Plugin()
        self.addAsyncCleanup(self.p._unload)

    async def test_preserve_settings(self):
        self.path.write_text(json.dumps(dict(repos=["org/demo","Org/Demo"], update_mode="ask",
            pinned_versions={"org/demo":"v1.0"}, repo_storage_version=1)))
        await self.p._main()
        data = await self.p.get_repos()
        self.assertEqual(data["repos"], ["org/demo"])
        self.assertEqual(data["pinned_versions"], {"org/demo":"v1.0"})
        self.assertEqual(data["update_mode"], "ask")

    async def test_recover_invalid_json(self):
        self.path.write_bytes(b'{"repos":')
        await self.p._main()
        self.assertEqual(next(self.root.glob("settings-invalid-*.json")).read_bytes(), b'{"repos":')
        self.assertEqual(self.p.settings["update_mode"], "ask")

    async def test_partial_shutdown(self):
        await self.p._unload()
        await self.p._main()
        await self.p._unload()
        self.assertTrue(self.p.task.done())

    async def test_restart_once_after_final_approval(self):
        await self.p._main()
        self.p.settings.update(restart_pending=True, pending_updates=[{"repo":"org/demo"}])
        self.assertFalse((await self.p.claim_ui_restart())["success"])
        self.p.settings["pending_updates"].clear()
        results = await asyncio.gather(self.p.claim_ui_restart(), self.p.claim_ui_restart())
        self.assertEqual(sum(r["success"] for r in results),1)

    async def test_failed_restart_write_can_retry(self):
        await self.p._main()
        self.p.settings["restart_pending"] = True
        with patch.object(self.p, "_save", side_effect=OSError("disk full")), self.assertRaises(OSError):
            await self.p.claim_ui_restart()
        self.assertTrue((await self.p.claim_ui_restart())["success"])

    async def test_inventory_runs_off_event_loop(self):
        await self.p._main()
        threads = []
        def inventory():
            threads.append(threading.get_ident())
            return []
        with patch.object(self.p, "_installed_plugins", inventory):
            self.p.release_status.update(repo="org/demo", running=True)
            await self.p.get_release_status()
            self.assertFalse(threads)
            await self.p.get_repos()
            self.assertNotEqual(threads[0], threading.get_ident())

    async def test_corrupt_plugin_and_history(self):
        folder = self.root / "plugins" / "test"
        folder.mkdir(parents=True)
        (folder/"package.json").write_text("null")
        (folder/"plugin.json").write_text("{}")
        self.path.write_text(json.dumps({"last_check":{"rows":[None,4],"result":{"errors":[None]}}}))
        await self.p._main()
        self.assertEqual((await self.p.get_repos())["installed"],[])
        self.assertEqual((await self.p.get_check_status())["rows"],[])

    async def test_concurrent_checks(self):
        await self.p._main()
        with patch.object(self.p, "check_updates", side_effect=asyncio.Event().wait):
            first = await self.p.start_check()
            second = await self.p.start_check()
            self.assertTrue(first["started"])
            self.assertFalse(second["started"])
            await self.p._unload()
