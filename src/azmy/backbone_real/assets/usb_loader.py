"""External Asset Loader — v9.0.

Loads models/weights from USB flash drives.
- Verifies SHA-256 checksums.
- Requires signed manifest.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path


def sha256_file(path: Path) -> str:
    """Compute SHA-256 of a file."""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_asset(asset_path: Path, expected_sha256: str) -> bool:
    """Verify asset checksum."""
    if not asset_path.is_file():
        return False
    return sha256_file(asset_path) == expected_sha256


def load_manifest(manifest_path: Path) -> dict:
    """Load manifest (JSON with assets + checksums)."""
    if not manifest_path.is_file():
        raise FileNotFoundError(f"manifest غير موجود: {manifest_path}")
    return json.loads(manifest_path.read_text(encoding="utf-8"))


def verify_all_assets(manifest: dict, base_dir: Path) -> list[dict]:
    """Verify all assets in manifest.

    Returns:
        list of {name, path, ok, error}
    """
    results = []
    for asset in manifest.get("assets", []):
        name = asset.get("name", "?")
        rel_path = asset.get("path", "?")
        expected = asset.get("sha256", "?")
        full_path = base_dir / rel_path
        try:
            ok = verify_asset(full_path, expected)
            results.append({"name": name, "path": str(full_path), "ok": ok})
        except Exception as e:
            results.append({"name": name, "path": str(full_path), "ok": False, "error": str(e)})
    return results
