## [3.17.2] - 2026-12-25
### Fixed
- `black` formatting for `src/azmy/learning/__init__.py` + `adapter.py`
  (CI failed on v3.17.1 with 2 files needing reformat)

### Changed
- `pyproject.toml`: version 3.17.1 → 3.17.2

## [3.17.1] - 2026-12-25
### Fixed
- `azmy.learning` wrapper was incomplete in v3.17.0 commit `8af5c80`:
  - `src/azmy/learning/adapter.py` — added (was missing)
  - `src/azmy/learning/contracts.py` — added (was missing)
  - `tests/test_learning.py` — added (7 tests)
- `capabilities.py`: `learning` added to `_MODULE_KEYS` (12 → 13),
  `wrapped_modules` (5 → 6), `wrapped_backbone_modules` (5 → 6)
- `_WRAPPER_TO_BACKBONE["learning"] = ["learning"]`

### Changed
- `pyproject.toml`: 3.17.0 → 3.17.1

## [3.17.0] - 2026-12-25
### Added
- `azmy.learning` wrapper over `backbone_agents.learning`

### Changed
- `pyproject.toml`: version 3.16.13 -> 3.17.0

## [3.16.13] - 2026-12-24
### Changed
- pyproject.toml: bump 3.16.12 → 3.16.13 (5379008)
- README.md: sync displayed version to v3.16.13 (0fe676f)
- FAILURES.md: add deferred lint + test notes (288429b)
- orchestrator.py: surface backbone_real.compilers import error in unsupported-compiler message (12673eb)
- orchestrator.py: sort imports (Any, ClassVar)
- agents/__init__.py: docstring documenting namespace stub

### Added
- tests/test_backbone_honesty.py — 8 honesty tests (97bb7d8)

## [3.16.12] - 2026-12-24
### Changed
- pyproject.toml: bump 3.16.11 → 3.16.12 (fc04c8c)

## [3.16.11] - 2026-12-24
### Changed
- pyproject.toml: bump 3.16.10 → 3.16.11
- Apply safe ruff cleanups for 3.16.11 (e8e51e5)

## [3.16.10] - 2026-12-24
### Added
- scripts/bump_version.py — idempotent version bump helper (a4a8a43)
- scripts/report_deferred_ruff.py — line-level deferred ruff report (50694b1)
### Changed
- pyproject.toml: bump 3.16.9 → 3.16.10 (9c79702)

## [3.16.9] - 2026-12-24
### Added
- BackboneResilienceBridge (10ae3c9) — CircuitBreaker + EventLog + MessageSanitizer
- 5 tests for resilience isolation

## [3.16.8] - 2026-12-24

- Added `--bus-secret-file` (base64 validation, max 4096 bytes) and `--max-bytes` to `azmy swarm` (`56aa1eb`).
- Enforced pre-dispatch payload size checks and mapped `MessageTooLarge` (exit `2`) and `ResultRejected` (exit `1`) (`56aa1eb`).
- Added unit tests in `tests/test_cli.py` covering `max_bytes` overflow (`84a8441`), bus exceptions (`630ecea`), missing/oversized secret files (`d59c07f`), and invalid base64 secret files (`01559ae`).

## [3.16.7] - 2026-12-24
### Added
- Add `azmy swarm` subcommand (`status`, `dispatch`) in `src/azmy/cli.py` backed by `azmy.backbone_real.multi_agent.bus.MessageBus` (with `sys.modules`-safe overrides).
- Enforce base64 validation for `AZMY_SWARM_BUS_SECRET` from environment variables with explicit exit codes (`2` for invalid/missing secret or missing `--goal`, `1` for unavailable bus module/interface).
- Add 4 unit tests in `tests/test_cli.py` covering secret validation, missing bus module, and `MessageBus` dispatch.

## [3.16.5] - 2026-12-24 - PWA verified on Android Chrome

### Verified (Rule 2)
- PWA installability confirmed on real Android Chrome (127.0.0.1:5000)
- Service Worker active (scope /), installed, standalone launch confirmed
- Note: pyproject bumped to 3.16.5 in 2477da3; CHANGELOG entry added in follow-up

## [3.16.4] - 2026-12-23 - PWA installable (azmy-web/)

### Added
- `azmy-web/` - Flask 3.1.3 PWA server, standalone from src/azmy (no backbone import)
  - GET `/` - Arabic RTL shell (index.html)
  - GET `/api/stats` - serves docs/backbone_stats.json (503 if missing)
  - GET `/manifest.json` - installability manifest (display: standalone, 192+512 icons)
  - GET `/sw.js` - service worker with fetch handler (Chrome installability gate)
    - Service-Worker-Allowed: /, Cache-Control: no-cache
  - GET `/static/icons/*` - 192x192 and 512x512 PNG icons
- `tests/web/test_web.py` - 7 Flask test_client tests
  - index HTML has manifest link + AZMY text
  - api/stats returns ok+data or 503 if stats file missing
  - manifest has required PWA keys + 192+512 icons
  - sw.js has fetch handler (installability critical)
  - sw.js has Service-Worker-Allowed + Cache-Control headers
  - icons serve with image/png

### Changed
- `pyproject.toml`: version 3.16.3 -> 3.16.4
- `.github/workflows/ci.yml`: black scope extended to `azmy-web tests/web`
- `.github/workflows/release.yml`: black scope extended to `azmy-web tests/web`

### Not verified (Rule 2)
- PWA installability on real Android Chrome - PENDING manual test
  - Requires: HTTPS or localhost, Chrome 90+, "Add to Home Screen" prompt
  - This CHANGELOG does NOT claim "installable" until manual device test is done

## [3.16.3] — 2026-12-23

### Fixed
- `_cmd_orchestrate` now tolerates missing `azmy.backbone_real` — REGISTRY
  import wrapped in `try/except ModuleNotFoundError`.
- `test_orchestrate_unknown_compiler` injects a fake REGISTRY via
  `sys.modules` — passes in CI without backbone_real.

### Changed
- `pyproject.toml` → 3.16.3.

### Preserved
- All v3.15.0 legacy flags, v3.16.x subcommands.

### Known debt
- mypy 2.5.0 crashes on Termux (INTERNAL ERROR) — CI passes; local issue only.
- `azmy.workflow` exports ≠ v3.6.0 docs.
- `cli/` remains namespace package (no `__init__.py`).

## [3.16.2] — 2026-12-23 — ORPHANED

CI fail: ModuleNotFoundError in `_cmd_orchestrate`. Tag exists,
no release created. PyPI: 3.15.0. See `FAILURES.md`.
## [3.16.2] — 2026-12-23

### Fixed
- `black` formatting for `src/azmy/cli.py` + `tests/test_cli.py`.
- `pyproject.toml` bumped to 3.16.2.
- Added `FAILURES.md` (v3.16.0, v3.16.1, v3.14.0, v3.13.2).

### Added
- Unified CLI subcommands (from v3.16.0, now properly formatted):
  `version`, `capabilities`, `delegate`, `llm query`, `orchestrate`.
- `tests/test_cli.py` — 14 tests (capsys + monkeypatch).

### Preserved
- All v3.15.0 legacy flags intact.

### Known debt
- `azmy.workflow` does not export `SecretsDetector`/`CodeRefiner`.
- `cli/` remains namespace package (no `__init__.py`).
- `azmy swarm` / `azmy compile` / PWA deferred to v3.16.3+.

## [3.16.1] — 2026-12-23 — ❌ ORPHANED

See `FAILURES.md`. Tag + release exist on `0b277ba` (broken commit).
PyPI never updated. Superseded by v3.16.2.

## [3.16.0] — 2026-12-23 — ❌ ORPHANED

See `FAILURES.md`. `black` failed; tag + release created before CI success.
PyPI never updated. Superseded by v3.16.2.

## [3.15.0] - 2026-12-22

### Added
- `azmy.llm_integration` — lazy wrapper around
  `backbone_agents.llm_integration.LLMOrchestrator` (single public
  entry point; internal components `PromptGuard`, `RateLimiter`,
  `SecureLLMClient`, `ResponseValidator` are used by backbone itself
  and not wrapped directly).
  - `LLMIntegrationAdapter(api_endpoint, api_key, max_requests_per_minute=10)`
    — all three constructor args required
  - `query(request: LLMRequest) -> LLMResponse` — never raises,
    returns `LLMResponse(ok=False, error=...)` on failure
  - `LLMRequest(task_description, context_extras, agent_id)` —
    `task_description` is the primary field; maps to
    `PromptGuard.ALLOWED_DATA_TYPES` key; `context_extras` get
    `context_` prefix
- `tests/test_llm_integration.py` — 7 unit tests (offline, mocked at
  `LLMOrchestrator.query`)
- `tests/integration/test_llm_integration_e2e.py` — 1 integration
  test through real backbone (fake endpoint fails fast)

### Changed
- `detect_capabilities()`: `llm_integration` moved from
  `unwrapped_backbone_modules` (8 → 7) to `wrapped_modules` (4 → 5)
  and `wrapped_backbone_modules` (4 → 5)
- `_WRAPPER_TO_BACKBONE`: added `"llm_integration": ["llm_integration"]`
- `_MODULE_KEYS`: 12/12 preserved
- `pyproject.toml`: version 3.14.3 → 3.15.0

### Notes
- Prior WIP (stashed) was incompatible with backbone:
  - `LLMOrchestrator()` missing required `api_endpoint`, `api_key`
  - `orch.generate(prompt)` — method is `query(agent_id, prompt_data)`
  - `{"prompt": ...}` — rejected by `PromptGuard` (allowed keys are
    `ALLOWED_DATA_TYPES` or `context_*`)
  - `FakeOrch.generate()` in tests — mocked a fabricated interface
- This release rewrites the wrapper from scratch with the real API.

## [3.14.3] - 2026-12-22

### Fixed
- `pyproject.toml` `[project].version` was stuck at `3.13.1` despite
  tags v3.14.0, v3.14.1, and v3.14.2. Those three releases shipped
  without bumping the version field. Now bumped to `3.14.3`.

### Notes
- v3.15.0 (`llm_integration` wrapper) postponed. WIP was stashed
  (not committed): the WIP adapter was incompatible with the real
  `LLMOrchestrator.__init__(api_endpoint, api_key)` and
  `query(agent_id, prompt_data)` API — it used a fabricated
  `generate(prompt)` interface. Tests passed only because a mock
  with that wrong interface was used. Will be re-attempted with
  the real API.

### Verified
- Tests: 120 passed, 3 skipped
- Coverage: 100% (138/138)

## [3.14.2] - 2026-12-22

### Added
- `Capabilities.wrapped_backbone_modules` — real field (not a property)
  mapping azmy wrapper names to backbone module names:
  `delegation → orchestration`, `swarms → negotiation`,
  `messaging → distributed`, `workflow → workflow_engine`.
  Appears in `to_dict()`. Closes gap #2 completely.

### Fixed
- `CHANGELOG.md` — v3.14.0 entry was mixing commits from v3.13.2 to v3.14.1;
  split per actual release tag now.

## [3.14.1] - 2026-12-22

### Fixed
- `release.yml`: add `PYTHONPATH: src` at workflow level. Fixes
  `test_stats_script_emits_json` subprocess failure in `build-and-verify`.
  (Diagnosed empirically: uninstalling `-e install` reproduces the
  failure without `PYTHONPATH`; adding it alone is sufficient.)
- `audit.yml`: expanded from bridge-only to full test suite with
  `pytest-timeout` (60s/test).

### Notes
- First clean release through the hardened gate. v3.14.0 was never
  published to PyPI (`publish-pypi` skipped via `needs: build-and-verify`).

## [3.14.0] - 2026-12-21

### Changed
- `ci.yml`: `black --check` covers full `src/azmy` + `tests`
  (previously 9 specific targets; 30 files reformatted).
- `ci.yml`: `pytest` enforces `--cov-fail-under=100` (was report-only).
- `release.yml`: `build-and-verify` runs black + pytest before
  `python -m build`. Blocks PyPI publish on failure via
  `publish-pypi` `needs: build-and-verify`.

### Known Issues
- Release Check failed at `Run test suite` (subprocess couldn't
  import `azmy`). Fixed in v3.14.1. Tag v3.14.0 remains in history.

## [3.13.3] - 2026-12-21

### Fixed
- `tests/test_backbone_capabilities.py` black formatting
  (v3.13.2 CI failure at `57320e8`, preserved in history).

## [3.13.2] - 2026-12-21

### Added
- `detect_capabilities().modules["workflow_engine"]` — 11 → 12 modules.
  `workflow_engine` was already on disk; missing from `_MODULE_KEYS`.

## [3.12.1] - 2026-12-21

### Fixed
- عزل اختبارات عقد المترجمات (`tests/test_compiler_registry_contract.py` و`tests/test_new_compilers_compile_contract.py`) و`tests/test_real_backbone_agent.py` عبر `pytest.importorskip("azmy.backbone_real")` (`1400277`، `4f8a9c4`).

### Verified
- اجتياز كامل مجموعة الاختبارات عبر `pytest` (**89 passed**) وعودة `CI` على `main` إلى الحالة الخضراء (`✓`).

## [3.12.0] - 2026-12-21

### Added
- تغليف وتوحيد محولات `dspy` (`DSPyCompiler`) و`haystack` (`HaystackCompiler`) و`semantic_kernel` (`SemanticKernelCompiler`) كفئات ترث من `BaseCompiler` وتسجيلها في `_auto_register()` (`_plugins`) ليرتفع السجل النشط في `REGISTRY` إلى 10 مترجمات.

### Changed
- مواءمة إرجاع `compile()` في المحولات الثلاثة لإعادة قائمة مسارات الملفات المولّدة (`[Path]`) بما يتوافق مع `Orchestrator.process()` والتحقق من الكود المولّد.
- تحديث `tests/test_compiler_registry_contract.py` و`tests/integration/test_e2e_full_pipeline.py` لمطابقة السجل الموحّد (10 مترجمات).

### Fixed
- إصلاح مولّدات `haystack` و`semantic_kernel` في `backbone` (`46230aa`) لإخراج شيفرة بايثون صالحة للتحليل النحوي (`ast.parse`) دون فواصل يتيمة أو كتل ناقصة الإزاحة.

### Verified
- اجتياز كامل مجموعة الاختبارات عبر `pytest` (**89 passed**)، بما في ذلك اختبارات E2E لجميع المترجمات العشرة واختبارات عقد `compile()` في `tests/test_new_compilers_compile_contract.py` (`19dd202`)، واجتياز فحوصات `flake8` / `pre-commit` على ملفات المترجمات في `backbone` (`ef6d42f`، `46230aa`).

## [3.11.0] - 2026-12-21
- Extended `Orchestrator.check_kernels_status()` to optionally cover `vision`, `code`, and `domain` kernels alongside `audit` and `brain`.
- Added `tests/test_compiler_registry_contract.py` locking `REGISTRY` (7 plugins) vs. standalone functional generators (`dspy`, `haystack`, `semantic_kernel`).
- Verified 83 passing tests and regenerated `docs/backbone_stats.json`.

## v3.5.0 (2026-12-20)

### Feat
- `azmy.messaging.SecureChannelPair`: in-memory `socket.socketpair()` wrapped by
  `backbone_agents.distributed.SecureChannel` (no network required)
- `SocketChannelEndpoint`: send/receive `MessageEnvelope` over a socket
- Contracts in `azmy.messaging.contracts`: `MessageEnvelope`, `MessageChannel` Protocol

### Honest naming note
- `SecureChannel` **signs** messages (integrity/authenticity) but does **not encrypt**
  their content. This is documented in `azmy/messaging/contracts.py`. Do not use
  this channel for confidentiality.

### Tests
- **66 passed** (was 59): +6 unit (mocked) + 1 integration (real socketpair + SecureChannel)

## v3.4.0 (2026-12-20)

### Feat
- `azmy.swarms.NegotiationSwarms`: wraps
  `backbone_agents.negotiation.SecureNegotiationBus` + `ContractNetManager`
  (register/unregister/announce_task/submit_bid/resolve)
- Contracts in `azmy.swarms.contracts`:
  `ContractorBid`, `SwarmOutcome`, `SwarmContract` Protocol
- Explicit `ImportError` when backbone_agents is absent — no silent fallback

### Tests
- **59 passed** (was 53): +5 unit (mocked) + 1 integration (real backbone on Termux)

## v3.3.0 (2026-12-20)

### Feat
- `azmy.delegation.LocalTaskDelegation`: wraps
  `backbone_agents.orchestration.TaskDelegator` + `AgentRegistry`
  (register/unregister/create/delegate/complete/statistics)
- Contracts in `azmy.delegation.contracts`:
  `AgentSpec`, `DelegationTask`, `DelegationResult`, `DelegationContract`
- Explicit `ImportError` when backbone_agents is absent — no silent fallback

### Tests
- **53 passed** (was 47): +5 unit (mocked) + 1 integration (real backbone on Termux)
- CI: `black --check` expanded to also cover delegation + capabilities files

## v3.2.4 (2026-12-20)

### Fix
- README: actually add the "الأرقام الحية من Backbone" section
  (was claimed under v3.2.3 CHANGELOG but not applied due to /tmp permission
  failure on Termux; the section is now present and generated by detect_capabilities())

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
