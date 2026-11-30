"""Reproducible two-vault functional demonstration; no files or keys retained."""
import json
from core import Relay
from exchange import Exchange


def demonstrate():
    alice = Relay(':memory:', 'temporary alice demo passphrase')
    bob = Relay(':memory:', 'temporary bob different demo passphrase')
    try:
        sender, receiver = Exchange(alice), Exchange(bob)
        a, b = sender.card(), receiver.card()
        # Test harness only: public fingerprints are trusted by direct object access.
        # Human use requires independent fingerprint verification before enrollment.
        sender.enroll(b,b['fingerprint'])
        receiver.enroll(a,a['fingerprint'])
        envelope = sender.send(b['fingerprint'],'Water treatment station requests replacement filters.')
        accepted = receiver.accept(envelope)
        sender.accept_ack(accepted['ack'])
        return dict(separate_private_keys=sender.kem.private_bytes_raw()!=receiver.kem.private_bytes_raw(),
                    received_plaintext_matches=accepted['plaintext']=='Water treatment station requests replacement filters.',
                    sender_status=sender.history()[0]['status'],
                    envelope_bytes=len(json.dumps(envelope).encode()),
                    sender_audit_valid=alice.evidence()['chain_valid'],
                    recipient_audit_valid=bob.evidence()['chain_valid'],
                    note='Local in-memory functional test using two independently provisioned vaults, not a network or external audit.')
    finally:
        alice.close()
        bob.close()


if __name__ == '__main__':
    print(json.dumps(demonstrate(),indent=2))
