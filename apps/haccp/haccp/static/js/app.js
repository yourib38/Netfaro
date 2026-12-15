// Kernvers HACCP-app: invullen, schaal, offline wachtrij en uitloggen.
// Wat zonder verbinding wordt ingevuld, komt in de wachtrij op dit toestel (localStorage)
// en wordt verstuurd zodra er weer verbinding is.
"use strict";

(function () {
  const lichaam = document.body;
  const gebruiker = lichaam.dataset.gebruiker || "";
  const vestiging = lichaam.dataset.vestiging || "";
  const WACHTRIJ = "haccp-wachtrij";
  const LOKAAL_OPEN = "haccp-lokaal-open";
  const BEWAARD_OP = "haccp-paginas-bewaard";

  // ------------------------------------------------------------ hulpjes

  const csrf = () => (document.querySelector('meta[name="csrf"]') || {}).content || "";

  function leesJson(sleutel, standaard) {
    try { return JSON.parse(localStorage.getItem(sleutel)) || standaard; } catch (e) { return standaard; }
  }
  function schrijfJson(sleutel, waarde) {
    try { localStorage.setItem(sleutel, JSON.stringify(waarde)); } catch (e) { /* vol of uitgezet */ }
  }
  function nieuweUuid() {
    if (crypto.randomUUID) return crypto.randomUUID();
    const b = crypto.getRandomValues(new Uint8Array(16));
    b[6] = (b[6] & 0x0f) | 0x40; b[8] = (b[8] & 0x3f) | 0x80;
    const h = Array.from(b, (x) => x.toString(16).padStart(2, "0")).join("");
    return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
  }
  function getal(tekst) {
    if (tekst === null || tekst === undefined) return null;
    const schoon = String(tekst).trim().replace(",", ".").replace("−", "-").replace(/\s/g, "");
    if (schoon === "" || !/^-?\d+(\.\d+)?$/.test(schoon)) return null;
    return parseFloat(schoon);
  }
  function graden(w) {
    const t = Math.abs(w).toFixed(1).replace(".", ",");
    return (w < 0 ? "−" : "") + t + " °C";
  }
  function grensWaarde(tekst) { return tekst === "" || tekst === undefined ? null : parseFloat(tekst); }
  function binnen(w, min, max) { return (min === null || w >= min) && (max === null || w <= max); }
  function uurMinuut(datum) { return datum.toTimeString().slice(0, 5); }

  // ------------------------------------------------------------ service worker

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js", { scope: "/" }).then(() => {
      if (!gebruiker || !vestiging) return;
      // De invulschermen één keer per 10 minuten op het toestel bewaren, zodat ze offline openen.
      const vorige = Number(sessionStorage.getItem(BEWAARD_OP) || 0);
      if (Date.now() - vorige < 10 * 60 * 1000) return;
      sessionStorage.setItem(BEWAARD_OP, String(Date.now()));
      navigator.serviceWorker.ready.then((reg) => {
        if (!reg.active) return;
        reg.active.postMessage({ type: "bewaar", urls: [
          "/", "/temperatuur", "/temperatuur?moment=opening", "/temperatuur?moment=sluiting",
          "/schoonmaak", "/schoonmaak?moment=opening", "/schoonmaak?moment=sluiting",
          "/ontvangst", "/kerntemperatuur",
        ] });
      });
    }).catch(() => { /* geen https of niet ondersteund: de app werkt dan alleen online */ });
  }

  // ------------------------------------------------------------ balk bovenin

  const balk = document.getElementById("netbalk");
  let balkTimer = null;
  let moetInloggen = false;

  function eigenWachtrij() {
    return leesJson(WACHTRIJ, []).filter((i) => i.gebruiker === gebruiker);
  }

  function toonBalk(tekst, blijven) {
    if (!balk) return;
    clearTimeout(balkTimer);
    if (!tekst) { balk.hidden = true; return; }
    balk.textContent = tekst;
    balk.hidden = false;
    if (!blijven) balkTimer = setTimeout(() => { balk.hidden = true; }, 4000);
  }

  function werkBalkBij() {
    const n = eigenWachtrij().length;
    const stuks = n === 1 ? "1 registratie staat" : `${n} registraties staan`;
    if (!navigator.onLine) {
      toonBalk(n ? `Geen verbinding. ${stuks} op dit toestel en ${n === 1 ? "gaat" : "gaan"} vanzelf door.` : "Geen verbinding. Je kunt gewoon verder invullen.", true);
    } else if (n && moetInloggen) {
      toonBalk(`${stuks} nog op dit toestel. Log opnieuw in om ze te versturen.`, true);
    } else if (n) {
      toonBalk(`${stuks} nog op dit toestel. Versturen…`, true);
    } else if (!balk.hidden && balk.textContent.startsWith("Geen verbinding")) {
      toonBalk("Verbinding is terug.");
    }
  }

  // ------------------------------------------------------------ wachtrij versturen

  let bezig = false;

  async function stuur(data) {
    const regelaar = new AbortController();
    const timer = setTimeout(() => regelaar.abort(), 10000);
    try {
      const antwoord = await fetch("/api/registraties", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf() },
        body: JSON.stringify(data),
        credentials: "same-origin",
        signal: regelaar.signal,
      });
      let inhoud = {};
      try { inhoud = await antwoord.json(); } catch (e) { /* geen json */ }
      return { status: antwoord.status, inhoud };
    } finally {
      clearTimeout(timer);
    }
  }

  async function verstuurWachtrij() {
    if (bezig || !navigator.onLine || !gebruiker) { werkBalkBij(); return; }
    bezig = true;
    let verstuurd = 0;
    try {
      for (const item of eigenWachtrij()) {
        let uitslag;
        try { uitslag = await stuur(item.data); } catch (e) { break; } // nog geen verbinding
        if (uitslag.status === 401 || uitslag.status === 400) { moetInloggen = true; break; }
        if (uitslag.status >= 500) break;
        // 200/201 = opgeslagen, 403/409/422 = kan nooit lukken: niet blijven proberen.
        const rij = leesJson(WACHTRIJ, []).filter((i) => i.data.uuid !== item.data.uuid);
        schrijfJson(WACHTRIJ, rij);
        if (uitslag.status < 300) verstuurd += 1;
      }
    } finally {
      bezig = false;
    }
    if (!eigenWachtrij().length) {
      localStorage.removeItem(LOKAAL_OPEN); // de server weet nu alles
      moetInloggen = false;
      if (verstuurd) toonBalk(verstuurd === 1 ? "1 registratie verstuurd." : `${verstuurd} registraties verstuurd.`);
      else werkBalkBij();
    } else {
      werkBalkBij();
    }
  }

  function zetInWachtrij(data) {
    const rij = leesJson(WACHTRIJ, []);
    rij.push({ gebruiker, gemaakt: new Date().toISOString(), data: Object.assign({}, data, { offline: true, gebruiker, vestiging }) });
    schrijfJson(WACHTRIJ, rij);
    werkBalkBij();
  }

  window.addEventListener("online", verstuurWachtrij);
  window.addEventListener("offline", werkBalkBij);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) verstuurWachtrij(); });
  setInterval(() => { if (eigenWachtrij().length) verstuurWachtrij(); }, 30000);
  verstuurWachtrij();

  // ------------------------------------------------------------ min-teken en schaal

  function leesWaarde(formulier) {
    const veld = formulier.querySelector('input[name="waarde"]');
    if (!veld) return null;
    const w = getal(veld.value);
    if (w === null) return null;
    const teken = formulier.querySelector("[data-teken]");
    const min = teken && teken.getAttribute("aria-pressed") === "true";
    return min && w > 0 ? -w : w;
  }

  function grenzen(formulier) {
    const norm = formulier.querySelector('input[name="norm"]:checked');
    const bron = norm || formulier;
    return { min: grensWaarde(bron.dataset.min), max: grensWaarde(bron.dataset.max) };
  }

  function tekenSchaal(formulier) {
    const schaal = formulier.querySelector("[data-schaal]");
    if (!schaal) return;
    const { min, max } = grenzen(formulier);
    if (min === null && max === null) { schaal.hidden = true; return; }
    schaal.hidden = false;
    let laag, hoog;
    if (min !== null && max !== null) { const m = Math.max(3, (max - min) * 0.6); laag = min - m; hoog = max + m; }
    else if (max !== null) { laag = max - 12; hoog = max + 6; }
    else { laag = min - 15; hoog = min + 15; }
    const pos = (w) => Math.min(100, Math.max(0, ((w - laag) / (hoog - laag)) * 100));
    const goed = schaal.querySelector(".schaal-goed");
    const links = min === null ? 0 : pos(min);
    const rechts = max === null ? 100 : pos(max);
    goed.style.left = links + "%";
    goed.style.width = rechts - links + "%";
    goed.classList.toggle("open-links", min === null);
    goed.classList.toggle("open-rechts", max === null);
    schaal.querySelectorAll(".schaal-tik").forEach((t) => t.remove());
    [min, max].forEach((g) => {
      if (g === null) return;
      const tik = document.createElement("span");
      tik.className = "schaal-tik";
      tik.textContent = (g < 0 ? "−" : "") + Math.abs(g);
      tik.style.left = pos(g) + "%";
      schaal.appendChild(tik);
    });
    const wijzer = schaal.querySelector(".schaal-wijzer");
    const w = leesWaarde(formulier);
    if (w === null) { wijzer.hidden = true; schaal.dataset.staat = ""; return; }
    wijzer.hidden = false;
    wijzer.style.left = pos(w) + "%";
    wijzer.dataset.waarde = graden(w);
    schaal.dataset.staat = binnen(w, min, max) ? "goed" : "fout";
  }

  document.querySelectorAll("[data-teken]").forEach((knop) => {
    knop.addEventListener("click", () => {
      const aan = knop.getAttribute("aria-pressed") !== "true";
      knop.setAttribute("aria-pressed", aan ? "true" : "false");
      knop.textContent = aan ? "−" : "+";
      tekenSchaal(knop.closest("form"));
    });
  });

  document.querySelectorAll("form[data-registratie]").forEach((f) => {
    const veld = f.querySelector('input[name="waarde"]');
    if (veld) {
      veld.addEventListener("input", () => {
        // Typt iemand zelf een min, zet dan de knop goed.
        if (veld.value.trim().startsWith("-") || veld.value.trim().startsWith("−")) {
          veld.value = veld.value.replace(/^\s*[-−]/, "");
          const t = f.querySelector("[data-teken]");
          if (t) { t.setAttribute("aria-pressed", "true"); t.textContent = "−"; }
        }
        tekenSchaal(f);
      });
    }
    f.querySelectorAll('input[name="norm"]').forEach((r) => r.addEventListener("change", () => {
      const tempBlok = f.querySelector("[data-temperatuur]");
      const { min, max } = grenzen(f);
      if (tempBlok) tempBlok.hidden = min === null && max === null;
      // Diepvries: min-teken alvast aan
      const t = f.querySelector("[data-teken]");
      if (t) { const aan = max !== null && max < 0; t.setAttribute("aria-pressed", aan ? "true" : "false"); t.textContent = aan ? "−" : "+"; }
      tekenSchaal(f);
    }));
    tekenSchaal(f);
    f.addEventListener("submit", (e) => { e.preventDefault(); verwerkFormulier(f); });
  });

  // ------------------------------------------------------------ invullen

  function lokaalOpen() { return leesJson(LOKAAL_OPEN, {}); }

  function openControle(f) {
    if (f.dataset.controleVan) return f.dataset.controleVan;
    if (f.dataset.registratie === "temperatuur") {
      const l = lokaalOpen()[`${vestiging}:${f.dataset.meetpunt}`];
      return l ? l.uuid : "";
    }
    return "";
  }

  // Wat wordt de uitkomst? De server beslist, maar offline moet de app het zelf weten.
  function verwachteUitkomst(f, waarde) {
    const soort = f.dataset.registratie;
    if (soort === "schoonmaak") return "goed";
    if (soort === "ontvangst") {
      const nee = (naam) => (f.querySelector(`input[name="${naam}"]:checked`) || {}).value === "nee";
      if (nee("verpakking") || nee("datum_ok")) return "afwijking";
    }
    const { min, max } = grenzen(f);
    if (waarde === null || binnen(waarde, min, max)) return "goed";
    return openControle(f) ? "afwijking" : "controle";
  }

  function zetUitslag(f, tekst, klasse) {
    const u = f.querySelector("[data-uitslag]");
    if (!u) return;
    u.className = (u.classList.contains("wanneer") ? "wanneer " : "uitslag ") + (klasse || "");
    u.textContent = tekst;
  }

  function verzamel(f) {
    const soort = f.dataset.registratie;
    const data = { uuid: nieuweUuid(), soort, gemeten_op: new Date().toISOString(), vestiging };
    const waarde = (naam) => { const v = f.querySelector(`[name="${naam}"]`); return v ? v.value.trim() : ""; };
    const gekozen = (naam) => (f.querySelector(`input[name="${naam}"]:checked`) || {}).value || "";
    if (soort === "temperatuur") data.meetpunt_id = Number(f.dataset.meetpunt);
    if (soort === "schoonmaak") data.taak_id = Number(f.dataset.taak);
    if (waarde("moment")) data.moment = waarde("moment");
    if (soort === "kern" || soort === "ontvangst") { data.norm = gekozen("norm"); data.omschrijving = waarde("omschrijving"); }
    if (soort === "ontvangst") { data.verpakking = gekozen("verpakking"); data.datum_ok = gekozen("datum_ok"); data.opmerking = waarde("opmerking"); }
    const w = leesWaarde(f);
    if (w !== null) data.waarde = w;
    if (waarde("maatregel")) data.maatregel = waarde("maatregel");
    const cv = openControle(f);
    if (cv) data.controle_van_uuid = cv;
    return data;
  }

  function naOpslaan(f, data, uitkomst, tekst, klasse, opnieuwVanaf) {
    const soort = f.dataset.registratie;
    const mb = f.querySelector("[data-maatregel]");
    if (soort === "schoonmaak") {
      f.classList.add("gedaan");
      const knop = f.querySelector("button");
      if (knop) knop.remove();
      zetUitslag(f, tekst, klasse);
      return;
    }
    const veld = f.querySelector('input[name="waarde"]');
    if (veld) veld.value = "";
    if (uitkomst === "controle") {
      f.dataset.controleVan = data.uuid;
      if (soort === "temperatuur") {
        const open = lokaalOpen();
        open[`${vestiging}:${f.dataset.meetpunt}`] = { uuid: data.uuid, tijd: data.gemeten_op };
        schrijfJson(LOKAAL_OPEN, open);
      } else {
        const melding = f.querySelector("[data-controle-melding]");
        if (melding) {
          melding.hidden = false;
          melding.querySelector("p").textContent = `Controlemeting voor ${data.omschrijving}. ` +
            (soort === "kern" ? "Verhit verder en meet opnieuw." : "Meet een tweede product uit dezelfde levering.");
        }
      }
    } else {
      delete f.dataset.controleVan;
      if (soort === "temperatuur") {
        const open = lokaalOpen();
        delete open[`${vestiging}:${f.dataset.meetpunt}`];
        schrijfJson(LOKAAL_OPEN, open);
      } else {
        f.reset();
        const melding = f.querySelector("[data-controle-melding]");
        if (melding) melding.hidden = true;
        f.querySelectorAll('input[name="norm"]:checked').forEach((r) => r.dispatchEvent(new Event("change")));
      }
      if (mb) { mb.hidden = true; const t = mb.querySelector("textarea"); if (t) t.value = ""; }
    }
    zetUitslag(f, tekst, klasse);
    tekenSchaal(f);
    voegToeAanLijst(data, uitkomst);
  }

  function voegToeAanLijst(data, uitkomst) {
    const tabel = document.querySelector(".log tbody");
    if (!tabel || data.soort === "temperatuur" || data.soort === "schoonmaak") return;
    const tr = document.createElement("tr");
    if (uitkomst === "afwijking") tr.className = "is-afwijking";
    const td = (tekst, klasse) => { const c = document.createElement("td"); c.textContent = tekst; if (klasse) c.className = klasse; return c; };
    tr.append(td(uurMinuut(new Date()), "tijd"),
      td(`${data.omschrijving}${data.waarde !== undefined ? ": " + graden(data.waarde) : ""}${uitkomst !== "goed" ? (uitkomst === "controle" ? " (opnieuw meten)" : " (afwijking)") : ""}`),
      td("jij", "zacht"));
    tabel.prepend(tr);
    const leeg = document.querySelector(".blad .leeg");
    if (leeg && leeg.textContent.startsWith("Nog niets")) leeg.closest(".blad").remove();
  }

  async function verwerkFormulier(f) {
    const knop = f.querySelector("button:not([data-teken])");
    const soort = f.dataset.registratie;
    const data = verzamel(f);

    if (soort !== "schoonmaak") {
      const { min, max } = grenzen(f);
      const temperatuurNodig = !(soort === "ontvangst" && min === null && max === null);
      if ((soort === "kern" || soort === "ontvangst") && !data.omschrijving) {
        zetUitslag(f, soort === "kern" ? "Vul het product in." : "Vul de leverancier en het product in.", "afwijking");
        f.querySelector('[name="omschrijving"]').focus();
        return;
      }
      if (temperatuurNodig && data.waarde === undefined) {
        zetUitslag(f, "Vul een temperatuur in, bijvoorbeeld 4,5.", "afwijking");
        f.querySelector('input[name="waarde"]').focus();
        return;
      }
      if (!temperatuurNodig) delete data.waarde;
    }

    const verwacht = verwachteUitkomst(f, data.waarde === undefined ? null : data.waarde);
    const mb = f.querySelector("[data-maatregel]");
    if (verwacht === "afwijking" && !data.maatregel && mb) {
      mb.hidden = false;
      mb.querySelector("textarea").focus();
      zetUitslag(f, "Vul in wat je hebt gedaan en sla dan op.", "afwijking");
      return;
    }

    if (knop) knop.disabled = true;
    try {
      if (!navigator.onLine) throw new Error("offline");
      const uitslag = await stuur(data);
      if (uitslag.status === 201 || uitslag.status === 200) {
        const i = uitslag.inhoud;
        let tekst = i.bericht;
        if (soort === "schoonmaak") tekst = `Gedaan om ${i.tijd} door jou`;
        else if (i.uitkomst === "goed" && data.waarde !== undefined) {
          tekst = data.controle_van_uuid ? `${graden(data.waarde)} om ${i.tijd}. Controlemeting is goed.`
            : `${graden(data.waarde)} opgeslagen om ${i.tijd}. Binnen de grens.`;
        }
        naOpslaan(f, data, i.uitkomst, tekst, i.uitkomst, i.opnieuw_vanaf);
      } else if (uitslag.status === 422) {
        zetUitslag(f, uitslag.inhoud.bericht, "afwijking");
        if (uitslag.inhoud.maatregel_nodig && mb) { mb.hidden = false; mb.querySelector("textarea").focus(); }
      } else if (uitslag.status === 401) {
        zetInWachtrij(data);
        moetInloggen = true;
        naOpslaan(f, data, verwacht, "Bewaard op dit toestel. Je bent uitgelogd: log opnieuw in om te versturen.", "wacht");
        werkBalkBij();
      } else if (uitslag.status >= 500) {
        throw new Error("server");
      } else {
        zetUitslag(f, (uitslag.inhoud && uitslag.inhoud.bericht) || "Opslaan lukte niet. Laad de pagina opnieuw.", "afwijking");
      }
    } catch (e) {
      // Geen verbinding: bewaren op het toestel en later versturen.
      zetInWachtrij(data);
      let tekst = "Bewaard op dit toestel. Wordt verstuurd zodra er verbinding is.";
      if (verwacht === "controle") {
        const minuten = soort === "temperatuur" ? Number(lichaam.dataset.wachten || 30) : 0;
        tekst += minuten ? ` Buiten de grens: meet om ${uurMinuut(new Date(Date.now() + minuten * 60000))} opnieuw.`
          : " Buiten de grens: meet opnieuw.";
      }
      if (verwacht === "afwijking") tekst += " Dit is een afwijking.";
      naOpslaan(f, data, verwacht, soort === "schoonmaak" ? "Gedaan, wacht op verbinding" : tekst, "wacht");
    } finally {
      if (knop && knop.isConnected) knop.disabled = false;
    }
  }

  // Controlemeting voor kern of ontvangst: formulier alvast invullen
  document.querySelectorAll("[data-vul-controle]").forEach((knop) => {
    knop.addEventListener("click", () => {
      const f = document.querySelector("form[data-registratie]");
      f.dataset.controleVan = knop.dataset.uuid;
      f.querySelector('[name="omschrijving"]').value = knop.dataset.omschrijving;
      const r = f.querySelector(`input[name="norm"][value="${knop.dataset.norm}"]`);
      if (r) { r.checked = true; r.dispatchEvent(new Event("change")); }
      const melding = f.querySelector("[data-controle-melding]");
      melding.hidden = false;
      melding.querySelector("p").textContent = `Controlemeting voor ${knop.dataset.omschrijving}.`;
      knop.closest(".melding").remove();
      f.querySelector('input[name="waarde"]').focus();
    });
  });

  // ------------------------------------------------------------ slider met vestigingen (beheerpanel)

  document.querySelectorAll("[data-slider]").forEach((slider) => {
    const baan = slider.querySelector("[data-slider-baan]");
    const terug = slider.querySelector("[data-slider-terug]");
    const verder = slider.querySelector("[data-slider-verder]");
    const werkBij = () => {
      terug.disabled = baan.scrollLeft <= 2;
      verder.disabled = baan.scrollLeft + baan.clientWidth >= baan.scrollWidth - 2;
    };
    terug.addEventListener("click", () => baan.scrollBy({ left: -baan.clientWidth * 0.8 }));
    verder.addEventListener("click", () => baan.scrollBy({ left: baan.clientWidth * 0.8 }));
    baan.addEventListener("scroll", werkBij, { passive: true });
    window.addEventListener("resize", werkBij);
    // De gekozen vestiging in beeld zetten, zonder animatie
    const gekozen = baan.querySelector("[data-gekozen]");
    if (gekozen) {
      baan.style.scrollBehavior = "auto";
      const li = gekozen.parentElement;
      baan.scrollLeft = li.offsetLeft - baan.clientWidth / 2 + li.offsetWidth / 2;
      baan.style.scrollBehavior = "";
    }
    werkBij();
  });

  // ------------------------------------------------------------ overige knoppen

  document.querySelectorAll("[data-auto-verzenden]").forEach((s) => s.addEventListener("change", () => s.form.submit()));
  document.querySelectorAll("[data-afdrukken]").forEach((k) => k.addEventListener("click", () => window.print()));

  // Uitloggen: eerst proberen te versturen, en de bewaarde pagina's van dit toestel halen.
  document.querySelectorAll("[data-uitloggen]").forEach((link) => {
    link.addEventListener("click", async (e) => {
      e.preventDefault();
      await verstuurWachtrij();
      const n = eigenWachtrij().length;
      if (n && link.dataset.bevestigd !== "ja") {
        toonBalk(`${n === 1 ? "1 registratie is" : n + " registraties zijn"} nog niet verstuurd. Ze gaan door als jij weer inlogt. Tik nog een keer op Uitloggen om toch uit te loggen.`, true);
        link.dataset.bevestigd = "ja";
        return;
      }
      sessionStorage.removeItem(BEWAARD_OP);
      try {
        if (navigator.serviceWorker && navigator.serviceWorker.controller) navigator.serviceWorker.controller.postMessage({ type: "wissen" });
        if (window.caches) await caches.delete("haccp-paginas");
      } catch (fout) { /* niet erg */ }
      window.location.href = link.href;
    });
  });

  // ------------------------------------------------------------ menu rechtsboven

  document.querySelectorAll("[data-menu]").forEach((menu) => {
    document.addEventListener("click", (e) => { if (menu.open && !menu.contains(e.target)) menu.open = false; });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && menu.open) { menu.open = false; menu.querySelector("summary").focus(); }
    });
  });

  // ------------------------------------------------------------ zoeken in een lijst (andere vestiging)

  document.querySelectorAll("[data-zoek]").forEach((veld) => {
    const lijst = document.querySelector(veld.dataset.zoek);
    if (!lijst) return;
    const leeg = lijst.querySelector("[data-zoek-leeg]");
    veld.addEventListener("input", () => {
      const woorden = veld.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
      let zichtbaar = 0;
      lijst.querySelectorAll("[data-zoekterm]").forEach((rij) => {
        const past = woorden.every((w) => rij.dataset.zoekterm.includes(w));
        rij.hidden = !past;
        if (past) zichtbaar++;
      });
      lijst.querySelectorAll("[data-zoekgroep]").forEach((g) => { g.hidden = !g.querySelector("[data-zoekterm]:not([hidden])"); });
      if (leeg) leeg.hidden = zichtbaar > 0;
    });
  });

  werkBalkBij();
})();
