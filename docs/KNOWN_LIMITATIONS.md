# Known Limitations (`azmy-ecosystem`)

- **Baseline:** `main` at `c4fd63c` (after tag `v3.17.11`, PRs `#50` and `#51` merged).
- **Formatting vs. `flake8`:** CI enforces `black --check` with `src/azmy/backbone_real` excluded (`pyproject.toml`). Raw `flake8` without repo config reports legacy `E501` line-length items plus pre-existing `E301`/`E402` entries in untouched files.
- **Python 3.14 / Termux warnings:** `langsmith` emits `DeprecationWarning` for `asyncio.iscoroutinefunction` during `pytest` runs; use `$PREFIX/tmp/` or `$HOME/.cache/` on Termux.
- **External backbone dependency:** `audit.sh` historically targeted `$HOME/systems/backbone`; local repo verification must also cover `src/azmy`, `tests`, and `black --check`.
- **Legacy notes:** See `docs/FAILURES.md` for historical `src/azmy/cli/` archival and swarm security refusals.
- **Backbone baseline failures (2026-12-29):** 6–7 failures out of 2627 tests (`test_haystack_compiler.py` x3, `test_semantic_kernel_compiler.py`, `test_profiler.py`, `test_typecheck_pipeline.py`; 1 intermittent).

## Termux / Python 3.14 — mypy `ast_serialize` dlopen failure
- Baseline: `azmy-ecosystem` `main` (`e32c97e` pushed to `origin/main`, superseding `f4ffb06` and `a637c32`), `systems/backbone` `main` (`ce512fe`, after `25da7ba`).
- Symptom: `mypy` internal crash (`INTERNAL ERROR` / `PyExc_TypeError` during `ast_serialize` / `dlopen`) on Android Termux Python 3.14.
- Mitigation: `typecheck_pipeline` reports `status="error"` on internal `mypy` failures, Termux tests guard with `_skip_if_mypy_dlopen_broken`, and `audit.sh` runs `backbone` pytest with `-m "not slow"`.

## Resolved Security & Isolation Items

- **`test_system_manager_specialist_env_isolation_gap` (Closed in `systems/backbone` @ `3345fe6`):**
  `SystemManager` defaults to `SandboxPolicy(allow_network=False)` for `SpecialistRef` environment filtering and blocks in-process `callable` specialists under an active `sandbox_policy` with `SecurityError`. Full suite verified at `2621 passed, 4 skipped, 2 deselected, 0 xfailed`.
