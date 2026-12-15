/*
 * Masar – Abschluss-Animation für Anfragen und Termine
 * Ring zählt 0 → 100 % (gekoppelt an den echten Versand), wird zum Haken, „Danke!“ + Farbregen.
 *
 *   var f = MasarFertig.start({ titel: 'Anfrage wird gesendet' });
 *   f.done({ nr: 'ANF-2026-0012', text: 'Wir melden uns innerhalb von 24 Stunden.', weiter: function () {...} });
 *   f.fail('Fehlertext');
 * Formulare mit action="/kontakt.php" bekommen die Animation automatisch beim Absenden.
 *
 * WhatsApp mit Anfragenummer (Konfigurator, Genehmigungs-Check, Druckdaten-Check, Messestand-3D-Planer):
 *   MasarFertig.whatsapp({ text: 'Hallo, …', leistung: 'Konfigurator: Leuchtbuchstaben', einstieg: 'konfigurator', details: '…' });
 * Fragt kurz Name und Telefon (oder E-Mail), speichert die Anfrage wie der Anfrage-Assistent über /anfrage-log.php
 * (Anfragenummer, Übersicht, E-Mail an uns) und öffnet danach WhatsApp mit der Nummer im Text.
 * „Ohne Anfragenummer direkt zu WhatsApp“ bleibt möglich. Ohne fetch: WhatsApp direkt.
 * Freiwillig im Dialog (Dezember 2026): „Wie sind Sie auf uns aufmerksam geworden?“ (Feld quelle_kunde, Werte wie
 * ANF_QUELLEN_KUNDE). Mit gemerktem Kunden wird zur Nummer auch der persönliche Status-Schlüssel gemerkt (nur im Browser).
 */
(function () {
  'use strict';
  if (window.MasarFertig) return;
  var still = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var css = ''
    + '.mf{position:fixed;inset:0;z-index:100000;display:flex;align-items:center;justify-content:center;padding:20px;background:rgba(10,24,44,.62);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);opacity:0;transition:opacity .3s}'
    + '.mf.on{opacity:1}'
    + '.mf-k{position:relative;width:min(380px,100%);background:#fff;border-radius:22px;padding:34px 26px 26px;text-align:center;box-shadow:0 30px 80px rgba(0,0,0,.35);transform:translateY(14px) scale(.96);transition:transform .45s cubic-bezier(.2,.9,.3,1.2);overflow:hidden;font-family:Barlow,system-ui,sans-serif}'
    + '.mf.on .mf-k{transform:none}'
    + '.mf-k:before{content:"";position:absolute;left:0;right:0;top:0;height:5px;background:linear-gradient(90deg,#58d0bd,#132e50)}'
    + '.mf-ring{position:relative;width:148px;height:148px;margin:0 auto 18px}'
    + '.mf-ring svg{width:100%;height:100%;transform:rotate(-90deg)}'
    + '.mf-bg{fill:none;stroke:#e8f1f0;stroke-width:9}'
    + '.mf-pr{fill:none;stroke:url(#mfg);stroke-width:9;stroke-linecap:round;transition:stroke-dashoffset .12s linear}'
    + '.mf-orb{transform-origin:74px 74px}.mf-orb circle{fill:#58d0bd;filter:drop-shadow(0 0 6px rgba(88,208,189,.9))}'
    + '.mf-num{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font:900 40px/1 "Barlow Condensed",Barlow,sans-serif;color:#132e50;letter-spacing:.5px;transition:opacity .25s,transform .25s}'
    + '.mf-num small{font-size:20px;margin-left:2px;color:#177567}'
    + '.mf-ok{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;opacity:0;transform:scale(.6);transition:opacity .3s,transform .45s cubic-bezier(.2,.9,.3,1.5)}'
    + '.mf-ok span{width:96px;height:96px;border-radius:50%;background:linear-gradient(135deg,#58d0bd,#2bb39f);display:flex;align-items:center;justify-content:center;box-shadow:0 12px 30px rgba(43,179,159,.45)}'
    + '.mf-ok svg{width:52px;height:52px;transform:none}.mf-ok path{fill:none;stroke:#fff;stroke-width:3.2;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:30;stroke-dashoffset:30;transition:stroke-dashoffset .5s .15s ease}'
    + '.mf.fertig .mf-num{opacity:0;transform:scale(.7)}.mf.fertig .mf-ok{opacity:1;transform:none}.mf.fertig .mf-ok path{stroke-dashoffset:0}.mf.fertig .mf-orb{opacity:0}'
    + '.mf-t{font:900 26px/1.1 "Barlow Condensed",Barlow,sans-serif;text-transform:uppercase;color:#132e50;margin:0 0 6px}'
    + '.mf-s{font-size:15px;color:#5a7070;margin:0;min-height:22px;transition:opacity .2s}'
    + '.mf-nr{display:none;margin:14px auto 0;background:#e8f8f5;border:1px solid #58d0bd;color:#132e50;border-radius:999px;padding:6px 14px;font-weight:700;font-size:14px;width:max-content;max-width:100%}'
    + '.mf.fertig .mf-nr.has{display:block;animation:mfin .4s .2s both}'
    + '.mf-b{display:none;margin:18px auto 0;background:#132e50;color:#fff;border:0;border-radius:10px;padding:12px 26px;font:700 15px Barlow,sans-serif;cursor:pointer}'
    + '.mf.fertig .mf-b{display:inline-block;animation:mfin .4s .35s both}'
    + '.mf-err .mf-pr{stroke:#e57373}.mf-err .mf-t{color:#b3261e}.mf.mf-err .mf-b{display:inline-block}'
    + '.mf canvas{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}'
    + '.mf-form{text-align:left;max-height:calc(100vh - 40px);overflow-y:auto}.mf-form .mf-t{padding-right:34px}.mf-form .mf-s{min-height:0;line-height:1.5}'
    + '.mf-form label{display:block;font:700 14px Barlow,sans-serif;color:#132e50;margin:12px 0 0}.mf-form label small{font-weight:400;color:#5a7070}'
    + '.mf-form select{display:block;width:100%;box-sizing:border-box;font:16px Barlow,sans-serif;border:1px solid #c9d6d6;border-radius:8px;padding:10px 12px;margin-top:4px;color:#132e50;background:#fff;min-height:44px}'
    + '.mf-form input{display:block;width:100%;box-sizing:border-box;font:16px Barlow,sans-serif;border:1px solid #c9d6d6;border-radius:8px;padding:11px 12px;margin-top:4px;color:#132e50;background:#fff}'
    + '.mf-form input:focus{outline:2px solid #132e50;outline-offset:1px;box-shadow:0 0 0 4px rgba(88,208,189,.5)}.mf-form input[aria-invalid="true"]{border-color:#b3261e;box-shadow:0 0 0 1px #b3261e}'
    + '.mf-fe{color:#b3261e;font-size:13.5px;line-height:1.4;margin:8px 0 0}.mf-fe:empty{display:none}'
    + '.mf-go{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;margin:14px 0 0;background:#25d366;color:#08331a;border:0;border-radius:10px;padding:13px 18px;font:700 15px Barlow,sans-serif;cursor:pointer}'
    + '.mf-x{display:block;margin:10px auto 0;background:none;border:0;color:#177567;text-decoration:underline;font:600 13.5px Barlow,sans-serif;cursor:pointer;padding:8px}'
    + '.mf-dsk{font-size:12.5px;color:#5a7070;line-height:1.5;margin:8px 0 0}.mf-dsk a{color:#177567}'
    + '.mf-zu{position:absolute;top:10px;right:10px;width:40px;height:40px;background:none;border:0;border-radius:8px;font:400 28px/1 Barlow,sans-serif;color:#5a7070;cursor:pointer}.mf-zu:hover{background:#f0f4f4}'
    + '@keyframes mfin{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}'
    + '.mf-k:focus{outline:none}'
    + '@media (prefers-reduced-motion:reduce){.mf,.mf-k,.mf-num,.mf-ok,.mf-ok path,.mf-nr,.mf-b{transition:none!important;animation:none!important}}';
  var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);

  var SCHRITTE = ['Angaben werden geprüft …', 'Anfrage wird übertragen …', 'Wird sicher gespeichert …', 'Fast geschafft …'];
  var U = 2 * Math.PI * 64;
  var NR = 0;   // fortlaufende Nummer für eindeutige IDs

  // Barrierefreiheit (WCAG 2.2): Tab bleibt im Dialog, Escape-Verhalten wie bisher,
  // beim Schließen geht der Fokus an das Element zurück, das ihn vorher hatte.
  var FOKUSIERBAR = 'a[href],button:not([disabled]),input:not([disabled]):not([type=hidden]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])';
  function falle(el) {
    el.addEventListener('keydown', function (e) {
      if (e.key !== 'Tab') return;
      var f = Array.prototype.filter.call(el.querySelectorAll(FOKUSIERBAR), function (x) { return x.offsetWidth || x.offsetHeight || x.getClientRects().length; });
      e.preventDefault();   // auch für die allgemeine Fokusfalle in app.js: hier ist alles erledigt
      if (!f.length) return;
      var i = f.indexOf(document.activeElement);
      var n = e.shiftKey ? (i <= 0 ? f.length - 1 : i - 1) : (i < 0 || i === f.length - 1 ? 0 : i + 1);
      f[n].focus();
    });
  }
  function zurueck(el, zuvor) {
    // Nur zurückgeben, wenn der Fokus noch im Dialog oder nirgends ist (ein Abschluss-Schritt darf ihn selbst setzen)
    var a = document.activeElement;
    if (a && a !== document.body && !el.contains(a)) return;
    if (zuvor && zuvor.isConnected && zuvor.focus) { try { zuvor.focus({ preventScroll: true }); } catch (e) {} }
  }

  function start(o) {
    o = o || {};
    var id = 'mf-' + (++NR);
    var zuvor = o.zurueck || document.activeElement;
    var el = document.createElement('div'); el.className = 'mf'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true'); el.setAttribute('aria-labelledby', id + '-t'); el.setAttribute('aria-describedby', id + '-s');
    // Ring und Prozentzahl sind nur Grafik (aria-hidden) – die Zahl würde sonst bei jedem Bild neu vorgelesen.
    // Vorgelesen werden Titel, Schritt und Anfragenummer (role="status").
    el.innerHTML = '<div class="mf-k" tabindex="-1"><canvas aria-hidden="true"></canvas><div class="mf-ring" aria-hidden="true">'
      + '<svg viewBox="0 0 148 148" aria-hidden="true"><defs><linearGradient id="mfg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#58d0bd"/><stop offset="1" stop-color="#132e50"/></linearGradient></defs>'
      + '<circle class="mf-bg" cx="74" cy="74" r="64"/><circle class="mf-pr" cx="74" cy="74" r="64" stroke-dasharray="' + U + '" stroke-dashoffset="' + U + '"/>'
      + '<g class="mf-orb"><circle cx="138" cy="74" r="6"/></g></svg>'
      + '<div class="mf-num"><b>0</b><small>%</small></div>'
      + '<div class="mf-ok"><span><svg viewBox="0 0 24 24"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg></span></div></div>'
      + '<div class="mf-live" role="status"><p class="mf-t" id="' + id + '-t"></p><p class="mf-s" id="' + id + '-s"></p><div class="mf-nr"></div></div><button type="button" class="mf-b">Schließen</button></div>';
    el.querySelector('.mf-t').textContent = o.titel || 'Wird gesendet';
    document.body.appendChild(el);
    falle(el);
    requestAnimationFrame(function () { el.classList.add('on'); });
    var karte = el.querySelector('.mf-k');
    try { karte.focus({ preventScroll: true }); } catch (e) {}
    var pr = el.querySelector('.mf-pr'), orb = el.querySelector('.mf-orb'), num = el.querySelector('.mf-num b'), sub = el.querySelector('.mf-s');
    var wert = 0, ziel = 90, fertig = false, cb = null, t0 = performance.now();
    sub.textContent = SCHRITTE[0];

    function zeichne(v) {
      pr.style.strokeDashoffset = U * (1 - v / 100);
      orb.style.transform = 'rotate(' + (v * 3.6) + 'deg)';
      num.textContent = Math.round(v);
      // Text nur bei echtem Wechsel setzen (sonst meldet die Statuszeile bei jedem Bild „neu“)
      var t = fertig ? sub.textContent : SCHRITTE[Math.min(SCHRITTE.length - 1, Math.floor(v / 26))];
      if (sub.textContent !== t) sub.textContent = t;
    }
    function tick(now) {
      if (!el.isConnected) return;
      // bis 90 % gleichmäßig verlangsamt, dann warten auf echte Antwort; danach schnell auf 100
      var speed = fertig ? 2.6 : Math.max(0.06, (ziel - wert) * 0.018);
      if (still) wert = fertig ? 100 : Math.min(ziel, wert + 1.5); else wert = Math.min(fertig ? 100 : ziel, wert + speed);
      zeichne(wert);
      if (fertig && wert >= 100) { abschluss(); return; }
      requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);

    function abschluss() {
      el.classList.add('fertig');
      el.querySelector('.mf-t').textContent = cb.titel || 'Danke!';
      sub.textContent = cb.text || 'Ihre Anfrage ist bei uns angekommen.';
      if (cb.nr) { var n = el.querySelector('.mf-nr'); n.textContent = 'Nr. ' + cb.nr; n.classList.add('has'); }
      var b = el.querySelector('.mf-b'); b.textContent = cb.knopf || 'Schließen';
      b.onclick = schliessen; b.focus({ preventScroll: true });
      if (!still) konfetti(el.querySelector('canvas'));
      if (cb.auto) setTimeout(schliessen, cb.auto);
    }
    function schliessen() {
      if (!el.isConnected || el.inert) return;
      // sofort aus dem Tab-Weg und aus der allgemeinen Fokusfalle (Ausblenden dauert noch 300 ms)
      el.inert = true; el.removeAttribute('aria-modal'); el.setAttribute('aria-hidden', 'true');
      el.classList.remove('on'); setTimeout(function () { el.remove(); }, 300);
      if (cb && cb.weiter) { var w = cb.weiter; cb.weiter = null; w(); }
      zurueck(el, zuvor);
    }
    el.addEventListener('keydown', function (e) { if (e.key === 'Escape' && (fertig || el.classList.contains('mf-err'))) schliessen(); });
    return {
      done: function (d) {
        cb = d || {};
        var rest = Math.max(0, (o.mindestens || 1400) - (performance.now() - t0));   // kurze Mindestdauer, damit die Animation lesbar bleibt
        setTimeout(function () { fertig = true; }, rest);
      },
      fail: function (msg) {
        el.classList.add('mf-err'); el.querySelector('.mf-t').textContent = 'Nicht gesendet';
        sub.textContent = msg || 'Bitte erneut versuchen oder anrufen: 0178 514 3918.';
        ziel = wert; var b = el.querySelector('.mf-b'); b.onclick = function () { cb = null; schliessen(); };
        try { b.focus({ preventScroll: true }); } catch (e) {}
      },
      close: function () { cb = cb || {}; schliessen(); }
    };
  }

  function konfetti(cv) {
    var k = cv.parentNode, w = cv.width = k.offsetWidth * 2, h = cv.height = k.offsetHeight * 2, c = cv.getContext('2d');
    var farben = ['#58d0bd', '#132e50', '#2bb39f', '#e9b44c', '#7fd8c9'], teile = [];
    for (var i = 0; i < 90; i++) teile.push({ x: w / 2, y: h * .3, vx: (Math.random() - .5) * 26, vy: -Math.random() * 22 - 6, r: Math.random() * 6 + 4, f: farben[i % farben.length], a: Math.random() * 6, va: (Math.random() - .5) * .4, form: i % 3 });
    var t = 0;
    (function lauf() {
      c.clearRect(0, 0, w, h); t++;
      teile.forEach(function (p) {
        p.vy += .7; p.vx *= .985; p.x += p.vx; p.y += p.vy; p.a += p.va;
        c.save(); c.translate(p.x, p.y); c.rotate(p.a); c.globalAlpha = Math.max(0, 1 - t / 110); c.fillStyle = p.f;
        if (p.form === 0) c.fillRect(-p.r, -p.r / 2, p.r * 2, p.r); else if (p.form === 1) { c.beginPath(); c.arc(0, 0, p.r * .7, 0, 7); c.fill(); }
        else { c.beginPath(); c.moveTo(0, -p.r); c.lineTo(p.r, p.r); c.lineTo(-p.r, p.r); c.fill(); }
        c.restore();
      });
      if (t < 110) requestAnimationFrame(lauf); else c.clearRect(0, 0, w, h);
    })();
  }

  // ─── WhatsApp mit Anfragenummer (für Werkzeuge ohne Anfrage-Assistent) ───
  var WA_NR = '491785143918', T_LADEN = String(Date.now());   // Ladezeit für die Mindestzeit in anfrage-log.php
  var MAIL = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
  var QUELLEN = [['google', 'Google'], ['chatgpt', 'ChatGPT'], ['ki_andere', 'Gemini / Perplexity / andere KI'], ['social', 'Instagram / Facebook'],
    ['empfehlung', 'Persönliche Empfehlung'], ['bestandskunde', 'Bestandskunde'], ['sonstiges', 'Sonstiges'], ['keine_angabe', 'Keine Angabe']];
  function waUrl(text) { return 'https://wa.me/' + WA_NR + '?text=' + encodeURIComponent(text); }
  // Neuer Tab ohne „noopener“-Parameter (der lässt window.open immer null liefern); opener danach trennen
  function waOeffnen(url) { var w = null; try { w = window.open(url, '_blank'); } catch (e) {} if (w) { try { w.opener = null; } catch (e) {} } else location.href = url; }
  function whatsapp(o) {
    o = o || {};
    var text = String(o.text || 'Hallo Masar Werbeagentur,');
    if (!window.fetch) { waOeffnen(waUrl(text)); return; }
    var kunde = null; try { kunde = JSON.parse(localStorage.getItem('masar-kunde') || 'null'); } catch (e) {}
    var zuvor = document.activeElement;
    var el = document.createElement('div'); el.className = 'mf'; el.setAttribute('role', 'dialog'); el.setAttribute('aria-modal', 'true'); el.setAttribute('aria-labelledby', 'mfw-t'); el.setAttribute('aria-describedby', 'mfw-s');
    el.innerHTML = '<form class="mf-k mf-form" novalidate><button type="button" class="mf-zu" aria-label="Schließen">×</button>'
      + '<p class="mf-t" id="mfw-t">Anfrage per WhatsApp</p>'
      + '<p class="mf-s" id="mfw-s">Damit Ihre Anfrage eine Anfragenummer bekommt und bei uns nicht verloren geht: kurz Ihr Name und Ihre Telefonnummer.</p>'
      + '<label for="mfw-name">Name</label><input id="mfw-name" name="name" autocomplete="name" maxlength="80" aria-required="true">'
      + '<label for="mfw-k">Telefon / WhatsApp <small>(oder E-Mail)</small></label><input id="mfw-k" name="kontakt" type="text" autocomplete="tel" maxlength="100" spellcheck="false" autocapitalize="off" aria-required="true">'
      + '<label for="mfw-q">Wie sind Sie auf uns aufmerksam geworden? <small>(freiwillig)</small></label><select id="mfw-q" name="quelle_kunde"><option value="">Bitte wählen (optional)</option>'
      + QUELLEN.map(function (q) { return '<option value="' + q[0] + '">' + q[1] + '</option>'; }).join('') + '</select>'
      + '<p class="mf-fe" id="mfw-fe" role="alert"></p>'
      + '<button type="submit" class="mf-go">Anfrage per WhatsApp senden</button>'
      + '<button type="button" class="mf-x">Ohne Anfragenummer direkt zu WhatsApp</button>'
      + '<p class="mf-dsk">Kostenlos und unverbindlich. Wir verarbeiten Ihre Angaben nur zur Bearbeitung Ihrer Anfrage (Art. 6 Abs. 1 lit. b DSGVO) – mehr in der <a href="/datenschutz.html" target="_blank" rel="noopener">Datenschutzerklärung</a>.</p></form>';
    document.body.appendChild(el);
    falle(el);
    requestAnimationFrame(function () { el.classList.add('on'); });
    var f = el.querySelector('form'), inName = el.querySelector('#mfw-name'), inK = el.querySelector('#mfw-k'), fe = el.querySelector('#mfw-fe');
    if (kunde) { inName.value = kunde.name || ''; inK.value = kunde.tel || kunde.mail || ''; }
    setTimeout(function () { (inName.value ? (inK.value ? el.querySelector('.mf-go') : inK) : inName).focus({ preventScroll: true }); }, 60);
    function zu(danach) {
      if (!el.isConnected || el.inert) return;
      el.inert = true; el.removeAttribute('aria-modal'); el.setAttribute('aria-hidden', 'true');
      el.classList.remove('on'); setTimeout(function () { el.remove(); }, 300);
      document.removeEventListener('keydown', taste, true);
      if (danach) danach(); else if (zuvor && zuvor.focus) try { zuvor.focus({ preventScroll: true }); } catch (e) {}
    }
    function taste(e) { if (e.key === 'Escape') { e.preventDefault(); zu(); } }
    document.addEventListener('keydown', taste, true);
    el.addEventListener('click', function (e) { if (e.target === el) zu(); });
    el.querySelector('.mf-zu').addEventListener('click', function () { zu(); });
    el.querySelector('.mf-x').addEventListener('click', function () { zu(function () { waOeffnen(waUrl(text)); }); });
    [inName, inK].forEach(function (i) { i.addEventListener('input', function () { if (i.getAttribute('aria-invalid')) { i.removeAttribute('aria-invalid'); fe.textContent = ''; } }); });
    function fehler(i, t) { fe.textContent = t; i.setAttribute('aria-invalid', 'true'); i.setAttribute('aria-describedby', 'mfw-fe'); i.focus(); }
    var gesendet = false;
    f.addEventListener('submit', function (e) {
      e.preventDefault();
      if (gesendet) return;
      var name = inName.value.trim(), k = inK.value.trim(), istMail = k.indexOf('@') > -1;
      if (name.length < 2) return fehler(inName, 'Bitte Ihren Namen eintragen.');
      if (istMail ? !MAIL.test(k) : k.replace(/\D/g, '').length < 6) return fehler(inK, 'Bitte Ihre Telefonnummer oder E-Mail-Adresse eintragen – darüber melden wir uns, falls die WhatsApp-Nachricht nicht ankommt.');
      gesendet = true;
      zu(function () {});
      var fx = start({ titel: 'Anfrage wird gesendet', zurueck: zuvor });   // danach Fokus zurück auf den Auslöser (z. B. WhatsApp-Knopf)
      var payload = { _t: T_LADEN, _honey: '', seite: location.pathname, name: name, firma: '', email: istMail ? k : '', telefon: istMail ? '' : k,
        ort: String(o.ort || ''), leistung: String(o.leistung || ''), details: String(o.details || ''), wer: '', wann: '',
        einstieg: String(o.einstieg || ''), quelle_kunde: el.querySelector('#mfw-q').value, zusammenfassung: text };
      var fertig = false;
      function weiter(nr, tk) {
        if (fertig) return; fertig = true;
        if (nr && kunde) {   // nur wenn der Kunde „auf diesem Gerät merken“ früher selbst gewählt hat
          try {
            var d = new Date(), heute = ('0' + d.getDate()).slice(-2) + '.' + ('0' + (d.getMonth() + 1)).slice(-2) + '.' + d.getFullYear();
            var e = { nr: nr, leistung: String(o.leistung || 'Anfrage'), datum: heute }; if (tk && /^[a-f0-9]{40}$/.test(tk)) e.t = tk;
            kunde.anfragen = [e].concat((kunde.anfragen || []).filter(function (a) { return a.nr !== nr; })).slice(0, 10);
            localStorage.setItem('masar-kunde', JSON.stringify(kunde));
          } catch (e2) {}
        }
        var url = waUrl(nr ? text + '\n\nAnfragenummer: ' + nr : text);
        fx.done({ nr: nr, titel: 'Danke!', text: nr ? 'Ihre Anfrage ist gespeichert. Jetzt nur noch in WhatsApp auf „Senden“ tippen.' : 'Jetzt nur noch in WhatsApp auf „Senden“ tippen – dann ist Ihre Anfrage bei uns.',
          knopf: 'WhatsApp öffnen', weiter: function () { waOeffnen(url); } });
      }
      setTimeout(function () { weiter(''); }, 4000);
      fetch('/anfrage-log.php', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload), credentials: 'same-origin' })
        .then(function (r) { return r.ok ? r.json() : { nr: '' }; }).then(function (j) { weiter(j && j.nr ? j.nr : '', j && j.t ? String(j.t) : ''); }, function () { weiter(''); });
    });
  }

  window.MasarFertig = { start: start, whatsapp: whatsapp };

  // Klassische Formulare (/kontakt.php): Animation beim Absenden, Weiterleitung auf danke.html übernimmt den Abschluss
  document.addEventListener('submit', function (e) {
    var f = e.target;
    if (!f || !/\/kontakt\.php$/.test(f.getAttribute('action') || '') || e.defaultPrevented) return;
    setTimeout(function () { if (!e.defaultPrevented) start({ titel: 'Anfrage wird gesendet' }); }, 0);
  });
})();
