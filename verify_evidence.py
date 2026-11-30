import json
import sys
from pathlib import Path
from cryptography.exceptions import InvalidSignature
from pqc import verify_evidence

if __name__ == '__main__':
    try:
        path = Path(sys.argv[1])
        if path.stat().st_size > 5_000_000:
            raise ValueError('Evidence exceeds 5 MB limit.')
        verify_evidence(json.loads(path.read_text(encoding='utf-8')), sys.argv[2])
        print('VERIFIED: ML-DSA-65 signature matches the independently supplied signer fingerprint.')
        print('Signature authenticates this snapshot, not completeness or freshness of the audit history.')
    except (ValueError, InvalidSignature, KeyError, TypeError, IndexError, OSError) as exc:
        print(f'NOT VERIFIED: {exc}', file=sys.stderr)
        sys.exit(1)
