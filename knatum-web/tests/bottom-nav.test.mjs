import { readFile } from "node:fs/promises";
import test from "node:test";
import assert from "node:assert/strict";
import { JSDOM } from "jsdom";

const script = await readFile(new URL("../app/static/bottom-nav.js", import.meta.url), "utf8");

function dashboard() {
  return new JSDOM(`<!doctype html><html><body>
    <div class="fixed bottom-4">
      <div role="tablist" aria-orientation="horizontal" class="relative flex rounded-full bg-dock-gradient py-6 px-1.5 backdrop-blur-2xl ring-white/6">
        <a role="tab" id="radix-home" aria-controls="radix-home-panel" aria-selected="true" data-state="active" href="/"><span>Home</span></a>
        <a role="tab" id="radix-insights" aria-controls="radix-insights-panel" aria-selected="false" data-state="inactive" href="/insights"><span>Insights</span></a>
        <a role="tab" id="radix-settings" aria-controls="radix-settings-panel" aria-selected="false" data-state="inactive" href="/settings"><span>Settings</span></a>
      </div>
    </div>
  </body></html>`, { runScripts: "outside-only", url: "http://umbrel.local/" });
}

test("adds three styled external links without cloning or changing Radix tabs", () => {
  const dom = dashboard();
  const { window } = dom;
  const root = window.document.querySelector('[role="tablist"]');
  const originalTabs = Array.from(root.querySelectorAll(':scope > [role="tab"]'));
  const originalIds = originalTabs.map(tab => tab.id);

  window.eval(script);

  assert.deepEqual(
    Array.from(root.querySelectorAll(':scope > [role="tab"]')).map(tab => tab.textContent.trim()),
    ["Home", "Insights", "Settings"]
  );
  assert.deepEqual(originalTabs.map(tab => tab.id), originalIds);
  assert.equal(root.querySelectorAll('[role="tab"]').length, 3);

  const expected = [
    ["datum", "/datum/", "Datum"],
    ["wallet", "/wallet#watch", "Watch-only wallet"],
    ["signer", "/wallet#signer", "Offline signer"]
  ];
  for (const [key, href, alt] of expected) {
    const link = root.querySelector('[data-knatum-native-link="' + key + '"]');
    assert.ok(link, key + " link is present");
    assert.equal(link.getAttribute("href"), href);
    assert.equal(link.querySelector("img").getAttribute("alt"), alt);
    assert.equal(link.closest('[role="none"]').getAttribute("role"), "none");
    assert.equal(link.hasAttribute("aria-controls"), false);
    assert.equal(link.hasAttribute("id"), false);
  }

  const ids = Array.from(window.document.querySelectorAll("[id]"), node => node.id);
  assert.equal(new Set(ids).size, ids.length, "no duplicate DOM ids");
  dom.window.close();
});

test("is idempotent when the adapter is executed more than once", () => {
  const dom = dashboard();
  dom.window.eval(script);
  dom.window.eval(script);
  const root = dom.window.document.querySelector('[role="tablist"]');
  assert.equal(root.querySelectorAll('[data-knatum-native-link="datum"]').length, 1);
  assert.equal(root.querySelectorAll('[data-knatum-native-link="wallet"]').length, 1);
  assert.equal(root.querySelectorAll('[data-knatum-native-link="signer"]').length, 1);
  assert.equal(root.querySelectorAll('[role="tab"]').length, 3);
  dom.window.close();
});
