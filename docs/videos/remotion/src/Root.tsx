import React from "react";
import { Composition, Still } from "remotion";
import { Erklaervideo, type Plan } from "./Erklaervideo";
import { Installation } from "./Installation";
import { alle } from "./plaene/alle";
import { Reel, type ReelPlan } from "./Reel";
import { InstaSlide, SAETZE } from "./Slides";
import { alle as alleReels } from "./reels/alle";

const reels = alleReels as unknown as ReelPlan[];

// Vorschau der Installationsgrafiken ohne Aufnahme und Ton (npx remotion still … grafik-ipad)
const GRAFIKEN = ["pc", "ipad", "android"];
const VorschauGrafik: React.FC<{ id: string }> = ({ id }) => (
  <Installation szene={{ id: `k7-${id}`, ton: null, dauer: 360, untertitel: [] }} />
);

// Die Liste schreibt vorbereiten.mjs; jedes vorbereitete Video erscheint hier von selbst.
const plaene = alle as unknown as Plan[];

export const Root: React.FC = () => (
  <>
    {plaene.map((plan) => (
      <Composition
        key={plan.name}
        id={`video-${plan.name}`}
        component={Erklaervideo}
        durationInFrames={plan.dauer}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={{ plan }}
      />
    ))}
    {reels.flatMap((plan) =>
      [true, false].map((mitMusik) => (
        <Composition
          key={`${plan.name}-${mitMusik}`}
          id={`reel-${plan.name}${mitMusik ? "" : "-ohne-musik"}`}
          component={Reel}
          durationInFrames={plan.dauer}
          fps={30}
          width={1080}
          height={1920}
          defaultProps={{ plan, mitMusik }}
        />
      )),
    )}
    {Object.entries(SAETZE).flatMap(([satz, liste]) =>
      liste.map((_, i) => (
        <Still key={`${satz}-${i + 1}`} id={`${satz}-${i + 1}`} component={InstaSlide} width={1080} height={1080}
          defaultProps={{ nr: i + 1, satz }} />
      )),
    )}
    {GRAFIKEN.map((id) => (
      <Composition key={id} id={`grafik-${id}`} component={VorschauGrafik} durationInFrames={360} fps={30} width={1920} height={1080}
        defaultProps={{ id }} />
    ))}
  </>
);
