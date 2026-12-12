// Quadratische Instagram-Slides (Karussell, 1080×1080) zur Vorstellung des Wörterbuchs.
// Bilder: slides/bilder.py (Bildschirmfotos der Pages-Fassung). Rendern: slides/rendern.sh.
import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { AppSymbol, FARBE, textSchrift, titelSchrift } from "./Erklaervideo";
import { ADRESSE, KONTO } from "./Reel";

type Slide =
  | { art: "titel" }
  | { art: "bild"; titel: string; text: string; bild: string; bildBreite?: number }
  | { art: "schluss" };

export const SLIDES: Slide[] = [
  { art: "titel" },
  {
    art: "bild",
    titel: "Für Klasse 1 bis 4",
    text: "Über 5.700 Wörter mit Bild, Silbenbögen und kindgerechter Erklärung – zum Lesen und Vorlesen.",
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

const Seitenzahl: React.FC<{ nr: number; hell?: boolean }> = ({ nr, hell }) => (
  <div style={{ position: "absolute", right: 56, bottom: 48, fontFamily: textSchrift, fontSize: 30, fontWeight: 600,
    color: hell ? "rgba(255,255,255,.75)" : FARBE.tinteHell }}>
    {nr} / {SLIDES.length}{nr < SLIDES.length ? "  →" : ""}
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

const Titel: React.FC = () => (
  <AbsoluteFill style={{ background: dunkel, padding: 90, justifyContent: "center", color: "white", fontFamily: textSchrift }}>
    <AppSymbol groesse={180} />
    <div style={{ fontFamily: titelSchrift, fontSize: 112, fontWeight: 700, lineHeight: 1.02, marginTop: 56 }}>
      Das Grundschul-<br />Wörterbuch
    </div>
    <div style={{ fontSize: 44, fontWeight: 600, marginTop: 36, color: FARBE.pfirsich, lineHeight: 1.25 }}>
      Nachschlagen mit Silben, Vorlesen<br />und Rechtschreibstrategien
    </div>
    <div style={{ fontSize: 34, marginTop: 44, opacity: 0.85 }}>kostenlos · ohne Anmeldung · als App</div>
    <Seitenzahl nr={1} hell />
  </AbsoluteFill>
);

const Bild: React.FC<{ s: Extract<Slide, { art: "bild" }>; nr: number }> = ({ s, nr }) => (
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
    <Seitenzahl nr={nr} />
  </AbsoluteFill>
);

const Schluss: React.FC = () => (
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
    <Seitenzahl nr={SLIDES.length} hell />
  </AbsoluteFill>
);

export const InstaSlide: React.FC<{ nr: number }> = ({ nr }) => {
  const s = SLIDES[nr - 1];
  if (s.art === "titel") return <Titel />;
  if (s.art === "schluss") return <Schluss />;
  return <Bild s={s} nr={nr} />;
};
