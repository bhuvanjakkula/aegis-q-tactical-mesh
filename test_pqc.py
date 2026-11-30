import copy
import json
import unittest
from cryptography.exceptions import InvalidSignature, InvalidTag
import pqc
from core import Relay


class PQCTests(unittest.TestCase):
    def setUp(self):
        self.relay = Relay(':memory:', 'a long test passphrase')

    def tearDown(self):
        self.relay.close()

    def test_pqc_suite_and_unique_capsules(self):
        a = self.relay.enqueue('support','secret')
        b = self.relay.enqueue('support','secret')
        self.assertEqual(a['header']['suite'], pqc.SUITE)
        self.assertNotEqual(a['kem'],b['kem'])
        self.assertEqual(self.relay.receive(a),'secret')
        self.assertEqual(len(pqc.decode(a['kem'])),1088)
        self.assertEqual(len(pqc.decode(a['signature'])),3309)

    def test_tamper_every_protected_component(self):
        a = self.relay.enqueue('support','secret')
        for field in ('kem','signature','nonce','ciphertext'):
            bad = copy.deepcopy(a)
            data = bytearray(pqc.decode(bad[field]))
            data[0] ^= 1
            bad[field] = pqc.encode(data)
            with self.assertRaises((InvalidSignature,InvalidTag,ValueError)):
                self.relay.receive(bad)
        bad = copy.deepcopy(a)
        bad['header']['priority'] = 1
        with self.assertRaises(InvalidSignature):
            self.relay.receive(bad)

    def test_wrong_keys_and_downgrade(self):
        a = self.relay.enqueue('support','secret')
        with self.assertRaises(ValueError):
            pqc.open_envelope(a, pqc.MLKEM768PrivateKey.generate(), self.relay.signer)
        with self.assertRaises(ValueError):
            pqc.open_envelope(a, self.relay._recipient_key('support'), pqc.MLDSA65PrivateKey.generate())
        bad = copy.deepcopy(a)
        bad['header']['version'] = 1
        with self.assertRaises(InvalidTag):
            self.relay.receive(bad)

    def test_signature_corruption_quarantine(self):
        a = self.relay.enqueue('support','secret')
        a['signature'] = pqc.encode(bytes(3309))
        with self.relay.db:
            self.relay.db.execute('UPDATE messages SET envelope=?', (json.dumps(a),))
        self.assertEqual(self.relay.advance(True,20000)[0][1], 'quarantined')

    def test_key_wrapping_and_signed_evidence(self):
        self.relay.enqueue('support','secret')
        seed = self.relay.signer.private_bytes_raw()
        stored = self.relay.db.execute("SELECT wrapped FROM protected_keys WHERE name='identity:ML-DSA-65'").fetchone()[0]
        self.assertNotIn(seed,stored)
        bundle = pqc.sign_evidence(self.relay.evidence(), self.relay.signer)
        trusted = pqc.fingerprint(self.relay.signer)
        self.assertTrue(pqc.verify_evidence(bundle,trusted))
        with self.assertRaises(ValueError):
            pqc.verify_evidence(bundle,'0'*64)
        bundle['report']['head'] = 'altered'
        with self.assertRaises(InvalidSignature):
            pqc.verify_evidence(bundle,trusted)
