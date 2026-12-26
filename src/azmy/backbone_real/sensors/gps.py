"""GPS abstraction — v8.2 (Sovereign Tactical OS).

On Android/Termux: uses termux-location.
On Linux/PC: can parse NMEA sentences from a file or serial source.
"""
from __future__ import annotations
import json
import subprocess
import logging
import shutil

logger = logging.getLogger(__name__)
from pathlib import Path


class GPS:
    """Simple GPS abstraction with NMEA fallback."""

    def __init__(self, nmea_source: str | None = None):
        self.nmea_source = nmea_source

    def read(self) -> dict | None:
        """Read GPS data (unified interface)."""
        if self.nmea_source:
            return self._read_nmea_file()
        return self.get_location()

    def get_location(self) -> dict | None:
        """Read GPS via termux-location (Android)."""
        if shutil.which("termux-location"):
            try:
                out = subprocess.run(
                    ["termux-location", "-p", "gps"],
                    check=True, capture_output=True, text=True, timeout=10
                )
                return json.loads(out.stdout)
            except Exception:
                return None
        return None

    def _read_nmea_file(self) -> dict | None:
        """Read the last valid location from an NMEA file."""
        path = Path(self.nmea_source)
        if not path.is_file():
            return None
        try:
            lines = path.read_text(encoding="utf-8").strip().split("\n")
            for line in reversed(lines):
                parsed = self.parse_nmea(line)
                if parsed:
                    return parsed
        except Exception as exc:
            logger.debug("NMEA read failed: %s", exc)
            return None
        return None

    def parse_nmea(self, sentence: str) -> dict | None:
        """Parse a single NMEA sentence (GGA or RMC)."""
        try:
            if not sentence.startswith("$"):
                return None
            parts = sentence.strip().split(",")
            if parts[0] in ("$GPGGA", "$GNGGA"):
                if len(parts) >= 10 and parts[2] and parts[4]:
                    return {
                        "source": "nmea_gga",
                        "lat": self._nmea_to_dd(parts[2], parts[3]),
                        "lon": self._nmea_to_dd(parts[4], parts[5]),
                        "alt": float(parts[9]) if parts[9] else None,
                    }
            elif parts[0] in ("$GPRMC", "$GNRMC"):
                if len(parts) >= 7 and parts[2] == "A" and parts[3] and parts[5]:
                    return {
                        "source": "nmea_rmc",
                        "lat": self._nmea_to_dd(parts[3], parts[4]),
                        "lon": self._nmea_to_dd(parts[5], parts[6]),
                    }
        except (ValueError, IndexError):
            pass
        return None

    @staticmethod
    def _nmea_to_dd(val: str, hemi: str) -> float:
        """Convert NMEA ddmm.mmmm to decimal degrees."""
        if not val:
            return 0.0
        dot = val.find(".")
        deg_len = dot - 2 if dot > 2 else 2
        deg = float(val[:deg_len])
        mins = float(val[deg_len:])
        dd = deg + (mins / 60.0)
        if hemi in ("S", "W"):
            dd = -dd
        return round(dd, 6)
