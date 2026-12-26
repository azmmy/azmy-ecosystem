# Quick Start (English)

azmy-ecosystem==3.17.8 bundles `src/azmy/backbone_real` as regular package files inside the wheel (no symlinks, no Termux path leaks), while keeping lazy adapters and contract modules (`src/azmy/bridge`).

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

Note: `backbone_real` is bundled in `3.17.8+` wheels with fallback support for `backbone_agents`; tests still guard optional runtime environments explicitly.

## Bundled `backbone_real` (3.17.8+)

```bash
python3 -m pip install --upgrade "azmy-ecosystem==3.17.8"
python3 -c "import azmy, azmy.backbone_real; print(azmy.__version__, azmy.backbone_real.__file__)"
```
