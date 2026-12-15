#!/usr/bin/env bash
# Kritische Tests des Anfragesystems (lokal und in .github/workflows/site-checks.yml) – nur synthetische Daten.
#   bash tests/run.sh            Unit-Tests (tests/php/unit.php), Gegenproben des Preis-Prüfers (tests/preise_gegenproben.py),
#                                Rauchtest der Endpunkte (tests/smoke.sh), Browser-Test der Verwaltung (tests/browser/verwaltung.js,
#                                nur wenn Playwright installiert ist)
# Arbeitet nie im Repository selbst: legt eine Kopie der Website ohne Bilder/Videos in einem temporären Ordner an,
# schreibt dort eine synthetische kontakt-config.php (ohne SMTP-Zugang, ohne Telegram-Token, ohne KI-Schlüssel)
# und löscht alles am Ende wieder. Exit ≠ 0, wenn ein Test fehlschlägt.
set -u
HIER=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HIER/.." && pwd)
W=$(mktemp -d "${TMPDIR:-/tmp}/masar-tests.XXXXXX")
trap 'rm -rf "$W"' EXIT

kopie() {   # $1 = Zielordner
  mkdir -p "$1"
  cd "$ROOT" || exit 2
  if git -C "$ROOT" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    git ls-files -co --exclude-standard -z
  else
    find . -type f ! -path './.git/*' -printf '%P\0'
  fi | grep -zvE '^(intern|data|tools/angebot/privat|node_modules)/|\.(mp4|webm|webp|jpe?g|png|gif|pdf|zip|woff2?|ico|mov|psd|ai|eps)$' \
     | tar --null -T - -cf - | tar -xf - -C "$1"
  mkdir -p "$1/data"
  cat > "$1/kontakt-config.php" <<'CFG'
<?php
// SYNTHETISCHE Testkonfiguration (tests/run.sh) – keine Zugangsdaten, kein SMTP, kein Telegram, kein KI-Schlüssel
return [
    'host' => '', 'user' => '', 'pass' => '', 'from' => 'website@example.invalid',
    'aufbewahrung_auftrag_jahre' => 6,
];
CFG
}

fehler=0
echo "Kopie für die Tests: $W"
kopie "$W/unit"; kopie "$W/smoke"
mkdir -p "$W/tmp-unit"
echo; echo "### Unit-Tests (tests/php/unit.php)"
php -d sys_temp_dir="$W/tmp-unit" -d error_log="$W/unit-php-error.log" -d log_errors=1 -d display_errors=stderr \
  "$HIER/php/unit.php" "$W/unit" || fehler=1
if grep -h 'PHP \(Warning\|Fatal\|Parse\|Notice\|Deprecated\)' "$W/unit-php-error.log" 2>/dev/null | grep -v 'Anfragen-DB: Tabelle projekt ohne'; then
  echo "FEHLER: PHP-Warnungen in den Unit-Tests"; fehler=1
fi
echo; echo "### Gegenproben des Preis-Prüfers (tests/preise_gegenproben.py)"
kopie "$W/preise"
PY=$(command -v python3.13 || command -v python3)
"$PY" "$HIER/preise_gegenproben.py" "$W/preise" "$W/preise-w" || fehler=1
echo; echo "### Rauchtest der Endpunkte (tests/smoke.sh)"
bash "$HIER/smoke.sh" "$W/smoke" "$W/smoke-w" || fehler=1
echo; echo "### Browser-Test der Verwaltung (tests/browser/verwaltung.js)"
if node -e "require('playwright')" >/dev/null 2>&1; then
  kopie "$W/browser"; mkdir -p "$W/browser-w/tmp"
  BPW="synthetisches-Testpasswort-$(date +%s)"
  BHASH=$(php -r 'echo password_hash($argv[1], PASSWORD_DEFAULT);' "$BPW")
  # synthetische Anmeldung nur in dieser Kopie (Passwort entsteht beim Testlauf und wird danach gelöscht)
  php -r '$f=$argv[1]; $s=file_get_contents($f); $s=str_replace("return [", "return [\n    \x27admin_pass_hash\x27 => \x27".$argv[2]."\x27,", $s); file_put_contents($f,$s);' "$W/browser/kontakt-config.php" "$BHASH"
  BPORT=${BROWSER_PORT:-8766}
  ( cd "$W/browser" && http_proxy=http://127.0.0.1:9 https_proxy=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 HTTPS_PROXY=http://127.0.0.1:9 \
    exec php -d sys_temp_dir="$W/browser-w/tmp" -d error_log="$W/browser-w/php-error.log" -d log_errors=1 -d display_errors=0 \
    -d sendmail_path=/bin/true -S 127.0.0.1:$BPORT -t "$W/browser" > "$W/browser-w/server.log" 2>&1 ) &
  BSRV=$!
  for i in $(seq 1 50); do curl -s -o /dev/null "http://127.0.0.1:$BPORT/index.html" && break; sleep 0.1; done
  node "$HIER/browser/verwaltung.js" "http://127.0.0.1:$BPORT" "$BPW" || fehler=1
  kill $BSRV 2>/dev/null; wait $BSRV 2>/dev/null
  if grep -h 'PHP \(Warning\|Fatal\|Parse\|Notice\|Deprecated\)' "$W/browser-w/php-error.log" 2>/dev/null; then echo "FEHLER: PHP-Warnungen im Browser-Test"; fehler=1; fi
else
  echo "  übersprungen: Playwright ist nicht installiert (lokal: npm i -D playwright@1 && npx playwright install chromium)"
fi
echo
if [ "$fehler" = 0 ]; then echo "Alle Tests bestanden."; else echo "Tests fehlgeschlagen."; fi
exit $fehler
