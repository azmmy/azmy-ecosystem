"""تطبيق FastAPI الرئيسي لـ Backbone Agents."""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Any, Dict, Optional

import sys
from pathlib import Path as P


def _ensure_src_on_path() -> None:
    src_dir = str(P(__file__).resolve().parent.parent.parent)
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)


def _create_agent(agent_key: str):
    key = agent_key.lower()
    if key == "video":
        from backbone_agents.agents.specialists import VideoAgent

        return VideoAgent()
    if key == "audio":
        from backbone_agents.agents.specialists import AudioAgent

        return AudioAgent()
    if key == "vision":
        from backbone_agents.agents.specialists import VisionAgent

        return VisionAgent()
    if key == "pdf":
        from backbone_agents.agents.specialists import PDFAgent

        return PDFAgent()
    if key == "xray":
        from backbone_agents.agents.patterns import XRayAgent

        return XRayAgent()
    if key == "thermal":
        from backbone_agents.agents.patterns import ThermalSensorAgent

        return ThermalSensorAgent()
    if key == "investment":
        from backbone_agents.agents.patterns import InvestmentAgent

        return InvestmentAgent()
    if key == "contract":
        from backbone_agents.agents.patterns import ContractAgent

        return ContractAgent()
    return None

app = FastAPI(
    title="Backbone Agents API",
    description="واجهة برمجة تطبيقات للوكلاء الذكيين المتخصصين",
    version="3.13.0"
)

class ProcessRequest(BaseModel):
    item: str
    task: str = "analyze"
    agent_type: str  # video, audio, vision, pdf, xray, thermal, investment, contract

@app.post("/process")
async def process_item(request: ProcessRequest) -> Dict[str, Any]:
    """معالجة عنصر باستخدام الوكيل المختص."""
    agent = _create_agent(request.agent_type)
    if not agent:
        raise HTTPException(status_code=400, detail=f"نوع الوكيل غير مدعوم: {request.agent_type}")
    
    try:
        result = agent.process(request.item, request.task)
        return {"success": True, "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    """فحص شامل لصحة النظام."""
    from backbone_agents.agents.monitoring.health_monitor_agent import HealthMonitorAgent
    
    monitor = HealthMonitorAgent()
    report = monitor.check_system({"status": "healthy"})
    
    return {
        "status": "healthy" if report["healthy"] else "unhealthy",
        "timestamp": report["timestamp"],
        "uptime_seconds": report["uptime_seconds"],
        "metrics": report["metrics"],
        "workflow_count": report["workflow_count"],
        "error_count": report["error_count"],
        "specialist_calls": report["specialist_calls"],
        "agents_loaded": 8,
    }

@app.get("/health/detailed")
async def detailed_health_check():
    """تقرير صحة مفصل."""
    from backbone_agents.agents.monitoring.health_monitor_agent import HealthMonitorAgent
    
    monitor = HealthMonitorAgent()
    return monitor.check_system({"status": "healthy"})
