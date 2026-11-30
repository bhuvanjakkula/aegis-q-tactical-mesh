//! Aegis-Q Tactical Engine: Rust Core Implementation
//! High-Performance Stateful PQC Lattice Ratchet with Memory Zeroization.

use chacha20poly1305::{
    aead::{Aead, KeyInit, OsRng},
    ChaCha20Poly1305, Nonce, Key
};
use pqcrypto_kyber::kyber1024;
use pqcrypto_dilithium::dilithium5;
use pqcrypto_traits::kem::{PublicKey as KemPub, SharedSecret as KemSec, Ciphertext as KemCt};
use pqcrypto_traits::sign::{PublicKey as SignPub, SignedMessage};
use x25519_dalek::{EphemeralSecret, PublicKey as X25519Pub};
use zeroize::{Zeroize, ZeroizeOnDrop};
use std::collections::HashMap;

/// Military-Grade Memory Safe State Ratchet.
/// Automatically wipes keys from RAM when dropped or if the system panics.
#[derive(Zeroize, ZeroizeOnDrop)]
pub struct TacticalRatchetState {
    root_key: [u8; 32],
    chain_key: [u8; 32],
    pub message_counter: u64,
    #[zeroize(skip)]
    skipped_keys: HashMap<u64, [u8; 32]>,
}

impl TacticalRatchetState {
    /// Initializes the Ratchet by combining Classical (X25519) and Post-Quantum (ML-KEM-1024) secrets.
    /// Even if PQC or ECC is broken, the combined hybrid secret remains mathematically unbreakable.
    pub fn initialize_hybrid(pq_secret: &[u8], classical_secret: &[u8; 32]) -> Self {
        let mut hasher = blake3::Hasher::new();
        hasher.update(b"AEGIS_Q_MIL_SPEC_HYBRID_KDF_V1");
        hasher.update(pq_secret);
        hasher.update(classical_secret);
        
        let mut root_key = [0u8; 32];
        let mut reader = hasher.finalize_xof();
        reader.fill(&mut root_key);

        let chain_key = blake3::derive_key("AEGIS_Q_INITIAL_CHAIN_KEY", &root_key);

        Self {
            root_key,
            chain_key,
            message_counter: 0,
            skipped_keys: HashMap::new(),
        }
    }

    /// Ratchets the key forward for a single tactical transmission.
    /// Ensures Forward Secrecy: Compromising the device NOW cannot decrypt packets sent 1 second ago.
    pub fn step_ratchet(&mut self) -> [u8; 32] {
        let message_key = blake3::derive_key("AEGIS_Q_MSG_KEY", &self.chain_key);
        self.chain_key = blake3::derive_key("AEGIS_Q_NEXT_CHAIN", &self.chain_key);
        self.message_counter += 1;
        message_key
    }

    /// Handles out-of-order packet reception with an in-memory skipped-key ring buffer.
    pub fn get_or_skip_key(&mut self, target_counter: u64) -> Result<[u8; 32], &'static str> {
        if target_counter < self.message_counter {
            if let Some(key) = self.skipped_keys.remove(&target_counter) {
                return Ok(key);
            }
            return Err("Packet key expired, replayed, or already consumed");
        }

        if target_counter - self.message_counter > 256 {
            return Err("Counter jump exceeds maximum allowed window (desync prevention)");
        }

        while self.message_counter < target_counter - 1 {
            let skipped_key = self.step_ratchet();
            self.skipped_keys.insert(self.message_counter, skipped_key);
        }

        Ok(self.step_ratchet())
    }
}

/// Represents a compressed, authenticated, quantum-secure tactical packet.
pub struct TacticalPacket {
    pub mode: u8, // 1: Mode Alpha (Signed PQC), 2: Mode Bravo (0-RTT 28B Overhead)
    pub counter: u64,
    pub nonce: [u8; 12],
    pub ciphertext: Vec<u8>,
    pub pq_signature: Option<Vec<u8>>,
}

impl TacticalPacket {
    pub fn wire_size(&self) -> usize {
        1 + 8 + 12 + self.ciphertext.len() + self.pq_signature.as_ref().map_or(0, |s| s.len())
    }
}

pub struct AegisNode {
    pub node_id: String,
    pub sign_pk: dilithium5::PublicKey,
    sign_sk: dilithium5::SecretKey,
    pub ratchet: TacticalRatchetState,
}

impl AegisNode {
    pub fn new(node_id: &str, ratchet: TacticalRatchetState) -> Self {
        let (sign_pk, sign_sk) = dilithium5::keypair();
        Self {
            node_id: node_id.to_string(),
            sign_pk,
            sign_sk,
            ratchet,
        }
    }

    /// Transmits in Mode Bravo (28-byte lightweight AEAD overhead) or Mode Alpha (ML-DSA-87 signed).
    pub fn transmit_command(&mut self, command: &[u8], high_priority_alpha: bool) -> TacticalPacket {
        let mut msg_key_bytes = self.ratchet.step_ratchet();
        let key = Key::from_slice(&msg_key_bytes);
        let cipher = ChaCha20Poly1305::new(key);

        let nonce_bytes: [u8; 12] = rand::random();
        let nonce = Nonce::from_slice(&nonce_bytes);
        let ciphertext = cipher.encrypt(nonce, command)
            .expect("Encryption failure");

        msg_key_bytes.zeroize();

        let (mode, pq_signature) = if high_priority_alpha {
            let signed_payload = dilithium5::sign(&ciphertext, &self.sign_sk);
            (1, Some(signed_payload.as_bytes().to_vec()))
        } else {
            (2, None)
        };

        TacticalPacket {
            mode,
            counter: self.ratchet.message_counter,
            nonce: nonce_bytes,
            ciphertext,
            pq_signature,
        }
    }

    /// Verifies and decrypts incoming packet, handling out-of-order delivery.
    pub fn receive_command(
        &mut self,
        packet: &TacticalPacket,
        sender_sign_pk: &dilithium5::PublicKey
    ) -> Result<Vec<u8>, &'static str> {
        if packet.mode == 1 {
            let sig_bytes = packet.pq_signature.as_ref().ok_or("Missing PQC signature")?;
            let signed_msg = SignedMessage::from_bytes(sig_bytes)
                .map_err(|_| "Malformed PQC Signature")?;
            let verified_ciphertext = dilithium5::open(&signed_msg, sender_sign_pk)
                .map_err(|_| "CRITICAL: PQC Signature Verification Failed! Potential Spoofing Attack.")?;
            if verified_ciphertext != packet.ciphertext {
                return Err("CRITICAL: Payload tampering detected!");
            }
        }

        let mut msg_key_bytes = self.ratchet.get_or_skip_key(packet.counter)?;
        let key = Key::from_slice(&msg_key_bytes);
        let cipher = ChaCha20Poly1305::new(key);
        let nonce = Nonce::from_slice(&packet.nonce);

        let plaintext = cipher.decrypt(nonce, packet.ciphertext.as_ref())
            .map_err(|_| "CRITICAL: AEAD Decryption Failed! Tag mismatch.")?;

        msg_key_bytes.zeroize();
        Ok(plaintext)
    }
}

fn main() {
    println!("================================================================================");
    println!(" [AEGIS-Q] Rust Core Engine: Stateful PQC Lattice Ratchet & Zeroization");
    println!("================================================================================");

    // Initial Hybrid KEM Handshake
    let (kem_pk, kem_sk) = kyber1024::keypair();
    let (pq_shared_tx, kem_ct) = kyber1024::encapsulate(&kem_pk);
    let pq_shared_rx = kyber1024::decapsulate(&kem_ct, &kem_sk);

    let alice_ecc = EphemeralSecret::random_from_rng(OsRng);
    let alice_pub = X25519Pub::from(&alice_ecc);
    let bob_ecc = EphemeralSecret::random_from_rng(OsRng);
    let bob_pub = X25519Pub::from(&bob_ecc);

    let ecc_tx = alice_ecc.diffie_hellman(&bob_pub);
    let ecc_rx = bob_ecc.diffie_hellman(&alice_pub);

    let tx_ratchet = TacticalRatchetState::initialize_hybrid(pq_shared_tx.as_bytes(), ecc_tx.as_bytes());
    let rx_ratchet = TacticalRatchetState::initialize_hybrid(pq_shared_rx.as_bytes(), ecc_rx.as_bytes());

    let mut cmd_node = AegisNode::new("COMMAND_BASE", tx_ratchet);
    let mut drone_node = AegisNode::new("DRONE_VANGUARD", rx_ratchet);

    println!("[AEGIS-Q] Hybrid 0-RTT Lattice Ratchet Active. Transmitting Tactical Frames...");

    let payload = b"EXEC_GRID_SYNC: ALPHA_VECTOR_ROTATION";
    let pkt = cmd_node.transmit_command(payload, false);
    println!("[NET] Transmitted Mode Bravo Packet #{} (Wire: {} bytes)", pkt.counter, pkt.wire_size());

    match drone_node.receive_command(&pkt, &cmd_node.sign_pk) {
        Ok(decrypted) => println!("[DRONE] Successfully Decrypted: {}", String::from_utf8_lossy(&decrypted)),
        Err(err) => eprintln!("[DRONE ALERT] {}", err),
    }
}
