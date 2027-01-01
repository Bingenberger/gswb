"""Töne im Trägersatz „Das Wort heißt: …“ erzeugen und nur das Wort herausschneiden (für sehr kurze Wörter, an
denen Chatterbox allein scheitert, und als zweite Fassung beim Neu-Erzeugen).

Läuft mit der Chatterbox-Umgebung des Lese-Repos und dem Werkzeug aus dem Rechtschreib-Repo (siehe ton_erzeugen.py):

    ../lesen/werkzeuge/.cache/chatterbox/bin/python scripts/ton_satz.py auftrag.json ergebnis.json

auftrag.json wie bei ton_erzeugen.py ([{"key", "text", "wav"}]); ergebnis.json {key: {"gehoert", "passt", "versuche"}}
oder {key: {"fehler"}}.
"""
import json
import os
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent / "rechtschreibung" / "werkzeuge"))
TRAEGER = "Das Wort heißt: "
VERSUCHE = 4
GRENZE = 0.85


def norm_wort(text):
    return "".join(ch for ch in text.lower() if ch.isalnum())


def wortbeginn(woerter):
    """Index des ersten Worts hinter „heißt“ in der Liste erkannter Wörter, sonst None."""
    for i, wort in enumerate(woerter[:-1]):
        if norm_wort(wort) in {"heisst", "heißt"}:
            return i + 1
    return None


def leiseste_stelle(x, sr, von, bis):
    """Sample mit der geringsten Energie (10-ms-Fenster) zwischen von und bis (Sekunden): dort wird geschnitten."""
    import numpy as np
    win = int(sr * 0.01)
    a, b = max(0, int(von * sr)), min(len(x), int(bis * sr))
    env = [float(np.mean(x[i:i + win] ** 2)) for i in range(a, max(a + 1, b - win), win)]
    return a + int(np.argmin(env)) * win if env else a


def main(auf_p, erg_p):
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    import torch
    import torchaudio as ta
    import ton_chatterbox as tc
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    from faster_whisper import WhisperModel

    tts = ChatterboxMultilingualTTS.from_pretrained(device="cpu")
    asr = WhisperModel(tc.ASR, device="cpu", compute_type="int8")

    def hoeren(w):
        x = ta.functional.resample(w, tts.sr, 16000).squeeze(0).numpy()
        seg = list(asr.transcribe(x, language="de", beam_size=1, vad_filter=False, word_timestamps=True)[0])
        return " ".join(s.text for s in seg).strip(), [wd for s in seg for wd in (s.words or [])]

    auftraege = json.loads(Path(auf_p).read_text(encoding="utf-8"))
    erg = json.loads(Path(erg_p).read_text(encoding="utf-8")) if Path(erg_p).exists() else {}
    for i, a in enumerate(auftraege, 1):
        if a["key"] in erg:
            continue
        bester = None
        for v in range(VERSUCHE):
            torch.manual_seed(zlib.crc32(a["key"].encode()) + 7919 * (v + 1))
            try:
                w = tts.generate(TRAEGER + a["text"] + ".", language_id="de", audio_prompt_path=str(tc.REFERENZ), **tc.EINSTELLUNG)
            except Exception:
                continue
            _, wds = hoeren(w)
            k = wortbeginn([wd.word for wd in wds])
            if k is None:
                continue
            x = w.squeeze(0).numpy()
            start = leiseste_stelle(x, tts.sr, wds[k].start - 0.3, wds[k].start + 0.05)
            stueck = w[:, start:tc.satzende(x, tts.sr, wds[-1].end)].clone()
            if stueck.shape[1] < int(0.1 * tts.sr):
                continue
            n = int(0.05 * tts.sr)
            stueck[:, -n:] *= torch.linspace(1, 0, n)
            n = int(0.015 * tts.sr)
            stueck[:, :n] *= torch.linspace(0, 1, n)
            gehoert, _ = hoeren(stueck)
            p = tc.aehnlich(gehoert, a["text"])
            if not bester or p > bester[0]:
                bester = (p, stueck, gehoert, v + 1)
            if p >= GRENZE:
                break
        if bester:
            Path(a["wav"]).parent.mkdir(parents=True, exist_ok=True)
            ta.save(a["wav"], bester[1], tts.sr)
            erg[a["key"]] = {"gehoert": bester[2], "passt": round(bester[0], 2), "versuche": bester[3]}
        else:
            erg[a["key"]] = {"fehler": "kein brauchbarer Versuch"}
        print(f"  {i:4}/{len(auftraege)}  {erg[a['key']].get('passt', '----')}  {a['key']:34}", flush=True)
        Path(erg_p).write_text(json.dumps(erg, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2])
