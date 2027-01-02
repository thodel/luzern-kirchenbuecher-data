"use strict";
/* Kirchenbücher Kanton Luzern: a person-centred viewer. Everything shown is a machine reading that nobody has checked. */
const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
let lang = (() => { try { return localStorage.getItem("luzern-lang") || "de"; } catch { return "de"; } })();
const T = (de, en) => lang === "de" ? de : en;
const app = $("#app"), cache = {}, state = { osd: null };
const load = n => cache[n] ||= fetch(`data/${n}.json`, { cache: "no-cache" }).then(r => { if (!r.ok) throw new Error(`${n}: ${r.status}`); return r.json(); });
const num = x => Number(x).toLocaleString("de-CH");
const VSURL = "https://thodel.github.io/vernetzte-schweiz/#/e/";
const fold = s => String(s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ß/g, "ss");
// columns of persons.json
const [ID, VN, FN, MN, SEX, BORN, BQ, DIED, Y0, Y1, ORIG, PLACES, TYPES, FATHER, NENT, SKEY, FKEY] = Array(17).keys();
const TYPE = () => ({ t: T("Taufe", "Baptism"), e: T("Trauung", "Marriage"), d: T("Todesfall", "Death"), f: T("Firmung", "Confirmation"), j: T("Jahrzeit", "Anniversary mass"), r: T("Eheregister", "Marriage index") });
const ROLE = () => ({ kind: T("Kind", "child"), vater: T("Vater", "father"), mutter: T("Mutter", "mother"), grossvater_v: T("Grossvater väterlicherseits", "paternal grandfather"), grossvater_m: T("Grossvater mütterlicherseits", "maternal grandfather"), pate: T("Pate", "godfather"), patin: T("Patin", "godmother"), braeutigam: T("Bräutigam", "groom"), braut: T("Braut", "bride"), vater_braeutigam: T("Vater des Bräutigams", "groom’s father"), mutter_braeutigam: T("Mutter des Bräutigams", "groom’s mother"), vater_braut: T("Vater der Braut", "bride’s father"), mutter_braut: T("Mutter der Braut", "bride’s mother"), verstorben: T("verstorben", "deceased"), ehepartner: T("Ehepartner der verstorbenen Person", "spouse of the deceased"), pfarrer: T("Pfarrer", "pastor"), andere: T("erwähnt", "mentioned"), ehe_reg: T("Ehe laut Register", "marriage per index"), firmling: T("Firmling", "confirmand"), firmpate: T("Firmpate/-patin", "sponsor"), stellvertreter: T("Stellvertretung", "proxy"), zeuge: T("Zeuge", "witness"), stifter: T("Stifter/Stifterin", "founder"), mitglied: T("Mitglied", "member"), patenkind: T("Patenkind", "godchild"), partner: T("Ehe", "marriage") });
const MON = () => T("Jan. Febr. März April Mai Juni Juli Aug. Sept. Okt. Nov. Dez.", "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec").split(" ");
function dt(iso) {
  const m = /^(\d{4})(?:-(\d\d)-(\d\d))?/.exec(iso || ""); if (!m) return "";
  if (!m[2] || m[2] === "00") return m[1];
  return `${m[3] === "00" ? "" : +m[3] + T(". ", " ")}${MON()[m[2] - 1] || ""} ${m[1]}`;
}
const name = p => [p[VN], p[FN]].filter(Boolean).map(esc).join(" ") || T("ohne Namen", "unnamed");
const full = p => name(p) + (p[MN] ? ` <small>${T("verh.", "m.")} ${esc(p[MN])}</small>` : "");
const life = p => {
  const b = p[BORN] ? (p[BQ] === "alter" ? "~" : "*") + p[BORN].slice(0, 4) : "", d = p[DIED] ? "†" + p[DIED].slice(0, 4) : "";
  if (b || d) return [b, d].filter(Boolean).join(" ");
  if (!p[Y0]) return T("undatiert", "undated");
  return (p[TYPES] === "r" ? "~" : "") + (p[Y0] === p[Y1] ? p[Y0] : `${p[Y0]}–${p[Y1]}`);
};
let P, IX;
async function persons() { if (!P) { P = await load("persons"); IX = new Map(P.map(p => [p[ID], p])); } return P; }
const href = id => `#/person/${id}`;
const plink = id => { const p = IX.get(id); return p ? `<a href="${href(id)}">${full(p)}</a> <small>${life(p)}</small>` : esc(id); };
const SIG = ["", "124.1", "124.2", "124.3", "124.4", "125.1", "125.2", "125.3", "125.4", "125.5", "125.6", "125.7", "126.1", "126.5", "126.6", "126.7", "126.8", "127.1", "127.2", "127.3"], sig = v => `FA 29/${SIG[v]}`, rec = v => `https://dls.staatsarchiv.lu.ch/p/record/${v < 13 ? 1231862 + v : 1231864 + v}`;
const cite = e => `${sig(e[1])}, ${e[0] === "r" ? T("Register, S. ", "index, p. ") + esc(e[3]) : [e[3] && T("Bl. ", "fol. ") + esc(e[3]), e[4] && "Nr. " + esc(e[4]).replace(/\.$/, "")].filter(Boolean).join(", ") || T("Aufnahme ", "image ") + +e[2].slice(15, 19)}`;
// Page images are not published (rights not cleared); they exist only in the local copy.
const IMG = ["localhost", "127.0.0.1", "[::1]"].includes(location.hostname);
const READ = () => `<a href="#/entries?t=f">${T("Firmungen", "confirmations")}</a> ${T("und", "and")} <a href="#/entries?t=j">${T("sieben Jahrzeitbücher ab 1502", "seven registers of anniversary masses from 1502 on")}</a>`;
const warn = () => `<p class="caveat">${T("Maschinell gelesen, von niemandem geprüft. Vor dem Zitieren am Original kontrollieren.", "Machine-read and checked by nobody. Compare with the original before citing.")}</p>`;
const GR = () => ({ sicher: T("sicher", "certain"), wahrscheinlich: T("wahrscheinlich", "probable"), "möglich": T("möglich", "possible") });
const grade = g => `<span class="grade g-${g}">${GR()[g] || g}</span>`;

/* ---------- persons ---------- */
const F = { q: "", t: "", y0: 1500, y1: 1930, n: 60, sort: "name" };
async function vPersons(params) {
  const [L, vs] = await Promise.all([persons(), load("vs")]);
  if (params.has("q")) F.q = params.get("q");
  if (params.has("t")) F.t = params.get("t");
  const kinds = [["", T("alle", "all")], ["t", T("getauft", "baptised")], ["e", T("getraut", "married")], ["d", T("verstorben", "deceased")], ["p", T("Paten", "godparents")], ["multi", T("in mehreren Einträgen", "in several entries")], ["vs", "Vernetzte Schweiz"]];
  const bins = Array(43).fill(0); for (const p of L) if (p[Y0]) bins[Math.floor((p[Y0] - 1500) / 10)]++;
  const mx = Math.max(...bins);
  app.innerHTML = `<div class="intro"><h1>${T("Personen in den Luzerner Kirchenbüchern", "Persons in the church books of Lucerne")}</h1>
    <p>${T(`Kirchenbücher des Kantons Luzern, Pfarrei für Pfarrei. Den Anfang macht <b>Luthern</b> im Amt Willisau: Gelesen sind <a href="#/entries?t=t">Taufen</a>, <a href="#/entries?t=e">Ehen</a> und <a href="#/entries?t=d">Todesfälle</a> bis 1875, dazu ${READ()}. Die Tauf-, Ehe- und Sterbebücher vor 1781 folgen. Als nächste Pfarrei ist <b>Zell</b> in Vorbereitung (<a href="#/about">mehr dazu</a>). <b>${num(L.length)}</b> Personen, davon <b>${num(L.filter(p => p[NENT] > 1).length)}</b> in mehreren Einträgen. Dieselbe Person kann mehrfach vorkommen: Zusammengeführt wird nur, was sich belegen lässt.`, `Church books of the Canton of Lucerne, parish by parish, starting with <b>Luthern</b>: <a href="#/entries?t=t">baptisms</a>, <a href="#/entries?t=e">marriages</a> and <a href="#/entries?t=d">deaths</a> up to 1875 have been read, together with ${READ()}. The registers of baptisms, marriages and deaths before 1781 will follow. <b>Zell</b> is the next parish in preparation (<a href="#/about">more</a>). <b>${num(L.length)}</b> persons, <b>${num(L.filter(p => p[NENT] > 1).length)}</b> of them in several entries. One person can occur more than once: records are joined only on evidence.`)}</p>${warn()}</div>
    <div class="filters"><input id="q" type="search" value="${esc(F.q)}" placeholder="${T("Name, Ort, Familie … z. B. «Birrer Joseph Ellbach»", "Name, place, family … e.g. “Birrer Joseph Ellbach”")}" aria-label="${T("Personen suchen", "Search persons")}">
      <div class="yrange"><div class="yr-head"><span>${T("Jahre", "Years")}</span><b id="yl"></b></div><div class="yr-track"><div class="yr-hist">${bins.map((b, i) => `<i data-y="${1500 + i * 10}" style="height:${b ? Math.max(4, 100 * Math.sqrt(b / mx)) : 0}%" title="${1500 + i * 10}–${1509 + i * 10}: ${num(b)}"></i>`).join("")}</div>
      <input type="range" id="y0" min="1500" max="1930" step="5" value="${F.y0}" aria-label="${T("von", "from")}"><input type="range" id="y1" min="1500" max="1930" step="5" value="${F.y1}" aria-label="${T("bis", "to")}"></div></div>
      <select id="sort" aria-label="${T("Sortierung", "Sort")}"><option value="name">${T("nach Name", "by name")}</option><option value="year">${T("nach Jahr", "by year")}</option><option value="n">${T("nach Zahl der Einträge", "by number of entries")}</option></select></div>
    <div class="seg" id="kinds" style="flex-wrap:wrap">${kinds.map(([k, l]) => `<button data-k="${k}" class="${F.t === k ? "on" : ""}" aria-pressed="${F.t === k}">${l}</button>`).join("")}</div>
    <p class="muted small" id="cnt" aria-live="polite"></p><div class="list" id="list"></div><div class="more"></div>`;
  $("#sort").value = F.sort;
  const draw = () => {
    const w = fold(F.q).split(/\s+/).filter(Boolean);
    let R = L.filter(p => {
      if (p[Y0] ? (p[Y1] < F.y0 || p[Y0] > F.y1) : (F.y0 > 1500 || F.y1 < 1930)) return false;
      if (F.t === "vs" ? !vs[p[ID]] : F.t === "main" ? p[TYPES] === "r" : F.t === "multi" ? p[NENT] < 2 : F.t && !p[TYPES].includes(F.t)) return false;
      if (!w.length) return true;
      const h = p._h ||= fold([p[VN], p[FN], p[MN], p[ORIG], p[PLACES].join(" "), p[SKEY], p[FKEY]].join(" "));
      return w.every(x => h.includes(x));
    });
    if (F.sort === "year") R = [...R].sort((a, b) => (a[Y0] || 9999) - (b[Y0] || 9999)); else if (F.sort === "n") R = [...R].sort((a, b) => b[NENT] - a[NENT]);
    $("#yl").textContent = `${F.y0}–${F.y1}`;
    $$(".yr-hist i").forEach(i => i.classList.toggle("in", +i.dataset.y + 9 >= F.y0 && +i.dataset.y <= F.y1));
    $("#cnt").textContent = `${num(R.length)} ${T("Personen", "persons")}`;
    $("#list").innerHTML = R.slice(0, F.n).map(p => prow(p, vs)).join("") || `<p class="empty">${T("Keine Person gefunden.", "No person found.")}</p>`;
    $(".more").innerHTML = R.length > F.n ? `<button class="btn">${T("Weitere zeigen", "Show more")}</button>` : "";
    $(".more button")?.addEventListener("click", () => { F.n += 120; draw(); });
  };
  const re = () => { F.n = 60; draw(); };
  $("#q").oninput = e => { F.q = e.target.value; re(); };
  $("#sort").onchange = e => { F.sort = e.target.value; re(); };
  $("#y0").oninput = e => { F.y0 = Math.min(+e.target.value, F.y1); e.target.value = F.y0; re(); };
  $("#y1").oninput = e => { F.y1 = Math.max(+e.target.value, F.y0); e.target.value = F.y1; re(); };
  $$(".yr-hist i").forEach(i => i.onclick = () => { F.y0 = +i.dataset.y; F.y1 = F.y0 + 10; $("#y0").value = F.y0; $("#y1").value = F.y1; re(); });
  $$("#kinds button").forEach(b => b.onclick = () => { F.t = b.dataset.k; $$("#kinds button").forEach(x => { x.classList.toggle("on", x === b); x.setAttribute("aria-pressed", x === b); }); re(); });
  draw();
}
const TT = () => ({ t: T("Taufe", "baptism"), e: T("Trauung", "marriage"), d: T("Tod", "death"), p: T("Pate/Patin", "godparent"), v: T("Verwandte", "relative"), r: T("Eheregister", "index"), x: T("Pfarrer", "pastor") });
const prow = (p, vs) => `<a class="row prow" href="${href(p[ID])}"><span class="life">${life(p)}</span><span><span class="who">${full(p)}</span>
  <span class="sub">${[p[FATHER] && T("Vater ", "father ") + esc(p[FATHER]), p[PLACES].map(esc).join("; "), p[ORIG] && T("von ", "of ") + esc(p[ORIG])].filter(Boolean).join(" · ")}</span></span>
  <span class="tags">${[...p[TYPES]].map(t => `<span class="tag">${TT()[t] || t}</span>`).join("")}${vs[p[ID]] ? '<span class="tag vs">Vernetzte Schweiz</span>' : ""}</span></a>`;

async function vPerson(id) {
  const [, D, E, vs] = await Promise.all([persons(), load("person"), load("entries"), load("vs")]);
  if (!IX.has(id) && /^r\d/.test(id || "")) { // known from the index only when the link was made, the entry is read now
    const m = /^(.+)-(\d)$/.exec(id), to = m && (await load("alias"))[m[1]]?.[+m[2] + 1];
    if (to && IX.has(to)) return location.replace(href(to));
  }
  if (!IX.has(id)) { // the person was joined with an earlier mention since the link was made
    const m = /^(.+)-(\d+)$/.exec(id || ""), to = m && E[m[1]]?.[13][+m[2]]?.[0];
    if (to && IX.has(to)) return location.replace(href(to));
  }
  const p = IX.get(id), d = D[id]; if (!p) return nf();
  const inTree = await rootOf(id).catch(() => null);
  document.title = `${p[VN]} ${p[FN]} · Kirchenbücher Luzern`;
  const rel = k => d.rel.filter(r => r[0] === k).map(r => r[1]);
  const R = ROLE(), main = new Set(["kind", "verstorben", "braeutigam", "braut", "ehe_reg"]);
  const ev = [...d.ev].sort((a, b) => (E[a[0]][5] || String(E[a[0]][6] || 9999)).localeCompare(E[b[0]][5] || String(E[b[0]][6] || 9999)));
  const kin = (i, l, c = "") => { const q = IX.get(i); return q ? `<a class="kin ${c}" href="${href(i)}"><i>${l}</i>${name(q)}<br><span>${life(q)}</span></a>` : ""; };
  const par = [...rel("vater").map(i => kin(i, T("Vater", "father"))), ...rel("mutter").map(i => kin(i, T("Mutter", "mother")))];
  const kids = [...new Set(rel("kind"))].sort((a, b) => (IX.get(a)[Y0] || 0) - (IX.get(b)[Y0] || 0));
  const sib = new Set(); for (const q of [...rel("vater"), ...rel("mutter")]) for (const r of D[q].rel) if (r[0] === "kind" && r[1] !== id) sib.add(r[1]);
  const gp = []; for (const q of [...rel("vater"), ...rel("mutter")]) for (const r of D[q].rel) if (r[0] === "vater") gp.push(kin(r[1], T("Grossvater", "grandfather")));
  const same = P.filter(q => q[SKEY] === p[SKEY] && q[FKEY] === p[FKEY] && q[ID] !== id && p[SKEY] && (!q[Y0] || !p[Y0] || Math.abs(q[Y0] - p[Y0]) < 60));
  const facts = [[p[BQ] === "get" ? T("getauft/geboren", "baptised/born") : p[BQ] === "alter" ? T("geboren (aus dem Alter beim Tod)", "born (from age at death)") : T("geboren", "born"), dt(p[BORN])], [T("Tod/Begräbnis", "death/burial"), dt(p[DIED])], [T("Heimatort", "place of origin"), esc(p[ORIG])],
    [T("getauft in", "baptised at"), [...new Set(d.ev.filter(v => v[1] === "kind").map(v => E[v[0]][16][0]).filter(Boolean))].map(w => `<a href="#/?q=${encodeURIComponent(w)}">${esc(w)}</a>`).join("; ")], [T("Geburtsort der Kinder", "children baptised at"), [...new Set(d.ev.filter(v => v[1] === "vater" || v[1] === "mutter").map(v => E[v[0]][16][0]).filter(Boolean))].map(w => `<a href="#/?q=${encodeURIComponent(w)}">${esc(w)}</a>`).join("; ")],
    [T("Wohnorte", "residence"), [...new Set(d.ev.map(v => v[4]).filter(Boolean))].map(w => `<a href="#/?q=${encodeURIComponent(w)}">${esc(w)}</a>`).join("; ")], [T("Stand, Zusätze", "status, notes"), [...new Set(d.ev.map(v => v[5]).filter(Boolean))].map(esc).join("; ")],
    [T("Schreibungen", "spellings"), [...new Set(d.ev.map(v => v[2]))].length > 1 ? [...new Set(d.ev.map(v => v[2]))].map(esc).join("; ") : ""]].filter(f => f[1]);
  const god = [["pate", T("Pate", "godfather")], ["patin", T("Patin", "godmother")], ["patenkind", T("Patenkind", "godchild")]].flatMap(([k, l]) => d.rel.filter(r => r[0] === k).map(r => [l, r[1], r[2]]));
  const vw = Object.fromEntries(ev.map(v => [v[0], v[6]]));
  app.innerHTML = `<div class="lnav"><a href="#/">← ${T("alle Personen", "all persons")}</a><a href="#/?q=${encodeURIComponent(p[FN])}">${T("weitere mit dem Namen", "others named")} ${esc(p[FN])}</a></div>
  <h1 class="ptitle">${full(p)}</h1><p class="muted">${life(p)}${p[TYPES] === "r" ? " · " + T("nur aus dem Namensregister bekannt, das Jahr ist nach der Seitenzahl geschätzt", "known only from the name index; the year is estimated from the page number") : ""}</p>${warn()}
  <div class="person"><div>
    ${facts.length ? `<section class="pane"><dl class="facts">${facts.map(f => `<dt>${f[0]}</dt><dd>${f[1]}</dd>`).join("")}</dl></section>` : ""}
    <section class="pane"><h2>${T("Familie", "Family")}</h2>${inTree ? `<p><a href="#/tree/${id}">${T("Im Stammbaum zeigen", "Show in the family tree")} →</a></p>` : ""}${par.length + kids.length + rel("partner").length + gp.length ? `<div class="fam">
      ${gp.length ? `<div class="gen">${gp.join("")}</div>` : ""}${par.length ? `<div class="gen">${par.join("")}</div>` : ""}
      <div class="gen"><span class="kin self"><i>${T("diese Person", "this person")}</i>${name(p)}</span>${rel("partner").map(i => kin(i, T("Ehe", "marriage"))).join("")}</div>
      ${kids.length ? `<div class="gen">${kids.map(i => kin(i, T("Kind", "child"))).join("")}</div>` : ""}</div>` : `<p class="empty">${T("Keine Verwandten in den gelesenen Seiten.", "No relatives in the pages read.")}</p>`}
      ${sib.size ? `<p class="small">${T("Geschwister in den gelesenen Seiten", "Siblings in the pages read")}: ${[...sib].map(plink).join("; ")}</p>` : ""}</section>
    <section class="pane"><h2>${T("Lebenslauf in den Einträgen", "Life in the entries")}</h2><ol class="life-tl">${ev.map(v => { const e = E[v[0]]; return `<li class="${main.has(v[1]) ? "main" : ""}"><span class="when">${e[0] === "r" ? "~" + e[6] : dt(e[5]) || e[6] || T("undatiert", "undated")}</span><b>${TYPE()[e[0]]}</b>: ${R[v[1]] || v[1]}${v[6] ? ` (${esc(v[6])})` : ""}
      ${e[9] ? `<blockquote>${esc(e[9])}</blockquote>` : ""}<a class="src" href="#/entry/${v[0]}">${cite(e)} · ${IMG ? T("Bild und Lesung", "image and reading") : T("Lesung", "reading")}</a></li>`; }).join("")}</ol></section>
  </div><div>
    ${vs[id] ? `<section class="pane vsbox"><h2>Vernetzte Schweiz</h2>${vs[id].map(x => `<div style="margin-bottom:14px"><p>${grade(x[1])} ${x[0] ? `<a href="${VSURL}${x[0]}">${esc(x[2])}, ${x[4][0][0]}${x[4].length > 1 ? "–" + x[4].at(-1)[0] : ""}</a>` : esc(x[2])} <span class="muted small">${x[5] === "ptt" ? T("Telefonbuch", "phone book") : T("Adressbuch", "address book")}</span></p>${x[4].slice(0, 3).map(r => `<p class="rec">${r[0]}: ${esc(r[1])}</p>`).join("")}<p class="muted small">${T("Beleg", "Evidence")}: ${x[3].map(esc).join("; ")}</p></div>`).join("")}<p class="muted small">${T("Eine Verbindung, keine Gleichsetzung: Die Belege stehen dabei, geprüft hat sie niemand.", "A link, not an identification: the evidence is given, nobody has verified it.")}</p></section>` : ""}
    ${d.ml ? `<section class="pane"><h2>${T("Mögliche Trauung", "Possible marriage")}</h2><ul class="people">${d.ml.slice(0, 8).map(m => `<li>${grade(m[1])}<span>${plink(m[0])}<br><small>${esc(m[2])}</small></span></li>`).join("")}</ul></section>` : ""}
    ${god.length ? `<section class="pane"><h2>${T("Patenschaften", "Godparents and godchildren")}</h2><ul class="people">${god.map(g => `<li><span>${g[0]}</span><span>${plink(g[1])}${(() => { const v = D[g[1]].ev.find(z => g[2].includes(z[0])); return v && v[6] ? `<br><small>${esc(v[6])}</small>` : ""; })()}</span></li>`).join("")}</ul></section>` : ""}
    ${d.why ? `<section class="pane"><h2>${T("Warum diese Einträge zusammengehören", "Why these entries belong together")}</h2><ul>${d.why.map(w => `<li>${esc(w[0])}${w[1] > 1 ? ` (${w[1]}×)` : ""}</li>`).join("")}</ul></section>` : ""}
    ${same.length ? `<section class="pane"><h2>${T("Gleicher Name", "Same name")} <span class="muted">${num(same.length)}</span></h2><p class="muted small">${T("Namensgleich im Abstand von höchstens 60 Jahren, ohne Beleg für dieselbe Person. In Luthern sind wenige Namen sehr häufig.", "Same name within 60 years, without evidence of being the same person. A few names are very common at Luthern.")}</p><ul class="people">${same.sort((a, b) => Math.abs(a[Y0] - p[Y0]) - Math.abs(b[Y0] - p[Y0])).slice(0, 12).map(q => `<li><span>${life(q)}</span><span><a href="${href(q[ID])}">${full(q)}</a><br><small>${[q[FATHER] && T("Vater ", "father ") + esc(q[FATHER]), q[PLACES].map(esc).join("; "), [...q[TYPES]].map(t => TT()[t]).join(", ")].filter(Boolean).join(" · ")}</small></span></li>`).join("")}</ul></section>` : ""}
  </div></div>`;
}

/* ---------- entry ---------- */
async function vEntry(id, k2) {
  const [, D, E, pages] = await Promise.all([persons(), load("person"), load("entries"), load("pages")]);
  const e = E[id];
  if (!e) { const a = /^r\d/.test(id || "") && (await load("alias"))[id]; return a && E[a[0]] ? location.replace("#/entry/" + a[0]) : nf(); }
  const R = ROLE(), ids = Object.keys(E).filter(k => (E[k][0] === "r") === (e[0] === "r") && E[k][1] === e[1]), ix = ids.indexOf(id);
  const imgs = [...new Set([e[2], ...e[15].map(x => x[0])])], cur = imgs.includes(k2) ? k2 : imgs[0];
  document.title = `${TYPE()[e[0]]}, ${cite(e)} · Kirchenbücher Luzern`;
  const roleOf = (q, r) => { const v = D[q]?.ev.find(z => z[0] === id && z[1] === r); return v || []; };
  app.innerHTML = `<div class="lnav"><a href="${ix > 0 ? "#/entry/" + ids[ix - 1] : "#/entries"}">← ${T("vorheriger", "previous")}</a><span class="muted">${T("Band", "Volume")} ${e[1]}</span><a href="${ids[ix + 1] ? "#/entry/" + ids[ix + 1] : "#/entries"}">${T("nächster", "next")} →</a></div>
  <div class="letter${IMG ? "" : " noimgpane"}"><div class="pane imgpane">${IMG ? `<div id="osd"></div>` : ""}<div class="imgbar"><span>${T("Staatsarchiv Luzern", "State Archives of Lucerne")}, <a href="${rec(e[1])}" target="_blank" rel="noopener">${sig(e[1])}</a>, ${T("PDF-Seite", "PDF page")} ${+cur.slice(15, 19)}</span>${imgs.length > 1 ? `<span class="pages">${imgs.map((k, i) => `<a class="pg ${k === cur ? "on" : ""}" href="#/entry/${id}/${k}">${k === e[2] && e[0] !== "r" ? T("Eintrag", "entry") : T("Register", "index") + " " + (e[0] === "r" ? i + 1 : i)}</a>`).join("")}</span>` : ""}</div></div>
  <div class="pane"><h1>${TYPE()[e[0]]}, ${e[0] === "r" ? "~" + e[6] : dt(e[5]) || e[6] || T("undatiert", "undated")}</h1><p class="muted">${cite(e)}</p>${warn()}
    ${e[7] === "seite" ? `<p class="small muted">${T("Das Jahr stammt vom Seitenkopf.", "The year comes from the head of the page.")}</p>` : e[7] === "abgeleitet" ? `<p class="small muted">${T("Auf der Seite steht kein Jahr; es ist aus den Jahresüberschriften davor und danach abgeleitet.", "The page gives no year; it is derived from the headings before and after.")}</p>` : e[7] === "genannt" ? `<p class="small muted">${T("Das Jahr ist das erste, das im Eintrag steht. Meist ist es das Jahr der Stiftung, es kann aber auch ein anderes gemeint sein.", "The year is the first one named in the entry. Mostly it is the year of the foundation, but another year may be meant.")}</p>` : e[7] === "ohne" ? `<p class="small muted">${T("Das Jahr liess sich nicht bestimmen.", "The year could not be determined.")}</p>` : e[7] === "nachtrag" ? `<p class="small muted">${T("Der Eintrag ist nachgetragen und steht zwischen Einträgen eines anderen Jahres.", "The entry was added later and stands among entries of another year.")}</p>` : e[7] === "pruefen" ? `<p class="note-box">${T("Das Jahr ist unsicher: Auf der Seite steht keines, und die Überschriften davor und danach passen nicht zusammen.", "The year is uncertain: the page gives none, and the headings before and after do not fit together.")}</p>` : e[7] === "datum" ? `<p class="note-box">${T("Die gelesenen Daten (Geburt, Taufe, Verkündung, Trauung, Meldung, Tod) widersprechen sich.", "The dates as read (birth, baptism, banns, wedding, report, death) contradict each other.")}</p>` : e[7] === "reg" ? `<p class="small muted">${T("Der Eintrag selbst ist noch nicht gelesen. Bekannt ist er aus dem zeitgenössischen Register; das Jahr ist nach der Seitenzahl geschätzt.", "The entry itself has not been read yet. It is known from the contemporary index; the year is estimated from the page number.")}</p>` : ""}
    <ul class="people">${e[13].map(([q, r]) => { const v = roleOf(q, r); return `<li><span>${R[r] || r}</span><span><a href="${href(q)}">${esc(v[2]) || name(IX.get(q))}</a> <small>${[v[6], v[3] && T("von ", "of ") + v[3], v[4], v[5]].filter(Boolean).map(esc).join(" · ")}</small></span></li>`; }).join("")}</ul>
    ${e[16][0] || e[16][1] ? `<p class="small">${[e[16][0] && (e[0] === "e" ? T("Getraut in ", "Married at ") : e[0] === "t" ? T("Geboren in ", "Born at ") : T("Gestorben in ", "Died at ")) + `<b>${esc(e[16][0])}</b>`, e[16][1] && T("Trauung der Eltern: ", "Parents’ wedding: ") + dt(e[16][1]) + (e[16][11] ? ` (${esc(e[16][11])})` : "")].filter(Boolean).join(" · ")}</p>` : ""}
    ${e[0] === "e" && e[16][5] ? `<p class="small">${T("Verkündet ab ", "Banns from ")}${dt(e[16][5])}${e[16][6] ? " · " + T("keine Trauung eingetragen, das Datum oben ist das der Verkündung", "no wedding entered, the date above is that of the banns") : ""}</p>` : ""}
    ${e[16][7] ? `<p class="small">${T("Eingetragen ist die Geburt; eine Taufe ist nicht genannt.", "The birth is entered; no baptism is named.")}</p>` : ""}${e[16][3] ? `<p class="note-box">${T("Der Eintrag ist im Buch durchgestrichen.", "The entry is crossed out in the book.")}</p>` : ""}${e[16][8] ? `<p class="small">${T("Begraben", "Buried")}: ${dt(e[16][8])}</p>` : ""}${e[16][9] ? `<p class="small">${T("Todesursache laut Eintrag", "Cause of death as entered")}: ${esc(e[16][9])}</p>` : ""}${e[16][2] ? `<p class="small">${e[0] === "j" ? T("Angaben zur Stiftung", "Details of the foundation") : T("Randbemerkung", "Marginal note")}: ${esc(e[16][2])}</p>` : ""}${e[0] === "j" && e[8] ? `<p class="small">${T("Im Buch unter", "In the book under")}: ${esc(e[8])}</p>` : ""}
    ${e[9] ? `<h2>${T("Lesung", "Reading")}</h2><div class="etext">${esc(e[9])}</div>` : `<p class="small muted">${T("Der Eintrag steht in einer gedruckten Tabelle; gelesen sind die ausgefüllten Felder.", "The entry fills a printed form; what has been read are the completed fields.")}</p>`}
    ${e[10] && e[0] === "d" && e[10].some(Boolean) ? `<p class="small">${T("Alter", "Age")}: ${e[10].map((x, i) => x ? `${x} ${[T("Jahre", "years"), T("Monate", "months"), T("Tage", "days")][i]}` : "").filter(Boolean).join(", ")}</p>` : ""}
    ${e[16][10] ? `<p><a href="#/entry/${e[16][10]}">${T("Derselbe Eintrag im anderen Buch", "The same entry in the other book")}</a></p>` : ""}${e[14] ? `<p><a href="#/entry/${e[14]}">${T("Taufe derselben Person", "Baptism of the same person")}</a></p>` : ""}
    ${e[12].length ? `<p class="small muted">${T("Vom Leser als unsicher bezeichnet", "Marked uncertain by the reader")}: ${e[12].map(esc).join("; ")}</p>` : ""}
    ${(e[16][4] || []).map(x => `<p class="small${x[2] === "gleich" ? " muted" : ""}">${T("Im Namensregister des Bandes", "In the name index of the volume")}: ${esc(x[0])}, ${esc(x[1])}, S. ${x[4]}${x[2] === "gleich" ? "" : ` – <b>${x[2] === "andere_seite" ? T("andere Seitenzahl", "different page number") : T("dort anders gelesen", "read differently there")}</b>`}</p>`).join("")}
  </div></div>`;
  state.osd?.destroy(); state.osd = null;
  if (!IMG) return;
  if (!window.OpenSeadragon) { $("#osd").innerHTML = `<img src="img/${cur}.jpg" alt="" style="max-width:100%">`; return; }
  const o = state.osd = OpenSeadragon({ id: "osd", tileSources: { type: "image", url: `img/${cur}.jpg` }, showNavigationControl: false, gestureSettingsMouse: { clickToZoom: false }, maxZoomPixelRatio: 3, visibilityRatio: .6 });
  o.addHandler("open-failed", () => { $("#osd").innerHTML = `<p class="noimg">${T("Das Seitenbild ist nur in der lokalen Fassung vorhanden.", "The page image is available only in the local version.")}</p>`; });
  if (e[11] && cur === e[2]) o.addHandler("open", () => {
    const s = o.world.getItemAt(0).getContentSize(), r = s.y / s.x, [y0, x0, y1, x1] = e[11].map(v => v / 1000), el = document.createElement("div"); el.className = "boxhl";
    o.addOverlay({ element: el, location: new OpenSeadragon.Rect(x0, y0 * r, x1 - x0, (y1 - y0) * r) });
    const pad = .06; o.viewport.fitBounds(new OpenSeadragon.Rect(Math.max(0, x0 - pad), Math.max(0, y0 * r - pad), x1 - x0 + 2 * pad, (y1 - y0) * r + 2 * pad), true);
  });
}
const G = { t: "", v: "" };
async function vEntries(params) {
  const [E, q] = await Promise.all([load("entries"), load("quality"), persons()]);
  if (params.has("v")) { G.v = params.get("v"); G.t = ""; }
  if (params.has("t")) { G.t = params.get("t"); G.v = ""; }
  const B = q.stat.baende, all = Object.entries(E).filter(([, e]) => e[0] !== "r");
  app.innerHTML = `<h1>${T("Gelesene Einträge", "Entries read")}</h1><p class="intro">${T("Einträge aller gelesenen Bände. Bis 1860 sind manche Fälle in zwei Büchern eingetragen und kommen hier zweimal vor. Auch Jahrzeitbücher wurden abgeschrieben: Dieselbe Stiftung kann in mehreren Bänden stehen.", "Entries of all volumes read. Up to 1860 some cases were entered in two books and appear twice here. Registers of anniversary masses were copied as well: the same foundation can stand in several volumes.")}</p>
  <div class="filters"><div class="seg">${["", "t", "e", "d", "f", "j"].map(k => `<button data-k="${k}" class="${G.t === k ? "on" : ""}">${k ? TYPE()[k] : T("alle", "all")} <span class="n">${num(all.filter(x => !k || x[1][0] === k).length)}</span></button>`).join("")}</div>
  <select id="vol" aria-label="${T("Band", "Volume")}"><option value="">${T("alle Bände", "all volumes")}</option>${Object.entries(B).filter(b => b[1][4]).map(([v, b]) => `<option value="${v}">${esc(b[2])}: ${esc(b[0])} ${esc(b[1])} (${b[4]})</option>`).join("")}</select></div><div class="list" id="list"></div><div class="more"></div>`;
  $("#vol").value = G.v;
  const main = { t: ["kind"], e: ["braeutigam", "braut"], d: ["verstorben"], f: ["firmling"], j: ["stifter"] };
  let n = 200;
  const draw = () => {
    const R = all.filter(([, e]) => (!G.t || e[0] === G.t) && (!G.v || e[1] === +G.v));
    $("#list").innerHTML = R.slice(0, n).map(([i, e]) => { const who = e[13].filter(x => main[e[0]].includes(x[1])).map(x => name(IX.get(x[0]))).join(" – ") || T("ohne Namen", "unnamed"); return `<a class="row" href="#/entry/${i}"><span class="num">${TYPE()[e[0]]}</span><span class="date">${dt(e[5]) || e[6] || ""}</span><span><span class="who">${who}</span> <span class="reg">${cite(e)}: ${esc((e[9] || e[16][0] || "").replace(/\s+/g, " ").slice(0, 150))}</span></span></a>`; }).join("");
    $(".more").innerHTML = R.length > n ? `<button class="btn">${T("Weitere zeigen", "Show more")} (${num(R.length - n)})</button>` : "";
    $(".more button")?.addEventListener("click", () => { n += 400; draw(); });
  };
  $("#vol").onchange = e => { G.v = e.target.value; n = 200; draw(); };
  $$(".seg button").forEach(b => b.onclick = () => { G.t = b.dataset.k; n = 200; $$(".seg button").forEach(x => x.classList.toggle("on", x === b)); draw(); });
  draw();
}

/* ---------- families, places ---------- */
async function vFamilies() {
  const L = await persons(), M = new Map();
  for (const p of L) if (p[SKEY]) { const m = M.get(p[SKEY]) || M.set(p[SKEY], { n: 0, f: new Map() }).get(p[SKEY]); m.n++; m.f.set(p[FN], (m.f.get(p[FN]) || 0) + 1); }
  const A = [...M.values()].map(m => { const f = [...m.f].sort((a, b) => b[1] - a[1]); return { n: m.n, f: f.map(x => x[0]) }; });
  const top = [...A].sort((a, b) => b.n - a.n).slice(0, 24); A.sort((a, b) => fold(a.f[0]).localeCompare(fold(b.f[0])));
  const it = a => `<li><a href="#/?q=${encodeURIComponent(a.f[0])}" title="${esc(a.f.slice(0, 12).join(", "))}">${esc(a.f[0])}</a> <small>${num(a.n)}${a.f.length > 1 ? " · " + esc(a.f.slice(1, 3).join(", ")) + (a.f.length > 3 ? " …" : "") : ""}</small></li>`;
  const by = {}; for (const a of A) { const c = fold(a.f[0])[0]?.toUpperCase(); if (/[A-Z]/.test(c)) (by[c] ||= []).push(a); }
  app.innerHTML = `<h1>${T("Familiennamen", "Family names")}</h1><p class="intro">${T(`${num(A.length)} Namen, ähnliche Schreibungen zusammengefasst. Frauen stehen unter ihrem Geburtsnamen, wo der Eintrag ihn nennt. Die Zahl zählt Personen, nicht Einträge.`, `${num(A.length)} names, similar spellings grouped. Women appear under their birth name where the entry gives it. Figures count persons, not entries.`)}</p>
  <h2>${T("Die häufigsten", "Most frequent")}</h2><ul class="cols">${top.map(it).join("")}</ul>
  <div class="letters">${Object.keys(by).map(c => `<button class="pg" data-c="${c}">${c}</button>`).join("")}</div>
  ${Object.entries(by).map(([c, l]) => `<h2 id="L${c}" style="scroll-margin-top:70px">${c}</h2><ul class="cols">${l.map(it).join("")}</ul>`).join("")}`;
  $$(".letters button").forEach(b => b.onclick = () => $("#L" + b.dataset.c).scrollIntoView({ behavior: "smooth" }));
}
/* court entries naming the place (scripts/link_gericht.py): on pages of places only, never on those of persons */
function court(J, k) {
  const l = (J.places[k] || []).map(i => J.rows[i]); if (!l.length) return "";
  const SRC = { turm: T("Turmbücher", "Turmbücher (interrogations)"), chor: T("Chorgerichtsmanuale", "Chorgerichtsmanuale (consistory)") };
  const row = r => `<li><small>${r[2] || T("ohne Jahr", "undated")}</small> <a href="${esc(r[7])}" target="_blank" rel="noopener">${esc(r[3] || r[1])}</a>${r[6] ? ` <small class="muted">${esc(r[6])}</small>` : ""}${r[4] !== "sicher" ? ` <small class="muted" title="${esc(r[5])}">${T("wahrscheinlich: ", "probable: ")}${esc(r[5])}</small>` : ""}</li>`;
  return `<section class="court"><h2>${T("Vor Gericht", "In court")}</h2><p class="muted">${T("Gerichtseinträge in Bern, die diesen Ort nennen, 16. bis 18. Jahrhundert. Verknüpft ist der Ort, nicht die Person: Ein gleicher Familienname belegt keine Verwandtschaft. Alles maschinell gelesen und ungeprüft.", "Court entries in Bern that name this place, 16th to 18th century. The link is to the place, not to a person: a shared family name proves no kinship. All machine-read and unchecked.")}</p>
  ${["turm", "chor"].map(s => { const m = l.filter(r => r[0] === s).sort((a, b) => (a[2] || 9999) - (b[2] || 9999)); return m.length ? `<details${m.length < 12 ? " open" : ""}><summary>${SRC[s]} <small>${m.length}</small></summary><ul class="courtlist">${m.map(row).join("")}</ul></details>` : ""; }).join("")}</section>`;
}
// how the municipality of a farm is known (scripts/orte.py)
const where = x => x.typ !== "f" ? "" : `<p class="small">${x.gem ? `${T("Gemeinde", "Municipality")}: <b>${esc(x.gem)}</b>. <span class="muted">${{ text: T("So steht es in mindestens einem Eintrag.", "At least one entry says so."), karte: T("Der Name steht auf der heutigen Landeskarte (swisstopo) in dieser Gemeinde.", "Today’s national map (swisstopo) has the name in this municipality."), stamm: T("Erschlossen: Der Name ist von einem Hof dieser Gemeinde abgeleitet oder eine andere Schreibung davon.", "Inferred: the name derives from a farm of this municipality or is another spelling of it."), dorf: T("Erschlossen: Dorfteil oder Einrichtung, ohne Ortsangabe genannt.", "Inferred: part of the village or an institution, named without a place.") }[x.wie]}</span>` : `<span class="muted">${T("Gemeinde nicht bestimmt.", "Municipality not determined.")}${x.auch ? " " + T("Den Namen gibt es heute unter anderem in ", "Today the name exists, among others, in ") + x.auch.map(esc).join(", ") + "." : ""}</span>`}</p>`;
async function vPlaces(k) {
  const [L] = await Promise.all([load("places"), persons()]); const vs = await load("vs");
  if (k) {
    const x = L.find(z => z.k === k || z.a?.includes(k)); if (!x) return nf();
    const J = await load("gericht").catch(() => ({ rows: [], places: {} }));
    app.innerHTML = `<div class="lnav"><a href="#/places">← ${T("Orte", "Places")}</a></div><h1>${esc(x.n)}${x.kt ? ` <small class="muted">${x.kt}</small>` : ""}</h1><p class="muted">${x.f.length > 1 ? T("Schreibungen: ", "Spellings: ") + x.f.map(esc).join(", ") : ""}</p>${where(x)}${court(J, x.k)}<div class="list">${x.p.map(i => IX.get(i)).sort((a, b) => (a[Y0] || 9999) - (b[Y0] || 9999)).slice(0, 400).map(p => prow(p, vs)).join("")}</div>${x.p.length > 400 ? `<p class="muted">${T("Gezeigt sind die ersten 400.", "Showing the first 400.")}</p>` : ""}`;
    return;
  }
  const n1 = x => `<li><a href="#/places/${encodeURIComponent(x.k)}">${esc(x.n)}</a>${x.kt ? ` <small class="muted">${x.kt}</small>` : ""} <small>${num(x.p.length)}</small></li>`, ul = l => `<ul class="cols">${l.map(n1).join("")}</ul>`;
  app.innerHTML = `<h1>${T("Orte", "Places")}</h1><p class="intro">${T("Wohnorte und Heimatorte, wie sie in den gelesenen Einträgen stehen, mit der Zahl der Personen. Gemeinden und Pfarreien stehen getrennt von Höfen und Flurnamen; diese sind nach Gemeinde geordnet, soweit sich das bestimmen lässt.", "Places of residence and origin as given in the entries read, with the number of persons. Municipalities and parishes are kept apart from farms and field names; these are arranged by municipality as far as it can be determined.")}</p>
  <div class="filters"><input id="pq" type="search" placeholder="${T("In allen Orten, Höfen und Flurnamen suchen", "Search all places, farms and field names")}" aria-label="${T("In allen Orten, Höfen und Flurnamen suchen", "Search all places, farms and field names")}"></div><div id="pl"></div>`;
  const hit = (x, q) => x.f.some(f => fold(f).includes(q)) || fold(x.n).includes(q);
  const draw = q => {
    const V = L.filter(x => q ? hit(x, q) : x.typ !== "f" || x.p.length > 1), G = V.filter(x => x.typ === "g"), R = V.filter(x => x.typ === "r"), F = V.filter(x => x.typ === "f"), by = new Map();
    for (const x of F) by.set(x.gem, [...(by.get(x.gem) || []), x]);
    const home = "Luthern", ks = [...by.keys()].sort((a, b) => (b === home) - (a === home) || !a - !b || a.localeCompare(b, "de"));
    const reg = R.length ? `<h3>${T("Kantone, Länder, Regionen", "Cantons, countries, regions")} <small class="muted">${num(R.length)}</small></h3>${ul(R)}` : "";
    const gname = g => g ? esc(g) : T("Gemeinde nicht bestimmt", "Municipality not determined");
    $("#pl").innerHTML = (G.length || R.length ? `<h2>${T("Gemeinden und Pfarreien", "Municipalities and parishes")}</h2>${ul(G)}${reg}` : "")
      + (F.length ? `<h2>${T("Höfe und Flurnamen", "Farms and field names")}</h2>${ks.map((g, i) => `<details class="farms" data-i="${i}"><summary>${gname(g)} <small class="muted">${num(by.get(g).length)} ${q ? T("Treffer", "found") : by.get(g).length === 1 ? T("Name", "name") : T("Namen", "names")}</small></summary><div></div></details>`).join("")}` : "") || `<p class="empty">${T("nichts gefunden", "nothing found")}</p>`;
    // a list is drawn when it is opened; its own search covers all names of the municipality
    $$("#pl details.farms").forEach(d => {
      const g = ks[+d.dataset.i], box = d.querySelector("div"), all = q ? by.get(g) : L.filter(x => x.typ === "f" && x.gem === g);
      const fill = f => { const l = f ? all.filter(x => hit(x, f)) : by.get(g); box.querySelector(".fl").innerHTML = l.length ? ul(l) : `<p class="empty">${T("nichts gefunden", "nothing found")}</p>`; };
      d.ontoggle = () => {
        if (!d.open || box.firstChild) return;
        const lab = g ? T(`Höfe und Flurnamen in ${g} suchen`, `Search farms and field names in ${g}`) : T("Namen ohne bestimmte Gemeinde suchen", "Search names without municipality");
        box.innerHTML = `${g ? "" : `<p class="small muted">${T("Die Einträge nennen keine Gemeinde, und die heutige Landeskarte kennt den Namen in Luthern nicht. Viele dieser Höfe und Häuser dürften in Luthern gelegen haben.", "The entries name no municipality, and today’s national map does not have the name at Luthern. Many of these farms and houses probably lay in Luthern.")}</p>`}${q ? "" : `<div class="filters"><input type="search" placeholder="${esc(lab)}" aria-label="${esc(lab)}"></div>${all.length > by.get(g).length ? `<p class="small muted">${T("Gezeigt sind Namen mit mindestens zwei Personen; die Suche findet alle", "Names with at least two persons are shown; the search finds all")} ${num(all.length)}.</p>` : ""}`}<div class="fl"></div>`;
        const inp = box.querySelector("input"); if (inp) inp.oninput = e => fill(fold(e.target.value.trim())); fill("");
      };
      if (q) d.open = true;
    });
  };
  $("#pq").oninput = e => draw(fold(e.target.value.trim())); draw("");
}

/* ---------- links ---------- */
async function vLinks() {
  const [, vs, E, D] = await Promise.all([persons(), load("vs"), load("entries"), load("person")]);
  const A = Object.entries(vs).flatMap(([i, l]) => l.map(x => [i, x])), o = ["sicher", "wahrscheinlich", "möglich"];
  A.sort((a, b) => o.indexOf(a[1][1]) - o.indexOf(b[1][1]) || name(IX.get(a[0])).localeCompare(name(IX.get(b[0]))) || a[1][4][0][0] - b[1][4][0][0]);
  const n = g => A.filter(a => a[1][1] === g).length;
  app.innerHTML = `<h1>${T("Luthern in Vernetzte Schweiz", "Luthern in Vernetzte Schweiz")}</h1><div class="intro"><p>${T(`Wer Luthern verliess, taucht teils in den Adressbüchern von Basel, Bern oder Zürich wieder auf. Verbunden sind ${num(A.length)} Einheiten aus <a href="https://thodel.github.io/vernetzte-schweiz/">Vernetzte Schweiz</a> (Adressbücher 1862–1914).`, `Some of those who left Luthern reappear in the address books of Basel, Bern or Zurich. ${num(A.length)} entities of <a href="https://thodel.github.io/vernetzte-schweiz/">Vernetzte Schweiz</a> (address books 1862–1914) are linked.`)}</p>
  <ul><li>${grade("sicher")} ${n("sicher")}: ${T("beide Familiennamen, Vorname, Heimatort Luthern im Adressbuch, und ein Eintrag nennt die Stadt", "both family names, forename, origin Luthern in the address book, and a register entry names the town")}</li><li>${grade("wahrscheinlich")} ${n("wahrscheinlich")}: ${T("dasselbe, ohne dass ein Eintrag die Stadt nennt", "the same, but no register entry names the town")}</li><li>${grade("möglich")} ${n("möglich")}: ${T("Namen des Paars stimmen, der Heimatort fehlt im Adressbuch", "the couple’s names agree but no origin is given")}</li></ul></div>
  <div class="list">${A.map(([i, x]) => { const p = IX.get(i); return `<div class="row prow"><span>${grade(x[1])}</span><span><a class="who" href="${href(i)}">${full(p)}</a> <span class="sub">${life(p)}</span><br><span class="sub">${x[4][0][0]}: ${esc(x[4][0][1])}</span></span><span class="tags">${x[0] ? `<a class="tag vs" href="${VSURL}${x[0]}">${esc(x[2])}</a>` : ""}</span></div>`; }).join("")}</div>`;
}

/* ---------- reading test, about ---------- */
/* ---------- family trees (scripts/genealogie.py) ---------- */
const HOW = () => ({ v: T("Vater laut Eintrag", "father according to the entry"), u: T("Mutter laut Eintrag", "mother according to the entry"), n: T("Name, Name des Vaters und Alter passen, niemand sonst passt", "name, father’s name and age fit, and nobody else does"), m: T("das Ehebuch kennt nur ein Paar mit diesen vier Namen", "the marriage register knows only one couple with these four names"), p: T("Name, Vater, Alter und der Name des Ehepartners passen", "name, father, age and the spouse’s name fit") });
const couple = (p, D) => { const s = [...new Set(D[p[ID]].rel.filter(r => r[0] === "partner").map(r => r[1]))].map(i => IX.get(i)).filter(Boolean); return s; };
async function rootOf(id) { const G = await load("genealogy"); let i = id, n = 0; while (G.up[i] && n++ < 60) i = G.up[i][0]; return G.roots.find(r => r[0] === i) ? i : null; }
async function vTrees(id, mark) {
  const [, D, G] = await Promise.all([persons(), load("person"), load("genealogy")]);
  if (id) {
    const top = await rootOf(id), r = top && G.roots.find(x => x[0] === top); if (!r) return nf();
    if (top !== id) mark = id;
    const K = {}; for (const [i, u] of Object.entries(G.up)) (K[u[0]] ||= []).push(i);
    const by = (a, b) => (IX.get(a)[BORN] || String(IX.get(a)[Y0] || 9999)).localeCompare(IX.get(b)[BORN] || String(IX.get(b)[Y0] || 9999)), R = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"], how = HOW();
    const box = (i, g) => { const p = IX.get(i), M = [i], kids = []; // M: every mention taken for this person
      for (let n = 0; n < M.length; n++) for (const k of K[M[n]] || []) ("nmp".includes(G.up[k][2]) ? M : kids).push(k);
      const seen = new Set(), s = M.flatMap(m => couple(IX.get(m), D)).filter(x => { const k = x[SKEY] + "|" + x[FKEY]; return !seen.has(k) && seen.add(k); }), more = {}; for (const m of M.slice(1)) (more[G.up[m][1] + G.up[m][2]] ||= []).push(m);
      const me = M.includes(mark);
      return `<li class="${M.length > 1 ? "added" : ""}"><div class="tnode${me ? " self" : ""}"${me ? ' id="mark"' : ""}><span class="tg">${R[g] || g}</span><span><a href="${href(i)}">${name(p)}</a> <small>${life(p)}</small>${s.length ? `<br><small>⚭ ${s.map(x => plink(x[ID])).join("; ")}</small>` : ""}${Object.values(more).map(l => { const u = G.up[l[0]]; return `<br>${grade(u[1])} <small>${T("auch", "also")} ${l.map(m => `<a href="${href(m)}">${life(IX.get(m))}</a>`).join(", ")}: ${how[u[2]]}</small>`; }).join("")}</span></div>${kids.length ? `<ul>${kids.sort(by).map(k => box(k, g + 1)).join("")}</ul>` : ""}</li>`; };
    const p = IX.get(top);
    document.title = `${T("Stammbaum", "Family tree")} ${p[FN]} · Kirchenbücher`;
    app.innerHTML = `<div class="lnav"><a href="#/trees">← ${T("alle Stammbäume", "all family trees")}</a><a href="#/trees?q=${encodeURIComponent(p[FN])}">${T("weitere der Familien", "others named")} ${esc(p[FN])}</a></div><h1>${T("Nachkommen von", "Descendants of")} ${name(p)}</h1>
    <p class="muted">${r[4]} ${T("Generationen", "generations")} · ${num(r[3])} ${T("Personen", "persons")} · ${r[5]}–${r[6]}${r[7] + r[8] ? ` · ${r[7] + r[8]} ${T("ergänzte Verbindungen", "added links")}` : ""}</p>${warn()}
    <p class="small muted">${T("Kinder stehen beim Vater, ohne bekannten Vater bei der Mutter. Töchter mit Familie sind verlinkt; ihre Kinder stehen im Stammbaum des Mannes. Fehlt jemand, heisst das nur, dass kein gelesener Eintrag ihn belegt. Gestrichelt: ergänzt, nicht aus einem Eintrag.", "Children are placed with the father, or with the mother if no father is known. Daughters with a family are linked; their children are in the husband’s tree. If someone is missing, that only means that no entry read so far attests them. Dashed: added, not stated in an entry.")}</p>
    <div class="scroll"><ul class="tree">${box(top, 1)}</ul></div>`;
    if (mark) $("#mark")?.scrollIntoView({ block: "center" });
    return;
  }
  const q0 = mark || "", t = G.test, s = G.stat, w = t["möglich"] || {}, m = t.wahrscheinlich || {};
  app.innerHTML = `<h1>${T("Stammbäume", "Family trees")}</h1><div class="prose"><p>${T(`${num(s.stammbaeume)} Stammbäume mit mindestens drei Generationen, aus den Eltern, Ehen und Kindern in den Einträgen. Oft ist die älteste Generation nur als Name des Grossvaters bekannt.`, `${num(s.stammbaeume)} family trees of at least three generations, built from the parents, marriages and children in the entries. The oldest generation is often known only as the grandfather’s name.`)}</p></div>
  <div class="treeform"><input class="q" id="tq" type="search" value="${esc(q0)}" placeholder="${T("Familienname", "Family name")}" aria-label="${T("Familienname", "Family name")}"> <span class="seg" id="tg">${[3, 4, 5].filter(g => G.roots.some(r => r[4] >= g)).map(g => `<button type="button" data-g="${g}">${T("ab", "from")} ${g} ${T("Generationen", "generations")}</button>`).join("")}</span></div>
  <p class="muted small" id="tc"></p><div class="scroll"><table class="scores"><thead><tr><th>${T("Stammvater oder Stammmutter", "Progenitor")}</th><th class="n">${T("Generationen", "Generations")}</th><th class="n">${T("Personen", "Persons")}</th><th class="n">${T("Jahre", "Years")}</th></tr></thead><tbody id="tl"></tbody></table></div><button class="pg" id="tm">${T("mehr", "more")}</button>
  <h2>${T("Ergänzte Verbindungen", "Added links")}</h2><div class="prose"><p>${T(`Eltern einer Taufe werden mit einem Paar im Ehebuch verbunden, wenn es nur ein Paar mit denselben vier Namen kennt. An ${num(t.paar.eindeutig)} Taufen, die den Trautag der Eltern nennen, war das Ergebnis ${num(t.paar.richtig)}-mal richtig. Solche Verbindungen heissen «wahrscheinlich».`, `Parents at a baptism are linked to a couple in the marriage register if it knows only one couple with the same four names. For ${num(t.paar.eindeutig)} baptisms that state the parents’ wedding day the result was right ${num(t.paar.richtig)} times. Such links are called “probable”.`)}</p><p>${T(`Wer erst als Erwachsener erscheint, wird mit einer Taufe verbunden, wenn Name, Name des Vaters und Alter passen und niemand sonst passt. Die Stufe steht dabei. Die Regel wurde an ${num(m.faelle || 0)} Erwachsenen geprüft, deren Taufe über ein Datum bekannt ist. Mit dem Namen des Vaters allein blieb bei ${num(w.eindeutig || 0)} genau eine Taufe übrig. Entfernt man zur Probe die richtige, findet die Regel bei ${num(w.falsch_ohne_richtige || 0)} trotzdem eine andere: So oft kann sie danebenliegen, wenn die richtige Taufe fehlt. Solche Verbindungen heissen darum nur «möglich».`, `Someone who first appears as an adult is linked to a baptism if name, father’s name and age fit and nobody else does. The grade is given. The rule was tested on ${num(m.faelle || 0)} adults whose baptism is known from a date. With the father’s name alone exactly one baptism remained for ${num(w.eindeutig || 0)}. When the right one is taken away, the rule still finds another for ${num(w.falsch_ohne_richtige || 0)}: that is how often it can go wrong if the right baptism is missing. Such links are therefore only called “possible”.`)}</p></div>`;
  let g = 3, n = 60; const key = r => fold(`${r[2]} ${r[1]}`);
  const draw = () => { const q = fold($("#tq").value.trim()), L = G.roots.filter(r => r[4] >= g && (!q || key(r).includes(q)));
    $$("#tg button").forEach(b => b.classList.toggle("on", +b.dataset.g === g)); $("#tc").textContent = `${num(L.length)} ${T("Stammbäume", "family trees")}`; $("#tm").hidden = L.length <= n;
    $("#tl").innerHTML = L.slice(0, n).map(r => { const p = IX.get(r[0]), s = couple(p, D)[0]; return `<tr><td><a href="#/tree/${r[0]}">${name(p)}</a>${s ? ` ⚭ ${name(s)}` : ""}</td><td class="n">${r[4]}</td><td class="n">${num(r[3])}</td><td class="n">${r[5]}–${r[6]}</td></tr>`; }).join(""); };
  $("#tq").oninput = () => { n = 60; draw(); }; $$("#tg button").forEach(b => b.onclick = () => { g = +b.dataset.g; n = 60; draw(); }); $("#tm").onclick = () => { n += 120; draw(); }; draw();
}

async function vTest() {
  const [q, E] = await Promise.all([load("quality"), load("entries"), persons()]), s = q.stat, c = q.q;
  const row = (t, a, b, w) => `<tr><td>${t}</td><td class="n">${num(a)} / ${num(b)}</td><td>${w}</td></tr>`, V = Object.values(E);
  const two = V.filter(e => e[1] === 4 && e[0] === "t" && e[6] >= 1834 && e[6] <= 1860), dead = V.filter(e => e[1] === 4 && e[0] === "d" && e[6] >= 1834 && e[6] <= 1858), wed2 = V.filter(e => e[1] === 4 && e[0] === "e" && e[6] >= 1834 && e[6] <= 1860), der = two.filter(e => e[7] === "abgeleitet"), weds = c.trautag.filter(x => x[1]), dd = V.filter(e => e[0] === "d" && e[1] > 10 && e[14]);
  const yr = k => V.filter(e => e[1] < 5 && e[7] === k).length;
  app.innerHTML = `<h1>${T("Wie gut ist die Lesung?", "How good is the reading?")}</h1><div class="prose"><p>${T(`Gelesen sind ${num(s.halbseiten)} Doppelseiten. Es gibt keine geprüfte Abschrift, also auch keine Fehlerquote. Manches steht aber in zwei Büchern, die getrennt geführt und getrennt gelesen wurden. Wo sie übereinstimmen, ist die Lesung an dieser Stelle bestätigt.`, `${num(s.halbseiten)} openings have been read. No corrected transcription exists, hence no error rate. But some facts stand in two books, kept and read separately. Where they agree, the reading is confirmed at that point.`)}</p></div>
  <h2>${T("Die Bücher gegen sich selbst", "The books against each other")}</h2><div class="scroll"><table class="scores"><thead><tr><th>${T("Probe", "Check")}</th><th class="n">${T("bestätigt", "confirmed")}</th><th>${T("Was das heisst", "What it means")}</th></tr></thead><tbody>
  ${row(T("Taufen 1834–1860 in zwei Büchern", "Baptisms 1834–1860 in two books"), two.filter(e => e[16][10]).length, two.length, T("Taufen aus FA 29/124.4, die im gedruckten Taufbuch FA 29/125.2 mit gleichem Tag, Namen und Elternteil wiedergefunden sind.", "baptisms in FA 29/124.4 found again in the printed register FA 29/125.2 with the same day, name and parent."))}
  ${row(T("davon mit abgeleitetem Jahr", "of these, with a derived year"), der.filter(e => e[16][10]).length, der.length, T("Auf vielen Seiten fehlt das Jahr. Die Ableitung aus den Überschriften bestätigt sich am zweiten Buch.", "Many pages give no year. Deriving it from the headings is confirmed by the second book."))}
  ${row(T("Todesfälle 1834–1858 in zwei Büchern", "Deaths 1834–1858 in two books"), dead.filter(e => e[16][10]).length, dead.length, T("Todesfälle aus FA 29/124.4, die im gedruckten Sterbebuch mit gleichem Namen und Tag (höchstens drei Tage Abweichung) stehen. Kleinkinder sind oft ohne Namen eingetragen und lassen sich nicht vergleichen.", "deaths in FA 29/124.4 found in the printed register with the same name and day (at most three days apart). Infants are often entered without a name and cannot be compared."))}
  ${row(T("Ehen 1834–1860 in zwei Büchern", "Marriages 1834–1860 in two books"), wed2.filter(e => e[16][10]).length, wed2.length, T("Trauungen, die in beiden Ehebüchern mit denselben Namen und demselben Tag stehen.", "marriages found in both registers with the same names and day."))}
  ${row(T("Trauung gegen Taufe", "Marriage against baptism"), c.ehe.filter(x => x[2]).length, c.ehe.length, T("Brautleute, die laut Ehebuch ab 1834 in Luthern geboren sind: Taufe mit demselben Tag und Namen gefunden.", "spouses born at Luthern from 1834 on according to the marriage register: baptism found with the same day and name."))}
  ${row(T("Trautag der Eltern gegen das Ehebuch", "Parents’ wedding day against the marriage register"), weds.filter(x => x[2] === 0).length, weds.length, T(`Taufbuch und Ehebuch nennen auf den Tag dasselbe Datum. Bei weiteren ${num(c.trautag.length - weds.length)} Taufen fand sich das Paar im Ehebuch nicht.`, `both books give the same day. For another ${num(c.trautag.length - weds.length)} baptisms the couple was not found in the marriage register.`))}
  </tbody></table></div>
  <h2>${T("Wo es schwierig ist", "Where it is difficult")}</h2><ul class="prose">
  <li>${T(`Jahre im alten Buch (FA 29/124.4): Bei ${num(yr("abgeleitet"))} Einträgen ist das Jahr abgeleitet, bei ${num(yr("pruefen"))} ist es unsicher. Beides steht beim Eintrag. Unsicher sind vor allem Todesfälle, weil Kinder und Erwachsene je Jahr getrennt gelistet sind; die Probe am gedruckten Buch ergab meist das richtige Jahr, sonst das Nachbarjahr.`, `Years in the early book (FA 29/124.4): derived for ${num(yr("abgeleitet"))} entries, uncertain for ${num(yr("pruefen"))}. Both are noted with the entry. Mostly deaths are uncertain, because children and adults are listed apart within a year; compared with the printed book the year is usually right, otherwise one off.`)}</li>
  <li>${T("Im alten Buch fehlen Taufen von 1793 bis 1804: Die Aufnahmen springen dort von einem Jahr zum anderen.", "In the early book baptisms from 1793 to 1804 are missing: the images jump from one year to the other.")}</li>
  <li>${T("Hofnamen sind am häufigsten falsch gelesen. Ähnliche Schreibungen sind noch nicht zusammengeführt.", "Farm names are misread most often. Similar spellings have not been merged yet.")}</li>
  <li>${T("Vornamen stehen teils lateinisch (Josephus), teils deutsch (Joseph). Für den Vergleich gelten sie als gleich, gezeigt wird die Form der Quelle.", "Forenames are partly Latin (Josephus), partly German (Joseph). They count as equal for matching; the form of the source is shown.")}</li></ul>
  <h2>${T("Bände von Luthern", "Volumes of Luthern")}</h2><div class="scroll"><table class="scores"><thead><tr><th>${T("Signatur", "Shelfmark")}</th><th>${T("Inhalt", "Content")}</th><th class="n">${T("gelesene Einträge", "entries read")}</th></tr></thead><tbody>${Object.entries(s.baende).map(([v, b]) => `<tr><td><a href="${esc(b[3])}" target="_blank" rel="noopener">${esc(b[2])}</a></td><td>${esc(b[0])}, ${esc(b[1])}</td><td class="n">${b[4] ? `<a href="#/entries?v=${v}">${num(b[4])}</a>` : T("noch nicht gelesen", "not read yet")}</td></tr>`).join("")}</tbody></table></div>`;
}
async function vAbout() {
  const q = await load("quality");
  app.innerHTML = `<div class="prose"><h1>${T("Über diese Seite", "About this site")}</h1>
  <p>${T("Die Seite erschliesst die Kirchenbücher des Kantons Luzern nach Personen. Sie wächst Pfarrei um Pfarrei und beginnt mit Luthern (Amt Willisau). Die Bücher liegen als Filme im Staatsarchiv Luzern (FA 29); Grundlage sind die Digitalisate des Digitalen Lesesaals. Aufbau und Gestaltung folgen den Seiten zu den Kirchenbüchern von Trub und Kallnach.", "This site opens up the church books of the Canton of Lucerne by person. It grows parish by parish and starts with Luthern (Amt Willisau). The books are held on film by the State Archives of Lucerne (FA 29); the readings are based on the images of its digital reading room. Structure and design follow the sites on the church books of Trub and Kallnach.")}</p>
  ${warn()}
  <h2>${T("Die Pfarreien", "The parishes")}</h2><ul>
  <li>${T("<b>Luthern</b> (FA 29/124–127): Gelesen sind die Tauf-, Firm-, Ehe- und Sterbebücher von 1781 bis 1875 und sieben Jahrzeitbücher, das älteste von 1502. Die Bücher von 1587 bis 1780 folgen.", "<b>Luthern</b> (FA 29/124–127): the registers of baptisms, confirmations, marriages and deaths from 1781 to 1875 and seven registers of anniversary masses, the oldest of 1502, have been read. The books from 1587 to 1780 will follow.")}</li>
  <li>${T("<b>Zell</b> (FA 29/273–275), ebenfalls im Amt Willisau, ist in Vorbereitung und noch nicht gelesen. Vorgesehen sind die Tauf-, Firm-, Ehe- und Sterbebücher von 1611 bis 1875 und das Jahrzeitbuch von 1605. Personen aus Zell erscheinen hier vorerst nur, soweit sie in den Büchern von Luthern vorkommen.", "<b>Zell</b> (FA 29/273–275), also in the Amt Willisau, is in preparation and has not been read yet. Planned are the registers of baptisms, confirmations, marriages and deaths from 1611 to 1875 and the register of anniversary masses of 1605. For now, people of Zell appear here only if they occur in the books of Luthern.")}</li></ul>
  <h2>${T("Wie gelesen wurde", "How it was read")}</h2><p>${T("Claude Opus 5.6 hat jede Doppelseite gelesen und zugleich in Einträge, Personen, Rollen, Daten und Orte gegliedert. Signatur und PDF-Seite stehen bei jedem Eintrag. Sechs Jahrzeitbücher (FA 29/126.5–126.8, 127.1 und 127.2) hat stattdessen Gemini 4 Argon gelesen. Der Text wurde nicht nachkorrigiert. Doppelt fotografierte Seiten zählen einmal. Jahrzeiten nach 1926 und undatierte jüngere Nachträge in FA 29/126.8 fehlen wegen der Schutzfrist.", "Claude Opus 5.6 read each opening and structured it into entries, persons, roles, dates and places at the same time. Shelfmark and PDF page are given with every entry. Six registers of anniversary masses (FA 29/126.5–126.8, 127.1 and 127.2) were read by Gemini 4 Argon instead. The text has not been corrected. Pages photographed twice count once. Anniversary masses after 1926 and undated later additions in FA 29/126.8 are left out because of the protection period.")}</p>
  <h2>${T("Wann zwei Nennungen eine Person sind", "When two mentions are one person")}</h2><p>${T("Joseph Birrer oder Maria Peter heissen in Luthern viele. Zusammengeführt wird darum nie nach dem Namen allein, sondern nur, wenn etwas Weiteres passt und nichts widerspricht:", "Many people at Luthern are called Joseph Birrer or Maria Peter. Mentions are therefore never joined on the name alone, only when something else fits and nothing contradicts:")}</p><ul>
  <li>${T("Trauung oder Tod und Taufe: Das angegebene Geburts- oder Taufdatum und der Name stimmen.", "Marriage or death and baptism: the stated date of birth or baptism and the name agree.")}</li>
  <li>${T("Ehepaare (als Brautleute, Eltern, Grosseltern oder Verwitwete): alle vier Namen und dazu ein Elternteil oder der Trautag; ab 1860 auch alle vier Namen, wenn das Ehebuch nur eine passende Trauung kennt.", "Couples (as spouses, parents, grandparents or widowed): all four names and in addition one parent or the wedding day; from 1860 on also all four names if the marriage register knows only one fitting wedding.")}</li>
  <li>${T("In zwei Büchern eingetragene Fälle: Name, Tag und, wo genannt, Eltern gleich.", "Cases entered in two books: name, day and, where given, parents agree.")}</li></ul>
  <p>${T("Der Grund steht bei jeder Person. Schwächeres erscheint als «möglich». Paten, Zeugen und die Namen in den Jahrzeitbüchern bleiben getrennt.", "The reason is given with every person. Weaker matches appear as “possible”. Godparents, witnesses and the names in the registers of anniversary masses are kept separate.")}</p>
  <h2>${T("Orte", "Places")}</h2><p>${T("Die Gemeinde eines Hofs stammt aus den Einträgen oder aus dem Vergleich mit heutigen Flurnamen (swissNAMES3D, © swisstopo). Worauf sie beruht, steht bei jedem Hof.", "The municipality of a farm comes from the entries or from a comparison with today’s field names (swissNAMES3D, © swisstopo). Every farm page says which.")}</p>
  <h2>${T("Bilder und Rechte", "Images and rights")}</h2><p>${T("Die Aufnahmen gehören dem Staatsarchiv Luzern. Ihre Veröffentlichung auf dieser Seite ist nicht geklärt; sie fehlen deshalb hier. Bei jedem Eintrag führt die Signatur zum Band im Digitalen Lesesaal.", "The images belong to the State Archives of Lucerne. Publishing them on this site has not been cleared, so they are missing here. With every entry the shelfmark leads to the volume in the digital reading room.")}</p>
  <p class="muted small">${T("Universität Bern, Digital Humanities. Stand", "University of Bern, Digital Humanities. As of")} 2.1.2027. ${num(q.stat.personen)} ${T("Personen", "persons")}.</p></div>`;
}
const nf = () => { app.innerHTML = `<h1>${T("Nicht gefunden", "Not found")}</h1><p><a href="#/">${T("Zu den Personen", "Go to the persons")}</a></p>`; };

let tok = 0;
async function route(keep) {
  const my = ++tok, [path, qs] = (location.hash.slice(1) || "/").split("?"), a = path.split("/").slice(1).map(decodeURIComponent), params = new URLSearchParams(qs || "");
  document.title = "Kirchenbücher Kanton Luzern · Personen"; document.documentElement.lang = lang;
  $$("[data-de]").forEach(e => e.textContent = e.dataset[lang]); $$("[data-lang]").forEach(b => { b.classList.toggle("on", b.dataset.lang === lang); b.setAttribute("aria-pressed", b.dataset.lang === lang); });
  $(".foot").textContent = T("Quellen: Staatsarchiv Luzern, FA 29/124–127 (Pfarrei Luthern) · Lesungen: maschinell, ungeprüft", "Sources: State Archives of Lucerne, FA 29/124–127 (parish of Luthern) · Readings: machine-made, unchecked");
  const nav = { "": "persons", person: "persons", tree: "trees", entry: "entries" }[a[0]] ?? a[0]; $$("[data-nav]").forEach(n => n.classList.toggle("on", n.dataset.nav === nav));
  if (a[0] !== "entry") { state.osd?.destroy(); state.osd = null; }
  try {
    await ({ "": () => vPersons(params), person: () => vPerson(a[1]), entry: () => vEntry(a[1], a[2]), entries: () => vEntries(params), families: vFamilies, trees: () => vTrees(null, params.get("q")), tree: () => vTrees(a[1]), places: () => vPlaces(a[1]), links: vLinks, test: vTest, about: vAbout }[a[0]] || nf)();
  } catch (err) { console.error(err); if (my === tok) app.innerHTML = `<p class="note-box">${T("Die Daten konnten nicht geladen werden.", "The data could not be loaded.")} ${esc(err.message)}</p>`; }
  if (keep !== true) scrollTo(0, 0);
}
$$("[data-lang]").forEach(b => b.onclick = () => { lang = b.dataset.lang; try { localStorage.setItem("luzern-lang", lang); } catch { } route(true); });
addEventListener("hashchange", route); route();
