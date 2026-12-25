# Deferred Lint & Test Notes (v3.16.13)

Current package version: `3.16.13` (no bump/tag in this step).

## Test Suite Baseline
- Local `pytest` (`PYTHONPATH="src:$HOME/systems/backbone/src"`):
  `222 passed, 3 skipped` (13 `langsmith` `DeprecationWarning`s on Python 3.14).

## Deferred `ruff` Findings (`src/`, `tests/`, `azmy-web/`, `tests/web/`) — 12 total

> After `ruff check --fix --unsafe-fixes`: 12 remaining
> (was 19; 4 safe + 2 unsafe + 1 already-fixed in previous session)

### Fixable (5)
- `I001` × 5 — import sort (mostly in `tests/`)

### Fixable but "unsafe" (2)
- `F841` × 2 — unused variable assignment

### Manual (12)
- `BLE001` — narrow `except Exception` per channel
- `I001` × 5 — needs organized imports
- `B025` × 2 — duplicate exception
- etc.

## History
- v3.16.13: ruff 19 (5 fixable, 2 unsafe, 12 manual)
- v3.16.8: ~40 ruff findings (pre-existing)
- pre-v3.16.14 notes: 100 total (superseded by v3.16.13)

## How to re-run
- `ruff check src/ tests/ azmy-web/ tests/web/`
- `ruff check --fix src/ tests/ azmy-web/ tests/web/`     # 5 safe fixes
- `ruff check --fix --unsafe-fixes src/ tests/`           # 2 unsafe fixes (review first)

## Not fixed (intentional)
- `BLE001` — deferred until per-channel `logging` + `except ImportError` design
- `F841` — deferred until manual review (2 occurrences, unrelated to any active PR)
