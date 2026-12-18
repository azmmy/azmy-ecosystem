import sys
from pathlib import Path

# إضافة مسار الـ Backbone
backbone_path = Path(__file__).parent.parent / "src" / "azmy" / "backbone_real"
sys.path.insert(0, str(backbone_path))

def test_health_monitor_agent_real():
    """اختبار يستدعي HealthMonitorAgent الحقيقي من Backbone."""
    try:
        from agents.monitoring.health_monitor_agent import HealthMonitorAgent
        
        # إنشاء الوكيل
        agent = HealthMonitorAgent(name="TestMonitor")
        
        # استدعاء check_system بدون arguments (optional)
        result = agent.check_system()
        
        # التحقق من المخرجات
        assert result is not None, "يجب أن يُرجع نتيجة"
        assert "healthy" in result, "يجب أن يحتوي على healthy"
        assert "timestamp" in result, "يجب أن يحتوي على timestamp"
        assert "metrics" in result, "يجب أن يحتوي على metrics"
        assert "uptime_seconds" in result, "يجب أن يحتوي على uptime_seconds"
        
        # التحقق من أن healthy هي boolean
        assert isinstance(result["healthy"], bool), "healthy يجب أن تكون boolean"
        
        print(f"\n✅ HealthMonitorAgent الحقيقي يعمل!")
        print(f"   - Healthy: {result['healthy']}")
        print(f"   - Uptime: {result['uptime_seconds']:.2f}s")
        print(f"   - Timestamp: {result['timestamp']}")
        
    except ImportError as e:
        print(f"\n⚠️  لم يتم استيراد HealthMonitorAgent: {e}")
        print("💡 قد يكون المسار مختلفاً أو BaseAgent غير موجود")
        pytest.skip("HealthMonitorAgent غير متاح")
    except Exception as e:
        print(f"\n❌ خطأ غير متوقع: {e}")
        raise

def test_agent_contract_validation():
    """اختبار نظام العقود من Backbone."""
    try:
        from agent_tools.agent_contract import AgentContract, ContractField
        
        # إنشاء عقد بسيط
        contract = AgentContract(
            tool_name="test_tool",
            input_schema=[
                ContractField(name="input_text", field_type="str", required=True),
                ContractField(name="count", field_type="int", required=False)
            ],
            output_schema=[
                ContractField(name="result", field_type="str", required=True)
            ]
        )
        
        # اختبار مدخلات صحيحة
        validated = contract.validate_input({"input_text": "مرحباً"})
        assert validated["input_text"] == "مرحباً"
        
        # اختبار مدخلات ناقصة (يجب أن يرفع خطأ)
        try:
            contract.validate_input({})
            assert False, "يجب أن يرفع ValueError"
        except ValueError as e:
            assert "Missing required fields" in str(e)
        
        print(f"\n✅ AgentContract يعمل بشكل صحيح!")
        print(f"   - Tool: {contract.tool_name}")
        print(f"   - Input fields: {len(contract.input_schema)}")
        
    except ImportError as e:
        print(f"\n⚠️  لم يتم استيراد AgentContract: {e}")
        pytest.skip("AgentContract غير متاح")
    except Exception as e:
        print(f"\n❌ خطأ غير متوقع: {e}")
        raise
