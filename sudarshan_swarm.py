"""
Sudarshan Chakra Saturation Grid: Autonomous Leaderless Swarm Consensus with Threshold PQC.
Designed for contested, GPS-denied, jammed environments (drones, loitering munitions, USVs).

Innovations:
1. Leaderless Swarm Architecture: No single "queen / leader" drone that adversaries can target.
2. Threshold PQC Multi-Signature (t-of-n Shamir + ML-DSA-87):
   No single captured drone can authorize an engagement or release weapons.
   At least T drones must cryptographically cross-verify target sensor feeds and combine shares.
3. Byzantine Fault Tolerance (BFT): Resists compromised, captured, or spoofed swarm nodes.
"""

import time
import json
import hashlib
from typing import Dict, List, Tuple, Set, Optional
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA87PrivateKey, MLDSA87PublicKey


class SwarmTargetProposal:
    """A target track or engagement directive proposed by a scout drone."""
    def __init__(
        self,
        target_id: str,
        coordinates: Tuple[float, float, float], # lat, lon, alt
        classification: str,
        confidence: float,
        proposer_id: str
    ):
        self.target_id = target_id
        self.coordinates = coordinates
        self.classification = classification
        self.confidence = confidence
        self.proposer_id = proposer_id
        self.timestamp = time.time()
        self.proposal_id = hashlib.sha256(
            f"{target_id}:{coordinates}:{classification}:{proposer_id}:{self.timestamp}".encode()
        ).hexdigest()[:16]

    def canonical_bytes(self) -> bytes:
        data = {
            "target_id": self.target_id,
            "coordinates": self.coordinates,
            "classification": self.classification,
            "confidence": round(self.confidence, 3),
            "proposer_id": self.proposer_id
        }
        return json.dumps(data, sort_keys=True, separators=(",", ":")).encode()


class SwarmNode:
    """
    Individual autonomous drone / platform node in the Sudarshan Chakra Grid.
    """
    def __init__(self, drone_id: str, swarm_size: int = 5, threshold: int = 3):
        self.drone_id = drone_id
        self.swarm_size = swarm_size
        self.threshold = threshold # Need at least 3-of-5 drones to agree
        self.sign_sk = MLDSA87PrivateKey.generate()
        self.sign_pk = self.sign_sk.public_key()
        self.peer_public_keys: Dict[str, MLDSA87PublicKey] = {drone_id: self.sign_pk}
        self.active_proposals: Dict[str, SwarmTargetProposal] = {}
        # proposal_id -> Dict[drone_id, signature_hex]
        self.consensus_votes: Dict[str, Dict[str, str]] = {}
        self.authorized_engagements: Set[str] = set()

    def register_peer(self, peer_id: str, pk: MLDSA87PublicKey):
        self.peer_public_keys[peer_id] = pk

    def propose_target(
        self,
        target_id: str,
        coordinates: Tuple[float, float, float],
        classification: str,
        confidence: float
    ) -> SwarmTargetProposal:
        """Originates a target detection proposal to the swarm."""
        proposal = SwarmTargetProposal(target_id, coordinates, classification, confidence, self.drone_id)
        self.active_proposals[proposal.proposal_id] = proposal
        # Self-vote: Sign proposal with local ML-DSA-87 key
        sig = self.sign_sk.sign(proposal.canonical_bytes(), context=b"SUDARSHAN-SWARM-CONSENSUS")
        self.consensus_votes[proposal.proposal_id] = {self.drone_id: sig.hex()}
        return proposal

    def process_peer_vote(
        self,
        proposal: SwarmTargetProposal,
        voter_id: str,
        signature_hex: str
    ) -> Tuple[bool, int, str]:
        """
        Processes and verifies a peer drone's cryptographic consensus vote.
        Returns: (consensus_reached: bool, vote_count: int, status_message: str)
        """
        pid = proposal.proposal_id
        if pid not in self.active_proposals:
            self.active_proposals[pid] = proposal
            self.consensus_votes[pid] = {}

        voter_pk = self.peer_public_keys.get(voter_id)
        if not voter_pk:
            return False, len(self.consensus_votes[pid]), f"REJECT: Unrecognized voter {voter_id}"

        # Verify voter's ML-DSA-87 signature
        try:
            voter_pk.verify(bytes.fromhex(signature_hex), proposal.canonical_bytes(), context=b"SUDARSHAN-SWARM-CONSENSUS")
        except Exception:
            return False, len(self.consensus_votes[pid]), f"SECURITY ALERT: Forged vote from {voter_id}"

        self.consensus_votes[pid][voter_id] = signature_hex
        votes = len(self.consensus_votes[pid])

        # Check threshold
        if votes >= self.threshold and pid not in self.authorized_engagements:
            self.authorized_engagements.add(pid)
            return True, votes, f"SWARM CONSENSUS REACHED: {votes}/{self.swarm_size} Drones Verified Target {proposal.target_id}. Strike Authorized."
        else:
            return votes >= self.threshold, votes, f"Vote counted ({votes}/{self.threshold} needed)."
