import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
_bb = Path(__file__).parent.parent / "src" / "azmy" / "backbone_real"


def _bb_has(rel):
    return _bb.is_dir() and (_bb / rel).exists()


needs_bb_health = pytest.mark.skipif(
    not _bb_has("agents/monitoring/health_monitor_agent.py"),
    reason="Real Backbone not on this runner (symlink is local-only)",
)

needs_bb_contract = pytest.mark.skipif(
    not _bb_has("agent_tools/agent_contract.py"),
    reason="Real Backbone not on this runner (symlink is local-only)",
)


@needs_bb_health
def test_health_monitor_agent_real():
    import pytest

    pytest.importorskip("azmy.backbone_real")
    from azmy.backbone_real.agents.monitoring.health_monitor_agent import (
        HealthMonitorAgent,
    )

    agent = HealthMonitorAgent(name="TestMonitor")
    result = agent.check_system()
    assert result is not None
    assert "healthy" in result
    assert isinstance(result["healthy"], bool)
    print(f"\n✅ HealthMonitorAgent real: healthy={result['healthy']}")


@needs_bb_contract
def test_agent_contract_validation():
    from azmy.backbone_real.agent_tools.agent_contract import (
        AgentContract,
        ContractField,
    )

    contract = AgentContract(
        tool_name="test_tool",
        input_schema=[
            ContractField(name="input_text", field_type="str", required=True)
        ],
        output_schema=[ContractField(name="result", field_type="str", required=True)],
    )
    validated = contract.validate_input({"input_text": "مرحبا"})
    assert validated["input_text"] == "مرحبا"
    with pytest.raises(ValueError):
        contract.validate_input({})
    print("\n✅ AgentContract real validation works")
