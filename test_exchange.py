import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.exceptions import InvalidSignature, InvalidTag
from core import Relay
from exchange import Exchange
import pqc


class ExchangeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.apath = Path(self.tmp.name)/'a.db'
        self.bpath = Path(self.tmp.name)/'b.db'
        self.a = Relay(self.apath,'vault alice long password')
        self.b = Relay(self.bpath,'vault bob different password')
        self.alice,self.bob = Exchange(self.a),Exchange(self.b)
        self.acard,self.bcard = self.alice.card(),self.bob.card()
        self.alice.enroll(self.bcard,self.bcard['fingerprint'])
        self.bob.enroll(self.acard,self.acard['fingerprint'])

    def tearDown(self):
        self.a.close()
        self.b.close()
        self.tmp.cleanup()

    def test_separate_vault_delivery_ack_and_restart(self):
        envelope = self.alice.send(self.bcard['fingerprint'],'private cross vault message')
        result = self.bob.accept(envelope)
        self.assertEqual(result['plaintext'],'private cross vault message')
        self.alice.accept_ack(result['ack'])
        self.assertEqual(self.alice.history()[0]['status'],'acknowledged')
        self.b.close()
        self.b = Relay(self.bpath,'vault bob different password')
        self.bob = Exchange(self.b)
        self.assertEqual(self.bob.inbox(result['id']),'private cross vault message')
        with self.assertRaisesRegex(ValueError,'Replay'):
            self.bob.accept(envelope)
        self.assertNotIn(b'private cross vault message',self.bpath.read_bytes())

    def test_wrong_fingerprint_and_modified_card(self):
        with self.assertRaises(ValueError):
            self.alice.enroll(self.bcard,'0'*64)
        bad = copy.deepcopy(self.bcard)
        bad['body']['kem'] = self.acard['body']['kem']
        with self.assertRaises(ValueError):
            self.alice.enroll(bad,self.bcard['fingerprint'])

    def test_unknown_sender_wrong_recipient_and_tampering(self):
        envelope = self.alice.send(self.bcard['fingerprint'],'hello')
        with self.assertRaises(ValueError):
            self.alice.accept(envelope)
        bad = copy.deepcopy(envelope)
        bad['ciphertext'] = pqc.encode(bytes(30))
        with self.assertRaises(InvalidSignature):
            self.bob.accept(bad)
        with self.b.db:
            self.b.db.execute('DELETE FROM contacts')
        with self.assertRaisesRegex(ValueError,'Unknown'):
            self.bob.accept(envelope)

    def test_receipt_tampering_wrong_message_and_replay(self):
        envelope = self.alice.send(self.bcard['fingerprint'],'hello')
        ack = self.bob.accept(envelope)['ack']
        bad = copy.deepcopy(ack)
        bad['body']['accepted_at'] += 1
        with self.assertRaises(InvalidSignature):
            self.alice.accept_ack(bad)
        bad = copy.deepcopy(ack)
        bad['body']['envelope_sha256'] = '0'*64
        with self.assertRaises(ValueError):
            self.alice.accept_ack(bad)
        self.alice.accept_ack(ack)
        with self.assertRaisesRegex(ValueError,'replay'):
            self.alice.accept_ack(ack)

    def test_expired_message_rejected(self):
        with patch('exchange.time.time',return_value=100):
            envelope = self.alice.send(self.bcard['fingerprint'],'hello',ttl=1)
        with self.assertRaisesRegex(ValueError,'Expired'):
            self.bob.accept(envelope)

    def test_receive_transaction_rolls_back_on_audit_failure(self):
        envelope = self.alice.send(self.bcard['fingerprint'],'hello')
        with patch.object(self.b,'audit',side_effect=RuntimeError('disk failure')):
            with self.assertRaises(RuntimeError):
                self.bob.accept(envelope)
        self.assertEqual(self.bob.history(),[])
        self.assertEqual(self.bob.accept(envelope)['plaintext'],'hello')

    def test_sender_lacks_recipient_private_key(self):
        envelope = self.alice.send(self.bcard['fingerprint'],'hello')
        with self.assertRaises(ValueError):
            pqc.open_envelope(envelope,self.alice.kem,self.a.signer)
        self.assertNotEqual(self.a._load_key('exchange:ML-KEM-768'),self.b._load_key('exchange:ML-KEM-768'))
