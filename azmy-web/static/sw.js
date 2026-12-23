// AZMY Ecosystem — Service Worker
// ⚠️  The `fetch` handler is REQUIRED for Chrome installability.
//     Removing it silently drops PWA install prompt. Do not touch.
const CACHE = "azmy-v1";
const PRECACHE = [
  "/",
  "/manifest.json",
  "/api/stats",
  "/static/icons/icon-192.png",
  "/static/icons/icon-512.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) =>
      cache.addAll(PRECACHE).catch(() => null)
    )
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

// REQUIRED — installability gate relies on this handler existing. Do not remove.
self.addEventListener("fetch", (event) => {
  event.respondWith(
    fetch(event.request).catch(() => caches.match(event.request))
  );
});
