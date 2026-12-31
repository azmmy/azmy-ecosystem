"""Read-only checks. This module NEVER writes to disk, NEVER deletes."""
from __future__ import annotations
import os
import re
import stat
from pathlib import Path
from typing import Iterator, Optional
from .models import Finding, Severity

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "__pycache__", ".pytest_cache",
    ".mypy_cache", ".ruff_cache", ".tox", ".nox", ".venv", "venv", "env",
    "dist", "build", "htmlcov", "recycle",
}
MAX_FILE_BYTES = 5 * 1024 * 1024
SCAN_EXTENSIONS = {
    ".py", ".js", ".ts", ".sh", ".bash", ".zsh",
    ".yaml", ".yml", ".json", ".toml", ".ini", ".cfg", ".conf",
    ".txt", ".md", ".env", ".envrc", ".sql", ".xml", ".properties",
}
SENSITIVE_FILE_PATTERNS = {
    "id_rsa": Severity.CRITICAL, "id_dsa": Severity.CRITICAL,
    "id_ecdsa": Severity.CRITICAL, "id_ed25519": Severity.CRITICAL,
    ".netrc": Severity.HIGH, ".pypirc": Severity.HIGH, ".npmrc": Severity.HIGH,
}
SECRET_PATTERNS = [
    ("sk-style-key", re.compile(r"sk-(?:proj|ant)-[A-Za-z0-9_\-]{20,}|sk-[A-Za-z0-9]{32,}"), Severity.CRITICAL),
    ("github-pat", re.compile(r"ghp_[A-Za-z0-9]{36}"), Severity.CRITICAL),
    ("github-oauth", re.compile(r"gho_[A-Za-z0-9]{36}"), Severity.CRITICAL),
    ("aws-access-key", re.compile(r"AKIA[0-9A-Z]{16}"), Severity.CRITICAL),
    ("private-key-pem", re.compile(r"-----BEGIN (RSA |EC |OPENSSH |DSA |PGP )?PRIVATE KEY-----"), Severity.CRITICAL),
    ("slack-token", re.compile(r"xox[baprs]-[A-Za-z0-9\-]{10,}"), Severity.HIGH),
    ("google-api-key", re.compile(r"AIza[0-9A-Za-z\-_]{35}"), Severity.HIGH),
]

# مفاتيح وهمية معروفة (من وثائق AWS الرسمية) — تُستثنى من الفحص
KNOWN_FAKE_PATTERNS = [
    re.compile(r"AKIAIOSFODNN7EXAMPLE"),
    re.compile(r"AKIAI44QH8DHBEXAMPLE"),
]


def _iter_files(root: Path) -> Iterator[Path]:
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            p = Path(dirpath) / fn
            try:
                if p.is_symlink() or not p.is_file():
                    continue
                yield p
            except OSError:
                continue


def _looks_scan_target(path: Path) -> bool:
    name = path.name
    if name == ".env" or name.startswith(".env."):
        return True
    return path.suffix.lower() in SCAN_EXTENSIONS


def _read_small(path: Path) -> Optional[str]:
    try:
        if path.stat().st_size > MAX_FILE_BYTES:
            return None
        return path.read_text(encoding="utf-8", errors="replace")
    except (OSError, UnicodeDecodeError):
        return None


def scan_secrets(root: Path) -> list[Finding]:
    out: list[Finding] = []
    for p in _iter_files(root):
        if not _looks_scan_target(p):
            continue
        text = _read_small(p)
        if text is None:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            for kind, pattern, sev in SECRET_PATTERNS:
                m = pattern.search(line)
                if not m:
                    continue
                frag = m.group(0)
                # استثناء المفاتيح الوهمية المعروفة (مثل أمثلة AWS الرسمية)
                if any(fp.search(frag) for fp in KNOWN_FAKE_PATTERNS):
                    continue
                redacted = frag[:6] + "*" * max(len(frag) - 6, 0)
                out.append(Finding(
                    severity=sev, category="secret",
                    title=f"Potential {kind} in file",
                    detail=f"matched {len(frag)} chars: {redacted}",
                    path=str(p.relative_to(root)), line=lineno,
                    remediation="Move to env var; rotate the credential if real.",
                ))
    return out


def scan_permissions(root: Path) -> list[Finding]:
    out: list[Finding] = []
    for p in _iter_files(root):
        try:
            mode = p.stat().st_mode
        except OSError:
            continue
        if mode & stat.S_IWOTH:
            rel = str(p.relative_to(root))
            out.append(Finding(
                severity=Severity.MEDIUM, category="permissions",
                title="World-writable file",
                detail=f"mode={oct(mode & 0o777)} — any user can modify",
                path=rel, remediation=f"chmod o-w {rel}",
            ))
    return out


def scan_symlinks(root: Path) -> list[Finding]:
    out: list[Finding] = []
    resolved_root = root.resolve()
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in list(filenames) + list(dirnames):
            p = Path(dirpath) / name
            if not p.is_symlink():
                continue
            rel = str(p.relative_to(root))
            try:
                target = p.resolve(strict=False)
            except (OSError, RuntimeError):
                out.append(Finding(
                    severity=Severity.HIGH, category="symlink",
                    title="Unresolvable symlink",
                    detail="cannot resolve symlink target",
                    path=rel, remediation="Inspect with ls -l and remove if untrusted.",
                ))
                continue
            try:
                target.relative_to(resolved_root)
            except ValueError:
                out.append(Finding(
                    severity=Severity.HIGH, category="symlink",
                    title="Symlink points outside project",
                    detail=f"-> {target}", path=rel,
                    remediation="Replace with regular file or move target inside project.",
                ))
    return out


def scan_gitignore(root: Path) -> list[Finding]:
    out: list[Finding] = []
    ignored: set[str] = set()
    gi = root / ".gitignore"
    if gi.is_file():
        try:
            for line in gi.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    ignored.add(line.rstrip("/"))
        except OSError:
            pass

    def is_ignored(name: str) -> bool:
        for pat in ignored:
            if pat in (name, "*"):
                return True
            if pat.startswith("*.") and name.endswith(pat[1:]):
                return True
        return False

    for name in (".env", ".env.local", ".env.production",
                 "id_rsa", "id_ed25519", ".netrc", ".pypirc"):
        if (root / name).is_file() and not is_ignored(name):
            out.append(Finding(
                severity=Severity.HIGH, category="gitignore",
                title=f"Sensitive file not in .gitignore: {name}",
                detail=f"{name} exists at root and is not ignored",
                path=name,
                remediation=f"Add `{name}` to .gitignore; rotate if committed.",
            ))
    return out


def scan_sensitive_files(root: Path) -> list[Finding]:
    out: list[Finding] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            p = Path(dirpath) / fn
            rel = str(p.relative_to(root))
            for pat, sev in SENSITIVE_FILE_PATTERNS.items():
                hit = rel.endswith(pat) if "/" in pat else fn == pat
                if hit:
                    out.append(Finding(
                        severity=sev, category="sensitive_file",
                        title=f"Sensitive file matched: {pat}",
                        detail="file name is a known secret container",
                        path=rel, remediation="Remove from project or move outside; rotate credential.",
                    ))
    return out
