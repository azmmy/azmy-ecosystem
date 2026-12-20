# Changelog

## [3.2.0] - 2026-12-20
- Align package version with `main` history after `v3.1.0-elite`.
- Remove `sys.path` hacks and sync `backbone` stats (`8c7fbc1`).
- Enforce `README.md` vs `REALITY_AUTO.md` parity in CI audit gate (`ce69ac2`, `5ed796a`).
- Add real interfaces for Messaging, Delegation, and Swarms after removing mock stubs (`f999fa3`, `761d6bc`, `20540e3`).
- Add optional `backbone` bridge contracts, CLI-backed status adapter, and fallback bridge (`src/azmy/bridge/`).
