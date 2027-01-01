"""Unsichere Töne nachhören: kleine Seite nur auf diesem Rechner (http://127.0.0.1:5077).

Liest data/ton/hoerpruefung.tsv (von ton_erzeugen.py), zeigt die schlechtesten zuerst und spielt die MP3 aus
data/ton/mp3 ab. Pro Wort „passt“ oder „neu“; die Entscheidung landet sofort in data/ton/entscheidungen.json
({lemma: "passt" | "neu"}). Tastatur: Leertaste = abspielen, j = passt, n = neu, Pfeil hoch/runter = wechseln.

Mit --neu: für die mit „neu“ markierten Wörter zwischen alter Fassung und den neuen Fassungen A und B (von
ton_nochmal.py) wählen, Ablage data/ton/auswahl.json ({lemma: "alt" | "a" | "b" | "keine"}).
Tastatur: 1/2/3 = alt/A/B abspielen, q/w/e = alt/A/B nehmen, k = keine passt.

    python3 scripts/ton_pruefen.py
    python3 scripts/ton_pruefen.py --neu
    python3 scripts/ton_pruefen.py --neu --ordner neu2 --aussprache data/ton/aussprache_vorschlag.tsv
"""
import argparse
import html
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ton_erzeugen import mp3_name  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
ENTSCHEIDUNGEN = ("passt", "neu")
WAHLEN = ("alt", "a", "b", "keine")


def eintraege(tsv, words_dir):
    """Zeilen der Hörprüfung mit MP3-Namen, schlechteste zuerst; Wörter ohne Ton haben mp3 None."""
    namen = {}
    for path in Path(words_dir).glob("*.json"):
        word = json.loads(path.read_text(encoding="utf-8"))
        namen[word["lemma"]] = mp3_name(word)
    rows = []
    for line in Path(tsv).read_text(encoding="utf-8").splitlines()[1:]:
        passt, wort, gehoert = (line.split("\t") + ["", ""])[:3]
        rows.append({"wort": wort, "passt": float(passt or 0), "gehoert": gehoert, "mp3": namen.get(wort)})
    rows.sort(key=lambda r: (r["passt"], r["wort"]))
    return rows


def lade(path):
    path = Path(path)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def speichere(path, wort, entscheidung, erlaubt=ENTSCHEIDUNGEN):
    if entscheidung not in erlaubt:
        raise ValueError(entscheidung)
    daten = lade(path)
    daten[wort] = entscheidung
    Path(path).write_text(json.dumps(daten, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    return daten


SEITE = """<!DOCTYPE html><html lang="de"><meta charset="utf-8"><title>Töne nachhören</title>
<style>
body{font:16px system-ui,sans-serif;margin:0 auto;max-width:56rem;padding:1rem;color:#222}
h1{font-size:1.3rem}.stand{color:#555}
table{border-collapse:collapse;width:100%}td{padding:.35rem .5rem;border-bottom:1px solid #ddd}
tr.aktiv{outline:3px solid #2a6fdb}tr.passt{background:#e6f4e6}tr.neu{background:#fbe9e7}
.wort{font-weight:600;font-size:1.1rem}.gehoert{color:#666}.zahl{color:#888;font-variant-numeric:tabular-nums}
button{font:inherit;padding:.25rem .7rem;margin-right:.3rem;cursor:pointer}
</style>
<h1>Töne nachhören</h1>
<p class="stand">Leertaste: abspielen · j: passt · n: neu erzeugen · ↑/↓: anderes Wort.
Entschieden: <b id="zahl">0</b> von __ANZAHL__.</p>
<table>__ZEILEN__</table>
<audio id="spieler"></audio>
<script>
const zeilen=[...document.querySelectorAll('tr[data-wort]')];let aktiv=0;
const spieler=document.getElementById('spieler');
function zaehlen(){document.getElementById('zahl').textContent=zeilen.filter(z=>z.classList.contains('passt')||z.classList.contains('neu')).length}
function waehle(i,spielen){if(i<0||i>=zeilen.length)return;zeilen[aktiv].classList.remove('aktiv');aktiv=i;
 const z=zeilen[i];z.classList.add('aktiv');z.scrollIntoView({block:'center'});if(spielen)abspielen()}
function abspielen(){const src=zeilen[aktiv].dataset.mp3;if(!src)return;spieler.src=src;spieler.play()}
async function entscheide(e){const z=zeilen[aktiv];
 const r=await fetch('/entscheidung',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({wort:z.dataset.wort,entscheidung:e})});
 if(!r.ok){alert('Speichern ging nicht');return}
 z.classList.remove('passt','neu');z.classList.add(e);zaehlen();waehle(aktiv+1,true)}
zeilen.forEach((z,i)=>{z.addEventListener('click',ev=>{const b=ev.target.closest('button');waehle(i,false);
 if(!b)return;if(b.dataset.e)entscheide(b.dataset.e);else abspielen()})});
document.addEventListener('keydown',ev=>{if(ev.key===' '){ev.preventDefault();abspielen()}
 else if(ev.key==='j')entscheide('passt');else if(ev.key==='n')entscheide('neu');
 else if(ev.key==='ArrowDown'){ev.preventDefault();waehle(aktiv+1,true)}else if(ev.key==='ArrowUp'){ev.preventDefault();waehle(aktiv-1,true)}});
const erstes=zeilen.findIndex(z=>!z.classList.contains('passt')&&!z.classList.contains('neu'));
zaehlen();waehle(erstes<0?0:erstes,false);
</script></html>"""


def seite(rows, entscheidungen):
    zeilen = []
    for r in rows:
        e = entscheidungen.get(r["wort"], "")
        mp3 = "/mp3/" + quote(r["mp3"]) if r["mp3"] else ""
        knopf = '<button>▶</button>' if mp3 else "<i>kein Ton</i> "
        zeilen.append(
            f'<tr class="{e}" data-wort="{html.escape(r["wort"])}" data-mp3="{html.escape(mp3)}">'
            f'<td class="zahl">{r["passt"]:.2f}</td><td class="wort">{html.escape(r["wort"])}</td>'
            f'<td class="gehoert">gehört: {html.escape(r["gehoert"])}</td>'
            f'<td>{knopf}<button data-e="passt">passt</button><button data-e="neu">neu</button></td></tr>')
    return SEITE.replace("__ANZAHL__", str(len(rows))).replace("__ZEILEN__", "".join(zeilen))


def _ergebnisse(ordner):
    daten = {}
    for path in sorted(Path(ordner).glob("ergebnis-*.json")):
        daten.update(json.loads(path.read_text(encoding="utf-8")))
    return daten


def auswahl_eintraege(ton, words_dir, ordner="neu", woerter=None):
    """Mit „neu“ markierte Wörter (oder die angegebenen); fassungen: {alt|a|b: Pfad relativ zu ton}, nur vorhandene."""
    ton = Path(ton)
    neu = woerter if woerter is not None else {k for k, v in lade(ton / "entscheidungen.json").items() if v == "neu"}
    ergebnis = {name: _ergebnisse(ton / ordner / name) for name in ("a", "b")}
    rows = []
    for path in Path(words_dir).glob("*.json"):
        word = json.loads(path.read_text(encoding="utf-8"))
        if word["lemma"] not in neu:
            continue
        name = mp3_name(word)
        fassungen, gehoert = {}, {}
        for key, rel in (("alt", f"mp3/{name}"), ("a", f"{ordner}/a/{name}"), ("b", f"{ordner}/b/{name}")):
            if (ton / rel).exists():
                fassungen[key] = rel
            e = ergebnis.get(key, {}).get("w:" + word["lemma"])
            if e and "passt" in e:
                gehoert[key] = f"{e['gehoert']} ({e['passt']:.2f})"
        rows.append({"wort": word["lemma"], "fassungen": fassungen, "gehoert": gehoert})
    rows.sort(key=lambda r: r["wort"])
    return rows


AUSWAHL_SEITE = """<!DOCTYPE html><html lang="de"><meta charset="utf-8"><title>Neue Töne auswählen</title>
<style>
body{font:16px system-ui,sans-serif;margin:0 auto;max-width:64rem;padding:1rem;color:#222}
h1{font-size:1.3rem}.stand{color:#555}
table{border-collapse:collapse;width:100%}td{padding:.35rem .5rem;border-bottom:1px solid #ddd;vertical-align:top}
tr.aktiv{outline:3px solid #2a6fdb}tr.gewaehlt{background:#e6f4e6}tr.keine{background:#fbe9e7}
.wort{font-weight:600;font-size:1.1rem}.gehoert{color:#666;font-size:.85rem;display:block}
button{font:inherit;padding:.2rem .6rem;margin:.1rem}button.an{background:#2a7a2a;color:#fff}
</style>
<h1>Neue Töne auswählen</h1>
<p class="stand">1/2/3: alt/A/B abspielen · q/w/e: alt/A/B nehmen · k: keine passt · ↑/↓: anderes Wort.
Entschieden: <b id="zahl">0</b> von __ANZAHL__.</p>
<table>__ZEILEN__</table>
<audio id="spieler"></audio>
<script>
const zeilen=[...document.querySelectorAll('tr[data-wort]')];let aktiv=0;const spieler=document.getElementById('spieler');
function zaehlen(){document.getElementById('zahl').textContent=zeilen.filter(z=>z.dataset.wahl).length}
function zeigen(z){z.classList.toggle('gewaehlt',!!z.dataset.wahl&&z.dataset.wahl!=='keine');z.classList.toggle('keine',z.dataset.wahl==='keine');
 z.querySelectorAll('button[data-w]').forEach(b=>b.classList.toggle('an',b.dataset.w===z.dataset.wahl))}
function waehle(i){if(i<0||i>=zeilen.length)return;zeilen[aktiv].classList.remove('aktiv');aktiv=i;zeilen[i].classList.add('aktiv');
 zeilen[i].scrollIntoView({block:'center'})}
function spiele(f){const src=zeilen[aktiv].dataset[f];if(!src)return;spieler.src=src;spieler.play()}
async function nimm(w){const z=zeilen[aktiv];if(w!=='keine'&&!z.dataset[w])return;
 const r=await fetch('/entscheidung',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({wort:z.dataset.wort,entscheidung:w})});
 if(!r.ok){alert('Speichern ging nicht');return}z.dataset.wahl=w;zeigen(z);zaehlen();waehle(aktiv+1);spiele(zeilen[aktiv].dataset.a?'a':'b')}
zeilen.forEach((z,i)=>{zeigen(z);z.addEventListener('click',ev=>{const b=ev.target.closest('button');waehle(i);if(!b)return;
 if(b.dataset.p)spiele(b.dataset.p);else nimm(b.dataset.w)})});
const tasten={'1':['p','alt'],'2':['p','a'],'3':['p','b'],'q':['w','alt'],'w':['w','a'],'e':['w','b'],'k':['w','keine']};
document.addEventListener('keydown',ev=>{const t=tasten[ev.key];if(t){t[0]==='p'?spiele(t[1]):nimm(t[1])}
 else if(ev.key==='ArrowDown'){ev.preventDefault();waehle(aktiv+1)}else if(ev.key==='ArrowUp'){ev.preventDefault();waehle(aktiv-1)}});
const erstes=zeilen.findIndex(z=>!z.dataset.wahl);zaehlen();waehle(erstes<0?0:erstes);
</script></html>"""


def auswahl_seite(rows, wahl):
    zeilen = []
    for r in rows:
        attrs = "".join(f' data-{k}="/ton/{html.escape(quote(v))}"' for k, v in r["fassungen"].items())
        zellen = []
        for key, titel in (("alt", "alt"), ("a", "A"), ("b", "B")):
            if key in r["fassungen"]:
                zellen.append(f'<td><button data-p="{key}">▶ {titel}</button><button data-w="{key}">nehmen</button>'
                              f'<span class="gehoert">{html.escape(r["gehoert"].get(key, ""))}</span></td>')
            else:
                zellen.append(f"<td><i>{titel}: fehlt</i></td>")
        zeilen.append(f'<tr data-wort="{html.escape(r["wort"])}" data-wahl="{html.escape(wahl.get(r["wort"], ""))}"{attrs}>'
                      f'<td class="wort">{html.escape(r["wort"])}</td>{"".join(zellen)}'
                      f'<td><button data-w="keine">keine</button></td></tr>')
    return AUSWAHL_SEITE.replace("__ANZAHL__", str(len(rows))).replace("__ZEILEN__", "".join(zeilen))


def auswahl_handler(rows, ton, ablage):
    erlaubt = {v for r in rows for v in r["fassungen"].values()}
    return _handler(lambda: auswahl_seite(rows, lade(ablage)), Path(ton), "/ton/", erlaubt,
                    {r["wort"] for r in rows}, ablage, WAHLEN)


def handler(rows, mp3_dir, ablage):
    return _handler(lambda: seite(rows, lade(ablage)), Path(mp3_dir), "/mp3/", {r["mp3"] for r in rows if r["mp3"]},
                    {r["wort"] for r in rows}, ablage, ENTSCHEIDUNGEN)


def _handler(seite_html, basis, praefix, erlaubt, woerter, ablage, werte):

    class Handler(BaseHTTPRequestHandler):
        def _senden(self, status, body, typ):
            self.send_response(status)
            self.send_header("Content-Type", typ)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/":
                self._senden(200, seite_html().encode("utf-8"), "text/html; charset=utf-8")
            elif self.path.startswith(praefix) and unquote(self.path[len(praefix):]) in erlaubt:
                self._senden(200, (basis / unquote(self.path[len(praefix):])).read_bytes(), "audio/mpeg")
            else:
                self._senden(404, b"nicht gefunden", "text/plain")

        def do_POST(self):
            try:
                daten = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
                if daten["wort"] not in woerter:
                    raise ValueError(daten["wort"])
                speichere(ablage, daten["wort"], daten["entscheidung"], werte)
            except (ValueError, KeyError, TypeError):
                self._senden(400, b"ungueltig", "text/plain")
                return
            self._senden(200, b"ok", "text/plain")

        def log_message(self, *args):
            pass

    return Handler


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ton", default=str(ROOT / "data/ton"))
    parser.add_argument("--words", default=str(ROOT / "data/import_words"))
    parser.add_argument("--port", type=int, default=5077)
    parser.add_argument("--neu", action="store_true", help="zwischen alter Fassung und A/B wählen")
    parser.add_argument("--ordner", default="neu", help="mit --neu: Unterordner der Fassungen (neu, neu2 …)")
    parser.add_argument("--aussprache", help="mit --neu: nur die Wörter dieser Lautschrift-Liste")
    args = parser.parse_args()
    ton = Path(args.ton)
    if args.neu:
        woerter = None
        if args.aussprache:
            zeilen = Path(args.aussprache).read_text(encoding="utf-8").splitlines()[1:]
            woerter = {z.split("\t")[0] for z in zeilen if z.strip()}
        rows = auswahl_eintraege(ton, args.words, args.ordner, woerter)
        ablage = ton / ("auswahl.json" if args.ordner == "neu" else f"auswahl-{args.ordner}.json")
        server = ThreadingHTTPServer(("127.0.0.1", args.port), auswahl_handler(rows, ton, ablage))
        print(f"{len(rows)} Wörter zur Auswahl: http://127.0.0.1:{args.port}  (Beenden mit Strg+C)", flush=True)
        server.serve_forever()
        return
    rows = eintraege(ton / "hoerpruefung.tsv", args.words)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler(rows, ton / "mp3", ton / "entscheidungen.json"))
    print(f"{len(rows)} Töne zum Nachhören: http://127.0.0.1:{args.port}  (Beenden mit Strg+C)", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
