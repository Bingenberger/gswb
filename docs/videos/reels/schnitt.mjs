// Reine Rechenhilfen für die Reels: Schnitte auf den Takt legen, Ausschnitte im Hochformat wählen.

const QUELLE = { b: 1920, h: 1080 };
const VERHAELTNIS = 4 / 5; // Breite : Höhe des App-Ausschnitts im Reel
const MIN_BREITE = 640;

const r3 = (x) => Math.round(x * 1000) / 1000;

/** Nächster Schlag (in Sekunden ab Reel-Beginn); musikAb = Startpunkt im Musikstück. */
export function auf_schlag(sekunden, takt, musikAb = 0) {
  const periode = 60 / takt.bpm;
  // Schläge im Reel: erster + k·periode − musikAb, nur ab 0
  const basis = (((takt.erster - musikAb) % periode) + periode) % periode;
  const k = Math.max(0, Math.round((sekunden - basis) / periode));
  return r3(basis + k * periode);
}

/** 4:5-Ausschnitt, der den Zoom umschließt, mindestens MIN_BREITE breit und ganz im Bild. */
export function ausschnitt(zoom, quelle = QUELLE) {
  // Ohne Zoom: die ganze Höhe, mittig
  const z = zoom ?? { x: quelle.b / 2, y: 0, b: 0, h: quelle.h };
  let h = Math.max(z.h, z.b / VERHAELTNIS, MIN_BREITE / VERHAELTNIS);
  h = Math.min(h, quelle.h);
  const b = Math.round(h * VERHAELTNIS);
  h = Math.round(h);
  const mx = z.x + z.b / 2;
  const my = z.y + z.h / 2;
  const x = Math.round(Math.min(Math.max(mx - b / 2, 0), quelle.b - b));
  const y = Math.round(Math.min(Math.max(my - h / 2, 0), quelle.h - h));
  return { x, y, b, h };
}
