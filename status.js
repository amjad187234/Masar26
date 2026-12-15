/*
 * Masar – Anfrage-Status für Kunden (/status.html)
 * Anfragenummer + Telefon oder E-Mail → Ablauf (Eingegangen → In Bearbeitung → Angebot → In Arbeit → Fertig).
 * Gemerkte Anfragen (nur wenn der Kunde „auf diesem Gerät merken“ gewählt hat) stehen als Liste darunter.
 * Persönlicher Link (Dezember 2026): status.html?nr=…#t=<Schlüssel> aus Bestätigungs-Mail, danke.html oder Terminbestätigung –
 * der Schlüssel steht hinter „#“ (wird nie an den Server geschickt, nur per POST an status.php) und ersetzt Telefon/E-Mail.
 * Alte Links (?nr=…) und die Abfrage mit Nummer + Telefon/E-Mail funktionieren unverändert.
 */
(function () {
  'use strict';
  var root = document.querySelector('[data-status]');
  if (!root) return;
  var KUNDE = 'masar-kunde';
  function kLesen() { try { return JSON.parse(localStorage.getItem(KUNDE) || 'null'); } catch (e) { return null; } }
  // Barrierefreiheit (WCAG 2.2): Bewegung nur ohne „weniger Bewegung“; nach einer Abfrage per Klick
  // geht der Fokus auf das Ergebnis (Überschrift), damit Screenreader es vorlesen.
  var WEICH = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth';
  function el(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
  function txt(tag, cls, t) { var e = el(tag, cls); e.textContent = t; return e; }
  function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  var SCHRITTE = ['Eingegangen', 'In Bearbeitung', 'Angebot', 'In Arbeit', 'Fertig'];
  var WA = '491785143918';

  var css = ''
    + '.st{max-width:760px;margin:0 auto;text-align:left}'
    + '.st-card{background:#fff;border:1px solid var(--border,#e0eaea);border-radius:16px;padding:1.5rem;box-shadow:0 10px 30px rgba(19,46,80,.07)}'
    + '.st-card+.st-card{margin-top:1rem}'
    + '.st h3,.st h2{font:900 clamp(1.3rem,3vw,1.7rem)/1.1 "Barlow Condensed",sans-serif;text-transform:uppercase;color:var(--navy,#132e50);margin:0 0 1rem}'
    + '.st label{display:block;font:700 14px Barlow,sans-serif;color:var(--navy,#132e50);margin:.9rem 0 .4rem}.st label small{font-weight:400;color:var(--muted,#5a7070)}'
    + '.st input{width:100%;font:16px Barlow,sans-serif;border:1px solid var(--border,#e0eaea);border-radius:8px;padding:12px 14px;color:#132e50;background:#fff}'
    + '.st input:focus,.st textarea:focus{outline:2px solid var(--navy,#132e50);outline-offset:1px;box-shadow:0 0 0 4px rgba(88,208,189,.6)}.st input[aria-invalid="true"]{border-color:#b3261e;box-shadow:0 0 0 1px #b3261e}'
    + '.st-go{margin-top:1.1rem;background:var(--navy,#132e50);color:#fff;border:0;border-radius:8px;padding:13px 22px;font:700 15px Barlow,sans-serif;cursor:pointer;width:100%}.st-go[disabled]{opacity:.5}'
    + '.st-err{color:#b3261e;font-size:14px;margin:.7rem 0 0;min-height:1em}'
    + '.st-res{background:linear-gradient(135deg,#132e50,#0e2340);color:#fff;border:0}'
    + '.st-res .st-nr{font:700 13px Barlow,sans-serif;letter-spacing:1.2px;color:#58d0bd;text-transform:uppercase}'
    + '.st-res h3,.st-res h4{font:900 clamp(1.6rem,4vw,2.1rem)/1.05 "Barlow Condensed",sans-serif;text-transform:uppercase;margin:.3rem 0 .6rem;color:#fff}'
    + '.st-res p{color:rgba(255,255,255,.85);line-height:1.6;margin:0 0 .8rem;font-size:15px}'
    + '.st-weg{display:grid;grid-template-columns:repeat(5,1fr);gap:4px;margin:1.2rem 0 1rem;position:relative}'
    + '.st-weg div{text-align:center;font:600 12px/1.3 Barlow,sans-serif;color:rgba(255,255,255,.75)}'
    + '.st-weg i{display:block;height:8px;border-radius:4px;background:rgba(255,255,255,.15);margin-bottom:6px;overflow:hidden;position:relative}'
    + '.st-weg i:after{content:"";position:absolute;inset:0;background:#58d0bd;transform:scaleX(0);transform-origin:left;transition:transform .45s ease}'
    + '.st-weg .an{color:#fff}.st-weg .an i:after{transform:scaleX(1)}'
    + '.st-weg .jetzt{color:#58d0bd;font-weight:800}'
    + '.st-info{list-style:none;margin:.4rem 0 1rem;padding:0;border-top:1px solid rgba(255,255,255,.12)}'
    + '.st-info li{display:flex;gap:.8rem;padding:.55rem 0;border-bottom:1px solid rgba(255,255,255,.12);font-size:14.5px}.st-info b{flex:0 0 110px;color:rgba(255,255,255,.6);font-weight:600}'
    + '.st-btns{display:flex;gap:.6rem;flex-wrap:wrap}'
    + '.st-btn{display:inline-flex;align-items:center;justify-content:center;border-radius:8px;padding:11px 16px;font:700 14.5px Barlow,sans-serif;text-decoration:none;background:#fff;color:#132e50}.st-btn.gr{background:#25d366;color:#08331a}.st-btn.tl{background:#58d0bd;color:#0e2340}'
    + '.st-list{list-style:none;margin:0;padding:0}'
    + '.st-list li{display:flex;align-items:center;justify-content:space-between;gap:.8rem;padding:.8rem 0;border-bottom:1px solid var(--border,#e0eaea)}'
    + '.st-list li b{display:block;color:var(--navy,#132e50)}.st-list li small{color:var(--muted,#5a7070)}'
    + '.st-list button{background:#e8f8f5;border:1px solid var(--teal,#58d0bd);color:var(--navy,#132e50);border-radius:8px;padding:8px 12px;font:700 13.5px Barlow,sans-serif;cursor:pointer;white-space:nowrap}'
    + '.st-weg-l{background:none;border:0;color:var(--muted,#5a7070);text-decoration:underline;font:13px Barlow,sans-serif;cursor:pointer;margin-top:.5rem;padding:.35rem 0;min-height:24px}'
    + '.st-hw{background:rgba(88,208,189,.14);border-left:3px solid #58d0bd;border-radius:8px;padding:.7rem .9rem;margin:.2rem 0 1rem;font-size:15px;line-height:1.5}.st-hw b{display:block;color:#58d0bd;font-size:12.5px;letter-spacing:.8px;text-transform:uppercase;margin-bottom:.15rem}'
    + '.st-tw{display:flex;gap:.6rem;flex-wrap:wrap;margin:0 0 .9rem}.st-tw .st-btn{border:0;cursor:pointer;background:rgba(255,255,255,.12);color:#fff}.st-tw .st-ab{background:none;border:1px solid rgba(255,255,255,.35)}'
    + '.st-twf{margin:0 0 1rem}.st-twf label{color:#fff}.st-twf label small{color:rgba(255,255,255,.65)}.st-twf textarea{width:100%;font:16px Barlow,sans-serif;border:0;border-radius:8px;padding:10px 12px;margin-bottom:.6rem;color:#132e50}.st-twf .st-btn{border:0;cursor:pointer}'
    + '.st-ok{background:rgba(37,211,102,.16);border-radius:8px;padding:.7rem .9rem;color:#fff!important}'
    + '@media(max-width:560px){.st-card{padding:1.1rem}.st-weg div{font-size:11px}.st-info b{flex-basis:92px}}';
  css += '.st-res{animation:masarIn .45s ease both}@keyframes masarIn{from{opacity:0;transform:translateY(10px) scale(.98)}to{opacity:1;transform:none}}@media(prefers-reduced-motion:reduce){.st-res{animation:none}}';
  var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);

  var kunde = kLesen();
  var q = new URLSearchParams(location.search);
  // Persönlicher Schlüssel nur aus dem Teil hinter „#“ (#t=…) – nie aus ?t=… (stünde sonst im Server-Protokoll).
  // Danach verschwindet er aus Adresszeile und Verlauf (wie danke.html); für Neuladen im selben Tab bleibt er in sessionStorage.
  var TOKEN = /^[a-f0-9]{40}$/;
  var linkT = (new URLSearchParams((location.hash || '').replace(/^#/, '')).get('t') || '').toLowerCase();
  if (!TOKEN.test(linkT)) linkT = '';
  if (linkT) {
    try { sessionStorage.setItem('masar-status-t', JSON.stringify({ nr: q.get('nr') || '', t: linkT })); } catch (e) {}
    if (history.replaceState) { try { history.replaceState(null, '', location.pathname + location.search); } catch (e) {} }
  } else {
    try {
      var gem = JSON.parse(sessionStorage.getItem('masar-status-t') || 'null');
      if (gem && TOKEN.test(gem.t || '') && (gem.nr || '') === (q.get('nr') || '')) linkT = gem.t;
    } catch (e) {}
  }
  var letzterToken = '';
  var box = el('div', 'st'); root.innerHTML = ''; root.appendChild(box);

  // Formular
  var f = el('form', 'st-card');
  f.appendChild(txt('h2', '', 'Status abfragen'));
  // Beschriftungen mit den Feldern verknüpfen (Antippen der Beschriftung setzt den Fokus, Screenreader lesen sie vor)
  var lNr = el('label', '', 'Anfragenummer <small>(steht in der Bestätigung, z. B. ANF-2026-0012)</small>'); lNr.htmlFor = 'st-nr'; f.appendChild(lNr);
  var inNr = el('input'); inNr.id = 'st-nr'; inNr.placeholder = 'ANF-2026-…'; inNr.autocomplete = 'off'; inNr.value = q.get('nr') || ''; inNr.maxLength = 20;
  inNr.spellcheck = false; inNr.setAttribute('autocapitalize', 'characters'); inNr.setAttribute('aria-required', 'true'); f.appendChild(inNr);
  var lK = el('label', '', 'Vollständige Telefonnummer oder E-Mail-Adresse aus Ihrer Anfrage'); lK.htmlFor = 'st-kontakt'; f.appendChild(lK);
  var inK = el('input'); inK.id = 'st-kontakt'; inK.placeholder = 'z. B. 0176 … oder name@firma.de'; inK.autocomplete = 'tel'; inK.maxLength = 160;
  inK.spellcheck = false; inK.setAttribute('autocapitalize', 'off'); inK.setAttribute('aria-required', 'true');
  inK.value = kunde ? (kunde.tel || kunde.mail || '') : ''; f.appendChild(inK);
  var go = txt('button', 'st-go', 'Status anzeigen'); go.type = 'submit'; f.appendChild(go);
  var err = el('p', 'st-err'); err.setAttribute('role', 'alert'); err.id = 'st-err'; f.appendChild(err);
  [inNr, inK].forEach(function (i) { i.addEventListener('input', function () { if (i.getAttribute('aria-invalid')) { i.removeAttribute('aria-invalid'); err.textContent = ''; } }); });
  function fehler(i, t) { err.textContent = t; i.setAttribute('aria-invalid', 'true'); i.setAttribute('aria-describedby', 'st-err'); i.focus(); }
  // Schreibweisen wie „anf 2026 12“, „2026-12“ oder „ANF20260012“ in das Format ANF-2026-0012 bringen
  // (ab der 10.000. Anfrage hat die Nummer mehr als vier Ziffern, z. B. ANF-2027-10000 – wie ANF_NR_MUSTER in inc/anfragen.php)
  function nummer(v) {
    var t = v.toUpperCase().replace(/\s+/g, '');
    var m = /^(?:ANF)?-?(\d{4})-?(\d{1,7})$/.exec(t);
    return m ? 'ANF-' + m[1] + '-' + (m[2].length < 4 ? ('000' + m[2]).slice(-4) : m[2]) : t;
  }
  box.appendChild(f);
  var aus = el('div'); box.appendChild(aus);

  var letzterKontakt = '';
  function abfragen(nr, kontakt, extra, ohneFokus, token) {
    err.textContent = ''; go.disabled = true; go.textContent = 'Wird geladen …';
    letzterKontakt = kontakt; letzterToken = token || '';
    var daten = token ? { t: token } : { nr: nr, kontakt: kontakt };
    if (extra) { daten.aktion = extra.aktion; daten.text = extra.text; }
    return fetch('/status.php', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(daten), credentials: 'same-origin' })
      .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
      .then(function (x) {
        go.disabled = false; go.textContent = 'Status anzeigen';
        if (!x.ok) { err.textContent = (x.j && x.j.fehler) || 'Keine Anfrage gefunden.'; return false; }
        zeigen(x.j, extra ? 'gesendet' : '', ohneFokus);
        return true;
      })
      .catch(function () { go.disabled = false; go.textContent = 'Status anzeigen'; err.textContent = 'Keine Verbindung. Bitte später erneut versuchen.'; });
  }

  function zeigen(j, meldung, ohneFokus) {
    aus.innerHTML = '';
    var c = el('div', 'st-card st-res');
    c.appendChild(txt('div', 'st-nr', j.nr + ' · Anfrage vom ' + j.datum));
    var titel = txt('h3', '', j.titel); titel.tabIndex = -1; titel.style.outline = 'none'; c.appendChild(titel);   // Überschriftenfolge: h2 „Status abfragen“ → h3
    c.appendChild(txt('p', '', j.text));
    if (j.schritt > 0) {
      var weg = el('div', 'st-weg'); weg.setAttribute('role', 'list'); weg.setAttribute('aria-label', 'Ablauf Ihrer Anfrage');
      SCHRITTE.forEach(function (n, i) { var d = el('div', i + 1 === j.schritt ? 'jetzt' : '', '<i aria-hidden="true"></i>' + n); d.setAttribute('role', 'listitem'); if (i + 1 === j.schritt) d.setAttribute('aria-current', 'step'); weg.appendChild(d); });
      c.appendChild(weg);
      // Balken nacheinander füllen
      Array.prototype.forEach.call(weg.children, function (d, i) { if (i < j.schritt) setTimeout(function () { d.classList.add('an'); }, 120 + i * 180); });
    }
    var ul = el('ul', 'st-info');
    if (j.hinweis) { var hw = el('div', 'st-hw'); hw.appendChild(txt('b', '', 'Hinweis von uns')); hw.appendChild(txt('span', '', j.hinweis)); c.appendChild(hw); }
    [['Leistung', j.leistung], ['Ort', j.stadt], ['Termin', j.termin], ['Aktualisiert', j.aktualisiert]].forEach(function (z) {
      if (z[1]) ul.appendChild(el('li', '', '<b>' + z[0] + '</b><span>' + esc(z[1]) + '</span>'));
    });
    c.appendChild(ul);
    // Termin verschieben / absagen
    if (j.termin_wunsch) {
      c.appendChild(txt('p', 'st-ok', (meldung ? 'Danke! ' : '') + 'Ihr Wunsch zur ' + j.termin_wunsch + ' des Termins ist bei uns eingegangen. Wir melden uns kurzfristig bei Ihnen.'));
    } else if (j.termin_aenderbar) {
      var tw = el('div', 'st-tw');
      var b1 = txt('button', 'st-btn', 'Termin verschieben'); b1.type = 'button';
      var b2 = txt('button', 'st-btn st-ab', 'Termin absagen'); b2.type = 'button';
      tw.appendChild(b1); tw.appendChild(b2); c.appendChild(tw);
      var fm = el('div', 'st-twf'); fm.hidden = true; c.appendChild(fm);
      var oeffnen = function (aktion) {
        fm.hidden = false; fm.innerHTML = '';
        var lb = el('label', '', aktion === 'absagen' ? 'Möchten Sie uns noch etwas mitteilen? <small>(optional)</small>' : 'Wann passt es Ihnen besser? <small>(z. B. „nächste Woche vormittags“)</small>');
        var ta = el('textarea'); ta.rows = 2; ta.maxLength = 500; lb.htmlFor = ta.id = 'st-tw-text';
        var ok = txt('button', 'st-btn tl', aktion === 'absagen' ? 'Absage senden' : 'Wunsch senden'); ok.type = 'button';
        ok.addEventListener('click', function () {
          if (aktion === 'verschieben' && ta.value.trim().length < 3) {
            // Fehler benennen und mit dem Feld verknüpfen (3.3.1)
            var fe = fm.querySelector('.st-twe') || el('p', 'st-err st-twe'); fe.id = 'st-tw-fehler'; fe.setAttribute('role', 'alert'); fe.style.color = '#ffb4ab';
            fe.textContent = 'Bitte kurz schreiben, wann es Ihnen besser passt.'; if (!fe.parentNode) fm.insertBefore(fe, ok);
            ta.setAttribute('aria-invalid', 'true'); ta.setAttribute('aria-describedby', fe.id); ta.focus(); return;
          }
          ok.disabled = true; ok.textContent = 'Wird gesendet …';
          abfragen(j.nr, letzterKontakt, { aktion: aktion, text: ta.value.trim() }, false, letzterToken).then(function (gut) { if (!gut) { ok.disabled = false; ok.textContent = 'Erneut senden'; } });
        });
        fm.appendChild(lb); fm.appendChild(ta); fm.appendChild(ok); ta.focus();
      };
      b1.addEventListener('click', function () { oeffnen('verschieben'); });
      b2.addEventListener('click', function () { oeffnen('absagen'); });
    }
    var b = el('div', 'st-btns');
    var wa = txt('a', 'st-btn gr', 'Frage per WhatsApp'); wa.href = 'https://wa.me/' + WA + '?text=' + encodeURIComponent('Hallo, ich habe eine Frage zu meiner Anfrage ' + j.nr + '.'); wa.target = '_blank'; wa.rel = 'noopener noreferrer'; b.appendChild(wa);
    if (j.schritt === 5 || j.schritt === 0) { var nb = txt('a', 'st-btn tl', 'Projekt anfragen'); nb.href = '/#kontakt'; b.appendChild(nb); }
    var tb = txt('a', 'st-btn', 'Beratung buchen'); tb.href = '/termin.html'; b.appendChild(tb);
    c.appendChild(b);
    aus.appendChild(c);
    if (!ohneFokus) { try { titel.focus({ preventScroll: true }); } catch (e) {} }
    c.scrollIntoView({ behavior: WEICH, block: 'start' });
  }

  f.addEventListener('submit', function (e) {
    e.preventDefault();
    var nr = nummer(inNr.value.trim());
    if (!/^ANF-\d{4}-\d{4,7}$/.test(nr)) return fehler(inNr, 'Bitte die Anfragenummer im Format ANF-2026-0012 eingeben – sie steht in Ihrer Bestätigung.');
    inNr.value = nr;
    if (inK.value.trim().length < 5) return fehler(inK, 'Bitte die vollständige Telefonnummer oder E-Mail-Adresse eingeben, die Sie bei der Anfrage angegeben haben.');
    abfragen(nr, inK.value.trim());
  });

  // Gemerkte Anfragen auf diesem Gerät
  if (kunde && kunde.anfragen && kunde.anfragen.length) {
    var l = el('div', 'st-card');
    l.appendChild(txt('h3', '', 'Ihre Anfragen auf diesem Gerät'));
    var ul = el('ul', 'st-list');
    kunde.anfragen.forEach(function (a) {
      var li = el('li', '', '<span><b>' + esc(a.nr) + '</b><small>' + esc(a.leistung || '') + (a.datum ? ' · ' + esc(a.datum) : '') + '</small></span>');
      var bt = txt('button', '', 'Status ansehen'); bt.type = 'button';
      bt.addEventListener('click', function () {
        inNr.value = a.nr;
        if (a.t && TOKEN.test(a.t)) { abfragen(a.nr, '', null, false, a.t); return; }   // gemerkter persönlicher Schlüssel
        if (!inK.value) inK.value = kunde.tel || kunde.mail || ''; abfragen(a.nr, inK.value.trim());
      });
      li.appendChild(bt); ul.appendChild(li);
    });
    l.appendChild(ul);
    var v = txt('button', 'st-weg-l', 'Gespeicherte Daten auf diesem Gerät löschen'); v.type = 'button';
    v.addEventListener('click', function () { try { localStorage.removeItem(KUNDE); } catch (e) {} l.remove(); inK.value = ''; });
    l.appendChild(v);
    box.appendChild(l);
  }

  // Direkt abfragen: mit persönlichem Link, sonst wenn Nummer im Link und Kontakt bekannt (beim Laden: Fokus nicht verschieben)
  if (linkT) abfragen(inNr.value.trim().toUpperCase(), '', null, true, linkT);
  else if (inNr.value && inK.value) abfragen(inNr.value.trim().toUpperCase(), inK.value.trim(), null, true);
})();
