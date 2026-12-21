# Quick Start (English)

azmy-ecosystem keeps backbone_real isolated behind lazy adapters and contract modules (src/azmy/bridge).

## Environment & Tests
  python -m venv .venv && source .venv/bin/activate
  pip install -e ".[dev]"
  pytest -q -W ignore::DeprecationWarning

## Full Bridge Coverage
  pytest -q -W ignore::DeprecationWarning --cov=src/azmy/bridge --cov-report=term-missing

## Lazy Adapter Imports
  from azmy.adapters import (
      AudioAgentAdapter,
      VisionAgentAdapter,
      CodeAgentAdapter,
      AuditReleaseAgentAdapter,
      HealthMonitorAdapter,
      AgentContractAdapter,
  )

Note: Optional backbone_real integrations fail explicitly (ok: False or pytest.importorskip in tests) when absent.
