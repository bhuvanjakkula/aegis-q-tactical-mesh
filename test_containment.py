import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.exceptions import InvalidTag
from core import Relay
from exchange import Exchange
from live_delivery import FolderIntake,atomic_export


class ContainmentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name)/'bob.db'
        self.a = Relay(':memory:','alice temporary long passphrase')
        self.b = Relay(self.path,'bob persistent long passphrase')
        self.alice,self.bob = Exchange(self.a),Exchange(self.b)
        self.ac,self.bc = self.alice.card(),self.bob.card()
        self.alice.enroll(self.bc,self.bc['fingerprint'])
        self.bob.enroll(self.ac,self.ac['fingerprint'])

    def tearDown(self):
        self.a.close()
        self.b.close()
        self.temp.cleanup()

    def test_revocation_survives_restart_and_cannot_reenroll(self):
        envelope = self.alice.send(self.bc['fingerprint'],'pending request')
        self.bob.revoke(self.ac['fingerprint'],'Device reported lost')
        with self.assertRaisesRegex(ValueError,'revoked'):
            self.bob.accept(envelope)
        with self.assertRaisesRegex(ValueError,'revoked'):
            self.bob.enroll(self.ac,self.ac['fingerprint'])
        self.b.close()
        self.b = Relay(self.path,'bob persistent long passphrase')
        self.bob = Exchange(self.b)
        self.assertEqual(self.bob.policy(self.ac['fingerprint'])['state'],'revoked')
        with self.assertRaises(ValueError):
            self.bob.reactivate(self.ac['fingerprint'],'0'*64)
        self.bob.reactivate(self.ac['fingerprint'],self.ac['fingerprint'])
        self.assertEqual(self.bob.accept(envelope)['plaintext'],'pending request')

    def test_revoke_blocks_send_and_ack_but_keeps_inbox(self):
        envelope = self.alice.send(self.bc['fingerprint'],'historical request')
        received = self.bob.accept(envelope)
        self.alice.revoke(self.bc['fingerprint'],'Compromise suspected')
        with self.assertRaisesRegex(ValueError,'revoked'):
            self.alice.send(self.bc['fingerprint'],'new request')
        with self.assertRaisesRegex(ValueError,'revoked'):
            self.alice.accept_ack(received['ack'])
        self.bob.revoke(self.ac['fingerprint'],'Contain sender')
        self.assertEqual(self.bob.inbox(received['id']),'historical request')

    def test_policy_edit_or_delete_fails_closed(self):
        fp = self.ac['fingerprint']
        with self.b.db:
            self.b.db.execute('UPDATE contact_controls SET record=? WHERE fingerprint=?',(bytes(50),fp))
        with self.assertRaises(InvalidTag):
            self.bob.contact(fp)
        with self.b.db:
            self.b.db.execute('DELETE FROM contact_controls WHERE fingerprint=?',(fp,))
        with self.assertRaisesRegex(ValueError,'Missing contact policy'):
            self.bob.contact(fp)

    def test_close_invalidates_existing_exchange_session(self):
        self.b.close()
        self.assertIsNone(self.bob.kem)
        self.assertIsNone(self.b.signer)
        self.assertIsNone(self.b.cipher)
        with self.assertRaisesRegex(ValueError,'locked'):
            self.bob.guard()
        with self.assertRaisesRegex(ValueError,'locked'):
            self.bob.card()

    def test_pending_receipt_cannot_bypass_revocation(self):
        incoming,outgoing = Path(self.temp.name)/'in',Path(self.temp.name)/'out'
        incoming.mkdir()
        outgoing.mkdir()
        envelope = self.alice.send(self.bc['fingerprint'],'hello')
        atomic_export(incoming,'message.json',envelope)
        agent = FolderIntake(self.bob,incoming,outgoing)
        agent.tick()
        with patch('live_delivery.atomic_export',side_effect=OSError('disk failure')):
            self.assertEqual(agent.tick()[0][1],'receipt_pending')
        self.bob.revoke(self.ac['fingerprint'],'Emergency containment')
        self.assertEqual(agent.tick()[0][1],'rejected')
        self.assertEqual(list(outgoing.iterdir()),[])

    def test_revocation_rolls_back_if_audit_write_fails(self):
        with patch.object(self.b,'audit',side_effect=RuntimeError('disk failure')):
            with self.assertRaises(RuntimeError):
                self.bob.revoke(self.ac['fingerprint'],'Lost device')
        self.assertEqual(self.bob.policy(self.ac['fingerprint'])['state'],'active')

    def test_missing_migration_marker_does_not_reset_revoked_contact(self):
        self.bob.revoke(self.ac['fingerprint'],'Lost device')
        with self.b.db:
            self.b.db.execute("DELETE FROM meta WHERE k='contact_controls_ready'")
        with self.assertRaisesRegex(ValueError,'marker missing'):
            Exchange(self.b)
