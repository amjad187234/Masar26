/**
 * MASAR WERBEAGENTUR — Cookie-Hinweis, Fassung 5 (ohne Analyse)
 * Ohne Analyse ist kein Cookie-Banner nötig; die verbleibenden Einwilligungen (Häkchen „Auf diesem Gerät merken“, KI-Vorführung)
 * werden direkt dort eingeholt, wo sie gebraucht werden (§ 25 Abs. 1 TDDDG).
 * - Entfernt Reste früherer Fassungen: Cookies _ga, _ga_<ID>, _gid, _gat und die Einträge masarCookieConsent/masarConsentDate.
 * - Links mit data-cookie-settings (Seitenfuß „Cookie-Einstellungen“) führen zur Erklärung /datenschutz.html#s7.
 * Der Dateiname bleibt, damit keine Seite neu verlinkt werden muss (nur ?v= erhöhen).
 */
(function () {
  'use strict';
  function gaCookiesLoeschen() {
    var namen = [];
    String(document.cookie || '').split(';').forEach(function (c) {
      var n = c.split('=')[0].replace(/^\s+|\s+$/g, '');
      if (/^(_ga|_gid|_gat)/.test(n)) namen.push(n);
    });
    if (!namen.length) return;
    var teile = String(location.hostname || '').split('.'), domains = [''];
    for (var i = 0; i < teile.length - 1; i++) {
      var d = teile.slice(i).join('.');
      domains.push('; domain=' + d, '; domain=.' + d);
    }
    namen.forEach(function (n) {
      domains.forEach(function (d) {
        document.cookie = n + '=; expires=Thu, 01 Jan 1970 00:00:00 GMT; max-age=0; path=/' + d;
      });
    });
  }
  function start() {
    gaCookiesLoeschen();
    try { localStorage.removeItem('masarCookieConsent'); localStorage.removeItem('masarConsentDate'); } catch (e) {}
    document.addEventListener('click', function (e) {
      var t = e.target.closest && e.target.closest('[data-cookie-settings]');
      if (!t) return;
      e.preventDefault();
      location.href = '/datenschutz.html#s7';
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
