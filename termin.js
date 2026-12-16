/*
 * Masar – Kostenlose Beratung buchen
 * Ablauf: Art → Sprache → Tag & Uhrzeit → Kontakt → Bestätigung
 * Server: /termin.php (freie Zeiten, Buchung). Container: <div data-termin></div>
 * Freiwillig (Dezember 2026): „Wie sind Sie auf uns aufmerksam geworden?“ (Feld quelle_kunde, Werte wie ANF_QUELLEN_KUNDE).
 * Nach der Buchung: „Status ansehen“ mit persönlichem Link (Schlüssel hinter „#“, nie im Server-Protokoll).
 */
(function () {
  'use strict';
  var root = document.querySelector('[data-termin]');
  if (!root || root.getAttribute('data-tm-ready')) return;
  root.setAttribute('data-tm-ready', '1');

  var ARTEN = [
    ['telefon', 'Telefon', 'Wir rufen Sie an', '<path d="M22 16.92v3a2 2 0 0 1-2.18 2 19.79 19.79 0 0 1-8.63-3.07 19.5 19.5 0 0 1-6-6 19.79 19.79 0 0 1-3.07-8.67A2 2 0 0 1 4.11 2h3a2 2 0 0 1 2 1.72 12.84 12.84 0 0 0 .7 2.81 2 2 0 0 1-.45 2.11L8.09 9.91a16 16 0 0 0 6 6l1.27-1.27a2 2 0 0 1 2.11-.45 12.84 12.84 0 0 0 2.81.7A2 2 0 0 1 22 16.92z"/>'],
    ['video', 'WhatsApp-Video', 'Sie zeigen uns Fassade, Fenster oder Entwurf', '<path d="m16 13 5.223 3.482a.5.5 0 0 0 .777-.416V7.87a.5.5 0 0 0-.752-.432L16 10.5"/><rect x="2" y="6" width="14" height="12" rx="2"/>'],
    ['vorort', 'Vor Ort (Berlin)', 'Wir kommen zu Ihnen, sehen uns alles an und messen', '<path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/>']
  ];
  var SPRACHEN = [['de', 'Deutsch'], ['en', 'English'], ['ar', 'العربية'], ['tr', 'Türkçe']];
  var THEMEN = ['Leuchtreklame', 'Schilder', 'Schaufenster & Fensterfolie', 'Fahrzeugbeschriftung', 'Banner & Druck', 'Logo & Webdesign', 'Social Media', 'Sonstiges'];
  var TAGE = ['So', 'Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa'];
  var MON = ['Jan', 'Feb', 'Mär', 'Apr', 'Mai', 'Jun', 'Jul', 'Aug', 'Sep', 'Okt', 'Nov', 'Dez'];
  var STEPS = ['Art', 'Sprache', 'Termin', 'Kontakt'];
  var QUELLEN = [['google', 'Google'], ['chatgpt', 'ChatGPT'], ['gemini', 'Google Gemini / KI-Übersicht'], ['perplexity', 'Perplexity'], ['copilot', 'Microsoft Copilot'], ['claude', 'Claude'], ['ki_andere', 'Andere KI'],
    ['social', 'Instagram / Facebook'], ['empfehlung', 'Persönliche Empfehlung'], ['bestandskunde', 'Bestandskunde'], ['sonstiges', 'Sonstiges'], ['keine_angabe', 'Keine Angabe']];

  var css = ''
    + '.tm{max-width:860px;margin:0 auto;background:#fff;border:1px solid var(--border,#e0eaea);border-radius:16px;padding:1.6rem;box-shadow:0 10px 30px rgba(19,46,80,.07);text-align:left;scroll-margin-top:96px}'
    + '.tm-top{display:flex;align-items:center;gap:1rem;margin-bottom:1.1rem;flex-wrap:wrap}'
    + '.tm-bar{flex:1;min-width:140px;height:6px;border-radius:3px;background:#e0eaea;overflow:hidden}.tm-bar i{display:block;height:100%;background:var(--teal,#58d0bd);transition:width .3s}'
    + '.tm-step{font:700 13px Barlow,sans-serif;letter-spacing:1.2px;text-transform:uppercase;color:var(--teal-ink,#177567)}'
    + '.tm-q{font:900 clamp(1.4rem,3vw,1.9rem)/1.1 "Barlow Condensed",sans-serif;text-transform:uppercase;color:var(--navy,#132e50);margin:0 0 1.1rem;outline:none}'
    + '.tm-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:.7rem}'
    + '.tm-opt{display:flex;align-items:center;gap:.8rem;width:100%;text-align:left;background:#f4f7f7;border:2px solid transparent;border-radius:12px;padding:1rem;font:600 16px/1.3 Barlow,sans-serif;color:var(--navy,#132e50);cursor:pointer;transition:border-color .15s,background .15s;min-height:56px}'
    + '.tm-opt small{display:block;font-weight:400;font-size:13.5px;color:var(--muted,#5a7070);margin-top:2px}'
    + '.tm-opt:hover,.tm-opt[aria-pressed="true"]{border-color:var(--teal,#58d0bd);background:#e8f8f5}'
    + '.tm-opt svg{width:24px;height:24px;flex-shrink:0;fill:none;stroke:var(--teal-ink,#177567);stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}'
    + '.tm-days{display:flex;gap:.5rem;overflow-x:auto;padding:2px 2px 10px;scroll-snap-type:x proximity}'
    + '.tm-day{flex:0 0 74px;scroll-snap-align:start;background:#f4f7f7;border:2px solid transparent;border-radius:12px;padding:.6rem .3rem;text-align:center;cursor:pointer;font:600 14px/1.25 Barlow,sans-serif;color:var(--navy,#132e50)}'
    + '.tm-day b{display:block;font:900 22px/1.1 "Barlow Condensed",sans-serif}.tm-day small{display:block;font-size:12px;color:var(--muted,#5a7070)}'
    + '.tm-day:hover,.tm-day[aria-pressed="true"]{border-color:var(--teal,#58d0bd);background:#e8f8f5}'
    + '.tm-day[disabled]{opacity:.35;cursor:not-allowed;background:#f4f7f7;border-color:transparent}'
    + '.tm-times{display:grid;grid-template-columns:repeat(auto-fill,minmax(86px,1fr));gap:.5rem;margin-top:.6rem}'
    + '.tm-time{background:#fff;border:2px solid var(--border,#e0eaea);border-radius:10px;padding:.65rem 0;font:700 15px Barlow,sans-serif;color:var(--navy,#132e50);cursor:pointer}'
    + '.tm-time:hover,.tm-time[aria-pressed="true"]{border-color:var(--teal,#58d0bd);background:#e8f8f5}'
    + '.tm-sub{display:block;font:700 14px Barlow,sans-serif;color:var(--navy,#132e50);margin:1.1rem 0 .45rem}.tm-sub small{font-weight:400;color:var(--muted,#5a7070)}'
    + '.tm-in{width:100%;font:16px Barlow,sans-serif;border:1px solid var(--border,#e0eaea);border-radius:8px;padding:12px 14px;background:#fff;color:#132e50}'
    + '.tm-in:focus{outline:2px solid var(--navy,#132e50);outline-offset:1px;box-shadow:0 0 0 4px rgba(88,208,189,.6)}.tm-in[aria-invalid="true"]{border-color:#b3261e;box-shadow:0 0 0 1px #b3261e}.tm-chk input[aria-invalid="true"]{outline:2px solid #b3261e;outline-offset:2px}textarea.tm-in{min-height:84px;resize:vertical}'
    + '.tm-two{display:grid;grid-template-columns:1fr 1fr;gap:0 1rem}'
    + '.tm-chk{display:flex;gap:.55rem;align-items:flex-start;font-size:14px;line-height:1.45;color:var(--muted,#5a7070);margin-top:1rem}.tm-chk input{margin-top:3px;width:18px;height:18px}'
    + '.tm-ds{font-size:13.5px;line-height:1.5;color:var(--muted,#5a7070);margin:.8rem 0 0}.tm-ds a,.tm-chk a{color:var(--teal-ink,#177567)}'
    + '.tm-err{color:#b3261e;font-size:14px;margin:.6rem 0 0;min-height:1em}.tm-ferr{display:block;color:#b3261e;font:600 13.5px/1.4 Barlow,sans-serif;margin:.35rem 0 0}.tm-ferr:empty{display:none}'
    + '.tm-sum{background:#e8f8f5;border:1px solid var(--teal,#58d0bd);border-radius:10px;padding:.8rem 1rem;font-size:15px;color:var(--navy,#132e50);margin-bottom:1rem}'
    + '.tm-nav{display:flex;justify-content:space-between;align-items:center;gap:.8rem;margin-top:1.4rem;flex-wrap:wrap}'
    + '.tm-back{background:none;border:0;color:var(--muted,#5a7070);font:600 14px Barlow,sans-serif;cursor:pointer;padding:.6rem 0;text-decoration:underline}'
    + '.tm-go{background:var(--navy,#132e50);color:#fff;border:0;border-radius:8px;padding:13px 22px;font:700 15px Barlow,sans-serif;cursor:pointer}.tm-go[disabled]{opacity:.4;cursor:not-allowed}'
    + '.tm-ok{border-radius:12px;background:linear-gradient(135deg,#132e50,#0e2340);color:#fff;padding:1.5rem}'
    + '.tm-ok h3,.tm-ok h4{font:900 1.7rem/1.05 "Barlow Condensed",sans-serif;text-transform:uppercase;margin:.2rem 0 .6rem;color:#fff}'
    + '.tm-ok p{color:rgba(255,255,255,.85);line-height:1.6;margin:0 0 .7rem;font-size:15px}'
    + '.tm-ok .tm-big{font:700 19px Barlow,sans-serif;color:#58d0bd}'
    + '.tm-btns{display:flex;gap:.6rem;flex-wrap:wrap;margin-top:.8rem}'
    + '.tm-btn{display:inline-flex;align-items:center;justify-content:center;border:0;border-radius:8px;padding:12px 18px;font:700 15px Barlow,sans-serif;text-decoration:none;cursor:pointer;background:#fff;color:#132e50}.tm-btn.tm-wa{background:#25d366;color:#08331a}'
    + '.tm-load{color:var(--muted,#5a7070);font-size:14px;margin:.6rem 0}.tm-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}'
    + '@media(max-width:620px){.tm{padding:1.1rem}.tm-two{grid-template-columns:1fr}.tm-nav .tm-go{margin-right:64px}}';
  css += '.tm-ok{animation:masarIn .45s ease both}@keyframes masarIn{from{opacity:0;transform:translateY(10px) scale(.98)}to{opacity:1;transform:none}}@media(prefers-reduced-motion:reduce){.tm-ok{animation:none}}';
  var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);

  // Barrierefreiheit (WCAG 2.2): Bewegung nur ohne „weniger Bewegung“; Ladehinweise und Ergebnisse
  // werden über eine eigene Statuszeile vorgelesen (4.1.3), die beim Neuzeichnen der Schritte erhalten bleibt.
  var RUHIG = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var WEICH = RUHIG ? 'auto' : 'smooth';
  function el(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
  function txt(tag, cls, t) { var e = el(tag, cls); e.textContent = t; return e; }
  function ico(d) { return '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">' + (d.charAt(0) === '<' ? d : '<path d="' + d + '"/>') + '</svg>'; }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function datum(tag) { var p = tag.split('-'); return new Date(+p[0], +p[1] - 1, +p[2]); }
  function tagText(tag) { var d = datum(tag); return TAGE[d.getDay()] + ', ' + pad(d.getDate()) + '.' + pad(d.getMonth() + 1) + '.' + d.getFullYear(); }
  function artName(k) { for (var i = 0; i < ARTEN.length; i++) if (ARTEN[i][0] === k) return ARTEN[i][1]; return k; }
  function sprName(k) { for (var i = 0; i < SPRACHEN.length; i++) if (SPRACHEN[i][0] === k) return SPRACHEN[i][1]; return k; }

  var t0 = Date.now();
  var s = { art: null, sprache: null, tag: null, zeit: null, name: '', tel: '', mail: '', firma: '', adresse: '', ort: '', thema: '', info: '', quelle: '' };
  // Kunde auf diesem Gerät merken (nur mit Häkchen; localStorage)
  var KUNDE = 'masar-kunde';
  function kLesen() { try { return JSON.parse(localStorage.getItem(KUNDE) || 'null'); } catch (e) { return null; } }
  function kSchreiben(k) { try { localStorage.setItem(KUNDE, JSON.stringify(k)); } catch (e) {} }
  var kunde = kLesen();
  if (kunde) { s.name = kunde.name || ''; s.tel = kunde.tel || ''; s.mail = kunde.mail || ''; s.firma = kunde.firma || ''; s.ort = kunde.ort || ''; }
  s.merken = !!kunde;
  // Thema aus dem Link der Leistungsseite (?thema=LKW-Beschriftung Berlin); „Werbeagentur Bernau“ → Ort
  try {
    var q = (new URLSearchParams(location.search).get('thema') || '').slice(0, 80).trim();
    var wa = /^Werbeagentur (.+)$/.exec(q);
    if (wa) s.ort = wa[1]; else if (q) s.thema = q;
    // Von NRW-Seiten: Beratung nur per Telefon/Video (Vor-Ort-Termine gibt es nur in Berlin)
    var reg = new URLSearchParams(location.search).get('region');
    if (reg === 'nrw' || reg === 'hamburg') {
      ARTEN = ARTEN.filter(function (a) { return a[0] !== 'vorort'; });
      if (reg === 'hamburg') { if (!s.ort) s.ort = 'Hamburg'; s.gebiet = 'Hamburg'; }
      var st = /(Köln|Düsseldorf|Dortmund|Essen|Bochum|Herne|Mülheim an der Ruhr|Bottrop)$/.exec(q);
      if (st && !s.ort) s.ort = st[1];
      s.nrw = true; s.waNr = '491785143918';
    }
  } catch (e) {}
  var step = 0, tageCache = {};
  var box = el('div', 'tm'); root.innerHTML = ''; root.appendChild(box);
  var ansage = el('p'); ansage.setAttribute('role', 'status'); ansage.style.cssText = 'position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap'; root.appendChild(ansage);
  function sagen(t) { ansage.textContent = ''; setTimeout(function () { ansage.textContent = t; }, 60); }

  function opt(cls, html, on, fn) {
    var b = el('button', cls, html); b.type = 'button'; b.setAttribute('aria-pressed', on ? 'true' : 'false');
    b.addEventListener('click', fn); return b;
  }

  function render() {
    box.innerHTML = '';
    var top = el('div', 'tm-top');
    top.appendChild(txt('span', 'tm-step', 'Schritt ' + (step + 1) + ' von ' + STEPS.length + ' · ' + STEPS[step]));
    var bar = el('div', 'tm-bar', '<i style="width:' + ((step + 1) / STEPS.length * 100) + '%"></i>'); top.appendChild(bar);
    box.appendChild(top);
    [stepArt, stepSprache, stepTermin, stepKontakt][step]();
  }

  function frage(t) { var h = txt('h3', 'tm-q', t); h.tabIndex = -1; box.appendChild(h); return h; }
  function nav(weiter, ok) {
    var n = el('div', 'tm-nav');
    if (step > 0) { var b = txt('button', 'tm-back', '← Zurück'); b.type = 'button'; b.addEventListener('click', function () { step--; render(); box.querySelector('.tm-q').focus(); }); n.appendChild(b); } else n.appendChild(el('span'));
    // Kein ausgegrauter Knopf (man weiß sonst nicht, was fehlt): beim Tippen sagen, was noch fehlt
    if (weiter) { var g = txt('button', 'tm-go', weiter); g.type = 'button'; g.addEventListener('click', function () {
      var fehlt = typeof ok === 'function' ? ok() : '';
      if (fehlt) { var e = box.querySelector('.tm-err'); if (e) e.textContent = fehlt; return; }
      step++; render(); box.querySelector('.tm-q').focus(); }); n.appendChild(g); }
    box.appendChild(n);
  }

  function stepArt() {
    if (kunde && kunde.name) box.appendChild(el('div', 'tm-sum', '👋 Willkommen zurück, <b>' + kunde.name.split(' ')[0].replace(/[<>&"]/g, '') + '</b>! Ihre Kontaktdaten sind schon eingetragen.'));
    if (s.thema) box.appendChild(el('div', 'tm-sum', 'Thema: <b>' + s.thema.replace(/[<>&"]/g, '') + '</b>'));
    frage('Wie möchten Sie beraten werden?');
    var g = el('div', 'tm-grid');
    ARTEN.forEach(function (a) {
      g.appendChild(opt('tm-opt', ico(a[3]) + '<span>' + a[1] + '<small>' + a[2] + '</small></span>', s.art === a[0], function () {
        if (s.art !== a[0]) { s.tag = null; s.zeit = null; }
        s.art = a[0]; step++; render(); box.querySelector('.tm-q').focus();
      }));
    });
    box.appendChild(g);
    box.appendChild(el('p', 'tm-load', s.nrw ? 'Kostenlos und unverbindlich · 30 Minuten · für ' + (s.gebiet || 'NRW') + ' per Telefon oder WhatsApp-Video – Aufmaß und Montage übernehmen unsere Partnerbetriebe vor Ort'
                                            : 'Kostenlos und unverbindlich · 30 Minuten (vor Ort 60) · Vor-Ort-Termine nur in Berlin'));
  }

  function stepSprache() {
    frage('In welcher Sprache?');
    var g = el('div', 'tm-grid');
    SPRACHEN.forEach(function (l) {
      g.appendChild(opt('tm-opt', '<span' + (l[0] === 'ar' ? ' dir="rtl" lang="ar"' : ' lang="' + l[0] + '"') + '>' + l[1] + '</span>', s.sprache === l[0], function () {
        s.sprache = l[0]; step++; render(); box.querySelector('.tm-q').focus();
      }));
    });
    box.appendChild(g);
    nav(null);
  }

  function stepTermin() {
    frage('Wann passt es Ihnen?');
    var tagL = el('span', 'tm-sub', 'Tag <small>(' + artName(s.art) + ', ' + (s.art === 'vorort' ? '60' : '30') + ' Min.)</small>'); tagL.id = 'tm-l-tag'; box.appendChild(tagL);
    var days = el('div', 'tm-days'); days.setAttribute('role', 'group'); days.setAttribute('aria-labelledby', 'tm-l-tag'); box.appendChild(days);
    var zeitWrap = el('div'); box.appendChild(zeitWrap);
    var err = el('p', 'tm-err'); err.setAttribute('role', 'alert'); box.appendChild(err);
    nav('Weiter zu Ihren Daten', function () {
      if (!s.tag) { var d = days.querySelector('.tm-day:not([disabled])'); if (d) d.focus(); return 'Bitte zuerst einen Tag wählen.'; }
      if (!s.zeit) { var z = zeitWrap.querySelector('.tm-time'); if (z) z.focus(); return 'Bitte noch eine Uhrzeit wählen.'; }
      return '';
    });
    var go = box.querySelector('.tm-go');

    function zeiten() {
      zeitWrap.innerHTML = '';
      if (!s.tag) return;
      var zeitL = el('span', 'tm-sub', 'Uhrzeit <small>am ' + tagText(s.tag) + '</small>'); zeitL.id = 'tm-l-zeit'; zeitWrap.appendChild(zeitL);
      var lade = txt('p', 'tm-load', 'Freie Zeiten werden geladen …'); zeitWrap.appendChild(lade); sagen('Freie Zeiten werden geladen …');
      fetch('/termin.php?tag=' + s.tag + '&art=' + s.art, { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (j) {
        lade.remove();
        var z = (j && j.zeiten) || [];
        if (!z.length) { zeitWrap.appendChild(txt('p', 'tm-load', 'An diesem Tag ist leider nichts mehr frei.')); sagen('An diesem Tag ist leider nichts mehr frei.'); return; }
        var g = el('div', 'tm-times'); g.setAttribute('role', 'group'); g.setAttribute('aria-labelledby', 'tm-l-zeit');
        sagen(z.length + (z.length === 1 ? ' freie Uhrzeit' : ' freie Uhrzeiten') + ' am ' + tagText(s.tag));
        z.forEach(function (u) {
          g.appendChild(opt('tm-time', u, s.zeit === u, function () {
            s.zeit = u; Array.prototype.forEach.call(g.children, function (c) { c.setAttribute('aria-pressed', c.textContent === u ? 'true' : 'false'); }); err.textContent = '';
            go.scrollIntoView({ block: 'nearest', behavior: WEICH });
          }));
        });
        zeitWrap.appendChild(g);
        // Am Handy liegen die Uhrzeiten oft unterhalb des Bildschirms: sichtbar machen
        if (window.innerWidth < 700) g.scrollIntoView({ block: 'nearest', behavior: WEICH });
      }).catch(function () { lade.textContent = 'Die Zeiten konnten nicht geladen werden. Bitte später erneut versuchen oder anrufen: 0178 514 3918.'; sagen(lade.textContent); });
    }

    function tage(liste) {
      days.innerHTML = '';
      liste.forEach(function (t) {
        var d = datum(t.tag);
        var b = opt('tm-day', TAGE[d.getDay()] + ' <b>' + d.getDate() + '</b> <small>' + MON[d.getMonth()] + '</small><span class="tm-sr">, ' + tagText(t.tag) + (t.frei ? ', ' + t.frei + ' Zeiten frei' : ', ausgebucht oder geschlossen') + '</span>', s.tag === t.tag, function () {
          s.tag = t.tag; s.zeit = null; err.textContent = '';
          Array.prototype.forEach.call(days.children, function (c) { c.setAttribute('aria-pressed', c === b ? 'true' : 'false'); });
          zeiten();
        });
        if (!t.frei) b.disabled = true;
        days.appendChild(b);
      });
      if (s.tag) zeiten();
    }

    if (tageCache[s.art]) tage(tageCache[s.art]);
    else {
      days.appendChild(txt('p', 'tm-load', 'Kalender wird geladen …')); sagen('Kalender wird geladen …');
      fetch('/termin.php?tage=1&art=' + s.art, { cache: 'no-store' }).then(function (r) { return r.json(); }).then(function (j) {
        tageCache[s.art] = (j && j.tage) || []; tage(tageCache[s.art]);
        var frei = tageCache[s.art].filter(function (t) { return t.frei; }).length;
        sagen(frei ? 'Kalender geladen: ' + frei + (frei === 1 ? ' Tag' : ' Tage') + ' mit freien Zeiten.' : 'Zurzeit sind keine Termine frei. Bitte rufen Sie uns an: 0178 514 3918.');
      }).catch(function () { days.innerHTML = ''; err.textContent = 'Der Kalender konnte nicht geladen werden. Bitte rufen Sie uns an: 0178 514 3918.'; });
    }
  }

  function feld(label, key, typ, ph, pflicht) {
    var w = el('label'); w.style.display = 'block';
    w.appendChild(el('span', 'tm-sub', label + (pflicht ? '' : ' <small>(optional)</small>')));
    var i = el(typ === 'area' ? 'textarea' : 'input', 'tm-in');
    if (typ !== 'area') i.type = typ;
    var ac = { name: 'name', tel: 'tel', mail: 'email', firma: 'organization', adresse: 'street-address', ort: 'address-level2' }[key];
    if (ac) i.autocomplete = ac;
    i.id = 'tm-' + key; i.name = key;
    if (pflicht) i.setAttribute('aria-required', 'true');
    if (typ === 'email' || typ === 'tel') { i.spellcheck = false; i.setAttribute('autocapitalize', 'off'); i.setAttribute('inputmode', typ); }
    i.addEventListener('input', function () { if (i.getAttribute('aria-invalid') === 'true') { i.removeAttribute('aria-invalid'); var e = box.querySelector('.tm-err[role=alert]'); if (e) e.textContent = ''; var fe = i.nextElementSibling; if (fe && fe.classList.contains('tm-ferr')) fe.textContent = ''; } });
    i.placeholder = ph || ''; i.value = s[key] || '';
    i.addEventListener('input', function () { s[key] = i.value; });
    w.appendChild(i); return w;
  }

  function stepKontakt() {
    frage('Ihre Kontaktdaten');
    box.appendChild(el('div', 'tm-sum', '<b>' + tagText(s.tag) + ', ' + s.zeit + ' Uhr</b> · ' + artName(s.art) + ' · ' + sprName(s.sprache)));
    var two = el('div', 'tm-two');
    two.appendChild(feld('Name', 'name', 'text', 'Vor- und Nachname', true));
    two.appendChild(feld('Telefon / WhatsApp', 'tel', 'tel', 'z. B. 0176 …', true));
    two.appendChild(feld('E-Mail', 'mail', 'email', 'für die Terminbestätigung', false));
    two.appendChild(feld('Firma', 'firma', 'text', '', false));
    box.appendChild(two);
    if (s.art === 'vorort') box.appendChild(feld('Adresse in Berlin', 'adresse', 'text', 'Straße, Hausnummer, PLZ', true));
    else box.appendChild(feld('Ihr Ort', 'ort', 'text', 'z. B. Köln oder 13349', false));
    var tw = el('label'); tw.style.display = 'block'; tw.appendChild(el('span', 'tm-sub', 'Worum geht es? <small>(optional)</small>'));
    var sel = el('select', 'tm-in'); sel.appendChild(txt('option', '', '– bitte wählen –')); sel.firstChild.value = '';
    (s.thema && THEMEN.indexOf(s.thema) < 0 ? [s.thema].concat(THEMEN) : THEMEN).forEach(function (t) { var o = txt('option', '', t); o.value = t; if (s.thema === t) o.selected = true; sel.appendChild(o); });
    sel.addEventListener('change', function () { s.thema = sel.value; }); tw.appendChild(sel); box.appendChild(tw);
    box.appendChild(feld('Nachricht', 'info', 'area', 'z. B. Maße, Wunschtermin für die Umsetzung, Fragen …', false));
    // Freiwillig, nie Pflicht: Herkunft laut Kunde
    var qw = el('label'); qw.style.display = 'block'; qw.htmlFor = 'tm-quelle';
    qw.appendChild(el('span', 'tm-sub', 'Wie sind Sie auf uns aufmerksam geworden? <small>(freiwillig)</small>'));
    var qs = el('select', 'tm-in'); qs.id = 'tm-quelle'; qs.name = 'quelle_kunde';
    var q0 = txt('option', '', 'Bitte wählen (optional)'); q0.value = ''; qs.appendChild(q0);
    QUELLEN.forEach(function (q) { var o = txt('option', '', q[1]); o.value = q[0]; if (s.quelle === q[0]) o.selected = true; qs.appendChild(o); });
    qs.addEventListener('change', function () { s.quelle = qs.value; }); qw.appendChild(qs); box.appendChild(qw);
    var hp = el('input'); hp.type = 'text'; hp.name = 'website'; hp.tabIndex = -1; hp.autocomplete = 'off'; hp.style.cssText = 'position:absolute;left:-9999px;width:1px;height:1px'; hp.setAttribute('aria-hidden', 'true'); box.appendChild(hp);
    var mk = el('label', 'tm-chk', '<input type="checkbox"' + (s.merken ? ' checked' : '') + '> <span>Meine Kontaktdaten <b>auf diesem Gerät</b> merken – für die nächste Buchung und den <a href="/status.html" target="_blank" rel="noopener">Anfrage-Status</a>. Jederzeit löschbar.</span>');
    mk.querySelector('input').addEventListener('change', function (e) { s.merken = e.target.checked; });
    box.appendChild(mk);
    // Kein Pflicht-Häkchen: Die Buchung ist eine vorvertragliche Anfrage (Art. 6 Abs. 1 lit. b DSGVO) – Hinweis statt „Zustimmung“
    box.appendChild(el('p', 'tm-ds', 'Wir verarbeiten Ihre Angaben nur zur Vereinbarung und Durchführung der Beratung und speichern sie mit einer Terminnummer (Art. 6 Abs. 1 lit. b DSGVO). Mehr dazu in der <a href="/datenschutz.html" target="_blank" rel="noopener">Datenschutzerklärung</a>.'));
    var err = el('p', 'tm-err'); err.setAttribute('role', 'alert'); box.appendChild(err);
    var n = el('div', 'tm-nav');
    var b = txt('button', 'tm-back', '← Zurück'); b.type = 'button'; b.addEventListener('click', function () { step--; render(); box.querySelector('.tm-q').focus(); }); n.appendChild(b);
    var go = txt('button', 'tm-go', 'Kostenlosen Termin buchen'); go.type = 'button'; n.appendChild(go);
    box.appendChild(n);

    go.addEventListener('click', function () {
      err.textContent = '';
      // Fehler am Feld markieren, Fokus dorthin, Meldung vorlesen
      function fehler(sel, text) {
        var f = box.querySelector(sel); err.textContent = text;
        if (!f) return;
        f.setAttribute('aria-invalid', 'true'); f.setAttribute('aria-describedby', err.id);
        // Meldung auch direkt unter dem Feld zeigen – die Sammelmeldung steht unten beim Knopf
        if (f.type !== 'checkbox') {
          var fe = f.nextElementSibling && f.nextElementSibling.classList.contains('tm-ferr') ? f.nextElementSibling : null;
          if (!fe) { fe = el('span', 'tm-ferr'); fe.setAttribute('aria-hidden', 'true'); f.insertAdjacentElement('afterend', fe); }
          fe.textContent = text;
        }
        f.focus();
      }
      err.id = 'tm-err-kontakt';
      if (s.name.trim().length < 2) return fehler('#tm-name', 'Bitte Ihren Namen angeben (Vor- und Nachname).');
      if (s.tel.replace(/\D/g, '').length < 6) return fehler('#tm-tel', 'Bitte eine Telefonnummer angeben – darüber erreichen wir Sie zum Termin.');
      if (s.mail.trim() && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(s.mail.trim())) return fehler('#tm-mail', 'Die E-Mail-Adresse scheint unvollständig – bitte im Format name@firma.de eingeben oder das Feld leer lassen.');
      if (s.art === 'vorort' && !/\b1[0-4]\d{3}\b/.test(s.adresse)) return fehler('#tm-adresse', 'Bitte Straße, Hausnummer und Berliner Postleitzahl angeben (z. B. Bristolstraße 19, 13349).');
      go.disabled = true; go.textContent = 'Wird gebucht …';
      var fx = window.MasarFertig ? MasarFertig.start({ titel: 'Termin wird gebucht' }) : null;
      fetch('/termin.php', { method: 'POST', headers: { 'Content-Type': 'application/json' }, credentials: 'same-origin', body: JSON.stringify({
        _t: Date.now() - t0, _honey: hp.value, art: s.art, sprache: s.sprache, tag: s.tag, zeit: s.zeit,
        name: s.name.trim(), telefon: s.tel.trim(), email: s.mail.trim(), firma: s.firma.trim(), adresse: s.adresse.trim(), ort: s.ort.trim(), thema: s.thema, nachricht: s.info.trim(),
        quelle_kunde: s.quelle || ''
      }) }).then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); }).then(function (x) {
        if (x.ok && x.j.nr) {
          if (fx) fx.done({ nr: x.j.nr, titel: 'Danke!', text: 'Ihr Termin ist gebucht: ' + x.j.termin, knopf: 'Weiter', weiter: function () { fertig(x.j); } });
          else fertig(x.j);
          return;
        }
        if (fx) fx.fail((x.j && x.j.fehler) || '');
        go.disabled = false; go.textContent = 'Kostenlosen Termin buchen';
        err.textContent = (x.j && x.j.fehler) || 'Das hat leider nicht geklappt. Bitte rufen Sie uns an: 0178 514 3918.';
        if (x.j && x.j.vergeben) { delete tageCache[s.art]; s.zeit = null; setTimeout(function () { step = 2; render(); }, 1800); }
      }).catch(function () { if (fx) fx.fail('Keine Verbindung.'); go.disabled = false; go.textContent = 'Kostenlosen Termin buchen'; err.textContent = 'Keine Verbindung. Bitte später erneut versuchen oder anrufen: 0178 514 3918.'; });
    });
  }

  function ics(j) {
    var a = new Date(j.start), e = new Date(a.getTime() + j.dauer * 60000);
    function f(d) { return d.getUTCFullYear() + pad(d.getUTCMonth() + 1) + pad(d.getUTCDate()) + 'T' + pad(d.getUTCHours()) + pad(d.getUTCMinutes()) + '00Z'; }
    var t = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//Masar Werbeagentur//Termin//DE', 'BEGIN:VEVENT', 'UID:' + j.nr + '@masar-werbeagentur.de', 'DTSTAMP:' + f(new Date()),
      'DTSTART:' + f(a), 'DTEND:' + f(e), 'SUMMARY:Kostenlose Beratung – Masar Werbeagentur (' + artName(s.art) + ')',
      'DESCRIPTION:Terminnummer ' + j.nr + '. Verschieben oder absagen: WhatsApp 0178 514 3918', s.art === 'vorort' ? 'LOCATION:' + s.adresse.replace(/[,;]/g, '\\$&') : 'LOCATION:Telefon / WhatsApp',
      'END:VEVENT', 'END:VCALENDAR'].join('\r\n');
    return URL.createObjectURL(new Blob([t], { type: 'text/calendar' }));
  }

  function fertig(j) {
    try {
      if (s.merken) {
        var k = kLesen() || {}; k.name = s.name.trim(); k.tel = s.tel.trim(); k.mail = s.mail.trim(); k.firma = s.firma.trim(); if (s.ort) k.ort = s.ort.trim();
        var e = { nr: j.nr, leistung: 'Beratung' + (s.thema ? ': ' + s.thema : '') + ' · ' + j.termin, datum: new Date().toLocaleDateString('de-DE') };
        if (j.t && /^[a-f0-9]{40}$/.test(j.t)) e.t = j.t;   // persönlicher Status-Schlüssel (nur in diesem Browser)
        k.anfragen = [e].concat((k.anfragen || []).filter(function (a) { return a.nr !== j.nr; })).slice(0, 10);
        kSchreiben(k);
      } else if (kunde) localStorage.removeItem(KUNDE);
    } catch (e) {}
    box.innerHTML = '';
    var ok = el('div', 'tm-ok');
    var okH = txt('h3', '', 'Termin gebucht – danke!'); okH.tabIndex = -1; okH.style.outline = 'none'; ok.appendChild(okH);   // Überschriftenfolge wie die Schritte (h3)
    ok.appendChild(txt('p', 'tm-big', j.termin));
    ok.appendChild(txt('p', '', artName(s.art) + ' · ' + sprName(s.sprache) + ' · Terminnummer ' + j.nr));
    ok.appendChild(txt('p', '', (s.art === 'vorort' ? 'Wir kommen zu Ihnen: ' + s.adresse + '.' : 'Wir melden uns zum Termin unter ' + s.tel + '.')
      + (s.mail ? ' Eine Bestätigung ist per E-Mail unterwegs.' : '')));
    var btns = el('div', 'tm-btns');
    var cal = txt('a', 'tm-btn', 'In Kalender eintragen'); cal.href = ics(j); cal.download = 'Termin-Masar-' + j.nr + '.ics'; btns.appendChild(cal);
    var stl = txt('a', 'tm-btn', 'Status ansehen'); stl.href = '/status.html?nr=' + encodeURIComponent(j.nr) + (j.t && /^[a-f0-9]{40}$/.test(j.t) ? '#t=' + j.t : ''); btns.appendChild(stl);
    var wa = txt('a', 'tm-btn tm-wa', 'Verschieben per WhatsApp'); wa.href = 'https://wa.me/' + (s.waNr || '491785143918') + '?text=' + encodeURIComponent('Hallo, ich möchte meinen Beratungstermin ' + j.nr + ' (' + j.termin + ') verschieben.');
    wa.target = '_blank'; wa.rel = 'noopener noreferrer'; btns.appendChild(wa);
    ok.appendChild(btns);
    box.appendChild(ok);
    try { okH.focus({ preventScroll: true }); } catch (e) {}
    box.scrollIntoView({ behavior: WEICH, block: 'start' });
  }

  render();
})();
