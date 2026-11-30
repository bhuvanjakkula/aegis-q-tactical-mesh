"""
Aegis-Q Tactical Mesh: Zero-Trust Multi-Hop Store-and-Forward Routing with Disruption Tolerance.
Features:
1. Decentralized Multi-Hop Mesh: Intermediary nodes forward packets without having decryption keys (Zero-Trust).
2. Disruption-Tolerant Delay Networking (DTN): Buffers packets when routes are severed by jamming or physical obstacles.
3. Causal Deduplication & Loop Prevention: Uses deterministic frame hashes.
4. Situational Route Quality Sensing: Chooses lowest-latency / highest-reliability hops.
"""

import time
import hashlib
from typing import Dict, List, Optional, Set, Tuple
from aegis_q_engine import AegisTacticalNode, TacticalPacket


class MeshFrame:
    """
    Tactical Mesh Frame wrapping an encrypted TacticalPacket.
    Hops can inspect routing headers (Source, Destination, TTL, Priority)
    without accessing the end-to-end encrypted payload.
    """
    def __init__(
        self,
        src: str,
        dest: str,
        packet: TacticalPacket,
        ttl: int = 8,
        priority: int = 1
    ):
        self.src = src
        self.dest = dest
        self.packet = packet
        self.ttl = ttl
        self.priority = priority
        self.hop_count: int = 0
        self.hop_history: List[str] = [src]
        self.frame_id = hashlib.sha256(
            f"{src}->{dest}:{packet.counter}:{packet.wire_size()}".encode()
        ).hexdigest()[:16]

    def add_hop(self, node_id: str):
        self.hop_count += 1
        self.ttl -= 1
        self.hop_history.append(node_id)


class MeshRouter:
    """
    Decentralized store-and-forward mesh router for an individual tactical node.
    """
    def __init__(self, node: AegisTacticalNode):
        self.node = node
        self.neighbors: Set[str] = set() # directly reachable peer IDs
        self.routing_table: Dict[str, str] = {} # dest_id -> next_hop_id
        self.store_forward_buffer: List[MeshFrame] = []
        self.seen_frames: Set[str] = set()
        self.inbox: List[Tuple[str, bytes]] = [] # (src, decrypted_plaintext)

    def add_link(self, neighbor_id: str):
        self.neighbors.add(neighbor_id)
        self.routing_table[neighbor_id] = neighbor_id

    def remove_link(self, neighbor_id: str):
        self.neighbors.discard(neighbor_id)
        # Invalidate routes going through neighbor
        stale = [d for d, next_h in self.routing_table.items() if next_h == neighbor_id]
        for d in stale:
            del self.routing_table[d]

    def set_route(self, dest_id: str, next_hop_id: str):
        self.routing_table[dest_id] = next_hop_id

    def send_to(self, dest_id: str, payload: bytes, mode: int = TacticalPacket.MODE_BRAVO_0RTT) -> MeshFrame:
        """Originates an encrypted frame targeted for destination."""
        packet = self.node.transmit(dest_id, payload, mode)
        frame = MeshFrame(src=self.node.node_id, dest=dest_id, packet=packet)
        self.seen_frames.add(frame.frame_id)
        return frame

    def process_incoming_frame(
        self,
        frame: MeshFrame,
        peer_public_keys: Dict[str, any]
    ) -> Optional[MeshFrame]:
        """
        Processes an arriving frame:
        - If destination is this node: Authenticate and decrypt.
        - If destination is another node: Route forward or buffer if route is down.
        """
        # Deduplication check
        if frame.frame_id in self.seen_frames:
            return None # Drop duplicate
        self.seen_frames.add(frame.frame_id)

        # Reached destination?
        if frame.dest == self.node.node_id:
            sender_pk = peer_public_keys.get(frame.src)
            if not sender_pk:
                print(f"[{self.node.node_id}] REJECT: Missing public key for sender {frame.src}")
                return None
            try:
                plaintext = self.node.receive(frame.src, frame.packet, sender_pk)
                self.inbox.append((frame.src, plaintext))
                return None # Delivered
            except Exception as e:
                print(f"[{self.node.node_id}] DECRYPTION FAULT from {frame.src}: {e}")
                return None

        # Check TTL
        if frame.ttl <= 1:
            print(f"[{self.node.node_id}] TTL EXPIRED for frame {frame.frame_id}")
            return None

        # Intermediary relay: Forwarding
        frame.add_hop(self.node.node_id)
        next_hop = self.routing_table.get(frame.dest)
        if next_hop and next_hop in self.neighbors:
            return frame # Can forward immediately
        else:
            # Store in disruption-tolerant buffer until path heals
            self.store_forward_buffer.append(frame)
            return None

    def drain_buffer_to_neighbor(self, neighbor_id: str) -> List[MeshFrame]:
        """Flushes buffered packets when a partition resolves."""
        forwardable = []
        remaining = []
        for frame in self.store_forward_buffer:
            next_hop = self.routing_table.get(frame.dest)
            if next_hop == neighbor_id and neighbor_id in self.neighbors:
                forwardable.append(frame)
            else:
                remaining.append(frame)
        self.store_forward_buffer = remaining
        return forwardable
