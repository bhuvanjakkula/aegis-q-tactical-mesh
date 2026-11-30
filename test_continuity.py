import copy
import itertools
import random
import unittest
from continuity import solve, verify


def message(mid, size=4, priority=1, expires=100):
    return dict(id=mid, recipient='support-'+mid, bytes=size, priority=priority, expires=expires)


class ContinuityTests(unittest.TestCase):
    def test_exact_beats_greedy_packing(self):
        # Greedy takes size 6 and schedules one; exact takes 5+5 and schedules two.
        report = solve([message('a',6),message('b',5),message('c',5)], [dict(at=0,capacity=10)], 0)
        self.assertEqual(report['delivered_by_priority'], [2,0,0])
        self.assertTrue(verify(report))

    def test_priority_overrides_total_count(self):
        r = solve([message('urgent',10),message('b',5,2),message('c',5,2)], [dict(at=0,capacity=10)], 0)
        self.assertEqual(r['delivered_by_priority'], [1,0,0])

    def test_deadline_is_strict_and_no_fragmentation(self):
        r = solve([message('late',1,expires=0),message('large',11)], [dict(at=0,capacity=10),dict(at=10,capacity=10)], 0)
        self.assertEqual(len(r['allocations']), 0)
        self.assertEqual(len(r['blocked']), 2)

    def test_verifier_rejects_modified_assignment_and_input(self):
        r = solve([message('a')], [dict(at=0,capacity=10)], 0)
        bad = copy.deepcopy(r)
        bad['allocations'][0]['bytes'] = 1
        self.assertFalse(verify(bad))
        bad = copy.deepcopy(r)
        bad['input']['windows'][0]['capacity'] = 0
        self.assertFalse(verify(bad))

    def test_explicit_limits(self):
        with self.assertRaises(ValueError):
            solve([message(str(i)) for i in range(13)], [dict(at=0,capacity=10)], 0)
        with self.assertRaises(ValueError):
            solve([], [dict(at=10,capacity=10),dict(at=0,capacity=10)], 0)

    def test_small_cases_against_exhaustive_oracle(self):
        rng = random.Random(42)
        for _ in range(35):
            messages = [message(str(i),rng.randint(1,8),rng.randint(1,3),rng.choice([1,11,21])) for i in range(5)]
            windows = [dict(at=0,capacity=rng.randint(0,12)),dict(at=10,capacity=rng.randint(0,12))]
            best = (0,0,0)
            for choices in itertools.product((-1,0,1), repeat=5):
                used, counts, valid = [0,0], [0,0,0], True
                for m,s in zip(messages, choices):
                    if s == -1:
                        continue
                    if windows[s]['at'] >= m['expires']:
                        valid = False
                    used[s] += m['bytes']
                    counts[m['priority']-1] += 1
                if valid and all(n <= w['capacity'] for n,w in zip(used,windows)):
                    best = max(best,tuple(counts))
            report = solve(messages,windows,0)
            self.assertEqual(tuple(report['delivered_by_priority']),best)
            self.assertTrue(verify(report))
