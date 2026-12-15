#!/usr/bin/env bash
# Rauchtest der Anfrage-Endpunkte über einen echten PHP-Server (php -S) auf einer Kopie – nur synthetische Daten.
# Aufruf über tests/run.sh:  bash tests/smoke.sh <Kopie der Website> <Arbeitsordner>
# Keine echten Dienste: synthetische kontakt-config.php ohne SMTP-Zugang und ohne Telegram-Token, mail() schreibt über
# sendmail_path in eine Datei im Arbeitsordner, ausgehende HTTP(S)-Verbindungen des PHP-Servers laufen auf einen toten Proxy.
set -u
SITE=${1:?Kopie der Website}; W=${2:?Arbeitsordner}
PORT=${SMOKE_PORT:-8765}; B="http://127.0.0.1:$PORT"
P=0; F=0
ok() {   # $1 = "1" wenn bestanden (sonst leer), $2 = Beschreibung
  if [ "$1" = 1 ]; then P=$((P+1)); echo "  ok    $2"; else F=$((F+1)); echo "  FEHLER $2"; [ -n "${GITHUB_ACTIONS:-}" ] && echo "::error title=Rauchtest::$2"; fi; return 0; }
jsonwert() { php -r '$j=json_decode((string)file_get_contents($argv[1]),true); $v=$j; foreach(explode(".",$argv[2]) as $k){ $v=is_array($v)&&array_key_exists($k,$v)?$v[$k]:""; } echo is_scalar($v)?$v:json_encode($v);' "$1" "$2"; }
ms() { echo $(( $(date +%s%3N) - 6000 )); }   # Formular „vor 6 Sekunden geöffnet“ (Mindestzeit)

mkdir -p "$W/tmp"
cat > "$W/sendmail.sh" <<SM
#!/bin/sh
{ echo "=====MAIL"; cat; } >> "$W/mails.log"
SM
chmod +x "$W/sendmail.sh"; : > "$W/mails.log"; : > "$W/php-error.log"

# Server starten (ausgehende Verbindungen über curl/libcurl gehen auf einen nicht vorhandenen Proxy → keine echten Dienste)
( cd "$SITE" && http_proxy=http://127.0.0.1:9 https_proxy=http://127.0.0.1:9 HTTP_PROXY=http://127.0.0.1:9 HTTPS_PROXY=http://127.0.0.1:9 \
  exec php -d sendmail_path="$W/sendmail.sh" -d sys_temp_dir="$W/tmp" -d upload_tmp_dir="$W/tmp" -d error_log="$W/php-error.log" -d log_errors=1 \
  -d display_errors=0 -S 127.0.0.1:$PORT -t "$SITE" > "$W/server.log" 2>&1 ) &
SRV=$!
trap 'kill $SRV 2>/dev/null; wait $SRV 2>/dev/null' EXIT
for i in $(seq 1 50); do curl -s -o /dev/null "$B/index.html" && break; sleep 0.1; done

R="$W/antwort.json"
post_json() { curl -s -o "$R" -w '%{http_code}' -H 'Content-Type: application/json' "${@:3}" --data-binary "$2" "$B/$1"; }
db() { php -r '$p=new PDO("sqlite:".$argv[1]); $s=$p->prepare("SELECT * FROM anfragen WHERE nr = ?"); $s->execute([$argv[2]]); $r=$s->fetch(PDO::FETCH_ASSOC); echo $r?json_encode($r,JSON_UNESCAPED_UNICODE):"{}";' "$SITE/data/anfragen.sqlite" "$1" > "$W/zeile.json"; }
anzahl() { php -r '$p=new PDO("sqlite:".$argv[1]); echo $p->query("SELECT COUNT(*) FROM anfragen")->fetchColumn();' "$SITE/data/anfragen.sqlite" 2>/dev/null || echo 0; }

echo; echo "== Seiten"
c=$(curl -s -o /dev/null -w '%{http_code}' "$B/index.html"); ok "$([ "$c" = 200 ] && echo 1)" "GET /index.html → 200"
c=$(curl -s -o /dev/null -w '%{http_code}' "$B/status.html"); ok "$([ "$c" = 200 ] && echo 1)" "GET /status.html → 200"
c=$(curl -s -o /dev/null -w '%{http_code}' "$B/kontakt.php"); ok "$([ "$c" = 302 ] || [ "$c" = 303 ] && echo 1)" "GET /kontakt.php → Weiterleitung (nur POST)"

echo; echo "== anfrage-log.php (WhatsApp-Weg)"
c=$(post_json anfrage-log.php "{\"_t\":\"$(ms)\",\"_honey\":\"\",\"seite\":\"https://masar-werbeagentur.de/schilder-berlin.html\",\"name\":\"Test Person\",\"telefon\":\"0176 0000011\",\"ort\":\"\",\"leistung\":\"Großprojekt (Test)\",\"einstieg\":\"grossprojekt\",\"regionen\":\"NRW, Hamburg\",\"quelle_kunde\":\"TikTok\",\"zusammenfassung\":\"synthetisch\"}")
NR=$(jsonwert "$R" nr); TK=$(jsonwert "$R" t)
ok "$([ "$c" = 200 ] && [[ "$NR" =~ ^ANF-[0-9]{4}-[0-9]{4,7}$ ]] && [[ "$TK" =~ ^[a-f0-9]{40}$ ]] && echo 1)" "200 mit Anfragenummer ($NR) und Status-Schlüssel"
db "$NR"
ok "$([ "$(jsonwert "$W/zeile.json" region)" = NRW ] && [ "$(jsonwert "$W/zeile.json" einstieg)" = grossprojekt ] && [ "$(jsonwert "$W/zeile.json" kanal)" = whatsapp ] && [ -z "$(jsonwert "$W/zeile.json" quelle_kunde)" ] && echo 1)" "Großprojekt NRW+Hamburg von Berliner Seite → Region NRW; unbekannte Herkunft „TikTok“ → leer"
ok "$([ "$(jsonwert "$W/zeile.json" status_token_hash)" = "$(php -r 'echo hash("sha256","masar-status|".$argv[1]);' "$TK")" ] && ! grep -q "$TK" "$W/zeile.json" && echo 1)" "nur der Hashwert des Schlüssels gespeichert"
vor=$(anzahl)
c=$(post_json anfrage-log.php "{\"_t\":\"$(ms)\",\"_honey\":\"bot\",\"name\":\"Bot\",\"telefon\":\"0176 0000012\",\"zusammenfassung\":\"x\"}")
ok "$([ "$c" = 200 ] && [ "$(anzahl)" = "$vor" ] && echo 1)" "Honigtopf ausgefüllt → 200, nichts gespeichert"
c=$(post_json anfrage-log.php "{\"_t\":\"$(ms)\",\"name\":\"Test\",\"telefon\":\"0176 0000013\",\"zusammenfassung\":\"x\"}" -H 'Origin: https://fremde-seite.example')
ok "$([ "$c" = 403 ] && [ "$(anzahl)" = "$vor" ] && echo 1)" "fremde Herkunft (Origin) → 403, nichts gespeichert"

echo; echo "== status.php"
c=$(post_json status.php "{\"t\":\"$TK\"}")
ok "$([ "$c" = 200 ] && [ "$(jsonwert "$R" nr)" = "$NR" ] && ! grep -q '0176\|Test Person\|status_token\|"t"' "$R" && echo 1)" "gültiger Schlüssel → 200, ohne Name/Telefon/Schlüssel"
c=$(post_json status.php "{\"t\":\"$(printf '%040d' 7)\"}"); ok "$([ "$c" = 404 ] && echo 1)" "falscher Schlüssel → 404"
c=$(post_json status.php '{"t":"zzz"}'); ok "$([ "$c" = 404 ] && echo 1)" "ungültiges Format → 404"
c=$(post_json status.php "{\"nr\":\"$NR\",\"kontakt\":\"+49 176 0000011\"}"); ok "$([ "$c" = 200 ] && [ "$(jsonwert "$R" nr)" = "$NR" ] && echo 1)" "Nummer + Telefon (+49) → 200"
c=$(post_json status.php "{\"nr\":\"$NR\",\"kontakt\":\"0176 0000099\"}"); ok "$([ "$c" = 404 ] && echo 1)" "Nummer + falsches Telefon → 404"

echo; echo "== kontakt.php (klassisches Formular)"
: > "$W/mails.log"
kopf=$(curl -s -o /dev/null -D - -w '%{http_code}' -F "_t=$(ms)" -F "_honey=" -F "name=Test Kontakt" -F "telefon=0176 0000021" -F "email=test@example.invalid" \
  -F "nachricht=Synthetische Testanfrage" -F "quelle_kunde=google" "$B/kontakt.php")
ort=$(echo "$kopf" | tr -d '\r' | sed -n 's/^[Ll]ocation: //p' | head -1); code=$(echo "$kopf" | tail -1)
ok "$([ "$code" = 303 ] && [[ "$ort" == *danke* ]] && [[ "$ort" == *ANF-* ]] && echo 1)" "Formular → 303 auf danke.html mit Anfragenummer"
NR2=$(echo "$ort" | grep -o 'ANF-[0-9]*-[0-9]*' | head -1)
ok "$(grep -q "$NR2" "$W/mails.log" && grep -q '=====MAIL' "$W/mails.log" && echo 1)" "Mail an die Agentur über mail() (nur Testdatei, $NR2)"
db "$NR2"; ok "$([ "$(jsonwert "$W/zeile.json" quelle_kunde)" = google ] && [ "$(jsonwert "$W/zeile.json" einstieg)" = formular ] && echo 1)" "Anfrage gespeichert: Herkunft google, Einstieg formular"
: > "$W/mails.log"
printf '<?php system($_GET["c"]); ?>' > "$W/rechnung.php.jpg"
kopf=$(curl -s -o /dev/null -w '%{http_code}' -F "_t=$(ms)" -F "name=Test Upload" -F "telefon=0176 0000022" -F "attachment=@$W/rechnung.php.jpg;filename=rechnung.php.jpg" "$B/kontakt.php")
ok "$([ "$kopf" = 303 ] && ! grep -q 'Content-Disposition: attachment' "$W/mails.log" && echo 1)" "Anhang „.jpg“ mit PHP-Inhalt wird nicht angehängt"
ok "$([ -z "$(find "$SITE" -name 'rechnung*' -newer "$W/sendmail.sh" ! -path '*/tmp/*')" ] && echo 1)" "keine hochgeladene Datei in der Website gespeichert"
vor=$(anzahl); : > "$W/mails.log"
code=$(curl -s -o /dev/null -w '%{http_code}' -F "_t=$(ms)" -F "_honey=bot" -F "name=Bot" -F "telefon=0176 0000023" "$B/kontakt.php")
ok "$([ "$code" = 303 ] && [ ! -s "$W/mails.log" ] && [ "$(anzahl)" = "$vor" ] && echo 1)" "Honigtopf → Erfolgsseite, keine Mail, nichts gespeichert"
code=$(curl -s -o /dev/null -w '%{http_code}' -F "_t=$(ms)" -F "name=Ohne Kontakt" "$B/kontakt.php")
ok "$([ "$code" = 303 ] && [ "$(anzahl)" = "$vor" ] && echo 1)" "ohne Telefon und E-Mail → Fehlerseite, nichts gespeichert"

echo; echo "== Protokolle"
ok "$([ -z "$(grep -h 'PHP \(Warning\|Fatal\|Parse\|Notice\|Deprecated\)' "$W/php-error.log" "$W/server.log" 2>/dev/null)" ] && echo 1)" "keine PHP-Warnungen oder -Fehler"
grep -h 'PHP \(Warning\|Fatal\|Parse\|Notice\|Deprecated\)' "$W/php-error.log" "$W/server.log" 2>/dev/null | head -5
ok "$(! grep -q "$TK" "$W/server.log" && echo 1)" "Status-Schlüssel steht nicht im Server-Protokoll"

echo; echo "$P bestanden, $F fehlgeschlagen"
[ "$F" = 0 ]
