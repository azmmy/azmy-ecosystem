"""Secure Wiping Utilities — DoD 5220.22-M compliant patterns."""
from __future__ import annotations

import os
import secrets
from pathlib import Path
from typing import Union


def secure_clear_buffer(buffer: Union[bytearray, memoryview]) -> None:
    """
    Securely clear a mutable buffer in memory using DoD 5220.22-M 3-pass pattern.
    Pass 1: 0x00, Pass 2: 0xFF, Pass 3: Random bytes.
    """
    if not isinstance(buffer, (bytearray, memoryview)):
        raise TypeError("Buffer must be bytearray or memoryview for secure clearing.")

    size = len(buffer)
    if size == 0:
        return

    # Pass 1: Zero out
    if isinstance(buffer, bytearray):
        for i in range(size):
            buffer[i] = 0x00
    else:
        buffer[:] = bytes(size)

    # Pass 2: Fill with 0xFF
    if isinstance(buffer, bytearray):
        for i in range(size):
            buffer[i] = 0xFF
    else:
        buffer[:] = bytes([0xFF] * size)

    # Pass 3: Random data
    random_data = secrets.token_bytes(size)
    if isinstance(buffer, bytearray):
        for i in range(size):
            buffer[i] = random_data[i]
    else:
        buffer[:] = random_data


def secure_wipe_file(file_path: Union[str, Path], passes: int = 3) -> None:
    """
    Securely wipe a file by overwriting its contents before deletion.
    Checks is_symlink() before resolve() and refuses symbolic links.
    """
    if passes < 1:
        raise ValueError("passes must be at least 1")

    raw_path = Path(file_path).expanduser()
    if raw_path.is_symlink():
        raise ValueError(f"Refusing to wipe symbolic link: {raw_path}")

    resolved_path = raw_path.resolve()
    if resolved_path.is_symlink() or not resolved_path.exists() or not resolved_path.is_file():
        return

    file_size = resolved_path.stat().st_size
    if file_size == 0:
        resolved_path.unlink()
        return

    with open(resolved_path, "r+b") as f:
        for pass_num in range(passes):
            f.seek(0)
            if pass_num == 0:
                # Pass 1: Zeros
                f.write(b"\x00" * file_size)
            elif pass_num == 1:
                # Pass 2: 0xFF
                f.write(b"\xFF" * file_size)
            else:
                # Pass 3+: Random data
                f.write(secrets.token_bytes(file_size))
            f.flush()
            os.fsync(f.fileno())

    # Final deletion
    resolved_path.unlink()
