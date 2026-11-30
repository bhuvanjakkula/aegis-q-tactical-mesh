"""Local encrypted store-and-forward research prototype. No network transport."""
import base64
import hashlib
import json
import os
import sqlite3
import time
import uuid
import weakref
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from cryptography.exceptions import InvalidTag, InvalidSignature
import pqc


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


class Relay:
    def __init__(self, path, password):
        from vault_lease import VaultLease
        if len(password) < 12:
            raise ValueError('Use a passphrase of at least 12 characters.')
        self.lease = VaultLease(path)
        try:
            self._initialize(path,password)
        except Exception:
            if hasattr(self,'db'):
                self.db.close()
            self.active = False
            self.cipher = self.signer = None
            self.lease.close()
            raise

    def _initialize(self,path,password):
        self.active = True
        self.sessions = weakref.WeakSet()
        if len(password) < 12:
            raise ValueError('Use a passphrase of at least 12 characters.')
        self.db = sqlite3.connect(path)
        self.db.executescript('''
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v BLOB NOT NULL);
        CREATE TABLE IF NOT EXISTS messages(id TEXT PRIMARY KEY, envelope TEXT NOT NULL,
          status TEXT NOT NULL, bytes INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS receipts(id TEXT PRIMARY KEY, received REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS audit(seq INTEGER PRIMARY KEY, event TEXT NOT NULL,
          previous TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS protected_keys(name TEXT PRIMARY KEY, wrapped BLOB NOT NULL);
        ''')
        row = self.db.execute("SELECT v FROM meta WHERE k='salt'").fetchone()
        salt = row[0] if row else os.urandom(16)
        key = Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(password.encode())
        self.cipher = AESGCM(key)
        if row:
            check = self.db.execute("SELECT v FROM meta WHERE k='check'").fetchone()[0]
            try:
                self.cipher.decrypt(check[:12], check[12:], b'aegis-v1')
            except Exception:
                self.db.close()
                raise ValueError('Incorrect passphrase or damaged vault.') from None
        else:
            nonce = os.urandom(12)
            with self.db:
                self.db.execute('INSERT INTO meta VALUES (?,?)', ('salt', salt))
                self.db.execute('INSERT INTO meta VALUES (?,?)',
                                ('check', nonce + self.cipher.encrypt(nonce, b'verified', b'aegis-v1')))
        # Provision once; later missing signing keys are an integrity error, never regenerated.
        if not self.db.execute("SELECT 1 FROM meta WHERE k='pqc_ready'").fetchone():
            with self.db:
                self._store_key('identity:ML-DSA-65', pqc.MLDSA65PrivateKey.generate().private_bytes_raw())
                self.db.execute("INSERT INTO meta VALUES ('pqc_ready',?)", (b'1',))
        self.signer = pqc.MLDSA65PrivateKey.from_seed_bytes(self._load_key('identity:ML-DSA-65'))

    def _store_key(self, name, seed):
        nonce = os.urandom(12)
        wrapped = nonce + self.cipher.encrypt(nonce, seed, name.encode())
        self.db.execute('INSERT INTO protected_keys VALUES (?,?)', (name, wrapped))

    def _load_key(self, name):
        self.ensure_unlocked()
        row = self.db.execute('SELECT wrapped FROM protected_keys WHERE name=?', (name,)).fetchone()
        if not row:
            raise ValueError('Required protected key missing; restore a trusted backup.')
        wrapped = row[0]
        return self.cipher.decrypt(wrapped[:12], wrapped[12:], name.encode())

    def ensure_unlocked(self):
        if not self.active:
            raise ValueError('Vault is locked. Reopen and unlock the application.')

    def _recipient_key(self, recipient, create=False):
        name = 'recipient:ML-KEM-768:' + recipient
        if create and not self.db.execute('SELECT 1 FROM protected_keys WHERE name=?', (name,)).fetchone():
            self._store_key(name, pqc.MLKEM768PrivateKey.generate().private_bytes_raw())
        return pqc.MLKEM768PrivateKey.from_seed_bytes(self._load_key(name))

    def _decrypt(self, envelope):
        header = envelope['header']
        if header['version'] == 2:
            return pqc.open_envelope(envelope, self._recipient_key(header['recipient']), self.signer)
        if header['version'] != 1:
            raise ValueError('Unsupported envelope version.')
        # Read-only compatibility for existing v0.1–v0.3 records.
        return self.cipher.decrypt(base64.b64decode(envelope['nonce'], validate=True),
                    base64.b64decode(envelope['ciphertext'], validate=True), canonical(header))

    def security_status(self):
        versions = {}
        for wire, in self.db.execute('SELECT envelope FROM messages'):
            try:
                version = str(json.loads(wire)['header']['version'])
            except (ValueError, KeyError, TypeError):
                version = 'unreadable'
            versions[version] = versions.get(version, 0) + 1
        return dict(new_message_suite=pqc.SUITE, signer_sha256=pqc.fingerprint(self.signer),
                    protected_key_count=self.db.execute('SELECT count(*) FROM protected_keys').fetchone()[0],
                    envelope_versions=versions, audit_valid=self.evidence()['chain_valid'],
                    trust='Simulation keys are local. Independent vault file exchange supports manually pinned public contacts in its separate exchange window. No automated PKI or independent protocol audit.')

    def audit(self, kind, detail):
        row = self.db.execute('SELECT digest FROM audit ORDER BY seq DESC LIMIT 1').fetchone()
        previous = row[0] if row else '0' * 64
        event = canonical({'time': time.time(), 'kind': kind, 'detail': detail}).decode()
        digest = hashlib.sha256(previous.encode() + event.encode()).hexdigest()
        self.db.execute('INSERT INTO audit(event,previous,digest) VALUES (?,?,?)',
                        (event, previous, digest))

    def enqueue(self, recipient, text, priority=2, ttl=3600):
        if not recipient.strip() or len(recipient) > 120:
            raise ValueError('Enter a recipient of 1–120 characters.')
        if not text.strip() or len(text.encode()) > 65536:
            raise ValueError('Message must contain 1–65536 bytes.')
        if priority not in (1, 2, 3) or not 1 <= ttl <= 604800:
            raise ValueError('Invalid priority or lifetime.')
        header = dict(version=1, id=str(uuid.uuid4()), recipient=recipient.strip(),
                      priority=priority, created=time.time(), expires=time.time() + ttl)
        with self.db:
            envelope = pqc.seal(header, text.encode(), self._recipient_key(header['recipient'], create=True), self.signer)
            wire = canonical(envelope).decode()
            self.db.execute('INSERT INTO messages VALUES (?,?,?,?)',
                            (header['id'], wire, 'queued', len(wire.encode())))
            self.audit('queued', header['id'])
        return envelope

    def receive(self, envelope):
        with self.db:
            return self._receive(envelope)

    def _receive(self, envelope):
        header = envelope['header']
        # Authenticate the entire routing header before trusting identifiers or deadlines.
        plaintext = self._decrypt(envelope)
        if header['expires'] <= time.time():
            raise ValueError('Unsupported or expired envelope.')
        if self.db.execute('SELECT 1 FROM receipts WHERE id=?', (header['id'],)).fetchone():
            raise ValueError('Replay rejected: message already received.')
        self.db.execute('INSERT INTO receipts VALUES (?,?)', (header['id'], time.time()))
        self.audit('received', header['id'])
        return plaintext.decode()

    def pending(self):
        result = []
        for mid, wire, status, size in self.db.execute('SELECT * FROM messages'):
            try:
                header = json.loads(wire)['header']
                if not isinstance(header, dict) or not all(k in header for k in ('priority','expires','created','recipient')):
                    raise ValueError('Malformed header')
                if not all(isinstance(header[k], (int, float)) for k in ('priority','expires','created')):
                    raise ValueError('Malformed scheduling metadata')
                header = dict(header, id=mid)
            except (ValueError, KeyError, TypeError):
                header = dict(id=mid, recipient='Unreadable envelope', priority=3, expires=0, created=0)
            result.append(dict(header, status=status, bytes=size))
        return sorted(result, key=lambda x: (x['priority'], x['expires'], x['created']))

    def inspect(self, message_id):
        row = self.db.execute('SELECT envelope,status,bytes FROM messages WHERE id=?', (message_id,)).fetchone()
        if not row:
            raise ValueError('Unknown message.')
        envelope = json.loads(row[0])
        header = envelope['header']
        plaintext = self._decrypt(envelope)
        if header['id'] != message_id or header['priority'] not in (1, 2, 3):
            raise ValueError('Invalid envelope identity or policy.')
        return dict(header=header, status=row[1], bytes=len(canonical(envelope)),
                    plaintext=plaintext.decode(), authenticated=True)

    def cancel(self, message_id):
        with self.db:
            changed = self.db.execute("UPDATE messages SET status='cancelled' WHERE id=? AND status='queued'", (message_id,)).rowcount
            if not changed:
                raise ValueError('Only queued messages can be cancelled.')
            self.audit('cancelled', message_id)

    def continuity(self, capacity, interval, count=4):
        from continuity import solve, verify
        if type(capacity) is not int or not 0 <= capacity <= 500000000:
            raise ValueError('Capacity must be 0–500000000 bytes.')
        if type(interval) is not int or not 1 <= interval <= 86400 or type(count) is not int or not 1 <= count <= 6:
            raise ValueError('Use 1–6 windows spaced 1–86400 seconds apart.')
        if not self.evidence()['chain_valid']:
            raise ValueError('Audit integrity failure: analysis blocked.')
        now = time.time()
        messages = []
        for mid, in self.db.execute("SELECT id FROM messages WHERE status='queued'").fetchall():
            v = self.inspect(mid)
            h = v['header']
            messages.append(dict(id=mid, recipient=h['recipient'], priority=h['priority'], expires=h['expires'], bytes=v['bytes']))
        windows = [dict(at=now + i*interval, capacity=capacity) for i in range(count)]
        baseline = solve(messages, windows, now)
        expanded = solve(messages, [dict(w, capacity=capacity*2) for w in windows], now)
        outage = solve(messages, [dict(w, capacity=0 if i == 0 else capacity) for i,w in enumerate(windows)], now)
        return dict(baseline=baseline, double_capacity=expanded, first_window_outage=outage,
                    feasibility_verified=all(verify(r) for r in (baseline,expanded,outage)),
                    audit_head=self.evidence()['head'], generated_at=now,
                    note='Read-only planning. No queue mutation or delivery occurs. Hash binds inputs but is not a signature.')

    def plan(self, budget):
        if not isinstance(budget, int) or budget < 0:
            raise ValueError('Budget must be a nonnegative integer.')
        result = []
        for item in self.pending():
            if item['status'] != 'queued':
                continue
            verified = self.inspect(item['id'])
            size = verified['bytes']
            decision = 'expired' if verified['header']['expires'] <= time.time() else 'send' if size <= budget else 'defer'
            if decision == 'send':
                budget -= size
            result.append(dict(id=item['id'], recipient=verified['header']['recipient'],
                               bytes=size, decision=decision, remaining_budget=budget))
        return result

    def advance(self, online, budget):
        if not isinstance(budget, int) or budget < 0:
            raise ValueError('Budget must be a nonnegative integer.')
        if not self.evidence()['chain_valid']:
            raise ValueError('Audit integrity check failed. Delivery blocked; preserve the vault for investigation.')
        outcomes = []
        # Validate records before reading routing metadata or calculating scheduling order.
        for mid, in self.db.execute("SELECT id FROM messages WHERE status='queued'").fetchall():
            try:
                self.inspect(mid)
            except (InvalidTag, InvalidSignature, ValueError, KeyError, TypeError, OverflowError):
                with self.db:
                    self.db.execute("UPDATE messages SET status='quarantined' WHERE id=?", (mid,))
                    self.audit('quarantined', mid)
                outcomes.append((mid, 'quarantined'))
        for item in self.pending():
            if item['status'] != 'queued':
                continue
            if item['expires'] <= time.time():
                with self.db:
                    self.db.execute("UPDATE messages SET status='expired' WHERE id=?", (item['id'],))
                    self.audit('expired', item['id'])
                outcomes.append((item['id'], 'expired'))
                continue
            size = self.inspect(item['id'])['bytes']
            if not online or size > budget:
                continue
            wire = self.db.execute('SELECT envelope FROM messages WHERE id=?', (item['id'],)).fetchone()[0]
            # One atomic transaction: simulated recipient acceptance and local ACK.
            with self.db:
                self._receive(json.loads(wire))
                self.db.execute("UPDATE messages SET status='delivered' WHERE id=?", (item['id'],))
                self.audit('acknowledged', item['id'])
            budget -= size
            outcomes.append((item['id'], 'delivered'))
        return outcomes

    def evidence(self):
        events = [dict(seq=r[0], event=json.loads(r[1]), previous=r[2], digest=r[3])
                  for r in self.db.execute('SELECT * FROM audit ORDER BY seq')]
        previous = '0' * 64
        valid = True
        for event in events:
            digest = hashlib.sha256(previous.encode() + canonical(event['event'])).hexdigest()
            valid &= event['previous'] == previous and event['digest'] == digest
            previous = event['digest']
        return dict(version=1, chain_valid=bool(valid), head=previous, events=events,
                    limitation='Unkeyed local hash chain: external anchoring required to detect full rewrite or truncation.')

    def close(self):
        if not self.active:
            return
        self.active = False
        for session in list(self.sessions):
            session.kem = None
        self.db.close()
        self.lease.close()
        self.cipher = None
        self.signer = None
