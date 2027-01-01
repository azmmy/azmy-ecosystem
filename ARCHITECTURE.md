# Azmy Architecture Decision — 2027-01-01

## Current state (11 repos)

### Tier 1 — Core (high test coverage)
- backbone (2631 tests) — المحرّك الأساسي
- azmy-ecosystem (397 tests) — تكامل agents
- azmy_product_suite (linter, archetypes) — منتجات
- azmy-reasoning — منطق استدلال

### Tier 2 — Skeletons (smoke tests only, 428KB total)
- azmy-runtime
- azmy-security
- azmy-federation
- azmy-orchestrator
- azmy-sentinel
- azmy-cli
- azmy-shell

## Decision: B — Cross-repo CI

Keeping 11 repos separate, adding unified CI to all.

## Rationale
- Tier 2 has real code (428KB) — not empty
- Separate git histories preserved
- CI matrix catches breakage in 30 min
- No loss of future work

## Consequences
- Each repo has .github/workflows/test.yml
- push to any repo runs tests
- PR fail = no merge

## Deadline for revisit
2027-Q2
