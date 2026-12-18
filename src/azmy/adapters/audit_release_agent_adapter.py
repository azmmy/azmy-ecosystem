"""AuditReleaseAgent Adapter — توحيد run() → process() مع عزل."""
from typing import Dict, Any, Union
from pathlib import Path


class AuditReleaseAgentAdapter:
    """محول لـ AuditReleaseAgent من Backbone مع توحيد الواجهة."""
    
    def __init__(self):
        self._agent = None
        self._loaded = False
    
    def _lazy_load(self):
        """تحميل كسول لـ AuditReleaseAgent من Backbone."""
        if self._loaded:
            return
        try:
            from azmy.backbone_real.agents.specialists.audit_release_agent import AuditReleaseAgent
            self._agent = AuditReleaseAgent()
        except Exception as e:
            self._agent = None
            self._load_error = str(e)
        self._loaded = True
    
    def process(self, request: Union[str, Dict[str, Any]], task: str = "audit") -> Dict[str, Any]:
        """
        معالجة طلب تدقيق — واجهة موحدة مع AZMY.
        
        Args:
            request: مسار المشروع أو وصف التدقيق
            task: المهمة (audit, scan, gate)
        
        Returns:
            Dict مع نتائج التدقيق + backbone_linked
        """
        self._lazy_load()
        
        if self._agent and hasattr(self._agent, 'run'):
            try:
                # توحيد run() → process()
                result = self._agent.run(request)
                
                # تحويل AuditReport إلى Dict
                if hasattr(result, '__dict__'):
                    result_dict = result.__dict__
                else:
                    result_dict = {'report': str(result)}
                
                result_dict['backbone_linked'] = True
                return result_dict
            except Exception as e:
                return {
                    'error': str(e),
                    'backbone_linked': True,
                    'fallback': True
                }
        
        return {
            'description': 'تدقيق إطلاق (fallback)',
            'task': task,
            'backbone_linked': False
        }
