// Baut aus Aufnahme (szenen.json), Sprechertext und – falls vorhanden – Tonspuren den Zeitplan
// für Remotion (src/plaene/<name>.json) und die Untertiteldatei ../fertig/<name>.vtt.
// Ohne Ton wird die Sprechdauer geschätzt.
//
//   node vorbereiten.mjs 01-erstes-blatt
//
// Tonspuren (aus sprecher/sprechen.py) liegen in public/<name>/ton/{intro,<szene>,outro}.wav

import { execFileSync } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { kapitelmarken, saetze, vtt } from "./untertitel.mjs";

const FPS = 30;
const HIER = dirname(fileURLToPath(import.meta.url));
const VIDEOS = join(HIER, "..");
const WOERTER_PRO_SEKUNDE = 2.2; // ruhiges Sprechtempo, nur für die Schätzung ohne Ton
const VORLAUF = 0.4; // Sekunden Stille vor dem Sprechen
const NACHLAUF = 0.7; // Sekunden nach dem Sprechen
const MAX_TEMPO = 1.6; // Aufnahme höchstens so viel schneller abspielen, wenn sie länger ist als der Text

const name = process.argv[2];
if (!name) throw new Error("Aufruf: node vorbereiten.mjs <name>, z. B. 01-erstes-blatt");

const text = JSON.parse(readFileSync(join(VIDEOS, "sprecher", `${name}.json`), "utf8"));
const ausgabe = join(VIDEOS, "ausgabe", name);
const szenen = JSON.parse(readFileSync(join(ausgabe, "szenen.json"), "utf8"));
const geraet = JSON.parse(readFileSync(join(ausgabe, "geraet.json"), "utf8"));

const pub = join(HIER, "public", name);
mkdirSync(join(pub, "ton"), { recursive: true });
copyFileSync(join(ausgabe, "aufnahme.mp4"), join(pub, "aufnahme.mp4"));
// App-Symbol des Wörterbuchs für Titelkarten und Installationsgrafiken
copyFileSync(join(VIDEOS, "..", "..", "scripts", "offline", "pwa", "icon-512.png"), join(HIER, "public", "icon-512.png"));

function ton(id, satz) {
  const datei = join(pub, "ton", `${id}.wav`);
  if (existsSync(datei)) {
    const s = execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", datei]);
    return { datei: `${name}/ton/${id}.wav`, sekunden: parseFloat(String(s)) };
  }
  return { datei: null, sekunden: satz.split(/\s+/).length / WOERTER_PRO_SEKUNDE };
}

const f = (s) => Math.round(s * FPS);

function block(id, satz, minimum) {
  const t = ton(id, satz);
  return {
    id,
    ton: t.datei,
    geschaetzt: !t.datei,
    dauer: Math.max(f(minimum), f(VORLAUF + t.sekunden + NACHLAUF)),
    untertitel: saetze(satz, t.sekunden, VORLAUF, FPS),
  };
}

const fehlend = szenen.map((sz) => sz.id).filter((id) => !text.szenen[id]);
if (fehlend.length) throw new Error(`Kein Sprechertext für Szene(n): ${fehlend.join(", ")}`);
const ungenutzt = Object.keys(text.szenen).filter((id) => !szenen.some((sz) => sz.id === id));
if (ungenutzt.length) console.warn(`Sprechertext ohne Szene in der Aufnahme: ${ungenutzt.join(", ")}`);

const plan = {
  name,
  nummer: text.nummer,
  titel: text.titel,
  untertitel: text.untertitel ?? null,
  adresse: text.adresse ?? null,
  kontakt: text.kontakt ?? null,
  weiter: text.weiter,
  hinweis: text.hinweis ?? null,
  video: `${name}/aufnahme.mp4`,
  geraet,
  intro: block("intro", text.intro, 5),
  szenen: szenen.map((sz) => {
    const satz = text.szenen[sz.id];
    // Schnitt: Wartezeit innerhalb der Szene (z. B. auf ein PDF) wird übersprungen.
    const schnitt = sz.schnitt ? { ab: f(sz.schnitt.ab - sz.start), laenge: f(sz.schnitt.bis - sz.schnitt.ab) } : null;
    const lokal = (t) => {
      const x = f(t - sz.start);
      return schnitt && x >= schnitt.ab ? Math.max(schnitt.ab, x - schnitt.laenge) : x;
    };
    const netto = sz.ende - sz.start - (schnitt ? schnitt.laenge / FPS : 0);
    // Szenen mit viel Leerlauf (Tippen, Warten) bis MAX_TEMPO beschleunigen
    const sprechen = VORLAUF + ton(sz.id, satz).sekunden + NACHLAUF;
    const tempo = netto > sprechen ? Math.min(MAX_TEMPO, netto / sprechen) : 1;
    const anzeige = (t) => Math.round(lokal(t) / tempo);
    const b = block(sz.id, satz, netto / tempo);
    const bild = { von: f(sz.start), laenge: f(netto), schnitt, tempo: Math.round(tempo * 1000) / 1000 };
    const zoom = sz.zoom
      ? { ...sz.zoom, ab: anzeige(sz.zoom.ab), bis: sz.zoom.bis != null ? anzeige(sz.zoom.bis) : null }
      : null;
    let blatt = null;
    if (sz.bild) {
      copyFileSync(join(ausgabe, sz.bild.datei), join(pub, sz.bild.datei));
      blatt = { datei: `${name}/${sz.bild.datei}`, ab: anzeige(sz.bild.ab) };
    }
    return { ...b, art: "aufnahme", bild, zoom, blatt };
  }),
  outro: block("outro", text.outro, text.hinweis ? 7 : 5.5),
};
// Grafik-Szenen (ohne Aufnahme, z. B. Installationsschritte) hinter die letzte Aufnahmeszene
// desselben Kapitels (Präfix vor dem ersten Bindestrich) setzen, in der Reihenfolge des Sprechertexts.
for (const [id, satz] of Object.entries(text.grafiken ?? {})) {
  const kapitel = id.split("-")[0];
  let nach = -1;
  plan.szenen.forEach((sz, i) => { if (sz.id.split("-")[0] === kapitel) nach = i; });
  if (nach < 0) throw new Error(`Grafik ${id}: keine Aufnahmeszene im Kapitel ${kapitel}`);
  plan.szenen.splice(nach + 1, 0, { ...block(id, satz, 4), art: "grafik" });
}

// Kapitel: Startframe der jeweils ersten Szene
plan.kapitel = (text.kapitel ?? []).map((k) => {
  const i = plan.szenen.findIndex((sz) => sz.id === k.ab);
  if (i < 0) throw new Error(`Kapitel „${k.titel}“: Szene ${k.ab} fehlt`);
  return { titel: k.titel, szene: k.ab, frame: plan.intro.dauer + plan.szenen.slice(0, i).reduce((n, sz) => n + sz.dauer, 0) };
});

plan.dauer = plan.intro.dauer + plan.szenen.reduce((n, s) => n + s.dauer, 0) + plan.outro.dauer;

const plaene = join(HIER, "src", "plaene");
mkdirSync(plaene, { recursive: true });
writeFileSync(join(plaene, `${name}.json`), JSON.stringify(plan, null, 2) + "\n");

// Liste aller Pläne für Root.tsx – so muss niemand neue Videos von Hand eintragen.
const alle = readdirSync(plaene).filter((d) => d.endsWith(".json")).sort();
writeFileSync(
  join(plaene, "alle.ts"),
  "// Erzeugt von vorbereiten.mjs – nicht von Hand ändern.\n" +
    alle.map((d, i) => `import p${i} from "./${d}";\n`).join("") +
    `export const alle = [${alle.map((_, i) => `p${i}`).join(", ")}];\n`,
);

mkdirSync(join(VIDEOS, "fertig"), { recursive: true });
writeFileSync(join(VIDEOS, "fertig", `${name}.vtt`), vtt(plan, FPS));
if (plan.kapitel.length) writeFileSync(join(VIDEOS, "fertig", `${name}-kapitel.txt`), kapitelmarken(plan, FPS));

const geschaetzt = [plan.intro, ...plan.szenen, plan.outro].filter((b) => b.geschaetzt).map((b) => b.id);
console.log(
  `${name}: ${(plan.dauer / FPS).toFixed(1)} s` +
    (geschaetzt.length ? ` – ohne Ton (geschätzt): ${geschaetzt.join(", ")}` : " – alle Tonspuren vorhanden"),
);
