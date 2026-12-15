// Browser-Test der Verwaltung (Playwright/Chromium) – nur auf einer Kopie mit synthetischer kontakt-config.php.
// Aufruf über tests/run.sh:  node tests/browser/verwaltung.js <Basis-URL> <Testpasswort>
// Prüft mit echten Formular-Klicks (curl ohne Origin-Kopf reicht nicht, Review SEC2-01):
//   • nach der Anmeldung zurück zur aufgerufenen Verwaltungsseite (?zurueck=, Review SEC2-10)
//   • eigene POSTs schicken einen Origin-Kopf der eigenen Seite und werden angenommen (Referrer-Policy same-origin)
//   • Zielmarge speichern (Kalkulation) und neuen Preisentwurf anlegen (Preise) gelingen, kein 403
'use strict';
const { chromium } = require('playwright');
const B = process.argv[2];
const PW = process.argv[3];
if (!B || !PW) { console.error('Aufruf: node tests/browser/verwaltung.js <Basis-URL> <Testpasswort>'); process.exit(2); }

let pass = 0, fail = 0;
function t(name, ok, info) {
  if (ok) { pass++; console.log('  ok    ' + name); return; }
  fail++; console.log('  FEHLER ' + name + (info ? '\n         ' + info : ''));
  if (process.env.GITHUB_ACTIONS) console.log('::error title=Browser-Test::' + name);
}

(async () => {
  const br = await chromium.launch();
  try {
    const ctx = await br.newContext();
    const p = await ctx.newPage();
    const posts = [];
    p.on('request', r => { if (r.method() === 'POST') posts.push({ url: r.url(), origin: r.headers()['origin'] || '' }); });
    const status = {};
    p.on('response', r => { if (r.request().method() === 'POST') status[r.url()] = r.status(); });
    // Keine Anfragen nach außen
    await ctx.route(u => !u.href.startsWith(B), r => r.abort());

    console.log('\n== Anmeldung mit Rücksprung');
    await p.goto(B + '/admin/kalkulation.php');
    t('ohne Sitzung → Anmeldeseite mit ?zurueck=kalkulation.php', /\/admin\/anfragen\.php\?zurueck=kalkulation\.php$/.test(p.url()), p.url());
    await p.fill('input[name=pw]', PW);
    await Promise.all([p.waitForNavigation(), p.click('button')]);
    t('nach der Anmeldung zurück auf /admin/kalkulation.php', /\/admin\/kalkulation\.php$/.test(p.url()), p.url());
    if (!/\/admin\/kalkulation\.php$/.test(p.url())) await p.goto(B + '/admin/kalkulation.php');

    console.log('\n== Schreibende Aktionen (echte Klicks)');
    await p.fill('#zl', '30');
    await Promise.all([p.waitForNavigation(), p.click('form:has(input[name=aktion][value=ziel]) button')]);
    let text = await p.textContent('body');
    t('Kalkulation: Zielmarge speichern → kein 403', !/Sicherheitsprüfung fehlgeschlagen/.test(text), text.slice(0, 160));
    const ziel = await p.locator('#zl').inputValue({ timeout: 3000 }).catch(() => '(Feld fehlt)');
    t('Kalkulation: Zielmarge steht danach auf 30', /^30([,.]0+)?$/.test(ziel.trim()), ziel);

    await p.goto(B + '/admin/preise.php');
    await Promise.all([p.waitForNavigation(), p.click('form:has(input[name=aktion][value=neu]) button', { timeout: 5000 })]);
    text = await p.textContent('body');
    t('Preise: neuer Entwurf → kein 403', !/Sicherheitsprüfung fehlgeschlagen/.test(text), text.slice(0, 160));
    t('Preise: neuer Entwurf geöffnet (?v=…)', /\/admin\/preise\.php\?v=\d+/.test(p.url()), p.url());

    const eigen = new URL(B).origin;
    // Nur die Verwaltungsseiten prüfen die Herkunft; die Anmeldung (anfragen.php, no-referrer) prüft nur den CSRF-Schlüssel
    const vw = posts.filter(x => /\/admin\/(projekte|preise|kalkulation)\.php/.test(x.url));
    t('Verwaltungs-POSTs mit Origin der eigenen Seite (nicht „null“)', vw.length >= 2 && vw.every(x => x.origin === eigen), JSON.stringify(posts));
    t('kein POST mit Status 403', Object.values(status).every(s => s !== 403), JSON.stringify(status));
    const meta = await p.getAttribute('meta[name=referrer]', 'content', { timeout: 3000 }).catch(() => '');
    t('Verwaltung: <meta name="referrer"> = same-origin', meta === 'same-origin', meta);
  } finally {
    await br.close();
  }
  console.log('\n' + pass + ' bestanden, ' + fail + ' fehlgeschlagen');
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1); });
