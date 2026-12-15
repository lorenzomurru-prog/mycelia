/* Service worker di Mycelia: rende l'app utilizzabile senza rete dopo il primo avvio. */
const VERSIONE = "mycelia-v1";
// Percorsi relativi alla cartella in cui vive l'app (es. /mycelia/ su GitHub Pages).
const RADICE = new URL(self.registration.scope).pathname;
const PESANTI = ["models/", "ort/", "data/", "brand/", "_next/static/"].map((p) => RADICE + p);

self.addEventListener("install", () => self.skipWaiting());

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches
      .keys()
      .then((chiavi) => Promise.all(chiavi.filter((k) => k !== VERSIONE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  const url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== self.location.origin) return;

  // File grandi e immutabili: prima la copia locale.
  if (PESANTI.some((p) => url.pathname.startsWith(p))) {
    e.respondWith(
      caches.open(VERSIONE).then(async (cache) => {
        const salvata = await cache.match(req);
        if (salvata) return salvata;
        const risposta = await fetch(req);
        if (risposta.ok) cache.put(req, risposta.clone());
        return risposta;
      }),
    );
    return;
  }

  // Pagine: prima la rete, poi la copia locale se manca la connessione.
  e.respondWith(
    fetch(req)
      .then((risposta) => {
        if (risposta.ok) caches.open(VERSIONE).then((cache) => cache.put(req, risposta.clone()));
        return risposta;
      })
      .catch(async () => (await caches.match(req)) ?? (await caches.match(RADICE)) ?? Response.error()),
  );
});
