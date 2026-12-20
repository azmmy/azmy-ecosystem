#!/usr/bin/env bash
set -euo pipefail

echo "# Real numbers — $(date '+%Y-%m-%d %H:%M')" > REALITY_AUTO.md
echo "" >> REALITY_AUTO.md

if [ -d ~/systems/backbone ]; then
    cd ~/systems/backbone
    echo "## Backbone" >> $OLDPWD/REALITY_AUTO.md
    echo "" >> $OLDPWD/REALITY_AUTO.md
    echo "- src/*.py: $(find src -name '*.py' | wc -l)" >> $OLDPWD/REALITY_AUTO.md
    echo "- tests/*.py: $(find tests -name '*.py' | wc -l)" >> $OLDPWD/REALITY_AUTO.md
    echo "- tests collected: $(python3 -m pytest --collect-only -q 2>&1 | tail -1)" >> $OLDPWD/REALITY_AUTO.md
    echo "- tests passed: $(python3 -m pytest -q --no-header 2>&1 | tail -1)" >> $OLDPWD/REALITY_AUTO.md
    echo "- compilers: $(ls src/backbone_agents/compilers/*.py 2>/dev/null | wc -l)" >> $OLDPWD/REALITY_AUTO.md
    echo "- specialists: $(ls src/backbone_agents/agents/specialists/*.py 2>/dev/null | wc -l)" >> $OLDPWD/REALITY_AUTO.md
    echo "- vault path: $(python3 -c 'from backbone_agents.paths import get_vault_dir; print(get_vault_dir())')" >> $OLDPWD/REALITY_AUTO.md
    cd - > /dev/null
fi

if [ -d ~/azmy-ecosystem ]; then
    cd ~/azmy-ecosystem
    echo "" >> $OLDPWD/REALITY_AUTO.md
    echo "## Ecosystem" >> $OLDPWD/REALITY_AUTO.md
    echo "- py files: $(find . -name '*.py' -not -path './.git/*' | wc -l)" >> $OLDPWD/REALITY_AUTO.md
    echo "- compilers: $(find ~/systems/backbone/src/backbone_agents/compilers -name '*.py' 2>/dev/null | wc -l)" >> $OLDPWD/REALITY_AUTO.md
fi
