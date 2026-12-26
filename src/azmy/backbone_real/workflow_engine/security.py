"""كاشف الأسرار والبيانات الحساسة في ملفات n8n"""
import re
from dataclasses import dataclass
from typing import List, Dict, Any

@dataclass
class SecretFinding:
    node_name: str
    parameter_name: str
    parameter_value: str
    risk_level: str
    recommendation: str

class SecretsDetector:
    SECRET_PATTERNS = {
        "token": re.compile(r"(token|api[_-]?key|secret|password)", re.IGNORECASE),
        "placeholder": re.compile(r"^(hosturl|token|bucket|org)$", re.IGNORECASE)
    }
    
    def __init__(self):
        self.findings: List[SecretFinding] = []
    
    def detect(self, workflow_data: Dict[str, Any]) -> List[SecretFinding]:
        self.findings = []
        for node in workflow_data.get("nodes", []):
            node_name = str(node.get("name", "Unknown"))
            parameters = node.get("parameters", {})
            values_section = parameters.get("values", {})
            
            for item in values_section.get("string", []):
                param_name = str(item.get("name", ""))
                param_value = str(item.get("value", ""))
                
                for pattern_name, pattern in self.SECRET_PATTERNS.items():
                    if pattern.search(param_name) or pattern.search(param_value):
                        risk = "high" if pattern_name == "token" else "medium"
                        self.findings.append(SecretFinding(
                            node_name=node_name,
                            parameter_name=param_name,
                            parameter_value=param_value,
                            risk_level=risk,
                            recommendation=f"استبدل '{param_value}' بمتغير بيئة أو Secure Vault"
                        ))
                        break
        return self.findings
    
    def get_report(self) -> str:
        if not self.findings:
            return "✅ لم يتم اكتشاف أي أسرار أو بيانات حساسة."
        report = ["🚨 تقرير اكتشاف الأسرار:", "=" * 60]
        for f in self.findings:
            icon = "🔴" if f.risk_level == "high" else "🟡"
            report.append(f"{icon} عقدة: {f.node_name} | معامل: {f.parameter_name} | قيمة: {f.parameter_value}")
            report.append(f"   توصية: {f.recommendation}")
        return "\n".join(report)
