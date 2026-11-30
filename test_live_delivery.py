import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from core import Relay
from exchange import Exchange
from live_delivery import FolderIntake, atomic_export


class LiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.incoming = self.root/'incoming'
        self.receipts = self.root/'receipts'
        self.incoming.mkdir()
        self.receipts.mkdir()
        self.a = Relay(':memory:','alice temporary long passphrase')
        self.b = Relay(':memory:','bob temporary different passphrase')
        self.alice,self.bob = Exchange(self.a),Exchange(self.b)
        ac,bc = self.alice.card(),self.bob.card()
        self.alice.enroll(bc,bc['fingerprint'])
        self.bob.enroll(ac,ac['fingerprint'])
        self.peer = bc['fingerprint']

    def tearDown(self):
        self.a.close()
        self.b.close()
        self.temp.cleanup()

    def deliver(self):
        envelope = self.alice.send(self.peer,'Live request for replacement parts')
        atomic_export(self.incoming,'message.json',envelope)
        return envelope

    def test_live_roundtrip_and_restart_deduplication(self):
        envelope = self.deliver()
        intake = FolderIntake(self.bob,self.incoming,self.receipts)
        self.assertEqual(intake.tick(),[])
        self.assertEqual(intake.tick(),[('message.json','accepted')])
        sender = FolderIntake(self.alice,self.receipts)
        sender.tick()
        self.assertEqual(sender.tick()[0][1],'acknowledged')
        self.assertEqual(self.alice.history()[0]['status'],'acknowledged')
        restarted = FolderIntake(self.bob,self.incoming,self.receipts)
        restarted.tick()
        self.assertEqual(restarted.tick(),[])
        self.assertEqual(len(self.bob.history()),1)
        self.assertTrue((self.incoming/'message.json').exists())

    def test_partial_file_waits_then_retries_changed_content(self):
        path = self.incoming/'partial.json'
        path.write_text('{',encoding='utf-8')
        agent = FolderIntake(self.bob,self.incoming)
        agent.tick()
        self.assertEqual(agent.tick()[0][1],'rejected')
        path.write_text(json.dumps(self.alice.send(self.peer,'complete message')),encoding='utf-8')
        self.assertEqual(agent.tick(),[])
        self.assertEqual(agent.tick()[0][1],'accepted')

    def test_unknown_sender_can_retry_after_enrollment(self):
        envelope = self.deliver()
        with self.b.db:
            self.b.db.execute('DELETE FROM contacts')
        agent = FolderIntake(self.bob,self.incoming)
        agent.tick()
        self.assertEqual(agent.tick()[0][1],'rejected')
        ac = self.alice.card()
        self.bob.enroll(ac,ac['fingerprint'])
        self.assertEqual(agent.tick(),[])
        agent.retry_rejected()
        self.assertEqual(agent.tick()[0][1],'accepted')

    def test_receipt_disk_failure_recovers_without_reaccepting(self):
        self.deliver()
        agent = FolderIntake(self.bob,self.incoming,self.receipts)
        agent.tick()
        with patch('live_delivery.atomic_export',side_effect=OSError('disk unavailable')):
            self.assertEqual(agent.tick()[0][1],'receipt_pending')
        self.assertEqual(len(self.bob.history()),1)
        self.assertEqual(agent.tick()[0][1],'accepted')
        self.assertEqual(len(self.bob.history()),1)

    def test_atomic_export_preserves_collision(self):
        atomic_export(self.incoming,'test.json',{'a':1})
        atomic_export(self.incoming,'test.json',{'a':1})
        with self.assertRaises(ValueError):
            atomic_export(self.incoming,'test.json',{'a':2})
        self.assertEqual(json.loads((self.incoming/'test.json').read_text()),{'a':1})
        self.assertEqual(list(self.incoming.glob('*.part')),[])

    def test_cards_never_auto_enrolled_and_audit_failure_stops(self):
        atomic_export(self.incoming,'contact.json',self.alice.card())
        agent = FolderIntake(self.bob,self.incoming)
        agent.tick()
        self.assertEqual(agent.tick()[0][1],'rejected')
        with self.b.db:
            self.b.db.execute("UPDATE audit SET digest='bad'")
        with self.assertRaisesRegex(ValueError,'integrity'):
            agent.tick()

    def test_input_limits_and_same_folder_rejected(self):
        with self.assertRaises(ValueError):
            FolderIntake(self.bob,self.incoming,self.incoming)
        (self.incoming/'large.json').write_bytes(b'x'*250001)
        agent = FolderIntake(self.bob,self.incoming)
        agent.tick()
        self.assertEqual(agent.tick()[0][1],'rejected')
