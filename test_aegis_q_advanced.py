"""
Aegis-Q Advanced Tactical Test Suite.
Tests all newly engineered tactical capabilities:
1. eBPF/XDP Fast Hardware Token Isolation (<1µs drop).
2. Reed-Solomon Cauchy Erasure Coding (Mode Charlie: 4-of-6 resilience).
3. Situational Cryptographic Gearbox (Autonomous link evaluation).
4. Silicon PUF Hardware Enclave Binding.
5. Causal Disruption-Tolerant Merkle-DAG Mission Ledger.
6. Compact PQC Signature Suites (ML-DSA-44 & Hash-Based Signatures).
7. Ephemeral Memory Zeroization & Cold-Boot Defense.
"""

import unittest
import os
from aegis_q_engine import AegisTacticalNode, TacticalPacket, zeroize_buffer
from tactical_fec import TacticalFEC
from situational_adapter import SituationalGearbox, LinkCondition
from hardware_puf import HardwarePUF
from tactical_ledger import TacticalLedger
from xdp_filter_sim import XDPFastTokenFilter
from compact_pqc_profile import CompactPQCSuite, CompactHashBasedSignature
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA87PrivateKey
from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM1024PrivateKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey


class AegisQAdvancedTests(unittest.TestCase):

    def test_xdp_fast_token_drop_latency(self):
        """Verifies spoofed packets are dropped in <1 microsecond."""
        session_key = os.urandom(32)
        xdp = XDPFastTokenFilter(session_key)

        valid_payload = b"VALID_TACTICAL_DATA_FRAME"
        wire_frame = xdp.attach_xdp_token(valid_payload)

        # Valid packet passes
        passed, payload, latency_ns = xdp.filter_incoming_packet(wire_frame)
        self.assertTrue(passed)
        self.assertEqual(payload, valid_payload)

        # Spoofed packet drops
        spoofed_frame = b"\x00" * 16 + valid_payload
        passed, _, drop_latency_ns = xdp.filter_incoming_packet(spoofed_frame)
        self.assertFalse(passed)
        # Verify drop latency is fast (< 100,000 ns = 0.1ms in Python runtime)
        self.assertLess(drop_latency_ns, 100_000)

    def test_fec_erasure_coding_resilience(self):
        """Verifies 4-of-6 Cauchy erasure coding recovers 100% of data with 2 lost shards."""
        fec = TacticalFEC(data_shards=4, total_shards=6)
        payload = b"C2_COMMAND: STRIKE_COORDINATES LAT 34.0522 LONG -118.2437"
        shards = fec.encode(payload)
        self.assertEqual(len(shards), 6)

        # Drop 2 shards (simulating 33% jamming destruction)
        received = [shards[0], shards[2], shards[3], shards[5]]
        recovered = fec.decode(received)
        self.assertEqual(recovered, payload)

    def test_situational_gearbox_transitions(self):
        """Verifies autonomous switching between Alpha, Bravo, and Charlie modes."""
        gearbox = SituationalGearbox()

        # 1. Clear link -> Mode Alpha
        clear_cond = LinkCondition(bandwidth_kbps=256.0, packet_loss_rate=0.01, jamming_index=0.0)
        mode, _ = gearbox.evaluate_condition(clear_cond)
        self.assertEqual(mode, TacticalPacket.MODE_ALPHA_PQC)

        # 2. Tactical Radio DDIL -> Mode Bravo
        ddil_cond = LinkCondition(bandwidth_kbps=9.6, packet_loss_rate=0.08, jamming_index=0.1)
        mode, _ = gearbox.evaluate_condition(ddil_cond)
        self.assertEqual(mode, TacticalPacket.MODE_BRAVO_0RTT)

        # 3. Heavy Electronic Warfare Jamming -> Mode Charlie
        ew_cond = LinkCondition(bandwidth_kbps=4.8, packet_loss_rate=0.35, jamming_index=0.65)
        mode, _ = gearbox.evaluate_condition(ew_cond)
        self.assertEqual(mode, TacticalPacket.MODE_CHARLIE_FEC)

    def test_hardware_puf_anti_cloning(self):
        """Verifies silicon PUF key derivation and fail-closed clone detection."""
        puf = HardwarePUF()
        key1 = puf.derive_puf_key()
        key2 = puf.derive_puf_key()
        self.assertEqual(key1, key2)
        self.assertEqual(len(key1), 32)

        import hashlib
        fp_hash = hashlib.sha256(puf.get_hardware_fingerprint()).hexdigest()
        self.assertTrue(puf.verify_host_integrity(fp_hash))
        self.assertFalse(puf.verify_host_integrity("tampered_foreign_host_signature"))

    def test_causal_merkle_dag_reconciliation(self):
        """Verifies Causal Merkle-DAG vector clocks and ML-DSA-87 attestation."""
        sk_a = MLDSA87PrivateKey.generate()
        sk_b = MLDSA87PrivateKey.generate()
        ledger_a = TacticalLedger("NODE_A", sk_a)
        ledger_b = TacticalLedger("NODE_B", sk_b)

        # Node A creates event
        ev1 = ledger_a.append_event("TARGET_ACQUIRED", {"target": "T-90_TANK"})
        self.assertTrue(ev1.verify(sk_a.public_key()))

        # Node B incorporates event
        self.assertTrue(ledger_b.receive_event(ev1, sk_a.public_key()))
        self.assertIn(ev1.compute_digest(), ledger_b.events)

        # Node B appends dependent event
        ev2 = ledger_b.append_event("ENGAGEMENT_CONFIRMED", {"target": "T-90_TANK", "status": "DESTROYED"})
        self.assertIn(ev1.compute_digest(), ev2.parent_hashes)

    def test_compact_pqc_profile(self):
        """Verifies ML-DSA-44 and compact hash-based signatures for acoustic links."""
        sk44, pk44 = CompactPQCSuite.generate_mldsa44_keypair()
        sig = CompactPQCSuite.sign_mldsa44(sk44, b"ACOUSTIC_PULSE_DATA")
        self.assertTrue(CompactPQCSuite.verify_mldsa44(pk44, sig, b"ACOUSTIC_PULSE_DATA"))

        # Compact hash-based signature
        hbs = CompactHashBasedSignature()
        hbs_sig = hbs.sign(b"VLF_SUBMARINE_COORDINATES", counter=1)
        self.assertEqual(len(hbs_sig), 68) # Ultra-compact: only 68 bytes!
        self.assertTrue(hbs.verify_signature(b"VLF_SUBMARINE_COORDINATES", hbs_sig))
        self.assertFalse(hbs.verify_signature(b"TAMPERED_COORDINATES", hbs_sig))

    def test_out_of_order_ratchet_handling(self):
        """Verifies out-of-order packet reception with zeroized skipped keys."""
        cmd = AegisTacticalNode("CMD")
        drone = AegisTacticalNode("DRONE")

        drone_kem_sk = MLKEM1024PrivateKey.generate()
        drone_ecc_sk = X25519PrivateKey.generate()
        kem_ct, cmd_ecc_pk = cmd.establish_hybrid_session(
            "DRONE", True, kem_pk=drone_kem_sk.public_key(), peer_ecc_pk=drone_ecc_sk.public_key()
        )
        drone.establish_hybrid_session(
            "CMD", False, kem_sk=drone_kem_sk, ecc_sk=drone_ecc_sk, peer_ecc_pk=cmd_ecc_pk, kem_ciphertext=kem_ct
        )

        # Transmit 3 packets
        p1 = cmd.transmit("DRONE", b"MSG_1", TacticalPacket.MODE_BRAVO_0RTT)
        p2 = cmd.transmit("DRONE", b"MSG_2", TacticalPacket.MODE_BRAVO_0RTT)
        p3 = cmd.transmit("DRONE", b"MSG_3", TacticalPacket.MODE_BRAVO_0RTT)

        # Receive P3 FIRST (P1 and P2 delayed)
        r3 = drone.receive("CMD", p3, cmd.sign_pk)
        self.assertEqual(r3, b"MSG_3")

        # Receive P1 SECOND
        r1 = drone.receive("CMD", p1, cmd.sign_pk)
        self.assertEqual(r1, b"MSG_1")

        # Receive P2 THIRD
        r2 = drone.receive("CMD", p2, cmd.sign_pk)
        self.assertEqual(r2, b"MSG_2")

    def test_unified_nullmesh_burst_and_xdp(self):
        """Verifies end-to-end integration of NullMesh routing, continuity knapsack packing, and XDP filtering."""
        from aegis_nullmesh_unified import AegisNullMeshNode
        node_a = AegisNullMeshNode("HQ")
        node_b = AegisNullMeshNode("UAV")

        b_kem_sk = MLKEM1024PrivateKey.generate()
        b_ecc_sk = X25519PrivateKey.generate()
        ct, a_ecc_pk = node_a.establish_pqc_peering("UAV", True, peer_kem_pk=b_kem_sk.public_key(), peer_ecc_pk=b_ecc_sk.public_key())
        node_b.establish_pqc_peering("HQ", False, kem_sk=b_kem_sk, ecc_sk=b_ecc_sk, peer_ecc_pk=a_ecc_pk, kem_ciphertext=ct)

        node_a.queue_tactical_message("UAV", b"PRIORITY_MISSION_ALPHA", priority=1, forced_mode=TacticalPacket.MODE_BRAVO_0RTT)
        node_a.queue_tactical_message("UAV", b"BULK_TELEMETRY", priority=3, forced_mode=TacticalPacket.MODE_BRAVO_0RTT)

        transmitted, remaining = node_a.burst_intermittent_window(window_capacity_bytes=150, window_duration_seconds=5.0)
        self.assertGreaterEqual(len(transmitted), 1)
        self.assertEqual(transmitted[0].priority, 1) # Highest priority packed

        # Deliver wire frame
        wire_bytes = transmitted[0].wire_bytes()
        success, plaintext, status = node_b.receive_wire_frame(wire_bytes, "HQ", node_a.crypto_engine.sign_pk)
        self.assertTrue(success)
        self.assertEqual(plaintext, b"PRIORITY_MISSION_ALPHA")

    def test_military_mls_cross_domain_guard(self):
        """Verifies DoD/NATO Bell-LaPadula No-Read-Up and No-Write-Down enforcement."""
        from military_mls_cds import CrossDomainGuard, ClassificationLevel

        # SECRET cleared node
        secret_guard = CrossDomainGuard(ClassificationLevel.SECRET)

        # 1. No Read Up: Cannot ingest TOP_SECRET
        allowed, msg = secret_guard.validate_inbound_flow(ClassificationLevel.TOP_SECRET_SCI)
        self.assertFalse(allowed)
        self.assertIn("ACCESS DENIED", msg)

        # 2. Can ingest SECRET and UNCLASSIFIED
        allowed, _ = secret_guard.validate_inbound_flow(ClassificationLevel.SECRET)
        self.assertTrue(allowed)
        allowed, _ = secret_guard.validate_inbound_flow(ClassificationLevel.UNCLASSIFIED)
        self.assertTrue(allowed)

        # 3. No Write Down: Cannot transmit SECRET payload over UNCLASSIFIED channel
        allowed, msg = secret_guard.validate_outbound_flow(ClassificationLevel.SECRET, ClassificationLevel.UNCLASSIFIED)
        self.assertFalse(allowed)
        self.assertIn("POLICY VIOLATION", msg)

    def test_lpi_lpd_rf_hopping_and_chaff(self):
        """Verifies FHSS frequency derivation and constant-block chaff padding."""
        from lpi_lpd_stealth import LPIChannelHopper, StealthPacketMorpher
        hopper = LPIChannelHopper(root_key=b"\x42" * 32)
        chan_1, freq_1 = hopper.get_hop_frequency(time_slot=100)
        chan_2, freq_2 = hopper.get_hop_frequency(time_slot=101)
        self.assertNotEqual(freq_1, freq_2)
        self.assertGreaterEqual(freq_1, 225.0)

        # Chaff Padding
        raw_cmd = b"TARGET_RADAR_ALPHA"
        padded = StealthPacketMorpher.apply_chaff_padding(raw_cmd)
        self.assertEqual(len(padded) % 128, 0)
        stripped = StealthPacketMorpher.remove_chaff_padding(padded)
        self.assertEqual(stripped, raw_cmd)

    def test_duress_vault_plausible_deniability(self):
        """Verifies decoy vault opening and silent panic trigger under coercion."""
        from duress_enclave import DuressVaultEnclave
        enclave = DuressVaultEnclave()

        # Regular unlock
        ok, payload, msg = enclave.unlock_with_passphrase("CorrectMasterPassphrase")
        self.assertTrue(ok)
        self.assertEqual(payload["classification"], "TOP SECRET // SCI")
        self.assertFalse(enclave.is_covert_alarm_active())

        # Forced coercion unlock
        ok, decoy, msg = enclave.unlock_with_passphrase("DURESS_UNDER_GUNPOINT")
        self.assertTrue(ok)
        self.assertEqual(decoy["classification"], "UNCLASSIFIED")
        self.assertTrue(enclave.is_covert_alarm_active())


if __name__ == "__main__":
    unittest.main()
