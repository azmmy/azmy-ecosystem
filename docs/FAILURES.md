# Known Failures & Operational Constraints (`azmy-ecosystem`)

- **Baseline:** `HEAD == origin/main == c7374a4`, `version = "3.16.13"` (no bump, no tag).

## 1. Intentional Security Refusals
- `azmy swarm status` (and `--json`) fails when `AZMY_SWARM_BUS_SECRET` is unset, invalid base64, or decodes to empty bytes (`src/azmy/cli.py`, covered by `tests/test_cli.py`).

## 2. Module vs. Package Coexistence (`src/azmy/cli`)
- `src/azmy/cli.py` is the entry point (`azmy = "azmy.cli:main"` in `pyproject.toml`).
- `src/azmy/cli/` has no `__init__.py`; importing `azmy.cli.unified_runner` raises `ModuleNotFoundError: 'azmy.cli' is not a package`.
- `src/azmy/cli/multi_core_orchestrator.py` is still referenced by `~/.local/bin/azmy_bridge_gate.sh` (line 15), so removing `src/azmy/cli/` requires updating the gate script first.

## 3. Backbone Integration Gaps
- `backbone_agents.multi_agent.bus` exposes `MessageBus` for live integration checks.
- `backbone_agents.orchestration` exposes no top-level runtime symbols beyond `annotations` in the current check; `LocalTaskDelegation` relies on lazy loading/mocks in CI.

## 4. Packaging & Environment Notes
- Historical `3.2.0` artifacts were isolated out of `dist/` into `$PREFIX/tmp/dist_archive_3.2.0/`.
- Historical CI failures (`97bb7d8`, `0c69b2c`) were superseded; current baseline `c7374a4` is green.
- Termux: use `$PREFIX/tmp/` or `$HOME/.cache/` instead of `/tmp`.

## Legacy `src/azmy/cli/` Archive Update (`d89f2e7`)

- Archived `src/azmy/cli/multi_core_orchestrator.py`, `src/azmy/cli/strict_healing_runner.py`, and `src/azmy/cli/unified_runner.py` to `$HOME/.cache/azmy-archive/cli_legacy_20261225/`.
- Decoupled `~/.local/bin/azmy_bridge_gate.sh` to guard the legacy grep with `[ -f "$TARGET" ]`.
- Governance preserved at `version = "3.16.13"` (no bump, no tag).
