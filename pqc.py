"""Experimental ML-KEM/ML-DSA envelope composition using PyCA primitives."""
import base64
import hashlib
import json
import os
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PrivateKey
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PrivateKey, MLDSA65PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

SUITE = 'ML-KEM-768/HKDF-SHA384/AES-256-GCM/ML-DSA-65'
CONTEXT = b'AEGIS-RELAY-ENVELOPE-V2'


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def encode(value):
    return base64.b64encode(value).decode()


def decode(value):
    return base64.b64decode(value, validate=True)


def public(key):
    return as_public(key).public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)


def as_public(key):
    return key.public_key() if hasattr(key, 'public_key') else key


def fingerprint(key):
    return hashlib.sha256(public(key)).hexdigest()


def derive(secret, header):
    return HKDF(algorithm=hashes.SHA384(), length=32, salt=hashlib.sha384(wire(header)).digest(), info=CONTEXT).derive(secret)


def seal(header, plaintext, recipient_key, signer):
    header = dict(header, version=2, suite=SUITE, recipient_key=fingerprint(recipient_key), signer=fingerprint(signer))
    secret, capsule = as_public(recipient_key).encapsulate()
    nonce = os.urandom(12)
    envelope = dict(header=header, kem=encode(capsule), nonce=encode(nonce),
                    ciphertext=encode(AESGCM(derive(secret, header)).encrypt(nonce, plaintext, wire(header))))
    envelope['signature'] = encode(signer.sign(wire(envelope), CONTEXT))
    return envelope


def open_envelope(envelope, recipient_key, signer):
    if set(envelope) != {'header', 'kem', 'nonce', 'ciphertext', 'signature'}:
        raise ValueError('Invalid PQC envelope schema.')
    header = envelope['header']
    if header['version'] != 2 or header['suite'] != SUITE:
        raise ValueError('Unsupported PQC suite; downgrade rejected.')
    if header['recipient_key'] != fingerprint(recipient_key) or header['signer'] != fingerprint(signer):
        raise ValueError('Pinned key fingerprint mismatch.')
    signed = {k:v for k,v in envelope.items() if k != 'signature'}
    as_public(signer).verify(decode(envelope['signature']), wire(signed), CONTEXT)
    secret = recipient_key.decapsulate(decode(envelope['kem']))
    return AESGCM(derive(secret, header)).decrypt(decode(envelope['nonce']), decode(envelope['ciphertext']), wire(header))


def sign_evidence(report, signer):
    return dict(version=1, algorithm='ML-DSA-65', public_key=encode(public(signer)),
                fingerprint=fingerprint(signer), report=report,
                signature=encode(signer.sign(wire(report), b'AEGIS-RELAY-EVIDENCE-V1')))


def verify_evidence(bundle, trusted_fingerprint):
    if bundle['version'] != 1 or bundle['algorithm'] != 'ML-DSA-65':
        raise ValueError('Unsupported evidence format.')
    key = decode(bundle['public_key'])
    digest = hashlib.sha256(key).hexdigest()
    if digest != trusted_fingerprint or digest != bundle['fingerprint']:
        raise ValueError('Evidence signer does not match independently pinned fingerprint.')
    MLDSA65PublicKey.from_public_bytes(key).verify(decode(bundle['signature']), wire(bundle['report']), b'AEGIS-RELAY-EVIDENCE-V1')
    return True
