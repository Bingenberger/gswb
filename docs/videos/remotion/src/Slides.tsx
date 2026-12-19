// Quadratische Instagram-Slides (Karussell, 1080×1080) zur Vorstellung des Wörterbuchs.
// Bilder: slides/bilder.py (Bildschirmfotos der Pages-Fassung). Rendern: slides/rendern.sh.
import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { AppSymbol, FARBE, textSchrift, titelSchrift } from "./Erklaervideo";
import { ADRESSE, KONTO } from "./Reel";

type Slide =
  | { art: "titel"; kopf?: string; zeile?: string; fuss?: string }
  | { art: "bild"; titel: string; text: string; bild: string; bildBreite?: number }
  | { art: "schluss" };

export const SLIDES: Slide[] = [
  { art: "titel" },
  {
    art: "bild",
    titel: "Für Klasse 1 bis 4",
    text: "Über 11.500 Wörter, fast 9.000 mit Bild – mit Silbenbögen und kindgerechter Erklärung, zum Lesen und Vorlesen.",
    bild: "slides/wort.png",
  },
  {
    art: "bild",
    titel: "Findet auch „Fahrad“",
    text: "Falsch geschrieben oder gebeugt? Das Wörterbuch führt trotzdem zum richtigen Wort.",
    bild: "slides/suche.png",
    bildBreite: 860,
  },
  {
    art: "bild",
    titel: "Rechtschreibung verstehen",
    text: "Zu jedem Wort die passenden Strategien nach FRESCH – mit einem Tipp genau für dieses Wort.",
    bild: "slides/strategien.png",
  },
  {
    art: "bild",
    titel: "Grundwortschatz NRW",
    text: "Alle Wörter des Grundwortschatzes, filterbar nach Klasse 1/2 und 3/4. Dazu Übersetzungen in vier Sprachen.",
    bild: "slides/gws.png",
  },
  { art: "schluss" },
];

// Satz „neu“: was seit der ersten Vorstellung dazugekommen ist (Dezember 2026)
export const SLIDES_NEU: Slide[] = [
  { art: "titel", kopf: "Neu im\nWörterbuch", zeile: "Doppelt so viele Wörter,\nWortfelder für den Aufsatz", fuss: "kostenlos · ohne Anmeldung · als App" },
  {
    art: "bild",
    titel: "Über 11.500 Wörter",
    text: "Doppelt so viele wie bisher – und fast 9.000 davon mit Bild. Vom Schnabeltier bis zum Leuchtturm.",
    bild: "slides/neu-schnabeltier.png",
    bildBreite: 620,
  },
  {
    art: "bild",
    titel: "Statt „sagen“ …",
    text: "Wortfelder für den Aufsatz: flüstern, rufen, erwidern, jammern – nach Bedeutung sortiert. Auch für gehen, sehen, schön, gut und mehr.",
    bild: "slides/neu-wortfeld.png",
  },
  {
    art: "bild",
    titel: "Wörter wie „gehen“",
    text: "Jede Wortseite zeigt, welche Wörter Ähnliches bedeuten – und führt zum passenden Aufsatz-Wortfeld.",
    bild: "slides/neu-woerter-wie.png",
    bildBreite: 620,
  },
  {
    art: "bild",
    titel: "arm oder Arm?",
    text: "Gibt es ein Wort klein und groß geschrieben, fragt das Wörterbuch nach, welches gemeint ist.",
    bild: "slides/neu-arm.png",
    bildBreite: 900,
  },
  { art: "schluss" },
];

export const SAETZE: Record<string, Slide[]> = { slide: SLIDES, neu: SLIDES_NEU };

const Seitenzahl: React.FC<{ nr: number; von: number; hell?: boolean }> = ({ nr, von, hell }) => (
  <div style={{ position: "absolute", right: 56, bottom: 48, fontFamily: textSchrift, fontSize: 30, fontWeight: 600,
    color: hell ? "rgba(255,255,255,.75)" : FARBE.tinteHell }}>
    {nr} / {von}{nr < von ? "  →" : ""}
  </div>
);

const Marke: React.FC<{ hell?: boolean }> = ({ hell }) => (
  <div style={{ display: "inline-flex", alignItems: "center", gap: 16, fontFamily: titelSchrift, fontSize: 34, fontWeight: 700,
    color: hell ? "white" : FARBE.tinte }}>
    <AppSymbol groesse={58} />
    Grundschul-Wörterbuch
  </div>
);

const dunkel = `radial-gradient(circle at 25% 20%, ${FARBE.tinteHell} 0%, ${FARBE.tinte} 60%, #1a2333 100%)`;
const hell = `linear-gradient(135deg, ${FARBE.aprikose} 0%, ${FARBE.papier} 45%, ${FARBE.periwinkleHell} 100%)`;

const mitUmbruch = (text: string) => text.split("\n").flatMap((t, i) => (i ? [<br key={i} />, t] : [t]));

const Titel: React.FC<{ s: Extract<Slide, { art: "titel" }>; von: number }> = ({ s, von }) => (
  <AbsoluteFill style={{ background: dunkel, padding: 90, justifyContent: "center", color: "white", fontFamily: textSchrift }}>
    <AppSymbol groesse={180} />
    <div style={{ fontFamily: titelSchrift, fontSize: 112, fontWeight: 700, lineHeight: 1.02, marginTop: 56 }}>
      {mitUmbruch(s.kopf ?? "Das Grundschul-\nWörterbuch")}
    </div>
    <div style={{ fontSize: 44, fontWeight: 600, marginTop: 36, color: FARBE.pfirsich, lineHeight: 1.25 }}>
      {mitUmbruch(s.zeile ?? "Nachschlagen mit Silben, Vorlesen\nund Rechtschreibstrategien")}
    </div>
    <div style={{ fontSize: 34, marginTop: 44, opacity: 0.85 }}>{s.fuss ?? "kostenlos · ohne Anmeldung · als App"}</div>
    <Seitenzahl nr={1} von={von} hell />
  </AbsoluteFill>
);

const Bild: React.FC<{ s: Extract<Slide, { art: "bild" }>; nr: number; von: number }> = ({ s, nr, von }) => (
  <AbsoluteFill style={{ background: hell, padding: "64px 70px", fontFamily: textSchrift, color: FARBE.tinte }}>
    <Marke />
    <div style={{ fontFamily: titelSchrift, fontSize: 74, fontWeight: 700, lineHeight: 1.05, marginTop: 40 }}>{s.titel}</div>
    <div style={{ fontSize: 34, lineHeight: 1.35, marginTop: 20, maxWidth: 900 }}>{s.text}</div>
    <div style={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center", marginTop: 28, minHeight: 0 }}>
      <Img
        src={staticFile(s.bild)}
        style={{ maxWidth: s.bildBreite ?? 940, maxHeight: "100%", objectFit: "contain", borderRadius: 28,
          boxShadow: "0 24px 60px rgba(36,48,66,.22)", background: "white" }}
      />
    </div>
    <div style={{ height: 40 }} />
    <Seitenzahl nr={nr} von={von} />
  </AbsoluteFill>
);

const Schluss: React.FC<{ von: number }> = ({ von }) => (
  <AbsoluteFill style={{ background: dunkel, padding: 90, justifyContent: "center", alignItems: "center", textAlign: "center",
    color: "white", fontFamily: textSchrift }}>
    <AppSymbol groesse={170} />
    <div style={{ fontFamily: titelSchrift, fontSize: 84, fontWeight: 700, lineHeight: 1.05, marginTop: 50 }}>
      Als App – auch<br />ohne Internet
    </div>
    <div style={{ fontSize: 36, lineHeight: 1.35, marginTop: 30, opacity: 0.9 }}>
      Auf iPad, Android-Tablet, PC und Chromebook installieren.<br />Oder als eine Datei für Moodle.
    </div>
    <div style={{ fontSize: 52, fontWeight: 800, marginTop: 50, background: "rgba(255,255,255,0.16)", borderRadius: 20, padding: "14px 36px" }}>
      {ADRESSE}
    </div>
    <div style={{ fontSize: 38, fontWeight: 600, marginTop: 30, color: FARBE.pfirsich }}>{KONTO}</div>
    <Seitenzahl nr={von} von={von} hell />
  </AbsoluteFill>
);

export const InstaSlide: React.FC<{ nr: number; satz?: string }> = ({ nr, satz = "slide" }) => {
  const liste = SAETZE[satz];
  const s = liste[nr - 1];
  if (s.art === "titel") return <Titel s={s} von={liste.length} />;
  if (s.art === "schluss") return <Schluss von={liste.length} />;
  return <Bild s={s} nr={nr} von={liste.length} />;
};
