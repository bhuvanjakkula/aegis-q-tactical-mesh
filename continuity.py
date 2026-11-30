"""Bounded exact allocation of indivisible envelopes to assumed delivery windows."""
import hashlib
import json
import math
from functools import lru_cache


def solve(messages, windows, now):
    if not isinstance(now, (int, float)) or not math.isfinite(now):
        raise ValueError('Invalid analysis time.')
    if len(messages) > 12 or not 1 <= len(windows) <= 6:
        raise ValueError('Exact analysis supports at most 12 messages and 1–6 windows.')
    if len({m['id'] for m in messages}) != len(messages):
        raise ValueError('Message IDs must be unique.')
    for m in messages:
        if m['priority'] not in (1, 2, 3) or type(m['bytes']) is not int or m['bytes'] <= 0 or not math.isfinite(m['expires']):
            raise ValueError('Invalid message policy.')
    for w in windows:
        if type(w['capacity']) is not int or not 0 <= w['capacity'] <= 10**9 or not math.isfinite(w['at']) or w['at'] < now:
            raise ValueError('Invalid delivery window.')
    if any(windows[i]['at'] >= windows[i+1]['at'] for i in range(len(windows)-1)):
        raise ValueError('Window times must strictly increase.')
    ordered = sorted(messages, key=lambda m: (m['priority'], m['expires'], m['id']))
    eligible = [[i for i,w in enumerate(windows) if w['at'] < m['expires']] for m in ordered]
    visits = 0

    @lru_cache(maxsize=None)
    def search(index, remaining):
        nonlocal visits
        visits += 1
        if visits > 60000:
            raise ValueError('Exact search limit reached. Reduce messages or windows; no optimality claim produced.')
        if index == len(ordered):
            return (0, 0, 0), ()
        score, tail = search(index + 1, remaining)
        best = score, (-1,) + tail
        m = ordered[index]
        for slot in eligible[index]:
            if remaining[slot] < m['bytes']:
                continue
            capacity = list(remaining)
            capacity[slot] -= m['bytes']
            score, tail = search(index + 1, tuple(capacity))
            score = list(score)
            score[m['priority']-1] += 1
            candidate = tuple(score), (slot,) + tail
            # Lexicographic priority counts: urgent first, then standard, then bulk.
            # Equal objectives retain the first deterministic assignment found.
            if candidate[0] > best[0]:
                best = candidate
        return best

    counts, assignment = search(0, tuple(w['capacity'] for w in windows))
    allocation, blocked = [], []
    for i, slot in enumerate(assignment):
        m = ordered[i]
        if slot >= 0:
            allocation.append(dict(id=m['id'], recipient=m['recipient'], bytes=m['bytes'], priority=m['priority'], window=slot, at=windows[slot]['at']))
        else:
            options = eligible[i]
            reason = ('deadline precedes every window' if not options else
                      'envelope exceeds every eligible window' if all(m['bytes'] > windows[s]['capacity'] for s in options) else
                      'capacity contention under priority objective')
            blocked.append(dict(id=m['id'], recipient=m['recipient'], reason=reason))
    snapshot = dict(messages=ordered, windows=windows, now=now)
    digest = hashlib.sha256(json.dumps(snapshot, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return dict(input=snapshot, input_sha256=digest, optimal=True, states_evaluated=visits,
                objective='Maximize delivered counts lexicographically: urgent, standard, bulk.',
                delivered_by_priority=list(counts), allocations=allocation, blocked=blocked,
                limitation='Conditional on supplied capacities and times; whole envelopes only, no retries, fragmentation, transport overhead beyond envelope, or remote ACK delay. Not a delivery guarantee.')


def verify(report):
    """Independently check feasibility and input binding; does not prove optimality."""
    try:
        snapshot = report['input']
        digest = hashlib.sha256(json.dumps(snapshot, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        if digest != report['input_sha256']:
            return False
        messages = {m['id']: m for m in snapshot['messages']}
        used = [0] * len(snapshot['windows'])
        seen, counts = set(), [0, 0, 0]
        for a in report['allocations']:
            m = messages[a['id']]
            s = a['window']
            if type(s) is not int or not 0 <= s < len(used) or a['id'] in seen:
                return False
            w = snapshot['windows'][s]
            if not snapshot['now'] <= w['at'] < m['expires'] or a['bytes'] != m['bytes'] or a['priority'] != m['priority'] or a['at'] != w['at'] or a['recipient'] != m['recipient']:
                return False
            seen.add(a['id'])
            used[s] += m['bytes']
            counts[m['priority']-1] += 1
        blocked = [m['id'] for m in report['blocked']]
        return (len(set(blocked)) == len(blocked) and not seen.intersection(blocked)
                and seen.union(blocked) == set(messages) and counts == report['delivered_by_priority']
                and all(n <= w['capacity'] for n,w in zip(used,snapshot['windows'])))
    except (KeyError, TypeError, ValueError, IndexError):
        return False
