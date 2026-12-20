# Changelog — azmy-ecosystem

## v3.2.3 (2026-12-20)

### Fix
- `FallbackBridge.run_contract` now returns `ok: false` with `error` reason (was `ok: true` + `output: null` — silent false success)
- `pythonpath = ["src"]` in pyproject.toml so pytest imports local `src`, not a stale site-packages copy (which masked the fallback fix)

### Feat
- `azmy.bridge.capabilities.detect_capabilities()` — live disk scan via `BACKBONE_PATH` env → symlink → none (no hardcoded counts)
- `LocalBackboneBridge` — exposes real capabilities via contracts (`action: status | capabilities`)
- `load_backbone_bridge` prefers Local → `backbone_agents.bridge` → CLI → fallback

### Docs
- README: new section **"الأرقام الحية من Backbone"** (auto-generated)
- Regenerate `docs/backbone_stats.json` from live detection:
  - `compilers=10`, `framework_adapters=3`, `unique backends=11`
  - `specialists=33`, `kernels=5`, `modules=13/13`
- `scripts/backbone_stats.py` — thin wrapper around `detect_capabilities()`

### Tests
- **47 passed** (was 40): +6 unit + 1 integration for capabilities
- `test_stats_script_emits_json` aligned to new schema
- Register pytest `integration` marker

### Corrections of earlier claims
- "12 translators" counted `test_generator.py`; honest = **10 compilers + 3 framework_adapters = 11 unique backends**
