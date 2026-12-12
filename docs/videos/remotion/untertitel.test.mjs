import assert from "node:assert/strict";
import { test } from "node:test";
import { kapitelmarken, saetze, vtt } from "./untertitel.mjs";

const block = (id, dauer, untertitel) => ({ id, dauer, untertitel });
const plan = {
  intro: block("intro", 150, [{ text: "Hallo.", von: 12, bis: 60 }]),
  szenen: [
    block("a", 300, [
      { text: "Schreibe {a} + {b} = {=} – fertig ★", von: 12, bis: 120 },
      { text: "Dann „drucken“.", von: 120, bis: 200 },
    ]),
    block("b", 90, [{ text: "Kurz.", von: 12, bis: 80 }]),
  ],
  outro: block("outro", 165, [{ text: "Tschüss!", von: 12, bis: 100 }]),
};

const zeit = (s) => {
  const [h, m, rest] = s.split(":");
  return Number(h) * 3600 + Number(m) * 60 + Number(rest);
};
const cues = (text) =>
  text
    .split("\n\n")
    .slice(1)
    .filter(Boolean)
    .map((c) => {
      const [zeile, ...inhalt] = c.split("\n");
      const [von, bis] = zeile.split(" --> ");
      return { von, bis, text: inhalt.join("\n") };
    });

test("vtt beginnt mit WEBVTT und hat steigende Zeiten", () => {
  const text = vtt(plan, 30);
  assert.ok(text.startsWith("WEBVTT\n\n"));
  const liste = cues(text);
  assert.equal(liste.length, 5);
  let ende = 0;
  for (const c of liste) {
    assert.match(c.von, /^\d\d:\d\d:\d\d\.\d{3}$/);
    assert.match(c.bis, /^\d\d:\d\d:\d\d\.\d{3}$/);
    assert.ok(zeit(c.von) >= ende, `${c.von} vor ${ende}`);
    assert.ok(zeit(c.bis) > zeit(c.von));
    ende = zeit(c.bis);
  }
  // zweite Szene beginnt nach Intro (150) + Szene a (300) = 450 Frames = 15 s, Satz ab Frame 12
  assert.equal(liste[3].von, "00:00:15.400");
});

test("sonderzeichen bleiben erhalten", () => {
  assert.ok(vtt(plan, 30).includes("Schreibe {a} + {b} = {=} – fertig ★"));
  assert.ok(vtt(plan, 30).includes("Dann „drucken“."));
});

test("cues enden innerhalb ihres Abschnitts", () => {
  const lang = { ...plan, szenen: [block("x", 60, [{ text: "Zu lang.", von: 12, bis: 200 }])] };
  const liste = cues(vtt(lang, 30));
  // Intro 150 + Szene 60 = 210 Frames = 7 s
  assert.equal(liste[1].bis, "00:00:07.000");
});

test("saetze teilt an Satzenden", () => {
  const s = saetze("Eins. Zwei!", 2, 0.4, 30);
  assert.equal(s.length, 2);
  assert.deepEqual(s[0], { text: "Eins.", von: 12, bis: 42 });
  assert.equal(s[1].text, "Zwei!");
});

test("kapitelmarken: Einstieg bei 0, danach je Kapitel MM:SS", () => {
  const plan = { kapitel: [{ titel: "Suchen", frame: 150 }, { titel: "Wortseite", frame: 2000 }] };
  assert.equal(kapitelmarken(plan, 30), "00:00 Einstieg\n00:05 Suchen\n01:06 Wortseite\n");
});

test("kapitelmarken: erstes Kapitel bei 0 ersetzt den Einstieg", () => {
  const plan = { kapitel: [{ titel: "Los geht's", frame: 0 }, { titel: "Ende", frame: 3600 }] };
  assert.equal(kapitelmarken(plan, 30), "00:00 Los geht's\n02:00 Ende\n");
});
