// Untertitel: Sätze über die Sprechdauer verteilen und als WebVTT ausgeben.

/** Sätze anteilig nach Zeichenzahl über die Sprechdauer verteilen (Frames relativ zum Abschnitt). */
export function saetze(text, sekunden, vorlaufS, fps) {
  const teile = text.split(/(?<=[.!?])\s+/).filter(Boolean);
  const gesamt = teile.reduce((n, t) => n + t.length, 0);
  let t = vorlaufS;
  return teile.map((teil) => {
    const d = (teil.length / gesamt) * sekunden;
    const e = { text: teil, von: Math.round(t * fps), bis: Math.round((t + d) * fps) };
    t += d;
    return e;
  });
}

function zeitstempel(frames, fps) {
  const ms = Math.round((frames / fps) * 1000);
  const h = Math.floor(ms / 3600000);
  const m = Math.floor((ms % 3600000) / 60000);
  const s = Math.floor((ms % 60000) / 1000);
  const p = (n, l = 2) => String(n).padStart(l, "0");
  return `${p(h)}:${p(m)}:${p(s)}.${p(ms % 1000, 3)}`;
}

/** WebVTT des ganzen Videos: Intro, Szenen, Outro hintereinander. */
export function vtt(plan, fps) {
  const zeilen = ["WEBVTT", ""];
  let versatz = 0;
  for (const b of [plan.intro, ...plan.szenen, plan.outro]) {
    for (const u of b.untertitel) {
      const von = versatz + Math.min(u.von, b.dauer);
      const bis = versatz + Math.min(u.bis, b.dauer);
      if (bis > von) zeilen.push(`${zeitstempel(von, fps)} --> ${zeitstempel(bis, fps)}`, u.text, "");
    }
    versatz += b.dauer;
  }
  return zeilen.join("\n");
}

/** Kapitelmarken für YouTube/Moodle: „MM:SS Titel“ je Zeile, beginnend bei 00:00. */
export function kapitelmarken(plan, fps) {
  const marken = plan.kapitel.map((k) => ({ titel: k.titel, frame: k.frame }));
  if (!marken.length || marken[0].frame > 0) marken.unshift({ titel: "Einstieg", frame: 0 });
  const p = (n) => String(n).padStart(2, "0");
  return marken
    .map(({ titel, frame }) => {
      const s = Math.floor(frame / fps);
      return `${p(Math.floor(s / 60))}:${p(s % 60)} ${titel}\n`;
    })
    .join("");
}
