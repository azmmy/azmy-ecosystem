from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

import pytest

BACKBONE_MODULES = [
    "azmy.backbone_real.aes",
    "azmy.backbone_real.crypto",
    "azmy.backbone_real.judge",
    "azmy.backbone_real.signing.code_signer",
    "azmy.backbone_real.signing.code_verifier",
]


def _repo_src_dir() -> Path:
    return Path(__file__).resolve().parents[1] / "src"


def test_backbone_real_imports_in_isolated_subprocess() -> None:
    """Verify all 5 backbone_real modules import cleanly when optional deps are absent."""
    snippet = """
import importlib
import sys

blocked_prefixes = ("Crypto", "purecrypt", "google")

class _BlockOptionalFinder:
    def find_spec(self, fullname, path, target=None):
        if fullname.startswith(blocked_prefixes):
            raise ModuleNotFoundError(f"Blocked optional dependency: {fullname}")
        return None

sys.meta_path.insert(0, _BlockOptionalFinder())

modules = [
    "azmy.backbone_real.aes",
    "azmy.backbone_real.crypto",
    "azmy.backbone_real.judge",
    "azmy.backbone_real.signing.code_signer",
    "azmy.backbone_real.signing.code_verifier",
]

for name in modules:
    sys.modules.pop(name, None)
    mod = importlib.import_module(name)
    assert mod is not None
"""
    env = {
        "PATH": "/usr/bin:/bin",
        "PYTHONNOUSERSITE": "1",
        "PYTHONPATH": str(_repo_src_dir()),
        "NO_COLOR": "1",
    }
    proc = subprocess.run(
        [sys.executable, "-c", snippet],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, (
        f"Isolated import check failed (rc={proc.returncode}).\n"
        f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    )


@pytest.mark.parametrize("module_name", BACKBONE_MODULES)
def test_backbone_real_module_import_with_monkeypatched_finder(
    monkeypatch: pytest.MonkeyPatch, module_name: str
) -> None:
    """Guard against accidental top-level optional imports inside the current process."""
    blocked_prefixes = ("Crypto", "purecrypt", "google")

    class _BlockOptionalFinder:
        def find_spec(self, fullname: str, path, target=None):
            if fullname.startswith(blocked_prefixes):
                raise ModuleNotFoundError(f"Blocked optional dependency: {fullname}")
            return None

    for key in list(sys.modules):
        if key == module_name or key.startswith(blocked_prefixes):
            monkeypatch.delitem(sys.modules, key, raising=False)

    finder = _BlockOptionalFinder()
    monkeypatch.setattr(sys, "meta_path", [finder, *sys.meta_path])

    mod = importlib.import_module(module_name)
    assert mod.__name__ == module_name


def test_lazy_callables_raise_actionable_import_error_when_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Ensure calling optional entrypoints surfaces clear installation guidance."""
    blocked_prefixes = ("Crypto", "purecrypt", "google")

    class _BlockOptionalFinder:
        def find_spec(self, fullname: str, path, target=None):
            if fullname.startswith(blocked_prefixes):
                raise ModuleNotFoundError(f"Blocked optional dependency: {fullname}")
            return None

    for key in list(sys.modules):
        if key.startswith(("azmy.backbone_real.", *blocked_prefixes)):
            monkeypatch.delitem(sys.modules, key, raising=False)

    monkeypatch.setattr(sys, "meta_path", [_BlockOptionalFinder(), *sys.meta_path])

    aes_mod = importlib.import_module("azmy.backbone_real.aes")
    with pytest.raises(ImportError, match="pycryptodome"):
        aes_mod.encrypt_data(b"payload", "secret")

    crypto_mod = importlib.import_module("azmy.backbone_real.crypto")
    with pytest.raises(ImportError, match="purecrypt"):
        crypto_mod.generate_keypair()

    signer_mod = importlib.import_module("azmy.backbone_real.signing.code_signer")
    sample_file = tmp_path / "sample.py"
    sample_file.write_text("print('hi')\n", encoding="utf-8")
    with pytest.raises(ImportError, match="purecrypt"):
        signer_mod.sign_code(sample_file, "AA==")
