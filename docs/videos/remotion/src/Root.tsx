import React from "react";
import { Composition } from "remotion";
import { Erklaervideo, type Plan } from "./Erklaervideo";
import { Installation } from "./Installation";
import { alle } from "./plaene/alle";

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
    {GRAFIKEN.map((id) => (
      <Composition key={id} id={`grafik-${id}`} component={VorschauGrafik} durationInFrames={360} fps={30} width={1920} height={1080}
        defaultProps={{ id }} />
    ))}
  </>
);
