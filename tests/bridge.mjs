import assert from "node:assert/strict";
import test from "node:test";
import {hubCall, hubLoaded, hubPanel, loaderCall, transferable} from "../src/bridge.ts";
test("Decky 4 QAM popup and Hub RPC", async () => {
  globalThis.window = {opener: { DeckyPluginLoader: {hasPlugin: name => name === "DeckyHub",
    plugins: [{name:"DeckyHub", content:"panel"}]}, DeckyBackend: {call: async (...args) => args}}};
  assert.ok(hubLoaded());
  assert.equal(hubPanel(),"panel");
  assert.deepEqual(await hubCall("add_custom_repo","a/b"),["loader/call_plugin_method","DeckyHub","add_custom_repo","a/b"]);
});
test("local callable and disconnected loader", async () => {
  globalThis.window = {DeckyBackend:{callable: path => async () => path}};
  assert.equal(await loaderCall("utilities/restart_webhelper"),"utilities/restart_webhelper");
  globalThis.window = {};
  assert.equal(hubLoaded(),false);
  assert.equal(hubPanel(),null);
  await assert.rejects(loaderCall("test"));
});
test("case-insensitive transfer, self and companion excluded", () => {
  assert.deepEqual(transferable(["x/y","X/Y","a/b","invalid","mazillka/deckyhub-plugin",
    "Steamdeckchecker/Github-Decky-Plugins-Updater"],["A/B"]),["x/y"]);
});
