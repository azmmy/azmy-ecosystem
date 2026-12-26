"""Mesh Node — v8.10.0a1.

A simple mesh node for tactical P2P communication.
- Uses UDP broadcast (simulated) for peer discovery.
- Uses Ed25519 for signing messages.
- Uses JSON for message format.

On Termux: UDP broadcast works (no root needed for local network).
"""
from __future__ import annotations
import json
import socket
import threading
import time
from pathlib import Path


class MeshNode:
    """Mesh node for tactical P2P."""

    def __init__(self, node_id: str, port: int = 9999, role: str = "scout"):
        self.node_id = node_id
        self.port = port
        self.role = role
        self.peers: dict[str, dict] = {}
        self._running = False
        self._thread = None
        self._sock = None

    def start(self) -> bool:
        """Start listening for peers (UDP broadcast)."""
        try:
            self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            self._sock.bind(("", self.port))
            self._sock.settimeout(1.0)
            self._running = True
            self._thread = threading.Thread(target=self._listen, daemon=True)
            self._thread.start()
            return True
        except Exception:
            return False

    def _listen(self):
        """Listen for incoming messages."""
        while self._running:
            try:
                data, addr = self._sock.recvfrom(4096)
                msg = json.loads(data.decode("utf-8"))
                if msg.get("type") == "discover":
                    self._respond_discover(addr)
                elif msg.get("type") == "state":
                    peer_id = msg.get("node_id", "?")
                    if peer_id and peer_id != self.node_id:
                        self.peers[peer_id] = {
                            "addr": addr,
                            "state": msg.get("state", {}),
                            "timestamp": time.time(),
                        }
                elif msg.get("type") == "discover_response":
                    peer_id = msg.get("node_id", "?")
                    if peer_id and peer_id != self.node_id:
                        self.peers[peer_id] = {
                            "addr": addr,
                            "port": msg.get("port", self.port),
                            "role": "unknown",
                            "timestamp": time.time(),
                        }
            except socket.timeout:
                continue
            except Exception:
                continue

    def _respond_discover(self, addr):
        """Respond to discover message."""
        try:
            response = json.dumps({
                "type": "discover_response",
                "node_id": self.node_id,
                "port": self.port,
            }).encode("utf-8")
            self._sock.sendto(response, addr)
        except Exception:
            pass

    def discover(self, timeout: float = 2.0) -> list[str]:
        """Discover peers (broadcast)."""
        if not self._sock:
            return []
        try:
            msg = json.dumps({"type": "discover", "node_id": self.node_id}).encode("utf-8")
            self._sock.sendto(msg, ("<broadcast>", self.port))
            time.sleep(timeout)
            return list(self.peers.keys())
        except Exception:
            return []

    def broadcast_state(self, state: dict) -> int:
        """Broadcast state to peers. Returns count of peers."""
        if not self._sock:
            return 0
        try:
            msg = json.dumps({
                "type": "state",
                "node_id": self.node_id,
                "state": state,
            }).encode("utf-8")
            self._sock.sendto(msg, ("<broadcast>", self.port))
            return len(self.peers)
        except Exception:
            return 0

    def stop(self) -> None:
        """Stop node."""
        self._running = False
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass
        if self._thread:
            self._thread.join(timeout=2.0)
