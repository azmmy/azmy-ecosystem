#!/bin/bash
echo "🔍 التحقق من وجود مستودعات الـ Backbone الأصلية..."
echo "=================================================="

REPOS=(
    "~/systems/backbone"
    "~/azmy-orchestrator"
    "~/azmy-runtime"
    "~/azmy-learning"
    "~/azmy-sentinel"
    "~/azmy-auto-architect"
    "~/azmy-federation"
)

ALL_GOOD=true
for repo in "${REPOS[@]}"; do
    # توسيع المسار (~)
    expanded_repo=$(eval echo "$repo")
    if [ -d "$expanded_repo" ]; then
        echo "✅ موجود: $repo"
    else
        echo "❌ مفقود: $repo"
        ALL_GOOD=false
    fi
done

echo "=================================================="
if [ "$ALL_GOOD" = true ]; then
    echo "🎉 جميع مستودعات الـ Backbone موجودة وسليمة."
else
    echo "⚠️  تحذير: بعض المستودعات غير موجودة في المسار المحدد."
fi
