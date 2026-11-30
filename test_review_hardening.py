import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from core import Relay
from live_delivery import atomic_export
import wire_format


class ReviewHardeningTests(unittest.TestCase):
    def test_strict_parser_rejects_ambiguous_inputs(self):
        for value in (b'{"a":1,"a":2}',b'{"a":NaN}',b'{"a":Infinity}',b'[]',b'"text"',b'\xff',b'x'*250001,
                      ('{"a":'+('['*34)+'0'+(']'*34)+'}').encode()):
            with self.assertRaises(ValueError):
                wire_format.loads(value)
        self.assertEqual(wire_format.loads(b'{"a":1}'),{'a':1})

    def test_output_collision_does_not_read_entire_file(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder)/'existing.json').write_bytes(b'x'*1000000)
            with patch.object(Path,'read_bytes',side_effect=AssertionError('unbounded read')):
                with self.assertRaises(ValueError):
                    atomic_export(folder,'existing.json',{'small':True})

    def test_vault_lease_blocks_second_process_and_releases(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'vault.db'
            relay = Relay(path,'long test vault passphrase')
            try:
                program = "from core import Relay; import sys; r=Relay(sys.argv[1], 'long test vault passphrase'); r.close()"
                result = subprocess.run([sys.executable,'-c',program,str(path)],capture_output=True,text=True,timeout=20)
                self.assertNotEqual(result.returncode,0)
                self.assertIn('exclusive local lease',result.stderr)
            finally:
                relay.close()
            result = subprocess.run([sys.executable,'-c',program,str(path)],capture_output=True,text=True,timeout=20)
            self.assertEqual(result.returncode,0,result.stderr)

    def test_wrong_passphrase_releases_lease(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'vault.db'
            Relay(path,'long test vault passphrase').close()
            with self.assertRaisesRegex(ValueError,'Incorrect'):
                Relay(path,'wrong but long passphrase')
            Relay(path,'long test vault passphrase').close()
