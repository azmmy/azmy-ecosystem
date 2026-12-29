#!/usr/bin/env bash
set -euo pipefail

OUT="${1:-$PWD/REALITY_AUTO.md}"
case "$OUT" in /*) ;; *) OUT="$PWD/$OUT" ;; esac
FAILED=0

{
    echo "# Real numbers — $(date '+%Y-%m-%d %H:%M')"
    echo ""
} > "$OUT"

if [ -d "$HOME/systems/backbone" ]; then
    cd "$HOME/systems/backbone"
    echo "## Backbone" >> "$OUT"
    echo "- src/*.py: $(find src -name '*.py' | wc -l)" >> "$OUT"
    echo "- tests/*.py: $(find tests -name '*.py' | wc -l)" >> "$OUT"

    # ── جمع ──
    COLLECT_OUT=$(python3 -m pytest --collect-only -q 2>&1 | tail -1)
    echo "- tests collected: $COLLECT_OUT" >> "$OUT"

    # ── تشغيل + بوّابة ──
    RUN_OUT=$(python3 -m pytest -q -m "not slow" --no-header 2>&1 | tail -1)
    echo "- tests run: $RUN_OUT" >> "$OUT"

    # فشل لو ظهر "failed"
    if echo "$RUN_OUT" | grep -qE '[0-9]+ failed'; then
        FAILED=1
    fi

    echo "- compilers: $(ls src/backbone_agents/compilers/*.py 2>/dev/null | wc -l)" >> "$OUT"
    echo "- specialists: $(ls src/backbone_agents/agents/specialists/*.py 2>/dev/null | wc -l)" >> "$OUT"
    cd - > /dev/null
fi

echo "## Ecosystem (local)" >> "$OUT"
echo "- src/azmy/*.py: $(find src/azmy -name '*.py' | wc -l)" >> "$OUT"
echo "- tests/*.py: $(find tests -name '*.py' | wc -l)" >> "$OUT"
if ! black --check --exclude 'src/azmy/backbone_real' src/azmy tests azmy-web tests/web >/dev/null 2>&1; then
    echo "- black --check: FAILED" >> "$OUT"
    FAILED=1
else
    echo "- black --check: OK" >> "$OUT"
fi
if ! pytest -q tests/test_backbone_pkg_paths.py >/dev/null 2>&1; then
    echo "- pkg_paths tests: FAILED" >> "$OUT"
    FAILED=1
else
    echo "- pkg_paths tests: OK" >> "$OUT"
fi

if [ "$FAILED" -ne 0 ]; then
    echo "❌ audit: اختبارات فاشلة — لا تعتمد على REALITY_AUTO.md" >&2
    exit 1
fi
echo "✅ audit: كل الاختبارات خضراء"
