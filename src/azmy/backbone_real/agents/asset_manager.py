"""Digital Asset Manager wrapping external asset verification utilities."""
from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    from backbone_agents.assets import usb_loader
except ModuleNotFoundError:
    from azmy.backbone_real.assets import usb_loader


class DigitalAssetManager:
    """Manages loading and SHA-256 verification of assets from a base directory."""

    def __init__(self, base_dir: Path | str = Path(".")) -> None:
        self.base_dir = Path(base_dir)
        self.manifest: dict[str, Any] = {}

    def load_manifest(self, manifest_path: Path | str) -> dict[str, Any]:
        self.manifest = usb_loader.load_manifest(Path(manifest_path))
        return self.manifest

    def verify_asset(self, asset_path: Path | str, expected_sha256: str) -> bool:
        return usb_loader.verify_asset(Path(asset_path), expected_sha256)

    def verify_all(self, base_dir: Path | str | None = None) -> list[dict[str, Any]]:
        target_dir = Path(base_dir) if base_dir is not None else self.base_dir
        return usb_loader.verify_all_assets(self.manifest, target_dir)

    def list_assets(self) -> list[dict[str, Any]]:
        return list(self.manifest.get("assets", []))

    def get_verified_asset_path(self, name: str, base_dir: Path | str | None = None) -> Path:
        target_dir = Path(base_dir) if base_dir is not None else self.base_dir
        for asset in self.manifest.get("assets", []):
            if asset.get("name") == name:
                rel_path = asset.get("path", "")
                expected = asset.get("sha256", "")
                full_path = target_dir / rel_path
                if not self.verify_asset(full_path, expected):
                    raise ValueError(f"Asset checksum/file verification failed for: {name}")
                return full_path
        raise KeyError(f"Asset not found in manifest: {name}")
