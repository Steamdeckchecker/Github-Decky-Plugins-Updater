import assert from "node:assert/strict";
import test from "node:test";
import {loaderCall} from "../src/bridge.ts";

const restart = "utilities/restart_webhelper";
test("Decky 4 popup uses main Steam window", async () => {
  globalThis.window = {opener:{DeckyBackend:{call: async route => route}}};
  assert.equal(await loaderCall(restart), restart);
});
test("local callable works even with inaccessible opener", async () => {
  globalThis.window = {get opener(){throw Error("blocked")}, DeckyBackend:{callable: path => async () => path}};
  assert.equal(await loaderCall(restart), restart);
});
test("never repeat a failed restart through the second window", async () => {
  let calls = 0;
  const backend = {call: async () => {calls++; throw Error("offline")}};
  globalThis.window = {DeckyBackend: backend, opener:{DeckyBackend: backend}};
  await assert.rejects(loaderCall(restart),/offline/);
  assert.equal(calls,1);
});
test("loader can reconnect after Steam starts", async () => {
  globalThis.window = {};
  await assert.rejects(loaderCall(restart),/unavailable/);
  window.DeckyBackend = {call: async () => "ok"};
  assert.equal(await loaderCall(restart),"ok");
});
