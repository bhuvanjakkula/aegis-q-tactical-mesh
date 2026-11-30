"""Reproduce exported planning objectives without a vault or decryption key."""
import json
import sys
from pathlib import Path
from continuity import solve, verify


def check_bundle(bundle):
    for key in ('baseline', 'double_capacity', 'first_window_outage'):
        report = bundle[key]
        if not verify(report):
            raise ValueError(f'{key}: feasibility or input hash check failed')
        inputs = report['input']
        reproduced = solve(inputs['messages'], inputs['windows'], inputs['now'])
        if reproduced['delivered_by_priority'] != report['delivered_by_priority']:
            raise ValueError(f'{key}: objective differs from exact recomputation')
    return True


if __name__ == '__main__':
    try:
        path = Path(sys.argv[1])
        if path.stat().st_size > 2_000_000:
            raise ValueError('Analysis file exceeds 2 MB limit.')
        check_bundle(json.loads(path.read_text(encoding='utf-8')))
        print('VERIFIED: input hashes, allocation feasibility, and exact priority objectives reproduced.')
        print('This verifies the supplied model; it does not authenticate the source or guarantee delivery.')
    except (ValueError, KeyError, TypeError, IndexError, OSError) as exc:
        print(f'NOT VERIFIED: {exc}', file=sys.stderr)
        sys.exit(1)
