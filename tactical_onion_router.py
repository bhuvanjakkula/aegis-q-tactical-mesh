"""
Aegis-Q v4.0 Multi-Hop Tactical Onion Router (Nested AES-256-GCM Anonymity Circuit).
Wraps tactical C2 directives in layered cryptographic skins so intermediate relays
(Satellite -> Drone -> Submersible) only learn the immediate next hop and cannot
correlate origin, destination, or payload under SIGINT traffic analysis.
"""

import json
import os
from typing import Dict, List, Tuple
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class TacticalOnionRouter:
    """
    Constructs and peels multi-hop AES-256-GCM onion packets across tactical mesh nodes.
    """

    def __init__(self):
        self.node_keys: Dict[str, bytes] = {}

    def register_relay_node(self, node_id: str, symmetric_key: bytes = None) -> bytes:
        key = symmetric_key or os.urandom(32)
        if len(key) != 32:
            raise ValueError("Relay key must be 32 bytes (AES-256).")
        self.node_keys[node_id] = key
        return key

    def build_onion(self, route: List[str], payload: bytes) -> bytes:
        """
        Encrypts payload from exit node backwards to entry node.
        Each layer contains JSON header {next_hop, inner_hex} authenticated via AES-256-GCM.
        """
        if not route:
            raise ValueError("Onion route must contain at least one hop.")

        current_blob = payload
        next_hop = "FINAL_DESTINATION"

        for node_id in reversed(route):
            if node_id not in self.node_keys:
                raise KeyError(f"Relay node '{node_id}' is not registered.")
            key = self.node_keys[node_id]
            nonce = os.urandom(12)
            envelope = json.dumps(
                {
                    "hop": node_id,
                    "next_hop": next_hop,
                    "data_hex": current_blob.hex(),
                }
            ).encode("utf-8")
            aad = f"AEGIS_ONION_V4:{node_id}".encode("utf-8")
            ct = AESGCM(key).encrypt(nonce, envelope, aad)
            current_blob = nonce + ct
            next_hop = node_id

        return current_blob

    def peel_layer(self, node_id: str, onion_bytes: bytes) -> Tuple[str, bytes]:
        """
        Peels exactly one cryptographic layer at `node_id`.
        Returns (next_hop, inner_bytes).
        """
        if node_id not in self.node_keys:
            raise KeyError(f"Relay node '{node_id}' is not registered.")
        if len(onion_bytes) < 28:
            raise ValueError("Truncated onion packet.")

        key = self.node_keys[node_id]
        nonce = onion_bytes[:12]
        ct = onion_bytes[12:]
        aad = f"AEGIS_ONION_V4:{node_id}".encode("utf-8")
        plaintext = AESGCM(key).decrypt(nonce, ct, aad)
        envelope = json.loads(plaintext.decode("utf-8"))
        return envelope["next_hop"], bytes.fromhex(envelope["data_hex"])

    def traverse_circuit(self, route: List[str], payload: bytes) -> Dict:
        """
        Builds and traverses an entire onion circuit, returning hop-by-hop telemetry
        showing ciphertext size shrinking at each relay peel.
        """
        onion = self.build_onion(route, payload)
        initial_size = len(onion)
        hops_log = []

        blob = onion
        for hop in route:
            in_size = len(blob)
            next_hop, blob = self.peel_layer(hop, blob)
            hops_log.append(
                {
                    "relay": hop,
                    "next_hop": next_hop,
                    "in_bytes": in_size,
                    "out_bytes": len(blob),
                    "layer_peeled": True,
                }
            )

        return {
            "route": route,
            "initial_onion_bytes": initial_size,
            "final_payload": blob.decode("utf-8", errors="replace"),
            "final_bytes": len(blob),
            "hops": hops_log,
            "integrity_verified": blob == payload,
        }
