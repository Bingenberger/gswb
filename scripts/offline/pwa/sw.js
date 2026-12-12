// Service Worker der Pages-Fassung: macht das Wörterbuch nach dem ersten Besuch offline nutzbar.
// build_offline.py setzt die Build-Kennung und die Dateiliste ein; jede neue Veröffentlichung
// bekommt so einen eigenen Cache, alte Caches werden beim Aktivieren gelöscht.
"use strict";
const CACHE = "gswb-__BUILD__";
const FILES = __FILES__;

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(FILES)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((key) => key.startsWith("gswb-") && key !== CACHE).map((key) => caches.delete(key))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  const url = new URL(request.url);
  // Nur eigene Dateien; Lizenzlinks und andere Seiten gehen unverändert ans Netz.
  if (request.method !== "GET" || url.origin !== self.location.origin) return;
  if (request.mode === "navigate") {
    // Seitenaufruf: erst das Netz (neuer Stand), ohne Netz die gespeicherte Seite.
    event.respondWith(
      fetch(request)
        .then((response) => {
          if (response.ok && !url.pathname.endsWith("woerterbuch.html")) {
            const copy = response.clone();
            caches.open(CACHE).then((cache) => cache.put("index.html", copy));
          }
          return response;
        })
        .catch(() => caches.match("index.html")),
    );
    return;
  }
  event.respondWith(caches.match(request).then((hit) => hit || fetch(request)));
});
