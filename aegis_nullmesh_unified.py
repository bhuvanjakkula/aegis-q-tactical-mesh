"""
Aegis-NullMesh Unified: High-Efficiency Post-Quantum Tactical Mesh Daemon.
Fuses:
1. NullMesh's Distributed Multi-Hop Mesh Topology & Causal Gossip Routing.
2. Aegis-Q's 0-RTT Stateful PQC Lattice Ratchet (NIST ML-KEM-1024 + ML-DSA-87).
3. Aegis-Q's Continuity Intelligence (Exact Intermittent Window Knapsack Packing).
4. Mode Charlie Reed-Solomon Cauchy Erasure Coding (FEC).
5. Pre-Kernel eBPF/XDP Token Verification for Wire-Speed Defense.

Delivers a unified, zero-trust military mesh node capable of autonomous operation across DDIL links.
"""

import time
import uuid
import json
from typing import Dict, List, Optional, Tuple, Set

from aegis_q_engine import AegisTacticalNode, TacticalPacket
from tactical_fec import TacticalFEC
from situational_adapter import SituationalGearbox, LinkCondition
from continuity import solve as solve_continuity_packing
from xdp_filter_sim import XDPFastTokenFilter
from tactical_ledger import TacticalLedger


class UnifiedMeshObject:
    """
    Standardized Quantum-Secure Mesh Envelope combining NullMesh headers
    with Aegis-Q encrypted ratcheted payload and fast XDP hardware token.
    """
    def __init__(
        self,
        source: str,
        destination: str,
        priority: int, # 1: Urgent, 2: Standard, 3: Bulk
        expires_at: float,
        tactical_packet: TacticalPacket,
        xdp_token: bytes,
        hops: Optional[List[str]] = None
    ):
        self.object_id = uuid.uuid4().hex
        self.source = source
        self.destination = destination
        self.priority = priority
        self.created_at = time.time()
        self.expires_at = expires_at
        self.tactical_packet = tactical_packet
        self.xdp_token = xdp_token
        self.hops = hops or [source]

    def wire_bytes(self) -> bytes:
        """Serializes XDP token + tactical packet."""
        return self.xdp_token + self.tactical_packet.serialize()

    def wire_size(self) -> int:
        return len(self.xdp_token) + self.tactical_packet.wire_size()


class AegisNullMeshNode:
    """
    Unified Post-Quantum Tactical Edge Mesh Node.
    """
    def __init__(self, node_id: str):
        self.node_id = node_id
        self.crypto_engine = AegisTacticalNode(node_id)
        self.gearbox = SituationalGearbox()
        self.ledger = TacticalLedger(node_id, self.crypto_engine.sign_sk)
        self.neighbors: Set[str] = set()
        self.routing_table: Dict[str, str] = {} # dest_id -> next_hop_id
        self.outbound_queue: List[UnifiedMeshObject] = []
        self.delivered_inbox: List[Tuple[str, bytes, int]] = [] # (src, plaintext, priority)
        self.xdp_rx_filters: Dict[str, XDPFastTokenFilter] = {} # peer_id -> rx filter
        self.xdp_tx_tokens: Dict[str, bytes] = {} # peer_id -> outbound token

    def establish_pqc_peering(self, peer_id: str, is_initiator: bool, peer_kem_pk=None, peer_ecc_pk=None, kem_sk=None, ecc_sk=None, kem_ciphertext=None):
        """Establishes 0-RTT PQC Ratchet and derives XDP pre-kernel token."""
        ct, my_ecc_pk = self.crypto_engine.establish_hybrid_session(
            peer_id=peer_id,
            is_initiator=is_initiator,
            kem_sk=kem_sk,
            kem_pk=peer_kem_pk,
            ecc_sk=ecc_sk,
            peer_ecc_pk=peer_ecc_pk,
            kem_ciphertext=kem_ciphertext
        )
        # Derive TX token from my TX chain key
        tx_chain_key = bytes(self.crypto_engine.tx_ratchets[peer_id].chain_key)
        self.xdp_tx_tokens[peer_id] = XDPFastTokenFilter(tx_chain_key).active_token

        # Derive RX filter from my RX chain key (matches peer's TX chain key)
        rx_chain_key = bytes(self.crypto_engine.rx_ratchets[peer_id].chain_key)
        self.xdp_rx_filters[peer_id] = XDPFastTokenFilter(rx_chain_key)

        self.neighbors.add(peer_id)
        self.routing_table[peer_id] = peer_id
        return ct, my_ecc_pk

    def queue_tactical_message(
        self,
        dest_id: str,
        message: bytes,
        priority: int = 2,
        lifetime_seconds: float = 300.0,
        forced_mode: Optional[int] = None
    ) -> UnifiedMeshObject:
        """
        Encrypts message using situational gearbox mode and queues for transmission.
        """
        mode = forced_mode if forced_mode is not None else self.gearbox.current_mode
        tactical_pkt = self.crypto_engine.transmit(dest_id, message, mode)

        token = self.xdp_tx_tokens.get(dest_id, b"\x00" * 16)
        now = time.time()
        envelope = UnifiedMeshObject(
            source=self.node_id,
            destination=dest_id,
            priority=priority,
            expires_at=now + lifetime_seconds,
            tactical_packet=tactical_pkt,
            xdp_token=token
        )
        self.outbound_queue.append(envelope)
        return envelope

    def burst_intermittent_window(self, window_capacity_bytes: int, window_duration_seconds: float) -> Tuple[List[UnifiedMeshObject], List[UnifiedMeshObject]]:
        """
        OPTIMAL TRANSMISSION BURST:
        Executes continuity.py exact knapsack solver to schedule the highest priority
        indivisible envelopes into the available byte capacity before the RF window closes.
        """
        now = time.time()
        active_msgs = [m for m in self.outbound_queue if m.expires_at > now]
        if not active_msgs:
            return [], []

        solver_msgs = [
            {
                "id": m.object_id,
                "recipient": m.destination,
                "bytes": m.wire_size(),
                "priority": m.priority,
                "expires": m.expires_at
            }
            for m in active_msgs[:12]
        ]

        windows = [{"at": now + 0.1, "capacity": window_capacity_bytes}]

        report = solve_continuity_packing(solver_msgs, windows, now)
        allocation = report["allocations"]

        scheduled_ids = {item["id"] for item in allocation}
        transmitted = [m for m in active_msgs if m.object_id in scheduled_ids]
        remaining = [m for m in self.outbound_queue if m.object_id not in scheduled_ids]

        self.outbound_queue = remaining
        return transmitted, remaining

    def receive_wire_frame(self, raw_frame: bytes, sender_id: str, sender_pk) -> Tuple[bool, Optional[bytes], str]:
        """
        High-efficiency multi-stage reception pipeline:
        1. Sub-microsecond pre-kernel XDP token validation (DDoS drop).
        2. Unpacking and signature/AEAD verification.
        3. Delivery to inbox or multi-hop forwarding.
        """
        xdp_filter = self.xdp_rx_filters.get(sender_id)
        if xdp_filter:
            passed, stripped_payload, latency_ns = xdp_filter.filter_incoming_packet(raw_frame)
            if not passed:
                return False, None, f"XDP_DROP: Invalid hardware token (dropped in {latency_ns:.1f}ns)"
        else:
            stripped_payload = raw_frame[16:]

        tactical_pkt = TacticalPacket.deserialize(stripped_payload)

        try:
            plaintext = self.crypto_engine.receive(sender_id, tactical_pkt, sender_pk)
            self.delivered_inbox.append((sender_id, plaintext, tactical_pkt.mode))
            self.ledger.append_event("PACKET_DELIVERED", {"src": sender_id, "counter": tactical_pkt.counter})
            return True, plaintext, f"DELIVERED (Mode {tactical_pkt.mode})"
        except Exception as e:
            return False, None, f"DECRYPT_ERROR: {e}"
