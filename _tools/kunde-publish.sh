#!/bin/bash
# Публикация клиентского сайта. Единственный путь: без зелёной проверки ничего не копируется
# (решение Степана 22.12.2026: ошибка на сайте клиента стоит дороже, чем 15 минут ожидания; к демо не относится).
#   bash _tools/kunde-publish.sh hautnahtur-original hautnahtur   → kravets-site/public/arbeiten/hautnahtur/ (показ клиенту)
#   bash _tools/kunde-publish.sh hautnahtur-original --live       → /tmp/live-hautnahtur-original/ для хостинга клиента (адрес /)
# Для показа рядом нужна свежая копия kravets-site (или KRAVETS_SITE=/путь). Печать проверки пишется туда
# в docs/kunden-pruefung.json; выкладка на хостинг сверяет её с файлами (scripts/kunden-check.mjs).
set -eu
cd "$(dirname "$0")/.."
SLUG="${1%/}"; ZIEL="${2:-}"
[ -f "$SLUG/astro.config.mjs" ] && [ -n "$ZIEL" ] || { echo "Как: bash _tools/kunde-publish.sh <папка> <имя в /arbeiten/ | --live>"; exit 2; }
[ -z "$(git status --porcelain -- "$SLUG")" ] || { echo "В $SLUG есть незакоммиченное: сначала коммит, чтобы было видно, что именно опубликовано."; exit 1; }
if [ "$ZIEL" != "--live" ]; then
  case "$ZIEL" in *[!a-z0-9-]*) echo "Имя: только a-z, 0-9 и дефис"; exit 2;; esac
  SITE="$(cd "${KRAVETS_SITE:-../kravets-site}" 2>/dev/null && pwd)" || { echo "Нет kravets-site рядом: задай KRAVETS_SITE=/путь"; exit 2; }
  [ -f "$SITE/scripts/kunden-check.mjs" ] || { echo "В $SITE нет scripts/kunden-check.mjs: обнови копию kravets-site"; exit 2; }
fi

bash _tools/check.sh "$SLUG" || { echo; echo "НЕ ОПУБЛИКОВАНО: проверка $SLUG не зелёная. Исправить находки и запустить снова."; exit 1; }

if [ "$ZIEL" = "--live" ]; then BASE=/; else BASE="/arbeiten/$ZIEL/"; fi
(cd "$SLUG" && DEMO_BASE="$BASE" npm run build >"/tmp/check-$SLUG/publish.log" 2>&1) || { echo "НЕ ОПУБЛИКОВАНО: сборка упала, /tmp/check-$SLUG/publish.log"; exit 1; }

if [ "$ZIEL" = "--live" ]; then
  # следы предпросмотра, с которыми сайт клиента запускать нельзя
  REST="$(grep -rnoE --include='*.html' --include='.htaccess' 'noindex|TODO|Vorschau:[^<]{0,40}|Beispielseite[^<]{0,40}' "$SLUG/dist" | sort -u | head -20 || true)"
  [ -z "$REST" ] || { echo "НЕ ГОТОВО К ЗАПУСКУ, убрать следы предпросмотра:"; echo "$REST"; exit 1; }
  OUT="/tmp/live-$SLUG"; rm -rf "$OUT"; cp -r "$SLUG/dist" "$OUT"
  echo "Готово к загрузке: $OUT (дальше скилл client-brief, раздел 5)"
else
  OUT="$SITE/public/arbeiten/$ZIEL"; rm -rf "$OUT"; mkdir -p "$(dirname "$OUT")"; cp -r "$SLUG/dist" "$OUT"
  (cd "$SITE" && node scripts/kunden-check.mjs --stempel "$ZIEL" "demo/$SLUG@$(git -C "$OLDPWD" rev-parse --short HEAD)")
  echo "Опубликовано в $OUT. Дальше коммит и push в kravets-site вместе с docs/kunden-pruefung.json."
fi
