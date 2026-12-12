// Nachgestellte Installationsschritte (PC/Chromebook, iPad, Android) für die Grafik-Szenen k7-*.
// Bewusst vereinfacht und selbst gezeichnet: keine Bildschirmfotos fremder Oberflächen, keine Markenlogos.
// Die Schritte erscheinen zu festen Anteilen der Szenendauer, passend zum Sprechertext.
import React from "react";
import { AbsoluteFill, Audio, Easing, interpolate, Sequence, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { AppSymbol, type Block, FARBE, textSchrift, titelSchrift, Untertitelzeile } from "./Erklaervideo";

const ADRESSE = "bingenberger.github.io/gswb";

// ------------------------------------------------------------------ Hilfen

function useSchritt(anteile: number[], dauer: number): number {
  const frame = useCurrentFrame();
  let s = 0;
  anteile.forEach((a, i) => {
    if (frame >= a * dauer) s = i;
  });
  return s;
}

function useEin(ab: number, dauer: number, laenge = 14): number {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({ frame: frame - ab * dauer, fps, config: { damping: 200 }, durationInFrames: laenge });
}

/** Pulsierender Ring um ein Bedienelement, das gerade angetippt werden soll. */
const Hinweisring: React.FC<{ x: number; y: number; r?: number; sichtbar: boolean }> = ({ x, y, r = 34, sichtbar }) => {
  const frame = useCurrentFrame();
  if (!sichtbar) return null;
  const puls = 1 + 0.18 * Math.sin(frame / 5);
  return (
    <div
      style={{
        position: "absolute",
        left: x - r,
        top: y - r,
        width: 2 * r,
        height: 2 * r,
        borderRadius: "50%",
        border: `6px solid ${FARBE.zoomRahmen}`,
        background: "rgba(245,166,35,.18)",
        transform: `scale(${puls})`,
      }}
    />
  );
};

/** Finger/Zeiger, der zum Ziel fährt. */
const Zeiger: React.FC<{ von: [number, number]; nach: [number, number]; ab: number; dauer: number; finger?: boolean }> = ({
  von,
  nach,
  ab,
  dauer,
  finger,
}) => {
  const frame = useCurrentFrame();
  const k = interpolate(frame, [ab * dauer, ab * dauer + 20], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.inOut(Easing.cubic),
  });
  const x = von[0] + (nach[0] - von[0]) * k;
  const y = von[1] + (nach[1] - von[1]) * k;
  return finger ? (
    <div style={{ position: "absolute", left: x - 26, top: y - 26, width: 52, height: 52, borderRadius: "50%", background: "rgba(36,48,66,.35)", border: "4px solid white" }} />
  ) : (
    <svg style={{ position: "absolute", left: x - 5, top: y - 3 }} width="40" height="40" viewBox="0 0 28 28">
      <path d="M5 3 L5 23 L10.5 17.8 L14.2 26 L18 24.3 L14.4 16.3 L22 16 Z" fill="#111" stroke="#fff" strokeWidth="2" strokeLinejoin="round" />
    </svg>
  );
};

/** Stark vereinfachte Startseite des Wörterbuchs als Inhalt der Mockups. */
const MiniSeite: React.FC<{ massstab?: number }> = ({ massstab = 1 }) => (
  <div style={{ width: "100%", height: "100%", background: `linear-gradient(135deg, ${FARBE.aprikose}, ${FARBE.papier} 50%, ${FARBE.periwinkleHell})`, display: "flex", justifyContent: "center", alignItems: "center" }}>
    <div style={{ background: "rgba(255,255,255,.85)", borderRadius: 28 * massstab, padding: `${36 * massstab}px ${48 * massstab}px`, width: "62%", boxShadow: "0 10px 30px rgba(36,48,66,.08)" }}>
      <div style={{ fontFamily: titelSchrift, fontWeight: 700, color: FARBE.tinte, fontSize: 64 * massstab }}>Finde ein Wort</div>
      <div style={{ marginTop: 20 * massstab, display: "flex", gap: 14 * massstab }}>
        <div style={{ flex: 1, height: 56 * massstab, borderRadius: 16 * massstab, background: "white", border: `2px solid ${FARBE.periwinkle}` }} />
        <div style={{ width: 130 * massstab, height: 56 * massstab, borderRadius: 16 * massstab, background: FARBE.periwinkle }} />
      </div>
    </div>
  </div>
);

const Dialog: React.FC<{ titel: string; knopf: string; ein: number; breite?: number; links: number; oben: number; skala?: number }> = ({
  titel,
  knopf,
  ein,
  breite = 560,
  links,
  oben,
  skala = 1,
}) => (
  <div
    style={{
      position: "absolute",
      left: links,
      top: oben,
      width: breite,
      background: "white",
      borderRadius: 20,
      padding: 32,
      boxShadow: "0 24px 70px rgba(0,0,0,.3)",
      opacity: ein,
      transform: `scale(${(0.92 + 0.08 * ein) * skala})`,
      transformOrigin: "50% 0",
      fontFamily: textSchrift,
      color: FARBE.tinte,
    }}
  >
    <div style={{ fontSize: 34, fontWeight: 700 }}>{titel}</div>
    <div style={{ display: "flex", alignItems: "center", gap: 20, marginTop: 24 }}>
      <AppSymbol groesse={72} />
      <div>
        <div style={{ fontSize: 30, fontWeight: 600 }}>Grundschul-Wörterbuch</div>
        <div style={{ fontSize: 24, opacity: 0.6 }}>{ADRESSE}</div>
      </div>
    </div>
    <div style={{ display: "flex", justifyContent: "flex-end", gap: 16, marginTop: 30 }}>
      <div style={{ fontSize: 26, padding: "12px 24px", borderRadius: 12, color: FARBE.tinteHell }}>Abbrechen</div>
      <div style={{ fontSize: 26, padding: "12px 28px", borderRadius: 12, background: FARBE.tinte, color: "white", fontWeight: 600 }}>{knopf}</div>
    </div>
  </div>
);

/** Home-Bildschirm mit neutralen Platzhalter-Apps und dem Wörterbuch, das hineinspringt. */
const HomeBildschirm: React.FC<{ ein: number; spalten: number; zeilen: number; zelle: number }> = ({ ein, spalten, zeilen, zelle }) => {
  const platzhalter = ["#9fb7d9", "#c8b6e2", "#a8d5c2", "#f2c6a0", "#e7a9a9", "#b9c7cf", "#d8d08f", "#9dc3c9"];
  const zellen = [];
  for (let i = 0; i < spalten * zeilen - 1; i++) {
    zellen.push(<div key={i} style={{ width: zelle, height: zelle, borderRadius: zelle * 0.22, background: platzhalter[i % platzhalter.length], opacity: 0.85 }} />);
  }
  zellen.push(
    <div key="wb" style={{ display: "flex", flexDirection: "column", alignItems: "center", transform: `scale(${ein})` }}>
      <AppSymbol groesse={zelle} />
      <div style={{ color: "white", fontFamily: textSchrift, fontSize: zelle * 0.24, fontWeight: 600, marginTop: 8, textShadow: "0 1px 4px rgba(0,0,0,.5)" }}>Wörterbuch</div>
    </div>,
  );
  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        background: "linear-gradient(160deg, #6d84b0, #34466b 70%)",
        display: "grid",
        gridTemplateColumns: `repeat(${spalten}, ${zelle}px)`,
        justifyContent: "center",
        alignContent: "center",
        gap: zelle * 0.55,
      }}
    >
      {zellen}
    </div>
  );
};

const Schritte: React.FC<{ titel: string; schritte: string[]; aktiv: number }> = ({ titel, schritte, aktiv }) => (
  <div style={{ position: "absolute", left: 70, top: 90, width: 420, fontFamily: textSchrift, color: FARBE.tinte }}>
    <div style={{ fontFamily: titelSchrift, fontSize: 54, fontWeight: 700, lineHeight: 1.1 }}>{titel}</div>
    <ol style={{ margin: "36px 0 0", padding: 0, listStyle: "none" }}>
      {schritte.map((s, i) => (
        <li
          key={s}
          style={{
            display: "flex",
            gap: 18,
            alignItems: "flex-start",
            fontSize: 32,
            lineHeight: 1.25,
            marginBottom: 26,
            opacity: i <= aktiv ? 1 : 0.35,
            fontWeight: i === aktiv ? 700 : 500,
          }}
        >
          <span
            style={{
              flex: "0 0 48px",
              height: 48,
              borderRadius: "50%",
              background: i <= aktiv ? FARBE.tinte : FARBE.periwinkle,
              color: "white",
              display: "grid",
              placeItems: "center",
              fontSize: 26,
              fontWeight: 700,
            }}
          >
            {i + 1}
          </span>
          {s}
        </li>
      ))}
    </ol>
  </div>
);

// ------------------------------------------------------------------ PC / Chromebook

const InstallSymbol: React.FC = () => (
  <svg width="34" height="34" viewBox="0 0 24 24" fill="none" stroke={FARBE.tinte} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <rect x="2" y="4" width="20" height="13" rx="2" />
    <path d="M8 21h8M12 17v4M12 7v6M9 10l3 3 3-3" />
  </svg>
);

const PC: React.FC<{ dauer: number }> = ({ dauer }) => {
  const anteile = [0, 0.28, 0.55, 0.78];
  const schritt = useSchritt(anteile, dauer);
  const dialog = useEin(anteile[2], dauer);
  const fenster = useEin(anteile[3], dauer, 20);
  const F = { x: 560, y: 110, b: 1280, h: 760 };
  const leiste = 110 * (1 - fenster); // Adressleiste verschwindet im App-Fenster
  return (
    <>
      <Schritte
        titel="PC und Chromebook"
        schritte={["In Chrome oder Edge öffnen", "Symbol „Installieren“ in der Adressleiste", "„Installieren“ bestätigen", "Eigenes Fenster"]}
        aktiv={schritt}
      />
      <div style={{ position: "absolute", left: F.x, top: F.y, width: F.b, height: F.h, borderRadius: 16, overflow: "hidden", background: "white", boxShadow: "0 30px 80px rgba(36,48,66,.3)" }}>
        <div style={{ height: 54, background: "#e4e7ee", display: "flex", alignItems: "center", gap: 12, padding: "0 18px", fontFamily: textSchrift, fontSize: 22, color: FARBE.tinte }}>
          {["#e6716c", "#e9c35d", "#7cc37b"].map((c) => (
            <span key={c} style={{ width: 16, height: 16, borderRadius: "50%", background: c }} />
          ))}
          <span style={{ marginLeft: 18, display: "flex", alignItems: "center", gap: 10 }}>
            {fenster > 0.5 && <AppSymbol groesse={30} />}
            {fenster > 0.5 ? "Wörterbuch" : "Grundschul-Wörterbuch"}
          </span>
        </div>
        <div style={{ height: Math.max(0, leiste - 54), overflow: "hidden", background: "#f4f5f8", display: "flex", alignItems: "center", padding: "0 22px" }}>
          <div style={{ flex: 1, height: 40, borderRadius: 20, background: "white", display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 10px 0 22px", fontFamily: textSchrift, fontSize: 22, color: FARBE.tinteHell }}>
            {ADRESSE}
            <InstallSymbol />
          </div>
        </div>
        <div style={{ position: "absolute", top: Math.max(54, leiste), left: 0, right: 0, bottom: 0 }}>
          <MiniSeite massstab={0.9} />
        </div>
      </div>
      <Hinweisring x={F.x + F.b - 22 - 10 - 17} y={F.y + 54 + 28} sichtbar={schritt === 1} />
      <Dialog titel="App installieren?" knopf="Installieren" ein={schritt === 2 ? dialog : 0} links={F.x + F.b - 620} oben={F.y + 120} />
      <Hinweisring x={F.x + F.b - 620 + 560 - 90} y={F.y + 120 + 250} r={50} sichtbar={schritt === 2} />
      <Zeiger von={[1300, 700]} nach={[F.x + F.b - 49, F.y + 82]} ab={anteile[1] + 0.03} dauer={dauer} />
    </>
  );
};

// ------------------------------------------------------------------ iPad

const TeilenSymbol: React.FC<{ groesse?: number }> = ({ groesse = 34 }) => (
  <svg width={groesse} height={groesse} viewBox="0 0 24 24" fill="none" stroke="#2f6fe0" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M8 9H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8a2 2 0 0 0-2-2h-2M12 15V3M8 7l4-4 4 4" />
  </svg>
);

const IPad: React.FC<{ dauer: number }> = ({ dauer }) => {
  const anteile = [0, 0.2, 0.42, 0.62, 0.8];
  const schritt = useSchritt(anteile, dauer);
  const blatt = useEin(anteile[2], dauer);
  const dialog = useEin(anteile[3], dauer);
  const home = useEin(anteile[4], dauer, 24);
  const R = { x: 560, y: 120, b: 1260, h: 800 };
  const menue = ["Kopieren", "Zur Leseliste hinzufügen", "Lesezeichen hinzufügen", "Zum Home-Bildschirm", "Drucken"];
  return (
    <>
      <Schritte
        titel="iPad"
        schritte={["In Safari öffnen", "Auf „Teilen“ tippen", "„Zum Home-Bildschirm“", "„Hinzufügen“ tippen", "Fertig: die App"]}
        aktiv={schritt}
      />
      <div style={{ position: "absolute", left: R.x - 30, top: R.y - 30, width: R.b + 60, height: R.h + 60, borderRadius: 54, background: "#1d1f1e", boxShadow: "0 30px 80px rgba(0,0,0,.35)" }} />
      <div style={{ position: "absolute", left: R.x, top: R.y, width: R.b, height: R.h, borderRadius: 22, overflow: "hidden", background: "white" }}>
        {schritt < 4 ? (
          <>
            <div style={{ height: 70, background: "#f6f6f8", display: "flex", alignItems: "center", padding: "0 26px", gap: 20, fontFamily: textSchrift, fontSize: 22, color: FARBE.tinteHell }}>
              <div style={{ flex: 1, height: 44, borderRadius: 12, background: "#e9e9ee", display: "grid", placeItems: "center" }}>{ADRESSE}</div>
              <TeilenSymbol />
            </div>
            <div style={{ position: "absolute", top: 70, left: 0, right: 0, bottom: 0 }}>
              <MiniSeite massstab={0.85} />
            </div>
            {schritt >= 2 && (
              <div
                style={{
                  position: "absolute",
                  right: 20,
                  top: 80,
                  width: 470,
                  background: "#f2f2f6",
                  borderRadius: 20,
                  boxShadow: "0 20px 60px rgba(0,0,0,.25)",
                  opacity: blatt,
                  transform: `translateY(${(1 - blatt) * 30}px)`,
                  fontFamily: textSchrift,
                  fontSize: 28,
                  color: FARBE.tinte,
                  overflow: "hidden",
                }}
              >
                {menue.map((m) => (
                  <div
                    key={m}
                    style={{
                      padding: "22px 28px",
                      borderBottom: "1px solid #dcdce2",
                      background: m === "Zum Home-Bildschirm" && schritt === 2 ? "#fff1d6" : "transparent",
                      fontWeight: m === "Zum Home-Bildschirm" ? 700 : 400,
                    }}
                  >
                    {m}
                  </div>
                ))}
              </div>
            )}
            <Dialog titel="Zum Home-Bildschirm" knopf="Hinzufügen" ein={schritt === 3 ? dialog : 0} links={R.b / 2 - 280} oben={180} />
          </>
        ) : (
          <HomeBildschirm ein={home} spalten={6} zeilen={3} zelle={110} />
        )}
      </div>
      <Hinweisring x={R.x + R.b - 26 - 17} y={R.y + 35} sichtbar={schritt === 1} />
      <Hinweisring x={R.x + R.b / 2 + 280 - 90} y={R.y + 180 + 250} r={50} sichtbar={schritt === 3} />
    </>
  );
};

// ------------------------------------------------------------------ Android

const Android: React.FC<{ dauer: number }> = ({ dauer }) => {
  const anteile = [0, 0.25, 0.5, 0.75];
  const schritt = useSchritt(anteile, dauer);
  const menueEin = useEin(anteile[1] + 0.08, dauer);
  const dialog = useEin(anteile[2], dauer);
  const home = useEin(anteile[3], dauer, 24);
  const R = { x: 900, y: 70, b: 520, h: 900 };
  const menue = ["Neuer Tab", "Verlauf", "Downloads", "App installieren", "Einstellungen"];
  return (
    <>
      <Schritte titel="Android" schritte={["In Chrome öffnen", "Menü ⋮ oben rechts", "„App installieren“", "Fertig: die App"]} aktiv={schritt} />
      <div style={{ position: "absolute", left: R.x - 22, top: R.y - 22, width: R.b + 44, height: R.h + 44, borderRadius: 60, background: "#1d1f1e", boxShadow: "0 30px 80px rgba(0,0,0,.35)" }} />
      <div style={{ position: "absolute", left: R.x, top: R.y, width: R.b, height: R.h, borderRadius: 40, overflow: "hidden", background: "white" }}>
        {schritt < 3 ? (
          <>
            <div style={{ height: 90, background: "#f4f5f8", display: "flex", alignItems: "center", padding: "20px 18px 0", gap: 14, fontFamily: textSchrift, fontSize: 20, color: FARBE.tinteHell }}>
              <div style={{ flex: 1, height: 44, borderRadius: 22, background: "#e8eaef", display: "flex", alignItems: "center", paddingLeft: 18 }}>{ADRESSE}</div>
              <div style={{ fontSize: 40, fontWeight: 700, color: FARBE.tinte, width: 30, textAlign: "center" }}>⋮</div>
            </div>
            <div style={{ position: "absolute", top: 90, left: 0, right: 0, bottom: 0 }}>
              <MiniSeite massstab={0.55} />
            </div>
            {schritt >= 1 && (
              <div
                style={{
                  position: "absolute",
                  right: 12,
                  top: 70,
                  width: 330,
                  background: "white",
                  borderRadius: 14,
                  boxShadow: "0 16px 50px rgba(0,0,0,.28)",
                  opacity: menueEin,
                  fontFamily: textSchrift,
                  fontSize: 26,
                  color: FARBE.tinte,
                  overflow: "hidden",
                }}
              >
                {menue.map((m) => (
                  <div
                    key={m}
                    style={{
                      padding: "20px 24px",
                      background: m === "App installieren" && schritt === 1 ? "#fff1d6" : "transparent",
                      fontWeight: m === "App installieren" ? 700 : 400,
                    }}
                  >
                    {m}
                  </div>
                ))}
              </div>
            )}
            <Dialog titel="App installieren" knopf="Installieren" ein={schritt === 2 ? dialog : 0} breite={480} links={20} oben={260} />
          </>
        ) : (
          <HomeBildschirm ein={home} spalten={4} zeilen={4} zelle={86} />
        )}
      </div>
      <Hinweisring x={R.x + R.b - 18 - 15} y={R.y + 20 + 45} sichtbar={schritt === 1 && menueEin < 0.3} />
      <Hinweisring x={R.x + 20 + 480 - 90} y={R.y + 260 + 250} r={50} sichtbar={schritt === 2} />
    </>
  );
};

// ------------------------------------------------------------------ Szene

export const Installation: React.FC<{ szene: Block }> = ({ szene }) => {
  const art = szene.id.split("-").slice(1).join("-");
  return (
    <AbsoluteFill style={{ background: `linear-gradient(135deg, ${FARBE.aprikose} 0%, ${FARBE.papier} 45%, ${FARBE.periwinkleHell} 100%)` }}>
      {art === "pc" && <PC dauer={szene.dauer} />}
      {art === "ipad" && <IPad dauer={szene.dauer} />}
      {art === "android" && <Android dauer={szene.dauer} />}
      {szene.ton && (
        <Sequence from={Math.round(0.4 * 30)}>
          <Audio src={staticFile(szene.ton)} />
        </Sequence>
      )}
      <Untertitelzeile zeilen={szene.untertitel} />
    </AbsoluteFill>
  );
};

// Nur das Gerät (ohne Schrittliste), eingepasst in eine Fläche breite × hoehe – für die Reels.
const GERAET_BEREICH = {
  pc: { x: 1000, y: 90, b: 880, h: 800 },
  ipad: { x: 900, y: 90, b: 940, h: 860 },
  android: { x: 840, y: 30, b: 660, h: 990 },
} as const;

export const InstallationsGeraet: React.FC<{ art: "pc" | "ipad" | "android"; dauer: number; breite: number; hoehe: number }> = ({
  art,
  dauer,
  breite,
  hoehe,
}) => {
  const r = GERAET_BEREICH[art];
  const k = Math.min(breite / r.b, hoehe / r.h);
  const links = (breite - r.b * k) / 2 - r.x * k;
  const oben = (hoehe - r.h * k) / 2 - r.y * k;
  return (
    <div style={{ position: "absolute", left: links, top: oben, width: 1920, height: 1080, transform: `scale(${k})`, transformOrigin: "0 0" }}>
      {art === "pc" && <PC dauer={dauer} />}
      {art === "ipad" && <IPad dauer={dauer} />}
      {art === "android" && <Android dauer={dauer} />}
    </div>
  );
};
