# Known Limitations (`azmy-ecosystem`)

- **Baseline:** `main` at `c4fd63c` (after tag `v3.17.11`, PRs `#50` and `#51` merged).
- **Formatting vs. `flake8`:** CI enforces `black --check` with `src/azmy/backbone_real` excluded (`pyproject.toml`). Raw `flake8` without repo config reports legacy `E501` line-length items plus pre-existing `E301`/`E402` entries in untouched files.
- **Python 3.14 / Termux warnings:** `langsmith` emits `DeprecationWarning` for `asyncio.iscoroutinefunction` during `pytest` runs; use `$PREFIX/tmp/` or `$HOME/.cache/` on Termux.
- **External backbone dependency:** `audit.sh` historically targeted `$HOME/systems/backbone`; local repo verification must also cover `src/azmy`, `tests`, and `black --check`.
- **Legacy notes:** See `docs/FAILURES.md` for historical `src/azmy/cli/` archival and swarm security refusals.
