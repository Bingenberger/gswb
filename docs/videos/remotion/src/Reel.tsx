// Instagram-Reel im Hochformat: Schlagzeile oben, App-Ausschnitt (4:5) in der Mitte, Abspann mit
// App-Symbol, Adresse und Konto. Schnitte und Einblendungen fallen auf Schläge der Musik (reels/vorbereiten.mjs).
import React from "react";
import { AppSymbol, FARBE as WB, textSchrift, titelSchrift } from "./Erklaervideo";
import { InstallationsGeraet } from "./Installation";
import {
  AbsoluteFill,
  Audio,
  Freeze,
  interpolate,
  OffthreadVideo,
  Sequence,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

const fontFamily = textSchrift;
const FARBE = {
  akzent: WB.tinteHell,
  akzentDunkel: WB.tinte,
  koralle: WB.pfirsich,
};
export const ADRESSE = "bingenberger.github.io/gswb";
export const KONTO = "@herrnfoerster";

const KARTE = { x: 100, y: 560, b: 880, h: 1100 }; // 4:5

type Ausschnitt = { x: number; y: number; b: number; h: number };
type Clip =
  | { video: string; von: number; ab: number; laenge: number; tempo: number; ausschnitt: Ausschnitt; zeile: string | null;
      quelle?: { b: number; h: number } }
  | { grafik: "ipad" | "android" | "pc"; ab: number; laenge: number; zeile: string | null };
export type ReelPlan = {
  name: string;
  schlagzeile: string;
  musik: string;
  musikAb: number;
  dauer: number;
  schlaege: number[];
  clips: Clip[];
  abspann: { ab: number; laenge: number };
};

const Logo: React.FC<{ groesse: number }> = ({ groesse }) => (
  <span style={{ display: "inline-flex", alignItems: "center", gap: groesse * 0.3, fontFamily: titelSchrift, fontSize: groesse * 0.62,
    fontWeight: 700, color: WB.tinte, lineHeight: 1 }}>
    <AppSymbol groesse={groesse} />
    Grundschul-Wörterbuch
  </span>
);

const Pille: React.FC<{ children: React.ReactNode; groesse: number }> = ({ children, groesse }) => (
  <div style={{ background: "white", borderRadius: 999, padding: `${groesse * 0.22}px ${groesse * 0.5}px`,
    display: "inline-flex", boxShadow: "0 8px 24px rgba(0,0,0,0.18)" }}>
    {children}
  </div>
);

// Leichtes Pochen im Takt (für die Karte)
function puls(frame: number, schlaege: number[]): number {
  const letzter = [...schlaege].reverse().find((s) => s <= frame);
  if (letzter == null) return 0;
  return Math.max(0, 1 - (frame - letzter) / 8);
}

// Nachgestellte Installation, auf die 4:5-Karte eingepasst
const GrafikKarte: React.FC<{ art: "ipad" | "android" | "pc"; laenge: number }> = ({ art, laenge }) => (
  <div style={{ width: KARTE.b, height: KARTE.h, overflow: "hidden", position: "relative",
    background: `linear-gradient(135deg, ${WB.aprikose} 0%, ${WB.papier} 45%, ${WB.periwinkleHell} 100%)` }}>
    <InstallationsGeraet art={art} dauer={laenge} breite={KARTE.b} hoehe={KARTE.h} />
  </div>
);

const ClipBild: React.FC<{ clip: Extract<Clip, { video: string }> }> = ({ clip }) => {
  const frame = useCurrentFrame();
  const a = clip.ausschnitt;
  const k = KARTE.b / a.b;
  return (
    <div style={{ width: KARTE.b, height: KARTE.h, overflow: "hidden", position: "relative", background: "#fdf7f0" }}>
      <div style={{ position: "absolute", left: -a.x * k, top: -a.y * k, width: (clip.quelle?.b ?? 1920) * k,
        height: (clip.quelle?.h ?? 1080) * k }}>
        <Freeze frame={Math.round(frame * clip.tempo)}>
          <OffthreadVideo src={staticFile(clip.video)} trimBefore={clip.von} muted style={{ width: "100%", height: "100%" }} />
        </Freeze>
      </div>
    </div>
  );
};

const Zeile: React.FC<{ text: string }> = ({ text }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame, fps, config: { damping: 14, stiffness: 180 } });
  return (
    <div style={{ position: "absolute", top: 410, width: "100%", display: "flex", justifyContent: "center",
      transform: `scale(${0.7 + 0.3 * s})`, opacity: s }}>
      <div style={{ background: FARBE.koralle, color: WB.tinte, fontSize: 50, fontWeight: 700, padding: "14px 34px",
        borderRadius: 18, maxWidth: 940, textAlign: "center", lineHeight: 1.15 }}>
        {text}
      </div>
    </div>
  );
};

const Abspann: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const logo = spring({ frame, fps, config: { damping: 12 } });
  const text = spring({ frame: frame - 8, fps, config: { damping: 14 } });
  return (
    <AbsoluteFill style={{ background: `linear-gradient(160deg, ${FARBE.akzent}, ${FARBE.akzentDunkel})`,
      justifyContent: "center", alignItems: "center", gap: 50, flexDirection: "column" }}>
      <div style={{ transform: `scale(${logo})` }}>
        <AppSymbol groesse={260} />
      </div>
      <div style={{ opacity: text, transform: `translateY(${(1 - text) * 40}px)`, color: "white", textAlign: "center" }}>
        <div style={{ fontFamily: titelSchrift, fontSize: 84, fontWeight: 700, lineHeight: 1.05 }}>Grundschul-<br />Wörterbuch</div>
        <div style={{ fontSize: 46, fontWeight: 600, margin: "26px 0 40px", color: FARBE.koralle }}>kostenlos · ohne Anmeldung · als App</div>
        <div style={{ fontSize: 58, fontWeight: 800, background: "rgba(255,255,255,0.16)", borderRadius: 20,
          padding: "16px 40px" }}>{ADRESSE}</div>
        <div style={{ fontSize: 46, fontWeight: 600, marginTop: 34, opacity: 0.9 }}>{KONTO}</div>
      </div>
    </AbsoluteFill>
  );
};

export const Reel: React.FC<{ plan: ReelPlan; mitMusik: boolean }> = ({ plan, mitMusik }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const kopf = spring({ frame, fps, config: { damping: 13, stiffness: 160 } });
  const p = puls(frame, plan.schlaege);
  const ausblenden = interpolate(frame, [plan.dauer - fps * 1.5, plan.dauer - 1], [1, 0], {
    extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <AbsoluteFill style={{ fontFamily, background: `linear-gradient(170deg, ${FARBE.akzent} 0%, ${FARBE.akzentDunkel} 100%)` }}>
      {mitMusik && <Audio src={staticFile(plan.musik)} trimBefore={plan.musikAb} volume={() => 0.9 * ausblenden} />}

      <div style={{ position: "absolute", top: 120, width: "100%", display: "flex", justifyContent: "center" }}>
        <Pille groesse={64}><Logo groesse={64} /></Pille>
      </div>
      <div style={{ position: "absolute", top: 230, width: "100%", padding: "0 70px", boxSizing: "border-box",
        textAlign: "center", color: "white", fontFamily: titelSchrift, fontSize: 82, fontWeight: 700, lineHeight: 1.05,
        transform: `translateY(${(1 - kopf) * -40}px)`, opacity: kopf, textShadow: "0 4px 18px rgba(0,0,0,0.25)" }}>
        {plan.schlagzeile}
      </div>

      <div style={{ position: "absolute", left: KARTE.x, top: KARTE.y + 40, borderRadius: 36, overflow: "hidden",
        boxShadow: "0 30px 70px rgba(0,0,0,0.35)", border: `6px solid rgba(255,255,255,${0.55 + 0.45 * p})`,
        transform: `scale(${1 + 0.012 * p})` }}>
        {plan.clips.map((c, i) => (
          <Sequence key={i} from={c.ab} durationInFrames={c.laenge} layout="none">
            {"grafik" in c ? <GrafikKarte art={c.grafik} laenge={c.laenge} /> : <ClipBild clip={c} />}
          </Sequence>
        ))}
      </div>
      {plan.clips.map((c, i) =>
        c.zeile ? (
          <Sequence key={`z${i}`} from={c.ab} durationInFrames={c.laenge} layout="none">
            <Zeile text={c.zeile} />
          </Sequence>
        ) : null,
      )}

      <Sequence from={plan.abspann.ab}>
        <Abspann />
      </Sequence>
    </AbsoluteFill>
  );
};
