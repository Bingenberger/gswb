// Baut aus einem Reel-Plan (reels/plaene/<name>.json) den Zeitplan für Remotion
// (remotion/src/reels/<name>.json). Die Szenen stammen aus den Aufnahmen der Erklärvideos
// (ausgabe/<video>/aufnahme.mp4 + szenen.json); Schnitte fallen auf Schläge der Musik.
//
//   node reels/vorbereiten.mjs 1-meintest-du
//
// Plan:
// { "schlagzeile": "…", "musik": "datei.mp3", "musikAb": 0, "takt": { "bpm": 100, "erster": 0.58 } (optional),
//   "clips": [{ "video": "grundschul-woerterbuch", "szene": "k2-meintest", "von": 0, "bis": null,
//               "tempo": 2, "zeile": "…", "ausschnitt": null | "ganz" | {x,y,b} },
//             { "grafik": "ipad" | "android" | "pc", "dauer": 4, "zeile": "…" }] }
// Ein Clip mit "grafik" zeigt die nachgestellten Installationsschritte (remotion/src/Installation.tsx).

import { execFileSync } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { auf_schlag, ausschnitt } from "./schnitt.mjs";

const FPS = 30;
const ABSPANN = 3; // Sekunden
const HIER = dirname(fileURLToPath(import.meta.url));
const VIDEOS = join(HIER, "..");
const REMOTION = join(VIDEOS, "remotion");
const f = (s) => Math.round(s * FPS);

const name = process.argv[2];
if (!name) throw new Error("Aufruf: node reels/vorbereiten.mjs <name>, z. B. 1-meintest-du");
const plan = JSON.parse(readFileSync(join(HIER, "plaene", `${name}.json`), "utf8"));

// Musik und Takt
const musikQuelle = join(HIER, "musik", plan.musik);
if (!existsSync(musikQuelle)) throw new Error(`Musik fehlt: ${musikQuelle}`);
const musikDauer = parseFloat(
  String(execFileSync("ffprobe", ["-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", musikQuelle])),
);
// Fester Takt im Plan schlägt die Erkennung (takt.py misst nur die ersten 60 s)
const takt = plan.takt ?? JSON.parse(
  String(execFileSync("uv", ["run", "--project", VIDEOS, "python", join(HIER, "takt.py"), musikQuelle])),
);
const musikAb = plan.musikAb ?? 0;
const periode = 60 / takt.bpm;

// Aufnahmen bereitstellen (dieselben Dateien wie für das Erklärvideo)
const szenenVon = {};
function aufnahme(video) {
  const ordner = join(VIDEOS, "ausgabe", video);
  if (!existsSync(join(ordner, "aufnahme.mp4"))) {
    throw new Error(`Aufnahme fehlt: ${video} – erst aufnahme/video_woerterbuch.py ausführen`);
  }
  if (!szenenVon[video]) {
    szenenVon[video] = JSON.parse(readFileSync(join(ordner, "szenen.json"), "utf8"));
    const ziel = join(REMOTION, "public", video, "aufnahme.mp4");
    if (!existsSync(ziel)) {
      mkdirSync(dirname(ziel), { recursive: true });
      copyFileSync(join(ordner, "aufnahme.mp4"), ziel);
    }
  }
  return szenenVon[video];
}

// Größe der Aufnahme (geraet.json; ältere Aufnahmen ohne Datei: 1920×1080)
function quelle(video) {
  const datei = join(VIDEOS, "ausgabe", video, "geraet.json");
  if (!existsSync(datei)) return { b: 1920, h: 1080 };
  const g = JSON.parse(readFileSync(datei, "utf8"));
  return { b: g.breite, h: g.hoehe };
}

function bildausschnitt(angabe, szene, q) {
  if (angabe === "ganz") return ausschnitt(null, q);
  // Eigener Ausschnitt: nur x, y, b nötig – die Höhe ergibt sich aus 4:5
  if (angabe) return { x: angabe.x, y: angabe.y, b: angabe.b, h: Math.round(angabe.b * 1.25) };
  return ausschnitt(szene.zoom ?? null, q);
}

// Ende eines Clips fester Dauer auf den nächsten Schlag legen
function feste_dauer(dauer) {
  let ende = auf_schlag(t + dauer, takt, musikAb);
  if (ende <= t + periode / 2) ende = auf_schlag(t + periode, takt, musikAb);
  return ende;
}

let t = 0;
const clips = plan.clips.map((c) => {
  if (c.grafik) {
    if (!["ipad", "android", "pc"].includes(c.grafik)) throw new Error(`Grafik „${c.grafik}“ gibt es nicht`);
    const ende = feste_dauer(c.dauer ?? 4);
    const clip = { grafik: c.grafik, ab: f(t), laenge: f(ende) - f(t), zeile: c.zeile ?? null };
    t = ende;
    return clip;
  }
  const szene = aufnahme(c.video).find((s) => s.id === c.szene);
  if (!szene) throw new Error(`Szene „${c.szene}“ gibt es in ${c.video} nicht`);
  const von = szene.start + (c.von ?? 0);
  const bis = c.bis != null ? szene.start + c.bis : szene.ende;
  if (bis <= von) throw new Error(`${c.video}/${c.szene}: „bis“ liegt vor „von“`);
  // Ende auf den nächsten Schlag legen; das Tempo gleicht die Differenz aus
  let ende = auf_schlag(t + (bis - von) / (c.tempo ?? 1), takt, musikAb);
  if (ende <= t + periode / 2) ende = auf_schlag(t + periode, takt, musikAb);
  const clip = {
    video: `${c.video}/aufnahme.mp4`,
    von: f(von),
    ab: f(t),
    laenge: f(ende) - f(t),
    tempo: Math.round(((bis - von) / (ende - t)) * 1000) / 1000,
    ausschnitt: bildausschnitt(c.ausschnitt, szene, quelle(c.video)),
    quelle: quelle(c.video),
    zeile: c.zeile ?? null,
  };
  t = ende;
  return clip;
});
const abspannEnde = auf_schlag(t + ABSPANN, takt, musikAb);
const dauer = f(abspannEnde);

if (musikAb + abspannEnde > musikDauer) {
  throw new Error(`Musik zu kurz: ${musikDauer.toFixed(1)} s ab ${musikAb} s, Reel braucht ${abspannEnde.toFixed(1)} s`);
}

// Schläge (in Bildern) für Einblendungen im Takt
const schlaege = [];
for (let s = auf_schlag(0, takt, musikAb); s < abspannEnde; s += periode) schlaege.push(f(s));

const reel = {
  name,
  schlagzeile: plan.schlagzeile,
  musik: `reels/musik/${plan.musik}`,
  musikAb: f(musikAb),
  dauer,
  takt,
  schlaege,
  clips,
  abspann: { ab: f(t), laenge: dauer - f(t) },
};

copyFileSync(join(VIDEOS, "..", "..", "scripts", "offline", "pwa", "icon-512.png"), join(REMOTION, "public", "icon-512.png"));
mkdirSync(join(REMOTION, "public", "reels", "musik"), { recursive: true });
copyFileSync(musikQuelle, join(REMOTION, "public", "reels", "musik", plan.musik));
const ordner = join(REMOTION, "src", "reels");
mkdirSync(ordner, { recursive: true });
writeFileSync(join(ordner, `${name}.json`), JSON.stringify(reel, null, 2) + "\n");
const alle = readdirSync(ordner).filter((d) => d.endsWith(".json")).sort();
writeFileSync(
  join(ordner, "alle.ts"),
  "// Erzeugt von reels/vorbereiten.mjs – nicht von Hand ändern.\n" +
    alle.map((d, i) => `import r${i} from "./${d}";\n`).join("") +
    `export const alle = [${alle.map((_, i) => `r${i}`).join(", ")}];\n`,
);

const sekunden = dauer / FPS;
const hinweis = sekunden < 20 || sekunden > 35 ? " – außerhalb von 20–35 s!" : "";
console.log(`${name}: ${sekunden.toFixed(1)} s, ${clips.length} Clips, ${takt.bpm} BPM${hinweis}`);
