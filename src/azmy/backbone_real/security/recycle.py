"""Quarantine Manager — Secure isolation and delayed destruction of sensitive artifacts."""
from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Union
from .secure_wipe import secure_wipe_file


class QuarantineManager:
    def __init__(self, quarantine_dir: str = "~/.backbone/recycle"):
        raw_q = Path(quarantine_dir).expanduser()
        if raw_q.is_symlink():
            raise ValueError(f"Quarantine directory cannot be a symbolic link: {raw_q}")
        self.quarantine_dir = raw_q.resolve()
        self.quarantine_dir.mkdir(parents=True, exist_ok=True)
        # Restrict permissions to owner only (rwx------)
        os.chmod(self.quarantine_dir, 0o700)

    def isolate(self, source_path: Union[str, Path], reason: str = "security_policy") -> Path:
        """Move a regular non-symlink file to quarantine securely."""
        raw_src = Path(source_path).expanduser()
        if raw_src.is_symlink():
            raise ValueError(f"Refusing to isolate symbolic link: {raw_src}")
        if not raw_src.exists():
            raise FileNotFoundError(f"Source file not found: {raw_src}")
        if not raw_src.is_file():
            raise ValueError(f"Can only isolate regular files: {raw_src}")

        src = raw_src.resolve()
        if src.is_symlink() or not src.is_file():
            raise ValueError(f"Resolved source must be a regular non-symlink file: {src}")

        dest = self.quarantine_dir / f"{src.name}.quarantined"
        counter = 1
        while dest.exists() or dest.is_symlink():
            dest = self.quarantine_dir / f"{src.name}.quarantined.{counter}"
            counter += 1

        if not dest.resolve().is_relative_to(self.quarantine_dir):
            raise ValueError("Destination escapes quarantine directory.")

        shutil.move(str(src), str(dest))

        log_file = self.quarantine_dir / "quarantine.log"
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"QUARANTINED: {src.name} -> {dest.name} | Reason: {reason}\n")

        return dest

    def purge(self, target_path: Union[str, Path]) -> None:
        """Securely wipe and delete a quarantined file within quarantine_dir."""
        raw_target = Path(target_path).expanduser()
        if raw_target.is_symlink():
            raise ValueError(f"Refusing to purge symbolic link: {raw_target}")

        path = raw_target.resolve()
        if not path.is_relative_to(self.quarantine_dir):
            raise ValueError("Can only purge files within the quarantine directory.")

        if path.exists() and path.is_file():
            secure_wipe_file(path, passes=3)
