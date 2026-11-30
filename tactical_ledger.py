"""
Aegis-Q Tactical Ledger: Causal Disruption-Tolerant (CDT) Merkle-DAG Mission Log.
Designed for distributed battlefield consensus without centralized servers or internet connectivity.

Features:
1. Causal Vector Clocks: Eliminates reliance on GPS or system clocks (immune to GPS spoofing).
2. Merkle-DAG Event Chaining: Every mission event binds cryptographically to parent event digests.
3. Post-Quantum Identity Attestation: Every log entry is verifiable via ML-DSA-87 signatures.
4. Anti-Entropy Gossip Sync: Synchronizes missing mission data seamlessly when nodes reconnect after radio silence.
"""

import time
import json
import hashlib
from typing import Dict, List, Optional, Set
from cryptography.hazmat.primitives.asymmetric.mldsa import (
    MLDSA87PrivateKey, MLDSA87PublicKey
)
from cryptography.exceptions import InvalidSignature


class LedgerEvent:
    """
    Cryptographically sealed mission event in the Merkle-DAG.
    """
    def __init__(
        self,
        event_id: str,
        origin_node: str,
        vector_clock: Dict[str, int],
        parent_hashes: List[str],
        event_type: str,
        payload: Dict,
        timestamp: float,
        signature: Optional[str] = None
    ):
        self.event_id = event_id
        self.origin_node = origin_node
        self.vector_clock = vector_clock
        self.parent_hashes = parent_hashes
        self.event_type = event_type
        self.payload = payload
        self.timestamp = timestamp
        self.signature = signature

    def canonical_bytes(self) -> bytes:
        data = {
            "event_id": self.event_id,
            "origin_node": self.origin_node,
            "vector_clock": self.vector_clock,
            "parent_hashes": sorted(self.parent_hashes),
            "event_type": self.event_type,
            "payload": self.payload,
            "timestamp": round(self.timestamp, 3)
        }
        return json.dumps(data, sort_keys=True, separators=(",", ":")).encode()

    def compute_digest(self) -> str:
        return hashlib.sha256(self.canonical_bytes()).hexdigest()

    def sign(self, sign_sk: MLDSA87PrivateKey):
        sig_bytes = sign_sk.sign(self.canonical_bytes(), context=b"AEGIS-Q-LEDGER-EVENT")
        self.signature = sig_bytes.hex()

    def verify(self, sign_pk: MLDSA87PublicKey) -> bool:
        if not self.signature:
            return False
        try:
            sign_pk.verify(bytes.fromhex(self.signature), self.canonical_bytes(), context=b"AEGIS-Q-LEDGER-EVENT")
            return True
        except (InvalidSignature, ValueError):
            return False


class TacticalLedger:
    """
    Decentralized Causal Merkle-DAG Ledger on each tactical node.
    """
    def __init__(self, node_id: str, sign_sk: MLDSA87PrivateKey):
        self.node_id = node_id
        self.sign_sk = sign_sk
        self.sign_pk = sign_sk.public_key()
        self.events: Dict[str, LedgerEvent] = {} # digest -> event
        self.vector_clock: Dict[str, int] = {node_id: 0}
        self.dag_heads: Set[str] = set() # digests of tips of DAG

    def append_event(self, event_type: str, payload: Dict) -> LedgerEvent:
        """Originates a new local event, updates vector clock, and signs it."""
        self.vector_clock[self.node_id] = self.vector_clock.get(self.node_id, 0) + 1
        now = time.time()
        event_id = f"{self.node_id}:{self.vector_clock[self.node_id]}"
        parents = list(self.dag_heads)

        event = LedgerEvent(
            event_id=event_id,
            origin_node=self.node_id,
            vector_clock=dict(self.vector_clock),
            parent_hashes=parents,
            event_type=event_type,
            payload=payload,
            timestamp=now
        )
        event.sign(self.sign_sk)
        digest = event.compute_digest()

        self.events[digest] = event
        # Update DAG tips: remove parents, add this new digest
        for p in parents:
            self.dag_heads.discard(p)
        self.dag_heads.add(digest)
        return event

    def receive_event(self, event: LedgerEvent, sender_pk: MLDSA87PublicKey) -> bool:
        """Validates and incorporates an incoming event from another node."""
        digest = event.compute_digest()
        if digest in self.events:
            return True # already seen

        # Verify signature
        if not event.verify(sender_pk):
            print(f"[{self.node_id}] FORGERY ALERT: Invalid signature on event {event.event_id}")
            return False

        # Merge vector clocks (causal dominance)
        for nid, clock_val in event.vector_clock.items():
            self.vector_clock[nid] = max(self.vector_clock.get(nid, 0), clock_val)

        self.events[digest] = event
        # Update DAG heads
        for p in event.parent_hashes:
            self.dag_heads.discard(p)
        self.dag_heads.add(digest)
        return True

    def get_anti_entropy_delta(self, remote_heads: Set[str]) -> List[LedgerEvent]:
        """Calculates missing events to sync with a remote peer."""
        if remote_heads == self.dag_heads:
            return [] # fully in sync
        return list(self.events.values())
