"""Baut das Wörterbuch als eine einzige HTML-Datei (offline nutzbar, z. B. iPad, Moodle).

- Rechtschreibstrategien werden auf FRESCH reduziert (Mitsprechen, Verlängern,
  Ableiten, Merken, Zerlegen) und bekommen kurze Standardtipps.
- Sprachausgabe über die Sprachausgabe des Geräts (Web Speech API), keine Audiodateien.
- Symbole von symbole.urff.app (CC BY 4.0), vorher mit fetch_symbols.py laden.
- Daten und Symbole werden gzip-komprimiert eingebettet und im Browser entpackt.

Aufruf: python scripts/offline/build_offline.py [--out dist/woerterbuch.html] [--ohne-bilder]
"""
import argparse
import base64
import gzip
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent

FRESCH_ORDER = ["Mitsprechen", "Verlängern", "Ableiten", "Merken", "Zerlegen"]
FRESCH_ICONS = {
    "Mitsprechen": "Symbol Mitsprechwort.svg",
    "Verlängern": "Symbol Verlängern.svg",
    "Ableiten": "Symbol Ableitung.svg",
    "Merken": "Symbol Merkwort.svg",
    "Zerlegen": "Symbol Baustein.svg",
}
FRESCH_INFO = {
    "Mitsprechen": "Schwinge das Wort in Silben und sprich jede Silbe deutlich mit. Was du hörst, schreibst du.",
    "Verlängern": "Am Wortende klingen b, d, g wie p, t, k. Verlängere das Wort, dann hörst du den richtigen Buchstaben.",
    "Ableiten": "Ob ä oder e, äu oder eu: Suche ein verwandtes Wort mit a oder au.",
    "Merken": "Manche Besonderheiten kann man nicht hören oder ableiten. Diese Wörter muss man sich merken.",
    "Zerlegen": "Zerlege lange Wörter in ihre Bausteine. Schreibe jeden Baustein richtig.",
}
CATEGORY_TO_FRESCH = {
    "Mitsprechwort": "Mitsprechen",
    "Wort mit Kürzezeichen": "Mitsprechen",
    "Verlängerungswort": "Verlängern",
    "Ableitungswort": "Ableiten",
    "Bausteinwort": "Zerlegen",
}
MERK_FEATURES = {
    "Merkwort mit ie": "ie",
    "Merkwort mit Dehnungs-h": "Dehnungs-h",
    "Merkwort mit ß": "ß",
    "Merkwort mit ä": "ä",
    "Merkwort mit V": "V/v",
    "Merkwort mit X": "x/chs",
    "Merkwort mit Qu": "Qu/qu",
    "Merkwort mit doppeltem Vokal": "doppeltem Vokal",
}
DOUBLE = re.compile(r"(ck|tz|bb|dd|ff|gg|ll|mm|nn|pp|rr|ss|tt|kk|zz)")
QUOTED = re.compile(r"[„\"'‚“]([^„“\"'‚‘’]{1,40})[“\"'‘’]")
MAX_SVG_BYTES = 40_000
PWA_DIR = HERE / "pwa"
ICONS = ["icon-192.png", "icon-512.png", "icon-maskable-512.png", "apple-touch-icon.png"]
# Was der Service Worker beim Installieren vorlädt (woerterbuch.html ist nur der Download)
SITE_FILES = ["index.html", "manifest.webmanifest"] + [f"icons/{name}" for name in ICONS]
MANIFEST = {
    "name": "Grundschul-Wörterbuch",
    "short_name": "Wörterbuch",
    "description": "Wörterbuch für die Grundschule mit Silben, Vorlesen und Rechtschreibstrategien",
    "lang": "de",
    "start_url": "./",
    "scope": "./",
    "display": "standalone",
    "background_color": "#f0efeb",
    "theme_color": "#243042",
    "icons": [
        {"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
        {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
        {"src": "icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
    ],
}
REL_KEYS = {"word_family": "fam", "word_field": "fie", "synonym": "syn"}


def strip_article(text):
    return re.sub(r"^(der|die|das)\s+", "", (text or "").strip())


def syllable_text(word):
    return " – ".join(s.strip() for s in (word.get("silben") or word["lemma"]).split("-") if s.strip())


def extension(word):
    forms = word.get("grammatische_formen") or {}
    if forms.get("plural"):
        plural = strip_article(forms["plural"].split(" / ")[0])
        if plural and plural.lower() != word["lemma"].lower():
            return plural
    if forms.get("komparativ"):
        return forms["komparativ"].split(" / ")[0]
    praesens = forms.get("praesens") or {}
    return praesens.get("wir")


def quoted_words(text):
    return [q.strip() for q in QUOTED.findall(text or "")]


def tip_for(strategy, word, categories, lemmas):
    lemma = word["lemma"]
    if strategy == "Mitsprechen":
        syllables = [s for s in (word.get("silben") or lemma).split("-") if s.strip()]
        if "Wort mit Kürzezeichen" in categories:
            match = DOUBLE.search(lemma.lower())
            letters = f"„{match.group(1)}“" if match else "zwei Mitlaute"
            if len(syllables) > 1:
                return f"Schwinge: {syllable_text(word)}. Der Selbstlaut davor ist kurz – darum schreibst du {letters}."
            ext = extension(word)
            if ext:
                return f"Der Selbstlaut ist kurz – darum {letters}. Verlängere und schwinge: {ext}."
            return f"Der Selbstlaut ist kurz – darum schreibst du {letters}."
        if len(syllables) > 1:
            return f"Schwinge das Wort in Silben und sprich deutlich mit: {syllable_text(word)}."
        return f"Sprich das Wort langsam und deutlich mit: {lemma}."
    if strategy == "Verlängern":
        ext = extension(word)
        if ext:
            return f"Verlängere: {lemma} – {ext}. Jetzt hörst du, welcher Buchstabe richtig ist."
        return "Verlängere das Wort. Dann hörst du, welcher Buchstabe richtig ist."
    if strategy == "Ableiten":
        lower = lemma.lower()
        candidates = [q for q in quoted_words(word.get("rechtschreibstrategie")) if q.lower() != lower and q in lemmas]
        candidates += [r["target_lemma"] for r in word.get("beziehungen", []) if r["relation_type"] == "word_family"]
        for candidate in candidates:
            c = candidate.lower()
            if ("äu" in lower and "au" in c) or ("ä" in lower and "a" in c.replace("ä", "")):
                if "ä" not in c or "äu" in lower:
                    return f"Leite ab: {lemma} kommt von {candidate}."
        return "Suche ein verwandtes Wort mit a oder au. Dann weißt du, ob du ä oder e schreibst."
    if strategy == "Merken":
        features = [MERK_FEATURES[c] for c in categories if c in MERK_FEATURES]
        joined = " und ".join(features)
        if features == ["doppeltem Vokal"]:
            return f"Merkwort: {lemma} schreibt man mit doppeltem Vokal. Das musst du dir merken."
        return f"Merkwort: {lemma} schreibt man mit {joined}. Das musst du dir merken."
    if strategy == "Zerlegen":
        parts = split_parts(word, lemmas)
        if parts:
            return f"Zerlege das Wort in seine Bausteine: {' + '.join(parts)}."
        return "Zerlege das Wort in seine Bausteine und schreibe jeden Baustein richtig."
    return ""


PREFIXES = {"ab", "an", "auf", "aus", "be", "bei", "ein", "ent", "er", "ge", "mit", "nach", "ver", "vor", "zer", "zu", "un", "weg", "her", "hin", "um", "über", "unter"}


SUFFIXES = {"ung", "heit", "keit", "lich", "ig", "isch", "bar", "chen", "lein", "schaft", "nis", "los", "sam", "haft", "in", "er", "en", "e", "s", "n"}


def split_parts(word, lemmas):
    """Bausteine aus den zitierten Teilen der alten Strategie-Erklaerung, geprueft gegen Woerter und Affixe."""
    lemma = word["lemma"]
    if " " in lemma or len(lemma) < 5:
        return None
    lower = lemma.lower()
    known = known_words(lemmas)
    found = []
    for q in quoted_words(word.get("rechtschreibstrategie")):
        token = q.strip("-–+ ").strip()
        t = token.lower()
        if len(t) < 2 or t == lower or t not in lower:
            continue
        is_prefix = t in PREFIXES and lower.startswith(t)
        is_suffix = t in SUFFIXES - {"e", "s", "n", "en", "er", "in"} and lower.endswith(t)
        if (t in known or is_prefix or is_suffix) and all(t != f[1] for f in found):
            found.append((lower.find(t) if not is_suffix else len(lower) - len(t), t, token, is_prefix, is_suffix))
    found.sort()
    pieces, pos = [], 0
    for start, t, token, is_prefix, is_suffix in found:
        if start < pos:
            continue
        gap = lower[pos:start]
        if gap:
            if pieces and gap in FUGEN:
                pieces[-1] += lemma[pos:start]  # Fugenlaut an den vorderen Baustein haengen
            elif gap in known or len(gap) > 3:
                pieces.append(cased(lemma[pos:start], lemmas))
            else:
                return auto_split(lemma, lemmas)
        text = cased(lemma[start:start + len(t)], lemmas)
        pieces.append(text + "-" if is_prefix else ("-" + text if is_suffix else text))
        pos = start + len(t)
    rest, rest_lower = lemma[pos:], lower[pos:]
    if rest and pieces:
        fuge = next((f for f in sorted(FUGEN, key=len, reverse=True) if f and rest_lower.startswith(f) and rest_lower[len(f):] in known), "")
        if fuge:
            pieces[-1] += rest[: len(fuge)]
            pieces.append(cased(rest[len(fuge):], lemmas))
        elif rest_lower in known or (pieces[-1].endswith("-") and len(rest) > 3):
            pieces.append(cased(rest, lemmas))
        elif rest_lower in SUFFIXES and rest_lower not in {"e", "s", "n", "en", "er"}:
            pieces.append("-" + rest)
        else:
            return auto_split(lemma, lemmas)
    if len(pieces) >= 2:
        return pieces
    return auto_split(lemma, lemmas)


FUGEN = ("", "s", "es", "n", "en", "e", "er")
_KNOWN = {}


def known_words(lemmas):
    key = id(lemmas)
    if key not in _KNOWN:
        _KNOWN.clear()
        _KNOWN[key] = {l.lower() for l in lemmas if " " not in l}
    return _KNOWN[key]


def cased(text, lemmas):
    """Schreibt einen Baustein so, wie er als eigenes Wort geschrieben wird (tür -> Tür)."""
    if text.capitalize() in lemmas:
        return text.capitalize()
    if text.lower() in lemmas:
        return text.lower()
    return text


def stem_known(head, known):
    for fuge in FUGEN:
        if fuge and not head.endswith(fuge):
            continue
        base = head[: len(head) - len(fuge)] if fuge else head
        if len(base) >= 2 and (base in known or base + "en" in known or base + "n" in known or base in PREFIXES):
            return True
    return False


def auto_split(lemma, lemmas):
    """Zerlegt Zusammensetzungen in zwei bekannte Woerter: Kinder|garten, Fahr|rad, Bade|zimmer."""
    lower = lemma.lower()
    known = known_words(lemmas)
    for i in range(2, len(lower) - 2):
        head, tail = lower[:i], lower[i:]
        if tail in known and len(tail) >= 3 and stem_known(head, known):
            if head in PREFIXES:
                return [lemma[:i] + "-", cased(lemma[i:], lemmas)]
            return [cased(lemma[:i], lemmas) if head in known else lemma[:i], cased(lemma[i:], lemmas)]
    return None


def fresch_strategies(word, lemmas):
    categories = word.get("rechtschreibkategorien") or []
    found = []
    for category in categories:
        strategy = "Merken" if category.startswith("Merkwort") else CATEGORY_TO_FRESCH.get(category)
        if strategy and strategy not in found:
            found.append(strategy)
    found.sort(key=FRESCH_ORDER.index)
    return [[s, tip_for(s, word, categories, lemmas)] for s in found]


def compact_svg(text):
    text = re.sub(r"<\?xml[^>]*>|<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r">\s+<", "><", text.strip())
    return re.sub(r"\s{2,}", " ", text)


def pack(obj):
    raw = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return base64.b64encode(gzip.compress(raw, 9, mtime=0)).decode("ascii"), len(raw)


def optimize_svgs(svg_dir, min_dir):
    """Verkleinert die Symbole mit SVGO (Koordinaten gerundet, ca. 1/3 der Groesse). Ergebnis wird zwischengespeichert."""
    npx = shutil.which("npx")
    if not npx:
        print("Hinweis: npx nicht gefunden, Symbole werden nicht mit SVGO verkleinert.")
        return svg_dir
    min_dir.mkdir(parents=True, exist_ok=True)
    missing = [p for p in svg_dir.glob("*.svg") if not (min_dir / p.name).exists()]
    if missing:
        with tempfile.TemporaryDirectory() as tmp:
            for path in missing:
                shutil.copy(path, tmp)
            subprocess.run([npx, "--yes", "svgo@3", "-q", "-f", tmp, "-o", str(min_dir), "--multipass", "--precision=0"], check=True)
    return min_dir


def write_site(html: str, site: Path) -> str:
    """Schreibt die installierbare Pages-Fassung nach site/ und gibt die Build-Kennung zurück."""
    site = Path(site)
    (site / "icons").mkdir(parents=True, exist_ok=True)
    build_id = hashlib.sha256(html.encode("utf-8")).hexdigest()[:12]
    for name in ("index.html", "woerterbuch.html"):
        (site / name).write_text(html, encoding="utf-8")
    (site / "manifest.webmanifest").write_text(json.dumps(MANIFEST, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sw = (PWA_DIR / "sw.js").read_text(encoding="utf-8")
    sw = sw.replace("__BUILD__", build_id).replace("__FILES__", json.dumps(SITE_FILES))
    (site / "sw.js").write_text(sw, encoding="utf-8")
    for name in ICONS:
        shutil.copyfile(PWA_DIR / name, site / "icons" / name)
    return build_id


def build(args):
    words = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path(args.words).glob("*.json"))]
    words.sort(key=lambda w: (w["lemma"].lower(), w["lemma"]))
    lemmas = {w["lemma"] for w in words}

    symbols, svg_index, svgs, skipped = {}, {}, [], []
    mapping_path = Path(args.symbols)
    svg_dir = Path(args.svg_dir)
    if not args.ohne_bilder and mapping_path.exists():
        symbols = json.loads(mapping_path.read_text(encoding="utf-8"))
        if not args.ohne_svgo:
            svg_dir = optimize_svgs(svg_dir, svg_dir.parent / (svg_dir.name + "_min"))

    entries = []
    for word in words:
        entry = {
            "l": word["lemma"],
            "p": word.get("wortart") or "",
            "s": word.get("silben") or word["lemma"],
            "e": word.get("begriffserklaerung") or "",
            "b": word.get("beispielsatz") or "",
            "k": word.get("klassenstufe") or "",
            "st": fresch_strategies(word, lemmas),
        }
        if word.get("grundwortschatz_nrw"):
            entry["g"] = word["grundwortschatz_nrw"]
        if word.get("grammatische_formen"):
            entry["f"] = word["grammatische_formen"]
        if word.get("uebersetzungen"):
            entry["t"] = [[t["language_code"], t["translation"]] for t in word["uebersetzungen"]]
        # Wie im Web: Wortfamilie = alle Woerter mit derselben Basis, Wortfeld = alle Woerter mit demselben Oberbegriff
        if word.get("wortfamilie_basen"):
            entry["fb"] = word["wortfamilie_basen"]
        relations = {}
        for relation in word.get("beziehungen") or []:
            if relation["target_lemma"] in lemmas and relation["target_lemma"] != word["lemma"]:
                key = REL_KEYS.get(relation["relation_type"])
                if key and relation["target_lemma"] not in relations.get(key, []):
                    relations.setdefault(key, []).append(relation["target_lemma"])
        if relations:
            entry["r"] = relations
        if word.get("fehlschreibungen"):
            entry["x"] = word["fehlschreibungen"]
        symbol = symbols.get(word["lemma"])
        if symbol:
            path = svg_dir / symbol["svg"]
            if path.exists():
                if symbol["svg"] not in svg_index:
                    svg = compact_svg(path.read_text(encoding="utf-8"))
                    if len(svg.encode()) > MAX_SVG_BYTES:
                        skipped.append(word["lemma"])
                        svg_index[symbol["svg"]] = None
                    else:
                        svg_index[symbol["svg"]] = len(svgs)
                        svgs.append(svg)
                if svg_index[symbol["svg"]] is not None:
                    entry["i"] = svg_index[symbol["svg"]]
        entries.append(entry)

    icons = {name: compact_svg((ROOT / "static/rs_icons" / file).read_text(encoding="utf-8")) for name, file in FRESCH_ICONS.items()}
    meta = {
        "built": date.today().isoformat(),
        "order": FRESCH_ORDER,
        "info": FRESCH_INFO,
        "icons": icons,
        "count": len(entries),
        "symbols": len(svgs),
        # Wortfelder fuer den Aufsatz (data/wortfelder_aufsatz.json)
        "essay": json.loads((ROOT / "data" / "wortfelder_aufsatz.json").read_text(encoding="utf-8")),
    }
    data_b64, data_raw = pack(entries)
    svg_b64, svg_raw = pack(svgs)

    def font_uri(match):
        path = ROOT / "static/fonts" / match.group(1)
        kind = "font/otf" if path.suffix == ".otf" else "font/ttf"
        return f'url("data:{kind};base64,{base64.b64encode(path.read_bytes()).decode("ascii")}")'

    # Dasselbe Stylesheet wie die Web-Fassung, Schriften als data-URIs
    styles = re.sub(r'url\("/static/fonts/([^"]+)"\)', font_uri, (ROOT / "static/css/styles.css").read_text(encoding="utf-8"))
    phosphor = {p.stem: compact_svg(p.read_text(encoding="utf-8")) for p in sorted((ROOT / "static/vendor/phosphor").glob("*.svg"))}
    meta["phosphor"] = phosphor

    template = (HERE / "template.html").read_text(encoding="utf-8")
    html = (
        template.replace("/*META*/", json.dumps(meta, ensure_ascii=False).replace("</", "<\\/"))
        .replace("__DATA__", data_b64)
        .replace("__SVGS__", svg_b64)
        .replace("/*STYLES*/", styles)
    )
    if getattr(args, "site", None):
        build_id = write_site(html, Path(args.site))
        out = Path(args.site) / "index.html"
        print(f"Site {args.site} (Build {build_id})")
    else:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")
    print(f"{len(entries)} Wörter, {len(svgs)} Symbole ({len(skipped)} zu groß, ausgelassen)")
    print(f"Daten {data_raw // 1024} KB → {len(data_b64) // 1024} KB, Symbole {svg_raw // 1024} KB → {len(svg_b64) // 1024} KB")
    print(f"{out}: {out.stat().st_size / 1024 / 1024:.1f} MB")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--words", default=str(ROOT / "data/import_words"))
    parser.add_argument("--symbols", default=str(ROOT / "data/offline/symbols.json"))
    parser.add_argument("--svg-dir", default=str(ROOT / "data/offline/svg"))
    parser.add_argument("--out", default=str(ROOT / "dist/woerterbuch.html"))
    parser.add_argument("--site", help="installierbare Fassung in diesen Ordner schreiben (statt --out)")
    parser.add_argument("--ohne-bilder", action="store_true")
    parser.add_argument("--ohne-svgo", action="store_true", help="Symbole nicht mit SVGO verkleinern")
    build(parser.parse_args())


if __name__ == "__main__":
    main()
