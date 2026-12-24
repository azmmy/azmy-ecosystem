# Deferred Lint & Test Notes (pre-v3.16.14)

Branch/Commit merged to `main`: `9a26afc` (fast-forward from `feat/backbone-bridges-and-ruff-narrowing`).
Current package version: `3.16.13` (no bump/tag in this step).

## Test Suite Baseline
- Local `pytest` (`PYTHONPATH="src:$HOME/systems/backbone/src"`): `197 passed, 3 skipped` (13 `langsmith` `DeprecationWarning`s on Python 3.14).

## Deferred `ruff` Findings (`src/azmy`, 100 total)
- `BLE001` (50): Broad `Exception` catches across adapters, CLI runners, cores, and orchestrator; narrow per-channel before removing suppression.
- `F401` (23): Remaining unused imports; audit `__init__.py` re-exports vs. safe removal.
- `UP035` (14): Deprecated `typing.Dict` / `Optional` imports; migrate manually after verifying `from __future__ import annotations`.
- `S110` / `S112` (7): Silent `try/except/pass` and `try/except/continue`; add structured logging before narrowing.
- `RUF012` (4): Mutable class defaults; convert to `field(default_factory=...)` or instance initialization.
- `PYI034` (1, unsafe): `src/azmy/messaging/secure_channel_adapter.py` (`SecureChannelPair.__enter__` return type).
- `F841` (1, unsafe): `src/azmy/security/__init__.py` (unused `sys_mod` assignment).
