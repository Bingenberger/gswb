// Service Worker der Pages-Fassung: macht das Wörterbuch nach dem ersten Besuch offline nutzbar.
// build_offline.py setzt die Build-Kennung und die Dateiliste ein; jede neue Veröffentlichung
// bekommt so einen eigenen Cache, alte Caches werden beim Aktivieren gelöscht.
"use strict";
const CACHE = "gswb-__BUILD__";
const FILES = __FILES__;

const WARTEN_MS = 3000; // so lange auf das Netz warten, dann aus dem Speicher starten (langsames Schul-WLAN)

self.addEventListener("install", (event) => {
  // cache: "reload" umgeht den HTTP-Cache des Browsers (GitHub Pages: max-age=600),
  // sonst landet nach einer Veröffentlichung womöglich noch der alte Stand im neuen Cache.
  event.waitUntil(
    caches.open(CACHE)
      .then((cache) => cache.addAll(FILES.map((file) => new Request(file, { cache: "reload" }))))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((key) => key.startsWith("gswb-") && key !== CACHE).map((key) => caches.delete(key))))
      .then(() => self.clients.claim()),
  );
});

function istStartseite(url) {
  const pfad = url.pathname.slice(new URL(self.registration.scope).pathname.length);
  return pfad === "" || pfad === "index.html";
}

self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);
  // Nur eigene Dateien; Lizenzlinks und andere Seiten gehen unverändert ans Netz.
  if (request.method !== "GET" || url.origin !== self.location.origin) return;
  if (request.mode === "navigate" && istStartseite(url)) {
    event.respondWith(startseite(event, request));
    return;
  }
  event.respondWith(caches.match(request).then((hit) => hit || fetch(request)));
});

// Startseite: erst das Netz (neuer Stand), ohne Netz, bei Fehlern oder nach WARTEN_MS die gespeicherte Seite.
function startseite(event, request) {
  // Ein Seitenaufruf (mode "navigate") lässt sich nicht mit Optionen neu bauen – daher über die Adresse.
  const netz = fetch(request.url, { cache: "no-cache", credentials: "same-origin" }).then((response) => {
    if (!response.ok) throw new Error("HTTP " + response.status);
    const speichern = caches.open(CACHE).then((cache) => cache.put("index.html", response.clone()));
    try {
      event.waitUntil(speichern);
    } catch {
      // Antwort kam erst nach dem Zeitlimit: das Ereignis ist schon abgeschlossen, gespeichert wird trotzdem.
    }
    return response;
  });
  const gespeichert = caches.match("index.html");
  const zeitlimit = new Promise((resolve) => setTimeout(resolve, WARTEN_MS));
  return Promise.race([netz, zeitlimit.then(() => gespeichert.then((hit) => hit || netz))])
    .catch(() => gespeichert.then((hit) => hit || netz));
}
