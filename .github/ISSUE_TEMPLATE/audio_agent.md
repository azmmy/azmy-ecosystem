---
name: AudioAgent Adapter
about: ربط AudioAgent من backbone_real
title: feat: add AudioAgent adapter
labels: good first issue, enhancement
---
## الهدف
إضافة adapter لـ AudioAgent في backbone_real.agents.specialists.audio_agent

## المتطلبات
- انشئ src/azmy/adapters/audio_agent_adapter.py
- استخدم Lazy Loading مثل vision_agent_adapter.py
- أضف اختباراً في test_real_agents_integration.py

## القبول
- azmy --status يعرض AudioAgent
- الاختبار يمر محلياً وعلى CI
