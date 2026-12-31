from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List


class AgentBackupSystem:
    def __init__(self, backup_dir: str = ".backups") -> None:
        self.backup_dir = Path(backup_dir)
        self.backup_dir.mkdir(parents=True, exist_ok=True)

    def backup(self, agent_id: str, state: Dict[str, Any] | None = None) -> str:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S%f")
        backup_id = f"{agent_id}-{stamp}"
        payload = {
            "backup_id": backup_id,
            "agent_id": agent_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "state": state or {},
        }
        (self.backup_dir / f"{backup_id}.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return backup_id

    def restore(self, backup_id: str, target_env: str = "default") -> Dict[str, Any]:
        file_path = self.backup_dir / f"{backup_id}.json"
        if not file_path.exists():
            raise FileNotFoundError(f"Backup {backup_id} not found")
        data = json.loads(file_path.read_text(encoding="utf-8"))
        return {"restored_to_env": target_env, "backup": data}

    def list_backups(self, agent_id: str | None = None) -> List[str]:
        files = sorted(p.stem for p in self.backup_dir.glob("*.json"))
        if agent_id:
            return [f for f in files if f.startswith(f"{agent_id}-")]
        return files
