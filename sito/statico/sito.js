/* Dizionario dialettale cerignolano — ricerca e piccole funzioni delle pagine.
   Tutto gira nel browser: l'indice delle parole (cerca.json) si scarica una volta sola,
   alla prima ricerca, e poi resta nella memoria del browser. */
(function () {
  "use strict";

  var R = document.body.getAttribute("data-radice") || "";

  // ------------------------------------------------------------ tema chiaro / scuro
  // Il pulsante mostra il tema in cui si passa. La scelta resta salvata nel browser.
  var ICONA_LUNA = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M21 14.5A9 9 0 0 1 9.5 3a9 9 0 1 0 11.5 11.5z"/></svg>';
  var ICONA_SOLE = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4.5" fill="currentColor"/><g stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 2v2.5M12 19.5V22M2 12h2.5M19.5 12H22M4.9 4.9l1.8 1.8M17.3 17.3l1.8 1.8M4.9 19.1l1.8-1.8M17.3 6.7l1.8-1.8"/></g></svg>';
  var radiceHtml = document.documentElement;
  var bottoneTema = document.getElementById("cambia-tema");

  function temaAttuale() {
    var scelto = radiceHtml.getAttribute("data-tema");
    if (scelto) return scelto;
    return window.matchMedia && matchMedia("(prefers-color-scheme: dark)").matches ? "scuro" : "chiaro";
  }
  function aggiornaBottoneTema() {
    var scuro = temaAttuale() === "scuro";
    bottoneTema.innerHTML = (scuro ? ICONA_SOLE : ICONA_LUNA) +
      '<span class="testo-tema">' + (scuro ? "Chiaro" : "Scuro") + "</span>";
    bottoneTema.setAttribute("aria-label", scuro ? "Passa al tema chiaro" : "Passa al tema scuro");
    bottoneTema.title = bottoneTema.getAttribute("aria-label");
  }
  if (bottoneTema) {
    aggiornaBottoneTema();
    bottoneTema.hidden = false;
    bottoneTema.addEventListener("click", function () {
      var nuovo = temaAttuale() === "scuro" ? "chiaro" : "scuro";
      radiceHtml.setAttribute("data-tema", nuovo);
      try { localStorage.setItem("tema", nuovo); } catch (e) {}
      aggiornaBottoneTema();
    });
    if (window.matchMedia) {
      matchMedia("(prefers-color-scheme: dark)").addEventListener("change", aggiornaBottoneTema);
    }
  }

  // ------------------------------------------------------------ normalizzazione
  // «abbruscè», «Abbrusce», «’ngappè» → «abbrusce», «ngappe»: senza accenti, apostrofi,
  // maiuscole e segni.
  function norm(s) {
    return (s || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
      .replace(/[’'‘`´]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
  }

  // Chiave di una grafia con la «e» muta segnata come «ə»: «p{e}gghiè» → «pəgghie».
  function chiaveMuta(grafia) {
    return (grafia || "").replace(/\^\d+/g, "").replace(/\{e\}/g, "ə")
      .normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
      .replace(/[^a-z0-9ə]+/g, "");
  }

  // Grafia → HTML, con la «e» muta più piccola come nelle pagine del sito.
  function grafiaHTML(grafia) {
    return (grafia || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/_/g, "")
      .replace(/\{e\}/g, '<span class="em">e</span>')
      .replace(/\^(\d+)/g, "<sup>$1</sup>");
  }

  // ------------------------------------------------------------ somiglianza tra parole
  // La grafia del cerignolano non è fissa: chi scrive spesso omette la «e» muta
  // (pgghiè per p{e}gghiè), scambia vocali vicine (fredd{e} per fridd{e}), raddoppia o no le
  // consonanti, scrive c per k o i per j. Questa è una «distanza» tra la parola scritta e
  // quella del dizionario in cui questi scarti costano poco, gli altri errori costano 1.
  var VOCALI = "aeiouə";
  function vocale(c) { return VOCALI.indexOf(c) >= 0; }

  function costoSostituzione(a, b) {          // a: lettera scritta, b: lettera del dizionario
    if (a === b) return 0;
    if (b === "ə") return vocale(a) ? 0.2 : 1;
    if (vocale(a) && vocale(b)) {
      var coppia = a + b;
      return (coppia === "ei" || coppia === "ie" || coppia === "ou" || coppia === "uo") ? 0.3 : 0.6;
    }
    var c2 = a + b;
    if (c2 === "ck" || c2 === "kc" || c2 === "ij" || c2 === "ji") return 0.3;
    return 1;
  }
  function costoOmissione(k, j) {             // la lettera k[j] del dizionario manca nello scritto
    var c = k[j];
    if (c === "ə") return 0.1;
    if (j > 0 && k[j - 1] === c && !vocale(c)) return 0.3;    // consonante doppia scritta semplice
    return vocale(c) ? 0.6 : 1;
  }
  function costoAggiunta(q, i) {              // la lettera q[i] scritta in più
    var c = q[i];
    if (i > 0 && q[i - 1] === c && !vocale(c)) return 0.3;    // consonante semplice scritta doppia
    return c === "e" ? 0.4 : 1;
  }

  // Distanza tra q (scritto) e k (dizionario). Con «inizio» confronta q con l'inizio di k
  // (per i suggerimenti mentre si scrive). Si ferma appena supera «limite».
  function distanza(q, k, inizio, limite) {
    var m = k.length, prec = [0], cur = [], i, j;
    for (j = 1; j <= m; j++) prec[j] = prec[j - 1] + costoOmissione(k, j - 1);
    for (i = 1; i <= q.length; i++) {
      cur = [prec[0] + costoAggiunta(q, i - 1)];
      var minimo = cur[0];
      for (j = 1; j <= m; j++) {
        var c = Math.min(prec[j - 1] + costoSostituzione(q[i - 1], k[j - 1]),
                         prec[j] + costoAggiunta(q, i - 1),
                         cur[j - 1] + costoOmissione(k, j - 1));
        cur[j] = c;
        if (c < minimo) minimo = c;
      }
      if (minimo > limite) return Infinity;
      prec = cur;
    }
    if (!inizio) return prec[m];
    var meglio = Infinity;
    for (j = 0; j <= m; j++) if (prec[j] < meglio) meglio = prec[j];
    return meglio;
  }

  function limiteDistanza(lunghezza) { return lunghezza <= 4 ? 0.7 : lunghezza <= 7 ? 1.2 : 1.8; }

  // ------------------------------------------------------------ indice
  var indice = null, promessa = null;

  function carica() {
    if (!promessa) {
      promessa = fetch(R + "cerca.json")
        .then(function (r) { return r.json(); })
        .then(function (j) {
          indice = [];
          j.d.forEach(function (x) {
            var km = chiaveMuta(x[6] || x[1]);
            indice.push({
              t: "d", id: x[0], lemma: x[1], omo: x[2], cat: x[3], sig: x[4], grafia: x[6],
              giorno: x[7], km: km,
              k: km.replace(/ə/g, "e"), ks: km.replace(/ə/g, ""),
              s: " " + norm(x[4]) + " ", f: x[5] ? " " + norm(x[5]) + " " : "", fr: x[5],
              u: "voce/" + encodeURIComponent(x[0]) + "/"
            });
          });
          j.i.forEach(function (x) {
            var k = norm(x[1]).replace(/ /g, "");
            indice.push({
              t: "i", id: x[0], lemma: x[1], omo: 0, cat: "", sig: x[3],
              k: k, ks: k, km: k, s: " " + norm(x[3]) + " ", f: "",
              u: "italiano/" + x[2] + "/#" + encodeURIComponent(x[0])
            });
          });
          return indice;
        });
    }
    return promessa;
  }

  // Punteggio: prima la parola esatta (anche scritta senza «e» mute), poi le parole che
  // iniziano così, poi le parole dialettali simili (vocali e «e» mute diverse), poi quelle che
  // la contengono, poi le voci in cui compare nel significato o nei modi di dire.
  function cerca(q) {
    var qn = norm(q), qc = qn.replace(/ /g, "");
    if (!qc) return [];
    var out = [], lunga = qc.length >= 3;
    var limite = limiteDistanza(qc.length);
    for (var n = 0; n < indice.length; n++) {
      var x = indice[n], p = 0, dove = "lemma", dist;
      var d = x.t === "d";
      if (x.k === qc || x.ks === qc) p = d ? 100 : 95;
      else if (x.k.indexOf(qc) === 0 || x.ks.indexOf(qc) === 0) p = d ? 80 : 75;
      else if (d && lunga && (dist = distanza(qc, x.km, false, limite)) <= limite) p = 70 - dist * 20;
      else if (lunga && (x.k.indexOf(qc) > 0 || x.ks.indexOf(qc) > 0)) p = d ? 55 : 50;
      else if (d && qc.length >= 4 && (dist = distanza(qc, x.km, true, limite * 0.8)) <= limite * 0.8) p = 48 - dist * 15;
      else if (lunga && x.s.indexOf(" " + qn) >= 0) { p = d ? 40 : 30; dove = d ? "significato" : "traduzione"; }
      else if (lunga && x.f && x.f.indexOf(" " + qn) >= 0) { p = 20; dove = "frase"; }
      if (p) out.push({ x: x, p: p, dove: dove });
    }
    out.sort(function (a, b) {
      return b.p - a.p || a.x.k.length - b.x.k.length ||
        (a.x.k < b.x.k ? -1 : a.x.k > b.x.k ? 1 : 0) || a.x.omo - b.x.omo;
    });
    return out;
  }

  // ------------------------------------------------------------ disegno di un risultato
  function el(tag, cls, testo) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (testo != null) e.textContent = testo;
    return e;
  }

  function corto(s, n) { return s.length > n ? s.slice(0, n - 1).replace(/\s+\S*$/, "") + "…" : s; }

  function frammentoFrase(fr, q) {
    // la frase in cui compare la parola cercata (per i risultati «nei modi di dire»)
    var parti = fr.split(" · "), qn = norm(q);
    for (var i = 0; i < parti.length; i++) {
      if ((" " + norm(parti[i]) + " ").indexOf(" " + qn) >= 0) return parti[i];
    }
    return parti[0];
  }

  function contenuto(a, r, q) {
    var x = r.x;
    var b = el("b");
    if (x.grafia) b.innerHTML = grafiaHTML(x.grafia); else b.textContent = x.lemma;
    a.appendChild(b);
    if (x.omo) a.appendChild(el("sup", null, String(x.omo)));
    a.appendChild(el("span", "sez", x.t === "d" ? "dialetto" : "italiano"));
    var testo = r.dove === "frase" ? frammentoFrase(x.fr, q) : (x.cat ? x.cat + " " : "") + x.sig;
    if (testo) a.appendChild(el("span", "sig", corto(testo, 110)));
  }

  // ------------------------------------------------------------ suggerimenti
  var campo = document.getElementById("q");
  var lista = document.getElementById("suggerimenti");
  var scelto = -1, voci = [];

  function chiudi() {
    lista.hidden = true; lista.innerHTML = ""; scelto = -1; voci = [];
    campo.setAttribute("aria-expanded", "false");
    campo.removeAttribute("aria-activedescendant");
  }

  function evidenzia(n) {
    voci.forEach(function (li, i) { li.setAttribute("aria-selected", i === n ? "true" : "false"); });
    scelto = n;
    if (n >= 0) {
      campo.setAttribute("aria-activedescendant", voci[n].id);
      voci[n].scrollIntoView({ block: "nearest" });
    } else campo.removeAttribute("aria-activedescendant");
  }

  function mostra() {
    var q = campo.value;
    if (!norm(q)) { chiudi(); return; }
    carica().then(function () {
      if (campo.value !== q) return;       // l'utente ha già scritto altro
      var ris = cerca(q);
      lista.innerHTML = ""; voci = []; scelto = -1;
      ris.slice(0, 8).forEach(function (r, i) {
        var li = el("li"); li.id = "sug-" + i; li.setAttribute("role", "option");
        var a = el("a"); a.href = R + r.x.u; a.tabIndex = -1;
        contenuto(a, r, q);
        li.appendChild(a); lista.appendChild(li); voci.push(li);
      });
      var tutti = el("li", "tutti"); tutti.setAttribute("role", "option"); tutti.id = "sug-tutti";
      var a = el("a", null, ris.length ? "Tutti i risultati (" + ris.length + ") →" : "Nessuna parola trovata");
      a.href = R + "cerca/?q=" + encodeURIComponent(q); a.tabIndex = -1;
      tutti.appendChild(a); lista.appendChild(tutti); voci.push(tutti);
      lista.hidden = false;
      campo.setAttribute("aria-expanded", "true");
    });
  }

  if (campo && lista) {
    campo.addEventListener("focus", function () { carica(); });
    campo.addEventListener("input", mostra);
    campo.addEventListener("keydown", function (e) {
      if (lista.hidden) return;
      if (e.key === "ArrowDown") { e.preventDefault(); evidenzia(Math.min(scelto + 1, voci.length - 1)); }
      else if (e.key === "ArrowUp") { e.preventDefault(); evidenzia(Math.max(scelto - 1, -1)); }
      else if (e.key === "Escape") { chiudi(); }
      else if (e.key === "Enter" && scelto >= 0) {
        e.preventDefault();
        location.href = voci[scelto].querySelector("a").href;
      }
    });
    document.addEventListener("click", function (e) {
      if (!e.target.closest || !e.target.closest(".cerca")) chiudi();
    });
  }

  // ------------------------------------------------------------ pagina dei risultati
  var risultati = document.getElementById("risultati");
  if (risultati) {
    var q = new URLSearchParams(location.search).get("q") || "";
    if (campo) campo.value = q;
    if (norm(q)) {
      risultati.innerHTML = "<p>Ricerca in corso…</p>";
      carica().then(function () {
        var ris = cerca(q);
        document.getElementById("titolo-ricerca").textContent = "Risultati per «" + q + "»";
        document.title = "«" + q + "» — Dizionario dialettale cerignolano";
        risultati.innerHTML = "";
        if (!ris.length) {
          risultati.appendChild(el("p", null, "Nessuna parola trovata. Prova a scrivere solo l’inizio della parola."));
          return;
        }
        var gruppi = [
          ["Parole dialettali", function (r) { return r.x.t === "d" && r.dove === "lemma"; }],
          ["Parole italiane", function (r) { return r.x.t === "i" && r.dove === "lemma"; }],
          ["Nel significato di una voce dialettale", function (r) { return r.dove === "significato"; }],
          ["Nelle traduzioni in dialetto", function (r) { return r.dove === "traduzione"; }],
          ["Nei modi di dire e nei proverbi", function (r) { return r.dove === "frase"; }]
        ];
        // i gruppi in ordine di pertinenza: prima quello con il risultato migliore
        // (chi cerca «pane» vede prima la parola italiana, chi cerca «abbinde» quella dialettale)
        gruppi = gruppi.map(function (g) { return [g[0], ris.filter(g[1])]; })
          .filter(function (g) { return g[1].length; })
          .sort(function (a, b) { return b[1][0].p - a[1][0].p; });
        gruppi.forEach(function (g) {
          var scelti = g[1];
          var sez = el("section", "gruppo-risultati");
          sez.appendChild(el("h2", null, g[0] + " (" + scelti.length + ")"));
          var ul = el("ul");
          scelti.slice(0, 150).forEach(function (r) {
            var li = el("li", "risultato"), a = el("a");
            a.href = R + r.x.u; contenuto(a, r, q); li.appendChild(a); ul.appendChild(li);
          });
          sez.appendChild(ul);
          if (scelti.length > 150) sez.appendChild(el("p", "nota-elenco", "… e altri " + (scelti.length - 150) + ": prova una ricerca più precisa."));
          risultati.appendChild(sez);
        });
      }).catch(function () {
        risultati.innerHTML = "<p>Non è stato possibile caricare l’indice delle parole.</p>";
      });
    }
  }

  // ------------------------------------------------------------ parola e proverbio del giorno
  // Cambiano ogni giorno anche senza ripubblicare il sito: la formula è la stessa di
  // sito/genera.py. I pulsanti ne mostrano un altro a caso.
  var oggi = Math.floor(Date.now() / 864e5);
  function delGiorno(quanti) { return (oggi * 7919) % quanti; }
  function aCaso(quanti) { return Math.floor(Math.random() * quanti); }

  var proverbio = document.getElementById("proverbio-del-giorno");
  if (proverbio && window.fetch) {
    fetch(R + "proverbi.json").then(function (r) { return r.json(); }).then(function (elenco) {
      if (!elenco.length) return;
      function mostraProverbio(p) {
        proverbio.querySelector("p").innerHTML = p[0];
        var a = proverbio.querySelector("footer a");
        a.href = R + p[1]; a.innerHTML = "<i>" + p[2] + "</i>";
      }
      mostraProverbio(elenco[delGiorno(elenco.length)]);
      var bottone = document.getElementById("altro-proverbio");
      bottone.hidden = false;
      bottone.addEventListener("click", function () { mostraProverbio(elenco[aCaso(elenco.length)]); });
    }).catch(function () {});
  }

  var parola = document.getElementById("parola-del-giorno");
  if (parola && window.fetch) {
    carica().then(function () {
      var adatte = indice.filter(function (x) { return x.giorno; });
      if (!adatte.length) return;
      function mostraParola(x) {
        var a = parola.querySelector(".parola-grafia a");
        a.href = R + x.u;
        a.innerHTML = "<b>" + grafiaHTML(x.grafia) + "</b>" + (x.omo ? "<sup>" + x.omo + "</sup>" : "");
        parola.querySelector(".categoria").textContent = x.cat;
        parola.querySelector(".parola-significato").textContent = corto(x.sig, 160);
      }
      mostraParola(adatte[delGiorno(adatte.length)]);
      var bottone = document.getElementById("altra-parola");
      bottone.hidden = false;
      bottone.addEventListener("click", function () { mostraParola(adatte[aCaso(adatte.length)]); });
    }).catch(function () {});
  }

  // ------------------------------------------------------------ filtro di proverbi e modi di dire
  var filtro = document.querySelector("[data-filtra]");
  if (filtro) {
    var righe = Array.prototype.slice.call(document.querySelectorAll(filtro.getAttribute("data-filtra") + " > li"));
    var testi = righe.map(function (li) { return " " + norm(li.textContent); });
    var conta = document.getElementById("conta-filtro");
    filtro.addEventListener("input", function () {
      var q = norm(filtro.value), visibili = 0;
      righe.forEach(function (li, i) {
        var ok = !q || testi[i].indexOf(" " + q) >= 0;
        li.hidden = !ok; if (ok) visibili++;
      });
      conta.textContent = q ? visibili + " trovati" : "";
    });
  }
})();
