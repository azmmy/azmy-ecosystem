"""الموزع الذكي — تصنيف وتوجيه الملفات والأنابيب بذكاء."""
from __future__ import annotations
import importlib.util
from pathlib import Path
from typing import Dict, Any

class SmartPlacer:
    def __init__(self, project_dir: Path):
        self.project_dir = Path(project_dir)
        self._available_tools = self._discover_tools()

    def _discover_tools(self) -> Dict[str, bool]:
        tools = ['black', 'flake8', 'mypy', 'bandit', 'pytest']
        return {t: importlib.util.find_spec(t) is not None for t in tools}

    def route_file(self, filename: str, content: str) -> Path:
        if filename.startswith('test_') or filename.endswith('_test.py'):
            target_dir = self.project_dir / 'tests'
        elif filename.endswith(('.py', '.pyx')):
            target_dir = self.project_dir / 'src'
        else:
            target_dir = self.project_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / filename
        target_path.write_text(content, encoding='utf-8')
        return target_path

    def process_new_code(self, filename: str, content: str) -> Dict[str, Any]:
        target_path = self.route_file(filename, content)
        results = {'file': str(target_path), 'pipelines': {}}
        
        if self._available_tools.get('black'):
            try:
                from backbone_agents.pipelines import FormatPipeline
            except ModuleNotFoundError:
                from azmy.backbone_real.pipelines import FormatPipeline
            results['pipelines']['format'] = FormatPipeline.run(target_path).status
        
        if self._available_tools.get('flake8'):
            try:
                from backbone_agents.pipelines import LintPipeline
            except ModuleNotFoundError:
                from azmy.backbone_real.pipelines import LintPipeline
            results['pipelines']['lint'] = LintPipeline.run(target_path).status
        
        try:
            from backbone_agents.pipelines import TestPipeline
        except ModuleNotFoundError:
            from azmy.backbone_real.pipelines import TestPipeline
        results['pipelines']['test'] = TestPipeline.run(project_dir=self.project_dir, timeout=30).status
        
        results['success'] = all(s in ('ok', 'tool_missing') for s in results['pipelines'].values())
        return results
