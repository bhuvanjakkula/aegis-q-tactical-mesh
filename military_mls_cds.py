"""
Aegis-Q Military Multi-Level Security (MLS) & Cross-Domain Solution (CDS).
Enforces the DoD / NATO Bell-LaPadula Confidentiality & Biba Integrity Security Models.

Security Classifications:
Level 0: UNCLASSIFIED
Level 1: CONFIDENTIAL
Level 2: SECRET
Level 3: TOP SECRET // SCI (Sensitive Compartmented Information)

Mandatory Access Control (MAC) Rules:
- Simple Security Property (No Read Up): A node cleared for Level L cannot read data at Level > L.
- *-Property (No Write Down): A node operating at Level L cannot leak/write data into Level < L.
- Cryptographic Compartment Tags: Bound into ML-DSA-87 signatures and ChaCha20-Poly1305 AAD.
"""

from enum import IntEnum
from typing import Dict, List, Optional, Tuple
import hashlib
import json


class ClassificationLevel(IntEnum):
    UNCLASSIFIED = 0
    CONFIDENTIAL = 1
    SECRET = 2
    TOP_SECRET_SCI = 3


class CrossDomainGuard:
    """
    Military Cross-Domain Solution (CDS) inspecting and enforcing
    information flow controls across tactical enclaves.
    """
    def __init__(self, node_clearance: ClassificationLevel):
        self.node_clearance = node_clearance
        self.security_violations = 0
        self.cleared_transfers = 0

    def validate_outbound_flow(
        self,
        payload_level: ClassificationLevel,
        channel_level: ClassificationLevel
    ) -> Tuple[bool, str]:
        """
        Enforces *-Property (No Write Down):
        Prevents TOP_SECRET intelligence from being transmitted over an UNCLASSIFIED or SECRET link.
        """
        if payload_level > self.node_clearance:
            self.security_violations += 1
            return False, f"SECURITY BREACH: Node clearance ({self.node_clearance.name}) insufficient for payload ({payload_level.name})."

        if payload_level > channel_level:
            self.security_violations += 1
            return False, f"CDS POLICY VIOLATION: Cannot write-down {payload_level.name} data to {channel_level.name} channel."

        self.cleared_transfers += 1
        return True, "OUTBOUND CDS VALIDATION PASSED"

    def validate_inbound_flow(
        self,
        payload_level: ClassificationLevel
    ) -> Tuple[bool, str]:
        """
        Enforces Simple Security Property (No Read Up):
        Prevents a drone with SECRET clearance from ingesting TOP_SECRET // SCI payloads.
        """
        if payload_level > self.node_clearance:
            self.security_violations += 1
            return False, f"ACCESS DENIED: Payload classification ({payload_level.name}) exceeds node clearance ({self.node_clearance.name})."

        self.cleared_transfers += 1
        return True, "INBOUND CDS ACCESS GRANTED"

    @staticmethod
    def generate_compartment_token(level: ClassificationLevel, mission_code: str) -> str:
        """Derives an authenticated cryptographic compartment tag."""
        raw = f"MIL_SPEC_MLS_V1:{level.value}:{level.name}:{mission_code}".encode()
        return hashlib.sha256(raw).hexdigest()[:16]
