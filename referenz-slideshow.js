/* Referenzen: Bildwechsel im Seitenkopf. Ohne Bibliothek, ohne externe Dienste.
   - alle 5 s ein Bild, weicher Übergang (CSS), Endlosschleife
   - Vor/Zurück, Pause/Start, Punkte, Pfeiltasten + Leertaste (bei Fokus auf dem Bild)
   - pausiert bei Hover/Fokus, außerhalb des Bildschirms und im Hintergrund-Tab
   - prefers-reduced-motion: kein automatischer Wechsel, Pause-Knopf entfällt, nur manuell
   - weitere Bilder (data-src) werden erst nachgeladen, wenn sie gleich dran sind */
(function () {
  'use strict';
  function start(wurzel) {
  var folien = Array.prototype.slice.call(wurzel.querySelectorAll('.rs-folie'));
  var punkte = Array.prototype.slice.call(wurzel.querySelectorAll('.rs-punkt'));
  var fenster = wurzel.querySelector('.rs-fenster');
  var knopfPP = wurzel.querySelector('.rs-pp');
  var n = folien.length;
  if (n < 2) { var l = wurzel.querySelector('.rs-leiste'); if (l) l.style.display = 'none'; return; }

  var ruhig = !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches);
  var intervall = parseInt(wurzel.getAttribute('data-intervall'), 10) || 5000;
  var i = 0, timer = null;
  var vomNutzerAn = !ruhig;      // Wunsch des Nutzers (Pause-Knopf)
  var sichtbar = true, hover = false, fokus = false, aktiv = !document.hidden;

  var bar = wurzel.querySelector('.rs-bar i'), zaehler = wurzel.querySelector('.rs-zaehler');
  if (ruhig) wurzel.classList.add('rs-ruhig');

  function laden(k) {
    var fo = folien[((k % n) + n) % n];
    if (fo.getAttribute('data-bg') && !fo.style.getPropertyValue('--rs-bg')) fo.style.setProperty('--rs-bg', 'url(' + fo.getAttribute('data-bg') + ')');
    var img = fo.querySelector('img[data-src]');
    if (!img) return;
    if (img.getAttribute('data-srcset')) img.srcset = img.getAttribute('data-srcset');
    img.src = img.getAttribute('data-src');
    img.removeAttribute('data-src'); img.removeAttribute('data-srcset');
  }

  function zeige(k, vomNutzer) {
    k = ((k % n) + n) % n;
    if (k === i) return;
    laden(k); laden(k + 1);
    folien[i].classList.remove('rs-an'); folien[i].setAttribute('aria-hidden', 'true');
    punkte[i].removeAttribute('aria-current');
    i = k;
    folien[i].classList.add('rs-an'); folien[i].removeAttribute('aria-hidden');
    punkte[i].setAttribute('aria-current', 'true');
    if (zaehler) zaehler.textContent = (i + 1) + ' / ' + n;
    // Bei Handbedienung/Pause dürfen Hilfstechniken den Wechsel ansagen, im Automatikbetrieb nicht
    fenster.setAttribute('aria-live', (vomNutzer || !laeuft()) ? 'polite' : 'off');
  }

  function laeuft() { return vomNutzerAn && sichtbar && !hover && !fokus && aktiv && !ruhig; }
  function balken(aktiv) {
    if (!bar) return;
    bar.style.animation = 'none'; bar.style.width = '0';
    if (aktiv) { void bar.offsetWidth; bar.style.animation = 'rsBar ' + intervall + 'ms linear forwards'; }
  }
  function takt() {
    if (timer) { clearTimeout(timer); timer = null; }
    var an = laeuft();
    balken(an);
    if (an) timer = setTimeout(function () { zeige(i + 1, false); takt(); }, intervall);
  }
  function knopfZustand() {
    if (!knopfPP) return;
    var an = vomNutzerAn;
    wurzel.classList.toggle('rs-pause', !an);
    knopfPP.setAttribute('aria-label', an ? knopfPP.getAttribute('data-an') : knopfPP.getAttribute('data-aus'));
    knopfPP.setAttribute('aria-pressed', an ? 'false' : 'true');
  }

  wurzel.querySelector('.rs-zurueck').addEventListener('click', function () { zeige(i - 1, true); takt(); });
  wurzel.querySelector('.rs-weiter').addEventListener('click', function () { zeige(i + 1, true); takt(); });
  if (knopfPP) knopfPP.addEventListener('click', function () { vomNutzerAn = !vomNutzerAn; knopfZustand(); takt(); });
  punkte.forEach(function (p, k) { p.addEventListener('click', function () { zeige(k, true); takt(); }); });

  fenster.addEventListener('keydown', function (e) {
    if (e.key === 'ArrowLeft') { e.preventDefault(); zeige(i - 1, true); takt(); }
    else if (e.key === 'ArrowRight') { e.preventDefault(); zeige(i + 1, true); takt(); }
    else if ((e.key === ' ' || e.key === 'Spacebar') && !ruhig) { e.preventDefault(); vomNutzerAn = !vomNutzerAn; knopfZustand(); takt(); }
  });

  // Wischen auf Touch-Geräten
  var tx = null;
  fenster.addEventListener('touchstart', function (e) { tx = e.touches[0].clientX; }, { passive: true });
  fenster.addEventListener('touchend', function (e) {
    if (tx === null) return;
    var dx = e.changedTouches[0].clientX - tx; tx = null;
    if (Math.abs(dx) > 40) { zeige(i + (dx < 0 ? 1 : -1), true); takt(); }
  }, { passive: true });

  // Anhalten, solange die Maus darüber ist oder die Bedienelemente den Fokus haben
  // nur echte Maus: auf Touch-Geräten löst ein Tippen „mouseenter“ aus, ein „mouseleave“ kommt nie – der Wechsel blieb dann stehen
  wurzel.addEventListener('pointerenter', function (e) { if (e.pointerType === 'mouse') { hover = true; takt(); } });
  wurzel.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') { hover = false; takt(); } });
  wurzel.addEventListener('focusin', function (e) { fokus = !!(e.target.matches && e.target.matches(':focus-visible') && !(window.matchMedia && matchMedia('(pointer: coarse)').matches)); takt(); });
  wurzel.addEventListener('focusout', function () { fokus = false; takt(); });

  document.addEventListener('visibilitychange', function () { aktiv = !document.hidden; takt(); });
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (es) { sichtbar = es[0].isIntersecting; takt(); }, { threshold: 0.25 }).observe(wurzel);
  }

  knopfZustand();
  // zweites Bild vorbereiten, sobald der Browser Luft hat (erstes Bild lädt mit höchster Priorität)
  var spaeter = window.requestIdleCallback || function (f) { setTimeout(f, 1200); };
  var vorladen = function () { laden(1); };
  if (document.readyState === 'complete') spaeter(vorladen); else window.addEventListener('load', function () { spaeter(vorladen); });
  takt();
  }
  Array.prototype.forEach.call(document.querySelectorAll('[data-rs]'), start);
})();
