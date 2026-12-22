#!/bin/bash
# Проверка демо одной командой: сборка + polish + weg (путь посетителя: прокрутка и нажатия) + аудит regress + pagecheck на телефоне.
#   bash _tools/check.sh firstlinie [другая-папка ...]
#   bash _tools/check.sh --changed [база]   — только папки, изменённые относительно базы (по умолчанию origin/main)
#   bash _tools/check.sh --list [база]      — только назвать эти папки, ничего не проверяя (для GitHub Actions)
# Выход 0 = всё чисто, 1 = есть находки (список в конце). Отчёты: /tmp/check-<папка>/.
# Скрипты всегда свежие из _template/tools (копия в <папка>/.check-tools, не коммитится).
# Осознанные исключения: regress.config.json в папке проекта: "ignore" (regress) "polishIgnore" (polish) и "pageIgnore" (pagecheck), "wegIgnore" (weg), у каждого "why".
# Свой калькулятор: <папка>/tools/invarianten.mjs (выход не 0 = нарушено), запускается, если есть.
# Запускается и в чате, и в GitHub Actions (.github/workflows/checks.yml).
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [ "${1:-}" = "--changed" ] || [ "${1:-}" = "--list" ]; then
  MODE="$1"; BASE="${2:-origin/main}"
  set -- $( { git diff --name-only "$BASE" -- . 2>/dev/null; git diff --name-only HEAD; git ls-files --others --exclude-standard; } \
    | cut -d/ -f1 | sort -u | while read -r d; do [ -f "$d/astro.config.mjs" ] && echo "$d"; done )
  [ "$MODE" = "--list" ] && { [ $# -eq 0 ] || printf '%s\n' "$@"; exit 0; }
  [ $# -eq 0 ] && { echo "Изменённых демо нет."; exit 0; }
fi
[ $# -eq 0 ] && { echo "Укажи папку демо или --changed"; exit 2; }

FAIL=()
for slug in "$@"; do
  slug="${slug%/}"
  [ -f "$slug/astro.config.mjs" ] || { echo "Пропуск $slug: не Astro-демо"; continue; }
  OUT="/tmp/check-$slug"; rm -rf "$OUT"; mkdir -p "$OUT"
  echo "=== $slug ==="
  (
    cd "$slug" || exit 1
    mkdir -p .check-tools
    for t in pagecheck polish regress weg; do cp "$ROOT/_template/tools/$t.mjs" .check-tools/; done
    [ -d node_modules ] || npm install --no-audit --no-fund >"$OUT/npm.log" 2>&1
    [ -d node_modules/playwright-core ] || npm i --no-save --no-package-lock playwright-core --no-audit --no-fund >>"$OUT/npm.log" 2>&1
    if [ -f scripts/bilder.mjs ]; then node scripts/bilder.mjs >"$OUT/build.log" 2>&1; fi
    DEMO_BASE=/ npx astro build >>"$OUT/build.log" 2>&1 || { echo "BUILD"; exit 0; }

    node .check-tools/polish.mjs >"$OUT/polish.txt" 2>&1 || echo "POLISH"
    node .check-tools/regress.mjs --audit "$OUT/regress" >"$OUT/regress.txt" 2>&1
    n=$(grep -o 'проблем: [0-9]*' "$OUT/regress/report.md" 2>/dev/null | grep -o '[0-9]*')
    [ "${n:-x}" = "0" ] || echo "REGRESS:${n:-нет отчёта}"
    node .check-tools/pagecheck.mjs 390x844 "$OUT/page390" >"$OUT/page390.json" 2>&1
    node .check-tools/weg.mjs >"$OUT/weg.txt" 2>&1 || echo "WEG"
    if [ -f tools/invarianten.mjs ]; then node tools/invarianten.mjs >"$OUT/invarianten.txt" 2>&1 || echo "INVARIANTEN"; fi
    node -e '
      const r = JSON.parse(require("fs").readFileSync(process.argv[1], "utf8").replace(/^[^{]*/, ""));
      let ig = []; try { ig = (JSON.parse(require("fs").readFileSync("regress.config.json")).pageIgnore || []).map((x) => new RegExp(x.re)); } catch {}
      r.bad = r.bad.filter((b) => !ig.some((re) => re.test(b)));
      const bad = r.sw > r.cw || r.topAfterReload > 0 || r.bad.length || r.logs.length;
      process.exit(bad ? 1 : 0);' "$OUT/page390.json" 2>/dev/null || echo "PAGECHECK"
  ) >"$OUT/result.txt" 2>&1
  if [ -s "$OUT/result.txt" ]; then
    FAIL+=("$slug: $(tr '\n' ' ' <"$OUT/result.txt")")
  else
    echo "  чисто"
    sed -n "/^ВОПРОСЫ/,/^$/p" "$OUT/weg.txt"
  fi
done

if [ ${#FAIL[@]} -gt 0 ]; then
  echo
  echo "НАХОДКИ (подробности в /tmp/check-<папка>/: build.log, polish.txt, regress/report.md, page390.json):"
  printf -- '- %s\n' "${FAIL[@]}"
  for slug in "$@"; do
    slug="${slug%/}"; O="/tmp/check-$slug"
    grep -q POLISH "$O/result.txt" 2>/dev/null && { echo "--- $slug polish"; tail -n 30 "$O/polish.txt"; }
    grep -q REGRESS "$O/result.txt" 2>/dev/null && { echo "--- $slug regress"; sed -n '/Ошибки текущей версии/,/^$/p' "$O/regress/report.md" 2>/dev/null | head -n 40; }
    grep -q PAGECHECK "$O/result.txt" 2>/dev/null && { echo "--- $slug pagecheck 390"; head -c 3000 "$O/page390.json"; echo; }
    grep -q WEG "$O/result.txt" 2>/dev/null && { echo "--- $slug weg (прокрутка и нажатия)"; tail -n 30 "$O/weg.txt"; }
    grep -q INVARIANTEN "$O/result.txt" 2>/dev/null && { echo "--- $slug invarianten"; tail -n 30 "$O/invarianten.txt"; }
    grep -q BUILD "$O/result.txt" 2>/dev/null && { echo "--- $slug build"; tail -n 30 "$O/build.log"; }
  done
  exit 1
fi
echo "Все проверки чистые."
