import { loadFont } from "@remotion/google-fonts/SourceSans3";
import React from "react";
import {
  AbsoluteFill,
  Audio,
  Easing,
  Freeze,
  Img,
  interpolate,
  OffthreadVideo,
  Sequence,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

const { fontFamily } = loadFont("normal", { weights: ["400", "600", "700"], subsets: ["latin", "latin-ext"] });

// Farben wie in der App (apps/web/src/styles.css, workspace.css)
export const FARBE = {
  akzent: "#1f5fbf",
  akzentDunkel: "#143f80",
  akzentHell: "#dce7f7",
  hintergrund: "#f4f5f7",
  text: "#1a1a1a",
  koralle: "#ef6f6c",
  mint: "#47b39d",
  zoomRahmen: "#f5a623",
};

type Untertitel = { text: string; von: number; bis: number };
type Block = { id: string; ton: string | null; dauer: number; untertitel: Untertitel[] };
type Szene = Block & {
  bild: { von: number; laenge: number; tempo?: number; schnitt?: { ab: number; laenge: number } | null };
  zoom: { x: number; y: number; b: number; h: number; ab: number; bis?: number | null } | null;
  blatt?: { datei: string; ab: number } | null;
};
export type Plan = {
  name: string;
  nummer: number | string;
  titel: string;
  weiter: string;
  hinweis?: string | null;
  video: string;
  geraet?: { geraet: "desktop" | "ipad"; breite: number; hoehe: number };
  intro: Block;
  szenen: Szene[];
  outro: Block;
  dauer: number;
};

// abgen-Schriftzug wie in der App: „ab“ in Koralle, „gen“ in Mint
const Logo: React.FC<{ groesse: number }> = ({ groesse }) => (
  <span style={{ fontSize: groesse, fontWeight: 800, letterSpacing: "-0.04em", lineHeight: 1 }}>
    <span style={{ color: FARBE.koralle }}>ab</span>
    <span style={{ color: FARBE.mint }}>gen</span>
  </span>
);

// ------------------------------------------------------------------ Untertitel

const Untertitelzeile: React.FC<{ zeilen: Untertitel[] }> = ({ zeilen }) => {
  const frame = useCurrentFrame();
  const aktiv = zeilen.find((z) => frame >= z.von && frame < z.bis + 6) ?? null;
  if (!aktiv) return null;
  const ein = interpolate(frame, [aktiv.von, aktiv.von + 6], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 56, pointerEvents: "none" }}>
      <div
        style={{
          maxWidth: 1500,
          padding: "16px 32px",
          borderRadius: 14,
          background: "rgba(16, 20, 28, 0.86)",
          color: "white",
          fontFamily,
          fontSize: 44,
          fontWeight: 600,
          lineHeight: 1.3,
          textAlign: "center",
          opacity: ein,
          boxShadow: "0 8px 30px rgba(0,0,0,.25)",
        }}
      >
        {aktiv.text}
      </div>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ Intro / Outro

const Titelkarte: React.FC<{ plan: Plan; block: Block; art: "intro" | "outro" }> = ({ plan, block, art }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const auf = spring({ frame, fps, config: { damping: 200 } });
  const y = interpolate(auf, [0, 1], [40, 0]);
  const aus = interpolate(frame, [block.dauer - 12, block.dauer], [1, 0], { extrapolateLeft: "clamp" });
  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(circle at 25% 20%, #2f74d6 0%, ${FARBE.akzent} 45%, ${FARBE.akzentDunkel} 100%)`,
        fontFamily,
        color: "white",
        justifyContent: "center",
        paddingLeft: 160,
        opacity: art === "intro" ? aus : 1,
      }}
    >
      <div style={{ transform: `translateY(${y}px)`, opacity: auf }}>
        <div style={{ display: "flex", alignItems: "center", gap: 24, fontSize: 40, fontWeight: 600 }}>
          <span style={{ background: "white", borderRadius: 14, padding: "8px 18px" }}>
            <Logo groesse={52} />
          </span>
          <span style={{ opacity: 0.9 }}>Erklärvideo {plan.nummer}</span>
        </div>
        {art === "intro" ? (
          <h1 style={{ fontSize: 104, lineHeight: 1.05, margin: "36px 0 0", fontWeight: 700, maxWidth: 1500 }}>{plan.titel}</h1>
        ) : (
          <>
            <h1 style={{ fontSize: 104, lineHeight: 1.05, margin: "36px 0 0", fontWeight: 700 }}>Geschafft!</h1>
            <p style={{ fontSize: 56, margin: "32px 0 0", fontWeight: 600, color: FARBE.akzentHell }}>{plan.weiter}</p>
            <p style={{ fontSize: 38, margin: "56px 0 0", opacity: 0.8 }}>Alles zum Nachlesen: Hilfe (F1) in abgen</p>
            {plan.hinweis && <p style={{ fontSize: 28, margin: "28px 0 0", opacity: 0.7 }}>{plan.hinweis}</p>}
          </>
        )}
      </div>
      {block.ton && <Sequence from={Math.round(0.4 * 30)}><Audio src={staticFile(block.ton)} /></Sequence>}
      <Untertitelzeile zeilen={block.untertitel} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ Bildschirmszene

const BREITE = 1920;
const HOEHE = 1080;

// Wo der aufgenommene Bildschirm im Video liegt (x, y, Breite, Höhe) und wie stark er skaliert ist
type Schirm = { x: number; y: number; b: number; h: number; k: number; ipad: boolean };
function schirm(plan: Plan): Schirm {
  const g = plan.geraet ?? { geraet: "desktop", breite: 1920, hoehe: 1080 };
  if (g.geraet !== "ipad") return { x: 0, y: 0, b: BREITE, h: HOEHE, k: BREITE / g.breite, ipad: false };
  // Bildschirmhöhe des iPads im Video: Rahmen endet oberhalb der Untertitel (ab etwa y = 880)
  const h = 760;
  const b = Math.round((h * g.breite) / g.hoehe);
  return { x: Math.round((BREITE - b) / 2), y: 80, b, h, k: h / g.hoehe, ipad: true };
}

const IpadRahmen: React.FC<{ s: Schirm; children: React.ReactNode }> = ({ s, children }) => {
  const rand = 34;
  return (
    <AbsoluteFill style={{ background: `radial-gradient(circle at 30% 20%, #eef1f6 0%, #d3d9e3 100%)` }}>
      <div
        style={{
          position: "absolute",
          left: s.x - rand,
          top: s.y - rand,
          width: s.b + 2 * rand,
          height: s.h + 2 * rand,
          borderRadius: 52,
          background: "#1d1f1e",
          boxShadow: "0 30px 80px rgba(0,0,0,.35), inset 0 0 0 3px #3a3d3b",
        }}
      />
      <div style={{ position: "absolute", left: s.x, top: s.y, width: s.b, height: s.h, borderRadius: 18, overflow: "hidden", background: "white" }}>
        {children}
      </div>
    </AbsoluteFill>
  );
};

const Bildschirmszene: React.FC<{ plan: Plan; szene: Szene }> = ({ plan, szene }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const sch = schirm(plan);
  // Aufnahme ggf. beschleunigt; nach ihrem Ende bleibt das letzte Bild stehen
  let bildFrame = Math.min(Math.floor(frame * (szene.bild.tempo ?? 1)), szene.bild.laenge - 1);
  const schnitt = szene.bild.schnitt;
  if (schnitt && bildFrame >= schnitt.ab) bildFrame += schnitt.laenge; // Wartezeit überspringen

  let scale = 1;
  let tx = 0;
  let ty = 0;
  if (szene.zoom) {
    const z = szene.zoom;
    const rein = spring({ frame: frame - z.ab, fps, config: { damping: 200 }, durationInFrames: 22 });
    // Herauszoomen ab „bis“ (zoom_aus in der Aufnahme), sonst zum Szenenende
    const rausAb = z.bis != null ? Math.min(z.bis, szene.dauer - 14) : szene.dauer - 14;
    const raus = interpolate(frame, [rausAb, rausAb + 14], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.inOut(Easing.cubic),
    });
    const k = rein * (1 - raus);
    // Ausschnitt (in Videopixeln der Aufnahme) auf das fertige Bild umrechnen
    const zb = z.b * sch.k;
    const zh = z.h * sch.k;
    // Ausschnitt mit etwas Rand einpassen, Seitenverhältnis wahren, nicht über 2,2-fach
    const ziel = Math.min(sch.ipad ? 1.7 : 2.2, Math.min(BREITE / (zb * 1.12), HOEHE / (zh * 1.25)));
    scale = 1 + (ziel - 1) * k;
    const cx = sch.x + z.x * sch.k + zb / 2;
    const cy = sch.y + z.y * sch.k + zh / 2;
    // Mittelpunkt des Ausschnitts zur Bildmitte schieben, ohne über den Rand hinauszuschauen
    const maxX = (BREITE * (scale - 1)) / 2;
    const maxY = (HOEHE * (scale - 1)) / 2;
    tx = Math.max(-maxX, Math.min(maxX, (BREITE / 2 - cx) * scale));
    ty = Math.max(-maxY, Math.min(maxY, (HOEHE / 2 - cy) * scale - 40 * k));
  }

  const video = (
    <Freeze frame={bildFrame}>
      <OffthreadVideo src={staticFile(plan.video)} trimBefore={szene.bild.von} muted
        style={{ width: "100%", height: "100%" }} />
    </Freeze>
  );
  return (
    <AbsoluteFill style={{ backgroundColor: FARBE.hintergrund, overflow: "hidden" }}>
      <AbsoluteFill style={{ transform: `translate(${tx}px, ${ty}px) scale(${scale})`, transformOrigin: "50% 50%" }}>
        {sch.ipad ? <IpadRahmen s={sch}>{video}</IpadRahmen> : video}
      </AbsoluteFill>
      {szene.blatt && <Blatt datei={szene.blatt.datei} ab={szene.blatt.ab} ende={szene.dauer} />}
      {szene.ton && <Sequence from={Math.round(0.4 * 30)}><Audio src={staticFile(szene.ton)} /></Sequence>}
      <Untertitelzeile zeilen={szene.untertitel} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ Eingeblendetes Blatt (PDF-Seite)

const Blatt: React.FC<{ datei: string; ab: number; ende: number }> = ({ datei, ab, ende }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (frame < ab) return null;
  const rein = spring({ frame: frame - ab, fps, config: { damping: 200 }, durationInFrames: 20 });
  const raus = interpolate(frame, [ende - 12, ende], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const k = rein * (1 - raus);
  return (
    <AbsoluteFill style={{ backgroundColor: `rgba(16, 20, 28, ${0.55 * k})`, justifyContent: "center", alignItems: "center" }}>
      <Img
        src={staticFile(datei)}
        style={{
          height: 940,
          transform: `translateY(${(1 - k) * 120}px) rotate(${(1 - k) * 2 - 0.6}deg)`,
          opacity: k,
          borderRadius: 4,
          boxShadow: "0 24px 60px rgba(0,0,0,.45)",
          background: "white",
        }}
      />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ Fortschritt

const Fortschritt: React.FC<{ gesamt: number }> = ({ gesamt }) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ justifyContent: "flex-end", pointerEvents: "none" }}>
      <div style={{ height: 8, width: `${(frame / gesamt) * 100}%`, background: FARBE.zoomRahmen }} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ Ganzes Video

export const Erklaervideo: React.FC<{ plan: Plan }> = ({ plan }) => {
  let von = 0;
  const teile: React.ReactNode[] = [];
  teile.push(
    <Sequence key="intro" from={von} durationInFrames={plan.intro.dauer} name="Intro">
      <Titelkarte plan={plan} block={plan.intro} art="intro" />
    </Sequence>,
  );
  von += plan.intro.dauer;
  for (const sz of plan.szenen) {
    teile.push(
      <Sequence key={sz.id} from={von} durationInFrames={sz.dauer} name={sz.id}>
        <Bildschirmszene plan={plan} szene={sz} />
      </Sequence>,
    );
    von += sz.dauer;
  }
  teile.push(
    <Sequence key="outro" from={von} durationInFrames={plan.outro.dauer} name="Outro">
      <Titelkarte plan={plan} block={plan.outro} art="outro" />
    </Sequence>,
  );
  return (
    <AbsoluteFill style={{ backgroundColor: "black" }}>
      {teile}
      <Sequence from={plan.intro.dauer} durationInFrames={plan.dauer - plan.intro.dauer - plan.outro.dauer}>
        <Fortschritt gesamt={plan.dauer - plan.intro.dauer - plan.outro.dauer} />
      </Sequence>
    </AbsoluteFill>
  );
};
