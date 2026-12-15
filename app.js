/**
 * ═══════════════════════════════════════════════════════════
 * MASAR WERBEAGENTUR — app.js
 * Vanilla JS: Navigation • FAQ • Before/After Slider
 *             Scroll-Effekte • Zeitstempel für kontakt.php
 * ═══════════════════════════════════════════════════════════
 */

'use strict';

// 1./2. Mehrschritt-Formular und Preisrechner (MasarForm/MasarPrice) am 14.12.2026 entfernt:
//      Keine Seite enthielt das Formular #masarForm mehr; sein Versand über /mail.php war ein
//      offenes Mail-Relay. Anfragen laufen über assistent.js und kontakt.php.


// ═══════════════════════════════════════════════════════════
// 3. BEFORE/AFTER SLIDER (No dependencies, keyboard accessible)
// ═══════════════════════════════════════════════════════════
const BeforeAfterSlider = {
  init() {
    document.querySelectorAll('.ba-slider').forEach(slider => this.setup(slider));
  },

  setup(slider) {
    const handle   = slider.querySelector('.ba-handle');
    const overlay  = slider.querySelector('.ba-after');
    if (!handle || !overlay) return;

    let dragging = false;
    let startX = 0;
    let startPct = 50;

    const getPercent = (clientX) => {
      const rect = slider.getBoundingClientRect();
      const pct = ((clientX - rect.left) / rect.width) * 100;
      return Math.max(2, Math.min(98, pct));
    };

    const move = (pct) => {
      overlay.style.width = pct + '%';
      handle.style.left   = pct + '%';
      handle.setAttribute('aria-valuenow', Math.round(pct));
    };

    // Initialize at 50%
    move(50);

    // Pointer Events (mouse + touch + pen)
    handle.addEventListener('pointerdown', e => {
      dragging = true;
      handle.setPointerCapture(e.pointerId);
      e.preventDefault();
    });

    slider.addEventListener('pointermove', e => {
      if (!dragging) return;
      move(getPercent(e.clientX));
    });

    slider.addEventListener('pointerup',     () => { dragging = false; });
    slider.addEventListener('pointercancel', () => { dragging = false; });

    // Click on slider track
    slider.addEventListener('click', e => {
      if (e.target === handle) return;
      move(getPercent(e.clientX));
    });

    // Keyboard accessibility (← →)
    handle.setAttribute('tabindex', '0');
    handle.setAttribute('role', 'slider');
    handle.setAttribute('aria-label', 'Vorher/Nachher Vergleich');
    handle.setAttribute('aria-valuemin', '0');
    handle.setAttribute('aria-valuemax', '100');
    handle.setAttribute('aria-valuenow', '50');

    handle.addEventListener('keydown', e => {
      const curr = parseFloat(overlay.style.width) || 50;
      if (e.key === 'ArrowLeft')  { move(Math.max(2, curr - 2));  e.preventDefault(); }
      if (e.key === 'ArrowRight') { move(Math.min(98, curr + 2)); e.preventDefault(); }
      if (e.key === 'Home')       { move(2);  e.preventDefault(); }
      if (e.key === 'End')        { move(98); e.preventDefault(); }
    });
  }
};


// ═══════════════════════════════════════════════════════════
// 4. STICKY CTA
// ═══════════════════════════════════════════════════════════
const StickyCta = {
  init() {
    const el = document.getElementById('stickyCta');
    if (!el) return;
    // Höhe der sichtbaren Leiste für css/a11y-2027.css (Fokus nie hinter der Leiste, WCAG 2.4.11)
    const hoehe = () => {
      const r = document.documentElement;
      if (el.classList.contains('visible') && el.offsetHeight && el.style.display !== 'none') r.style.setProperty('--scta-h', el.offsetHeight + 'px');
      else r.style.removeProperty('--scta-h');
    };
    window.addEventListener('scroll', () => {
      el.classList.toggle('visible', window.scrollY > 500);
      // nur bei Zustandswechsel neu messen (auch wenn ein Seitenskript die Klasse setzt)
      if (el.classList.contains('visible') !== !!document.documentElement.style.getPropertyValue('--scta-h')) hoehe();
    }, { passive: true });
    window.addEventListener('resize', hoehe, { passive: true });
    // Hide banner when CTA button clicked
    document.getElementById('stickyCtaBtn')?.addEventListener('click', () => {
      el.style.display = 'none'; hoehe();
    });
  }
};


// ═══════════════════════════════════════════════════════════
// 6. SMOOTH SCROLL & NAV
// ═══════════════════════════════════════════════════════════
const Nav = {
  init() {
    // Hamburger
    const ham = document.getElementById('hamburger');
    const mob = document.getElementById('mobNav');
    // Offenes Vollbild-Menü: alles dahinter „inert“ (WCAG 2.4.3/2.4.11) – sonst läuft der Tab-Fokus
    // nach dem letzten Menüpunkt auf verdeckte Seiteninhalte. Kopfzeile (Logo, Menüknopf), Cookie-Hinweis
    // und offene Dialoge bleiben bedienbar. Schon vorher „inert“ gesetzte Elemente bleiben unberührt.
    let gesperrt = [];
    const hintergrund = () => Array.prototype.filter.call(document.body.children, el =>
      el !== mob && !el.contains(mob) && !(ham && el.contains(ham)) && !el.inert &&
      el.id !== 'masar-cookie-root' && !el.matches('script,style,template,.mf,[aria-modal="true"]'));
    const setMenu = (open) => {
      if (!ham || !mob) return;
      mob.classList.toggle('open', open);
      ham.setAttribute('aria-expanded', String(open));
      ham.setAttribute('aria-label', open ? 'Menü schließen' : 'Menü öffnen');
      if (open && !gesperrt.length) { gesperrt = hintergrund(); gesperrt.forEach(el => { el.inert = true; }); }
      else if (!open && gesperrt.length) { gesperrt.forEach(el => { el.inert = false; }); gesperrt = []; }
    };
    ham?.addEventListener('click', () => setMenu(!mob?.classList.contains('open')));
    // Escape schließt das Mobilmenü und gibt den Fokus an den Menüknopf zurück
    document.addEventListener('keydown', e => {
      if (e.key === 'Escape' && mob?.classList.contains('open')) { setMenu(false); ham.focus(); }
    });

    // Beim Tippen in ein Formularfeld (Handy-Tastatur offen) die fixen Leisten ausblenden
    const feld = el => el && el.matches && el.matches('input:not([type=checkbox]):not([type=radio]):not([type=file]):not([type=submit]):not([type=button]),textarea,select');
    document.addEventListener('focusin', e => { if (feld(e.target)) document.body.classList.add('tippt'); });
    document.addEventListener('focusout', e => { if (feld(e.target)) setTimeout(() => { if (!feld(document.activeElement)) document.body.classList.remove('tippt'); }, 120); });

    // Smooth scroll
    document.querySelectorAll('a[href^="#"]').forEach(a => {
      a.addEventListener('click', e => {
        const href = a.getAttribute('href');
        if (href.length < 2 || e.defaultPrevented) return;
        let target = null;
        try { target = document.getElementById(decodeURIComponent(href.slice(1))) || document.querySelector(href); } catch (err) { return; }
        if (!target) return;
        e.preventDefault();
        // Menü zuerst schließen: solange es offen ist, ist der Hintergrund „inert“ und nimmt keinen Fokus an
        setMenu(false);
        const offset = target.getBoundingClientRect().top + window.scrollY - 90;
        const ruhig = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
        window.scrollTo({ top: offset, behavior: ruhig ? 'auto' : 'smooth' });
        // Tastatur/Screenreader: Fokus mit ans Ziel nehmen, sonst geht es beim nächsten Tab oben weiter
        if (!target.matches('a,button,input,select,textarea,[tabindex]')) target.setAttribute('tabindex', '-1');
        target.focus({ preventScroll: true });
        if (history.replaceState) history.replaceState(null, '', a.getAttribute('href'));
      });
    });
  }
};


// ═══════════════════════════════════════════════════════════
// 7. SCROLL REVEAL ANIMATIONS
// ═══════════════════════════════════════════════════════════
const Reveal = {
  init() {
    if (!('IntersectionObserver' in window)) return;
    const obs = new IntersectionObserver(entries => {
      entries.forEach((e, i) => {
        if (e.isIntersecting) {
          setTimeout(() => e.target.classList.add('in'), Math.min(i, 3) * 35);
          obs.unobserve(e.target);
        }
      });
    }, {threshold:0,rootMargin:"260px 0px 260px 0px"});

    document.querySelectorAll('.reveal, .reveal-l, .reveal-r').forEach(el => obs.observe(el));
  }
};


// ═══════════════════════════════════════════════════════════
// 8. FAQ ACCORDION
// ═══════════════════════════════════════════════════════════
const FAQ = {
  init() {
    document.querySelectorAll('.faq-q').forEach(btn => {
      if (!btn.hasAttribute('aria-expanded')) btn.setAttribute('aria-expanded', 'false');
      btn.querySelector('.faq-ic')?.setAttribute('aria-hidden', 'true');
      btn.addEventListener('click', () => {
        const answer = btn.nextElementSibling;
        const icon   = btn.querySelector('.faq-ic');
        const isOpen = answer?.classList.toggle('open');
        btn.setAttribute('aria-expanded', String(!!isOpen));
        if (icon) {
          icon.classList.toggle('open', isOpen);
          icon.textContent = isOpen ? '−' : '+';
        }
      });
    });
  }
};



// ═══════════════════════════════════════════════════════════
// 9. BARRIEREFREIHEIT 2027 (WCAG 2.2 AA)
// ═══════════════════════════════════════════════════════════
// Untermenü „Werbetechnik“: öffnet weiter bei Maus und Fokus, Escape schließt es (1.4.13),
// der Elternlink meldet den Zustand (aria-expanded), Pfeil nach unten springt in das Untermenü.
const Untermenue = {
  init() {
    const offen = sub => getComputedStyle(sub).display !== 'none';
    const items = document.querySelectorAll('.nav-links li.has-sub');
    items.forEach((li, i) => {
      const a = li.querySelector(':scope > a'), sub = li.querySelector('.subnav');
      if (!a || !sub) return;
      if (!sub.id) sub.id = 'subnav-' + (i + 1);
      a.setAttribute('aria-controls', sub.id);
      const melden = () => a.setAttribute('aria-expanded', String(offen(sub)));
      const zu = () => { sub.style.display = 'none'; a.setAttribute('aria-expanded', 'false'); };
      const auf = () => { sub.style.display = ''; };
      melden();
      li.addEventListener('focusin', e => { if (!li.contains(e.relatedTarget)) auf(); melden(); });
      li.addEventListener('focusout', e => { if (!li.contains(e.relatedTarget)) { auf(); setTimeout(melden, 0); } });
      li.addEventListener('mouseenter', () => { auf(); melden(); });
      li.addEventListener('mouseleave', () => { if (!li.contains(document.activeElement)) auf(); setTimeout(melden, 0); });
      li.addEventListener('keydown', e => {
        if (e.key === 'Escape' && offen(sub)) {
          const drin = sub.contains(document.activeElement);
          zu(); if (drin) a.focus();
          e.stopPropagation();
        } else if (e.key === 'ArrowDown' && e.target === a) {
          auf(); melden();
          const erster = sub.querySelector('a');
          if (erster) { e.preventDefault(); erster.focus(); }
        }
      });
    });
    // Escape schließt auch ein nur per Maus geöffnetes Untermenü
    if (items.length) document.addEventListener('keydown', e => {
      if (e.key !== 'Escape') return;
      items.forEach(li => { const sub = li.querySelector('.subnav'), a = li.querySelector(':scope > a'); if (sub && li.matches(':hover') && offen(sub)) { sub.style.display = 'none'; if (a) a.setAttribute('aria-expanded', 'false'); } });
    });
  }
};

// Dialoge mit aria-modal="true" (z. B. Lightbox auf referenzen.html, Cookie-Einstellungen):
// Tab bleibt im obersten sichtbaren Dialog, Fokus von außen wird hineingeholt (2.4.3, 2.4.11).
// Dialoge mit eigener Fokusfalle (fertig.js, cookie-consent.js) rufen preventDefault – dann nichts tun.
const Dialogfalle = {
  init() {
    const sichtbar = el => !!(el.offsetWidth || el.offsetHeight || el.getClientRects().length) && getComputedStyle(el).visibility !== 'hidden';
    const oben = () => {
      const d = Array.prototype.filter.call(document.querySelectorAll('[aria-modal="true"]'), el => sichtbar(el) && !el.closest('[inert],[aria-hidden="true"]'));
      return d[d.length - 1] || null;
    };
    const ziele = d => Array.prototype.filter.call(d.querySelectorAll('a[href],button:not([disabled]),input:not([disabled]):not([type=hidden]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"]),video[controls],summary'),
      el => sichtbar(el) && !el.closest('[inert]'));
    document.addEventListener('keydown', e => {
      if (e.key !== 'Tab' || e.defaultPrevented) return;
      const d = oben(); if (!d) return;
      const f = ziele(d);
      if (!f.length) { e.preventDefault(); return; }
      const i = f.indexOf(document.activeElement);
      if (e.shiftKey && i <= 0) { e.preventDefault(); f[f.length - 1].focus(); }
      else if (!e.shiftKey && (i === -1 || i === f.length - 1)) { e.preventDefault(); f[0].focus(); }
    });
    document.addEventListener('focusin', e => {
      const d = oben(); if (!d || d.contains(e.target)) return;
      const f = ziele(d); if (f[0]) f[0].focus();
    });
  }
};

// Laufband (kinetic-marquee): Knopf zum Anhalten (2.2.2 – Bewegung länger als 5 Sekunden).
// Das Laufband selbst ist aria-hidden; der Knopf steht deshalb daneben (eigenes Element mit Höhe 0, kein Layout-Sprung).
const Laufband = {
  init() {
    const PAUSE = '<svg viewBox="0 0 12 12" aria-hidden="true" focusable="false"><rect x="2" y="1" width="3" height="10" rx="1"/><rect x="7" y="1" width="3" height="10" rx="1"/></svg>';
    const PLAY = '<svg viewBox="0 0 12 12" aria-hidden="true" focusable="false"><path d="M3 1.5v9l7.5-4.5z"/></svg>';
    document.querySelectorAll('.kinetic-marquee-wrap').forEach(w => {
      if (w.nextElementSibling && w.nextElementSibling.classList.contains('mq-ctl')) return;
      const ctl = document.createElement('div'); ctl.className = 'mq-ctl';
      const b = document.createElement('button'); b.type = 'button'; b.className = 'mq-pause';
      const stand = aus => { w.classList.toggle('mq-aus', aus); b.setAttribute('aria-pressed', String(aus)); b.setAttribute('aria-label', aus ? 'Laufband fortsetzen' : 'Laufband anhalten'); b.innerHTML = aus ? PLAY : PAUSE; };
      stand(false);
      b.addEventListener('click', () => stand(!w.classList.contains('mq-aus')));
      ctl.appendChild(b); w.insertAdjacentElement('afterend', ctl);
    });
  }
};

// Karten- und Bilderstrecken mit Einrasten (Startseite/NRW mobil, Referenzen): Bekommt ein Link in einer nur
// angeschnittenen Karte den Tastaturfokus, die Strecke bis zu dieser Karte weiterschieben (2.4.11).
// Ohne das rastet die Strecke auf die vorige Karte zurück und der fokussierte Link liegt außerhalb des Bildes.
const Strecken = {
  init() {
    document.addEventListener('focusin', e => {
      const t = e.target.closest && e.target.closest('.svc-grid-3.svc-7, .sl-track');
      if (!t || t.scrollWidth <= t.clientWidth + 1) return;
      requestAnimationFrame(() => {
        const tr = t.getBoundingClientRect(), r = e.target.getBoundingClientRect();
        if (r.left >= tr.left - 1 && r.right <= tr.right + 1) return;   // ganz sichtbar
        let karte = e.target; while (karte.parentElement && karte.parentElement !== t) karte = karte.parentElement;
        const kr = karte.getBoundingClientRect();
        t.scrollBy({ left: kr.left - tr.left - (parseFloat(getComputedStyle(t).paddingLeft) || 0), behavior: 'auto' });
      });
    });
  }
};

// Endlos laufende Videos (Werbevideos starten beim Sichtbarwerden): immer mit Bedienelementen,
// damit man sie anhalten kann (2.2.2). Start und Pause beim Scrollen bleiben unverändert.
const VideoPause = {
  init() { document.querySelectorAll('video[loop]:not([controls])').forEach(v => { v.controls = true; }); }
};


// ═══════════════════════════════════════════════════════════
// INIT ALL MODULES
// ═══════════════════════════════════════════════════════════
// Zeitstempel für den Bot-Schutz des eigenen Formular-Handlers
const FormTimestamp = {
  init() {
    document.querySelectorAll('form[action="/kontakt.php"] input[name="_t"]')
      .forEach(el => { el.value = String(Date.now()); });
  }
};

function initAll() {
  FormTimestamp.init();
  Nav.init();
  Reveal.init();
  StickyCta.init();
  FAQ.init();
  BeforeAfterSlider.init();
  Untermenue.init();
  Dialogfalle.init();
  Laufband.init();
  Strecken.init();
  VideoPause.init();
}
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initAll);
} else {
  initAll();
}

