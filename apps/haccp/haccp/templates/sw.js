// Service worker van de Kernvers HACCP-app (versie {{ versie }}).
// Zorgt dat de invulschermen ook zonder verbinding openen. Wat je offline invult,
// bewaart app.js op het toestel en verstuurt het later.

const VERSIE = "{{ versie }}";
const STATISCH = "haccp-statisch-" + VERSIE;
const PAGINAS = "haccp-paginas";

const BESTANDEN = [
  "{{ url_for('static', filename='css/haccp.css') }}?v={{ versie }}",
  "{{ url_for('static', filename='js/app.js') }}?v={{ versie }}",
  "{{ url_for('static', filename='fonts/source-sans-3-latin-400-normal.woff2') }}",
  "{{ url_for('static', filename='fonts/source-sans-3-latin-600-normal.woff2') }}",
  "{{ url_for('static', filename='fonts/source-sans-3-latin-700-normal.woff2') }}",
  "{{ url_for('static', filename='iconen/icoon.svg') }}?v={{ versie }}",
  "{{ url_for('static', filename='iconen/symbolen.svg') }}?v={{ versie }}",
  "{{ url_for('static', filename='logo/logo-licht.svg') }}?v={{ versie }}",
  "{{ url_for('static', filename='logo/logo-kort-licht.svg') }}?v={{ versie }}",
  "{{ url_for('static', filename='logo/beeldmerk-licht.svg') }}?v={{ versie }}",
  "{{ url_for('static', filename='iconen/apple-touch-icon.png') }}?v={{ versie }}",
  "/offline",
];

// Deze pagina's mogen op het toestel bewaard worden. Het beheerpanel niet.
const INVULPAGINAS = ["/", "/temperatuur", "/schoonmaak", "/ontvangst", "/kerntemperatuur"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(STATISCH).then((c) => c.addAll(BESTANDEN)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((namen) => Promise.all(namen.filter((n) => n.startsWith("haccp-statisch-") && n !== STATISCH).map((n) => caches.delete(n))))
      .then(() => self.clients.claim())
  );
});

function isInvulpagina(url) {
  return url.origin === self.location.origin && INVULPAGINAS.includes(url.pathname);
}

async function bewaarPagina(verzoek, antwoord) {
  if (antwoord.ok && !antwoord.redirected && antwoord.type === "basic") {
    const c = await caches.open(PAGINAS);
    await c.put(verzoek, antwoord.clone());
  }
  return antwoord;
}

async function netwerkEerst(verzoek) {
  const metTijdslimiet = Promise.race([
    fetch(verzoek),
    new Promise((_, nee) => setTimeout(() => nee(new Error("tijd")), 6000)),
  ]);
  try {
    const antwoord = await metTijdslimiet;
    return bewaarPagina(verzoek, antwoord);
  } catch (fout) {
    const c = await caches.open(PAGINAS);
    const bewaard = (await c.match(verzoek)) || (await c.match(verzoek, { ignoreSearch: true }));
    return bewaard || (await caches.match("/offline")) || Response.error();
  }
}

self.addEventListener("fetch", (e) => {
  const verzoek = e.request;
  if (verzoek.method !== "GET") return;
  const url = new URL(verzoek.url);
  if (url.origin !== self.location.origin) return;

  if (url.pathname.startsWith("/static/")) {
    e.respondWith(caches.match(verzoek).then((bewaard) => bewaard || fetch(verzoek)));
    return;
  }
  if (verzoek.mode === "navigate") {
    if (isInvulpagina(url)) {
      e.respondWith(netwerkEerst(verzoek));
    } else {
      e.respondWith(fetch(verzoek).catch(() => caches.match("/offline")));
    }
  }
});

self.addEventListener("message", (e) => {
  const bericht = e.data || {};
  if (bericht.type === "bewaar") {
    e.waitUntil(Promise.all((bericht.urls || []).map((u) =>
      fetch(u, { credentials: "same-origin" }).then((a) => bewaarPagina(new Request(u), a)).catch(() => null)
    )));
  }
  if (bericht.type === "wissen") {
    e.waitUntil(caches.delete(PAGINAS));
  }
});
