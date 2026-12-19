import { test } from "node:test";
import assert from "node:assert/strict";
import { auf_schlag, ausschnitt } from "./schnitt.mjs";

const takt = { bpm: 120, erster: 0.1 }; // Schläge bei 0,1 / 0,6 / 1,1 …

test("auf_schlag rastet auf den nächsten Schlag", () => {
  assert.equal(auf_schlag(0.95, takt), 1.1);
  assert.equal(auf_schlag(0.8, takt), 0.6);
  assert.equal(auf_schlag(0, takt), 0.1);
});

test("auf_schlag mit Musikversatz: Schläge zählen ab Musikstart", () => {
  // Musik ab 0,3 s im Stück → Schläge im Reel bei 0,3 / 0,8 …
  assert.equal(auf_schlag(0.7, takt, 0.3), 0.8);
});

test("ausschnitt ohne Zoom: mittiges 4:5 über die volle Höhe", () => {
  assert.deepEqual(ausschnitt(null), { x: 528, y: 0, b: 864, h: 1080 });
});

test("ausschnitt umschließt den Zoom im Verhältnis 4:5", () => {
  const a = ausschnitt({ x: 800, y: 400, b: 400, h: 200 });
  assert.equal(a.b / a.h, 0.8);
  assert.ok(a.b >= 640);
  assert.ok(a.x <= 800 && a.x + a.b >= 1200 && a.y <= 400 && a.y + a.h >= 600);
});

test("ausschnitt am Rand wird ins Bild geschoben", () => {
  for (const zoom of [{ x: 0, y: 0, b: 300, h: 100 }, { x: 1800, y: 1000, b: 120, h: 80 }]) {
    const a = ausschnitt(zoom);
    assert.ok(a.x >= 0 && a.y >= 0 && a.x + a.b <= 1920 && a.y + a.h <= 1080, JSON.stringify(a));
  }
});

test("sehr breiter Zoom: höchstens volle Höhe, Mitte bleibt erhalten", () => {
  const a = ausschnitt({ x: 0, y: 0, b: 1600, h: 150 });
  assert.deepEqual([a.b, a.h], [864, 1080]);
  assert.equal(a.x, 800 - 432);
});

test("Hochformat-Aufnahme (864×1080): „ganz“ zeigt die ganze Aufnahme", () => {
  assert.deepEqual(ausschnitt(null, { b: 864, h: 1080 }), { x: 0, y: 0, b: 864, h: 1080 });
});
