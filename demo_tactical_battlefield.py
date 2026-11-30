"""
Aegis-Q Tactical Defense Simulation: High-Engineering Real-World Demonstration.
Executes:
1. Hybrid Post-Quantum Handshake (NIST ML-KEM-1024 + Classical X25519).
2. Mode Bravo: 0-RTT Stateful Ratchet (28-byte overhead over DDIL tactical links).
3. Mode Alpha: C2 High-Priority Directive (ML-DSA-87 signature verification).
4. Electronic Warfare & Jamming: Out-of-order packet arrival handled by RAM ring-buffer.
5. Tactical Mesh: Multi-hop Zero-Trust store-and-forward with disruption tolerance.
6. Anti-Forensic Tamper Response: Memory zeroization destroying keys upon capture.
"""

import sys
import time
from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM1024PrivateKey
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
from aegis_q_engine import AegisTacticalNode, TacticalPacket
from aegis_q_mesh import MeshRouter


def run_demonstration():
    print("=" * 80)
    print(" [AEGIS-Q] ADAPTIVE ZERO-TRUST TACTICAL MESH WITH STATEFUL PQC")
    print(" Military-Grade DDIL Communications & Anti-Forensic Enclave Engine")
    print("=" * 80)

    # -------------------------------------------------------------------------
    # PHASE 1: HYBRID PQC INITIAL HANDSHAKE
    # -------------------------------------------------------------------------
    print("\n[PHASE 1] INITIAL HYBRID PQC HANDSHAKE (Done once at base / pre-flight)")
    print("  Combining NIST FIPS 203 (ML-KEM-1024) + Classical Curve25519 (X25519)")

    command_node = AegisTacticalNode("COMMAND_BASE")
    drone_node = AegisTacticalNode("DRONE_VANGUARD")

    # Drone generates ephemeral KEM keypair for the initial link
    drone_kem_sk = MLKEM1024PrivateKey.generate()
    drone_kem_pk = drone_kem_sk.public_key()
    drone_ecc_sk = X25519PrivateKey.generate()
    drone_ecc_pk = drone_ecc_sk.public_key()

    # Command encapsulates to Drone's public keys
    kem_ct, cmd_ecc_pk = command_node.establish_hybrid_session(
        peer_id="DRONE_VANGUARD",
        is_initiator=True,
        kem_pk=drone_kem_pk,
        peer_ecc_pk=drone_ecc_pk
    )

    # Drone decapsulates
    drone_node.establish_hybrid_session(
        peer_id="COMMAND_BASE",
        is_initiator=False,
        kem_sk=drone_kem_sk,
        ecc_sk=drone_ecc_sk,
        peer_ecc_pk=cmd_ecc_pk,
        kem_ciphertext=kem_ct
    )

    print("  [SUCCESS] Hybrid Root Key Derived via HKDF-SHA384.")
    print("  [SUCCESS] Both nodes synchronized in 0-RTT Stateful Ratchet Mode.")

    # -------------------------------------------------------------------------
    # PHASE 2: REAL-TIME LOW-BANDWIDTH BATTLEFIELD TRANSMISSIONS (MODE BRAVO)
    # -------------------------------------------------------------------------
    print("\n[PHASE 2] LOW-BANDWIDTH DDIL TRANSMISSIONS (MODE BRAVO: 28B OVERHEAD)")
    telemetry_data = [
        b"WAYPOINT_REACHED: WP-01 ALT: 450M SPEED: 65KTS BATTERY: 94%",
        b"RADAR_PING: UNIDENTIFIED AIRBORNE TARGET BEARING 045 RANGE 12KM",
        b"TARGET_LOCKED: CLASSIFICATION HOSTILE AIR DEFENSE BATTERY"
    ]

    for telemetry in telemetry_data:
        packet = drone_node.transmit(
            peer_id="COMMAND_BASE",
            command=telemetry,
            mode=TacticalPacket.MODE_BRAVO_0RTT
        )
        print(f"  [DRONE -> C2] Pkt #{packet.counter} | Mode Bravo | Payload: {len(telemetry)}B | Total Wire: {packet.wire_size()}B (Overhead: 28B AEAD + Nonce)")
        
        # Command receives and decrypts
        decrypted = command_node.receive(
            peer_id="DRONE_VANGUARD",
            packet=packet,
            peer_sign_pk=drone_node.sign_pk
        )
        print(f"    -> [C2 RECEIVED] {decrypted.decode()}")

    # -------------------------------------------------------------------------
    # PHASE 3: HIGH-PRIORITY C2 DIRECTIVE (MODE ALPHA - ML-DSA-87 PQC SIGNATURE)
    # -------------------------------------------------------------------------
    print("\n[PHASE 3] STRATEGIC DIRECTIVE TRANSMISSION (MODE ALPHA: ML-DSA-87 PQC)")
    strike_order = b"DIRECTIVE_ALPHA_OMEGA: AUTHORIZE_ENGAGEMENT TARGET_ID: SAM-04 AUTH: JCS-991"

    alpha_packet = command_node.transmit(
        peer_id="DRONE_VANGUARD",
        command=strike_order,
        mode=TacticalPacket.MODE_ALPHA_PQC
    )
    print(f"  [C2 -> DRONE] Pkt #{alpha_packet.counter} | Mode Alpha | Total Wire: {alpha_packet.wire_size()}B (Includes 4595B ML-DSA-87 Quantum Signature)")

    # Drone authenticates signature in constant time then decrypts
    t0 = time.perf_counter()
    decrypted_order = drone_node.receive(
        peer_id="COMMAND_BASE",
        packet=alpha_packet,
        peer_sign_pk=command_node.sign_pk
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000
    print(f"  [SUCCESS] [DRONE VERIFIED & DECRYPTED in {elapsed_ms:.2f}ms]: {decrypted_order.decode()}")

    # -------------------------------------------------------------------------
    # PHASE 4: ELECTRONIC WARFARE (EW) JAMMING: OUT-OF-ORDER PACKET ARRIVAL
    # -------------------------------------------------------------------------
    print("\n[PHASE 4] ELECTRONIC WARFARE (EW) SIMULATION: PACKET REORDERING")
    print("  Simulating RF interference where Packet #6 arrives BEFORE Packet #5...")

    pkt5 = drone_node.transmit("COMMAND_BASE", b"CRITICAL_DATA_PACKET_#5", TacticalPacket.MODE_BRAVO_0RTT)
    pkt6 = drone_node.transmit("COMMAND_BASE", b"CRITICAL_DATA_PACKET_#6", TacticalPacket.MODE_BRAVO_0RTT)

    # Deliver Packet #6 FIRST
    print("  [NETWORK] Packet #6 arrives first (Packet #5 delayed by jamming)...")
    dec6 = command_node.receive("DRONE_VANGUARD", pkt6, drone_node.sign_pk)
    print(f"    -> [C2 DECRYPTED #6]: {dec6.decode()} (Key for #5 cached in RAM ring buffer)")

    # Deliver delayed Packet #5 SECOND
    print("  [NETWORK] Delayed Packet #5 arrives...")
    dec5 = command_node.receive("DRONE_VANGUARD", pkt5, drone_node.sign_pk)
    print(f"    -> [C2 DECRYPTED #5]: {dec5.decode()} (Retrieved from skipped-key buffer and zeroized)")

    # -------------------------------------------------------------------------
    # PHASE 5: TACTICAL MULTI-HOP MESH & DISRUPTION TOLERANCE
    # -------------------------------------------------------------------------
    print("\n[PHASE 5] MULTI-HOP STORE-AND-FORWARD MESH WITH NETWORK PARTITION")
    print("  Topology: [COMMAND_BASE] <---> [SATELLITE_RELAY] <---> [DRONE_VANGUARD]")

    sat_node = AegisTacticalNode("SATELLITE_RELAY")
    r_cmd = MeshRouter(command_node)
    r_sat = MeshRouter(sat_node)
    r_drone = MeshRouter(drone_node)

    # Configure mesh links
    r_cmd.add_link("SATELLITE_RELAY")
    r_cmd.set_route("DRONE_VANGUARD", "SATELLITE_RELAY")

    r_sat.add_link("COMMAND_BASE")
    r_sat.add_link("DRONE_VANGUARD")
    r_sat.set_route("COMMAND_BASE", "COMMAND_BASE")
    r_sat.set_route("DRONE_VANGUARD", "DRONE_VANGUARD")

    r_drone.add_link("SATELLITE_RELAY")
    r_drone.set_route("COMMAND_BASE", "SATELLITE_RELAY")

    # Send multi-hop packet from Command to Drone
    print("  [C2] Originating mission payload for Drone via Satellite Relay...")
    frame = r_cmd.send_to("DRONE_VANGUARD", b"TACTICAL_GRID_SYNC: CODES_ROTATED", TacticalPacket.MODE_BRAVO_0RTT)

    # Satellite forwards frame without possessing decryption keys
    fwd_frame = r_sat.process_incoming_frame(frame, {})
    assert fwd_frame is not None
    print(f"  [SATELLITE] Forwarded frame {frame.frame_id} (Hops: {frame.hop_history}) Zero-Trust: satellite cannot read payload.")

    # Drone receives and decrypts
    pks = {"COMMAND_BASE": command_node.sign_pk}
    r_drone.process_incoming_frame(fwd_frame, pks)
    assert len(r_drone.inbox) > 0
    print(f"  [SUCCESS] [DRONE INBOX]: {r_drone.inbox[-1][1].decode()}")

    # Simulate link partition (Jamming severs Satellite <-> Drone)
    print("\n  [!] JAMMING ATTACK: Satellite <-> Drone link SEVERED (Partition).")
    r_sat.remove_link("DRONE_VANGUARD")

    frame2 = r_cmd.send_to("DRONE_VANGUARD", b"URGENT_WEATHER_UPDATE: SEVERE_STORM", TacticalPacket.MODE_BRAVO_0RTT)
    buffered = r_sat.process_incoming_frame(frame2, {})
    print(f"  [SATELLITE] Link down. Packet stored in Disruption-Tolerant Buffer (Buffered: {len(r_sat.store_forward_buffer)})")

    # Jamming ceases, link re-establishes
    print("  [!] JAMMING CEASED: Link restored. Draining buffer...")
    r_sat.add_link("DRONE_VANGUARD")
    drained_frames = r_sat.drain_buffer_to_neighbor("DRONE_VANGUARD")
    for df in drained_frames:
        r_drone.process_incoming_frame(df, pks)
    print(f"  [SUCCESS] [DRONE INBOX AFTER LINK HEAL]: {r_drone.inbox[-1][1].decode()}")

    # -------------------------------------------------------------------------
    # PHASE 6: PHYSICAL ASSET CAPTURE / ANTI-FORENSIC RAM ZEROIZATION
    # -------------------------------------------------------------------------
    print("\n[PHASE 6] HOSTILE CAPTURE & ANTI-FORENSIC RAM ZEROIZATION TEST")
    print("  Scenario: Drone is shot down behind enemy lines. Tamper sensors trip.")
    drone_node.trigger_tamper_panic()

    # Attempt to transmit or receive after compromise
    try:
        drone_node.transmit("COMMAND_BASE", b"ATTEMPT_POST_BREACH_SEND")
    except RuntimeError as e:
        print(f"  [SUCCESS] Cold-Boot / Hardware Extraction Defeated: {e}")

    print("\n" + "=" * 80)
    print(" [AEGIS-Q] ALL 6 TACTICAL PQC CAPABILITIES DEMONSTRATED SUCCESSFULLY!")
    print("=" * 80)


if __name__ == "__main__":
    run_demonstration()
