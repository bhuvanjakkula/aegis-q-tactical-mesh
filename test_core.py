import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from cryptography.exceptions import InvalidTag, InvalidSignature
from core import Relay


class RelayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / 'test.db'
        self.relay = Relay(self.path, 'a long test passphrase')

    def tearDown(self):
        self.relay.close()
        self.temp.cleanup()

    def test_offline_restart_and_delivery(self):
        self.relay.enqueue('support', 'private payload')
        self.assertEqual(self.relay.advance(False, 10000), [])
        self.relay.close()
        self.relay = Relay(self.path, 'a long test passphrase')
        self.assertEqual(self.relay.advance(True, 10000)[0][1], 'delivered')
        self.assertEqual(self.relay.advance(True, 10000), [])
        self.assertNotIn(b'private payload', self.path.read_bytes())

    def test_authenticated_header_and_replay(self):
        envelope = self.relay.enqueue('support', 'hello')
        changed = copy.deepcopy(envelope)
        changed['header']['recipient'] = 'attacker'
        with self.assertRaises((InvalidTag, InvalidSignature, ValueError)):
            self.relay.receive(changed)
        self.assertEqual(self.relay.receive(envelope), 'hello')
        with self.assertRaisesRegex(ValueError, 'Replay'):
            self.relay.receive(envelope)

    def test_priority_and_budget(self):
        self.relay.enqueue('bulk', 'hello', 3)
        urgent = self.relay.enqueue('urgent', 'hello', 1)
        budget = self.relay.pending()[0]['bytes']
        self.assertEqual(self.relay.advance(True, budget), [(urgent['header']['id'], 'delivered')])
        self.assertEqual(sum(x['status']=='queued' for x in self.relay.pending()), 1)

    def test_expiry_even_offline(self):
        with patch('core.time.time', return_value=100):
            self.relay.enqueue('support', 'hello', ttl=1)
        self.assertEqual(self.relay.advance(False, 0)[0][1], 'expired')

    def test_wrong_password(self):
        self.relay.close()
        with self.assertRaisesRegex(ValueError, 'Incorrect'):
            Relay(self.path, 'a different long passphrase')

    def test_audit_tampering(self):
        self.relay.enqueue('support', 'hello')
        self.assertTrue(self.relay.evidence()['chain_valid'])
        with self.relay.db:
            self.relay.db.execute("UPDATE audit SET digest='corrupted' WHERE seq=1")
        self.assertFalse(self.relay.evidence()['chain_valid'])

    def test_ack_failure_rolls_back_receipt(self):
        envelope = self.relay.enqueue('support', 'hello')
        original = self.relay.audit
        def fail(kind, detail):
            if kind == 'acknowledged':
                raise RuntimeError('simulated disk failure')
            original(kind, detail)
        with patch.object(self.relay, 'audit', side_effect=fail):
            with self.assertRaises(RuntimeError):
                self.relay.advance(True, 10000)
        self.assertEqual(self.relay.pending()[0]['status'], 'queued')
        self.assertEqual(self.relay.db.execute('SELECT count(*) FROM receipts').fetchone()[0], 0)
        self.assertEqual(self.relay.advance(True, 10000), [(envelope['header']['id'], 'delivered')])

    def test_inspection_does_not_receive(self):
        envelope = self.relay.enqueue('support', 'inspect me')
        self.assertEqual(self.relay.inspect(envelope['header']['id'])['plaintext'], 'inspect me')
        self.assertEqual(self.relay.db.execute('SELECT count(*) FROM receipts').fetchone()[0], 0)

    def test_cancel_and_plan_without_mutation(self):
        envelope = self.relay.enqueue('support', 'hello')
        self.assertEqual(self.relay.plan(10000)[0]['decision'], 'send')
        self.assertEqual(self.relay.pending()[0]['status'], 'queued')
        self.relay.cancel(envelope['header']['id'])
        self.assertEqual(self.relay.advance(True, 10000), [])
        self.assertEqual(self.relay.pending()[0]['status'], 'cancelled')

    def test_audit_failure_blocks_delivery(self):
        self.relay.enqueue('support', 'hello')
        with self.relay.db:
            self.relay.db.execute("UPDATE audit SET digest='bad'")
        with self.assertRaisesRegex(ValueError, 'integrity'):
            self.relay.advance(True, 10000)
        self.assertEqual(self.relay.pending()[0]['status'], 'queued')

    def test_corrupt_packet_quarantined_without_blocking_healthy(self):
        bad = self.relay.enqueue('support', 'bad')['header']['id']
        good = self.relay.enqueue('support', 'good')['header']['id']
        with self.relay.db:
            self.relay.db.execute("UPDATE messages SET envelope='{}' WHERE id=?", (bad,))
        outcomes = self.relay.advance(True, 10000)
        self.assertIn((bad, 'quarantined'), outcomes)
        self.assertIn((good, 'delivered'), outcomes)

    def test_stored_size_cannot_bypass_budget(self):
        self.relay.enqueue('support', 'hello')
        with self.relay.db:
            self.relay.db.execute('UPDATE messages SET bytes=0')
        self.assertEqual(self.relay.advance(True, 0), [])

    def test_continuity_is_readonly_and_uses_authenticated_size(self):
        self.relay.enqueue('support', 'hello')
        before = self.relay.evidence()['head']
        report = self.relay.continuity(10000, 60, 3)
        self.assertTrue(report['feasibility_verified'])
        self.assertEqual(report['baseline']['delivered_by_priority'], [0,1,0])
        self.assertEqual(before, self.relay.evidence()['head'])
        self.assertEqual(self.relay.pending()[0]['status'], 'queued')


if __name__ == '__main__':
    unittest.main()
