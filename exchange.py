"""Offline file exchange across independent vaults with manually pinned contacts."""
import hashlib
import json
import math
import os
import time
import uuid
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PublicKey
import pqc
import wire_format

CARD_CONTEXT = b'AEGIS-CONTACT-V1'
ACK_CONTEXT = b'AEGIS-OFFLINE-ACK-V1'


def digest(value):
    return hashlib.sha256(pqc.wire(value)).hexdigest()


def read_file(path):
    path = Path(path)
    if path.stat().st_size > 250000:
        raise ValueError('Exchange file exceeds 250 KB limit.')
    with path.open('rb') as handle:
        raw = handle.read(250001)
    if len(raw) > 250000:
        raise ValueError('Exchange file exceeds 250 KB limit.')
    return wire_format.loads(raw)


class Exchange:
    def __init__(self, relay):
        self.relay = relay
        self.db = relay.db
        controls_existed = self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='contact_controls'").fetchone()
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS contacts(fingerprint TEXT PRIMARY KEY, card TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS transfers(id TEXT PRIMARY KEY, direction TEXT NOT NULL,
          peer TEXT NOT NULL, envelope TEXT NOT NULL, status TEXT NOT NULL, body BLOB, ack TEXT);
        CREATE TABLE IF NOT EXISTS contact_controls(fingerprint TEXT PRIMARY KEY, record BLOB NOT NULL);
        ''')
        if not self.db.execute("SELECT 1 FROM meta WHERE k='exchange_ready'").fetchone():
            with self.db:
                relay._store_key('exchange:ML-KEM-768', pqc.MLKEM768PrivateKey.generate().private_bytes_raw())
                self.db.execute("INSERT INTO meta VALUES ('exchange_ready',?)", (b'1',))
        self.kem = pqc.MLKEM768PrivateKey.from_seed_bytes(relay._load_key('exchange:ML-KEM-768'))
        relay.sessions.add(self)
        if not self.db.execute("SELECT 1 FROM meta WHERE k='contact_controls_ready'").fetchone():
            if controls_existed:
                raise ValueError('Contact policy initialization marker missing. Refusing to reset existing trust policies.')
            with self.db:
                for fp, in self.db.execute('SELECT fingerprint FROM contacts').fetchall():
                    self._set_policy(fp,'active','Migrated existing pinned contact')
                self.db.execute("INSERT INTO meta VALUES ('contact_controls_ready',?)",(b'1',))

    def guard(self):
        self.relay.ensure_unlocked()
        if not self.relay.evidence()['chain_valid']:
            raise ValueError('Audit integrity failure: exchange blocked.')

    def card(self):
        self.relay.ensure_unlocked()
        body = dict(version=1, purpose='aegis-offline-contact', kem=pqc.encode(pqc.public(self.kem)),
                    signing=pqc.encode(pqc.public(self.relay.signer)))
        return dict(body=body, fingerprint=digest(body),
                    signature=pqc.encode(self.relay.signer.sign(pqc.wire(body), CARD_CONTEXT)))

    def enroll(self, card, trusted_fingerprint):
        self.guard()
        body = card['body']
        if set(body) != {'version','purpose','kem','signing'} or body['version'] != 1 or body['purpose'] != 'aegis-offline-contact':
            raise ValueError('Unsupported contact card.')
        fp = digest(body)
        if fp != trusted_fingerprint.strip().lower() or fp != card['fingerprint']:
            raise ValueError('Contact does not match independently verified fingerprint.')
        MLKEM768PublicKey.from_public_bytes(pqc.decode(body['kem']))
        pqc.MLDSA65PublicKey.from_public_bytes(pqc.decode(body['signing'])).verify(pqc.decode(card['signature']),pqc.wire(body),CARD_CONTEXT)
        if fp == self.card()['fingerprint']:
            raise ValueError('Enroll a separate vault, not yourself.')
        exists = self.db.execute('SELECT 1 FROM contacts WHERE fingerprint=?',(fp,)).fetchone()
        if exists and self.policy(fp)['state'] != 'active':
            raise ValueError('Contact revoked. Use explicit reactivation after independently verifying its fingerprint.')
        with self.db:
            self.db.execute('INSERT OR IGNORE INTO contacts VALUES (?,?)',(fp,json.dumps(card)))
            if not exists:
                self._set_policy(fp,'active','Manually pinned contact')
            self.relay.audit('contact_enrolled',fp)
        return fp

    def contacts(self):
        return [r[0] for r in self.db.execute('SELECT fingerprint FROM contacts ORDER BY fingerprint')
                if self.policy(r[0])['state'] == 'active']

    def _set_policy(self, fp, state, reason):
        nonce = os.urandom(12)
        payload = pqc.wire(dict(state=state,reason=reason,updated=time.time()))
        record = nonce + self.relay.cipher.encrypt(nonce,payload,('contact-policy:'+fp).encode())
        self.db.execute('INSERT OR REPLACE INTO contact_controls VALUES (?,?)',(fp,record))

    def policy(self, fp):
        self.relay.ensure_unlocked()
        row = self.db.execute('SELECT record FROM contact_controls WHERE fingerprint=?',(fp,)).fetchone()
        if not row:
            raise ValueError('Missing contact policy. Contact blocked; restore trusted vault data.')
        record = row[0]
        policy = json.loads(self.relay.cipher.decrypt(record[:12],record[12:],('contact-policy:'+fp).encode()))
        if policy['state'] not in ('active','revoked'):
            raise ValueError('Invalid contact policy.')
        return policy

    def contact_statuses(self):
        return [dict(fingerprint=fp,**self.policy(fp)) for fp, in self.db.execute('SELECT fingerprint FROM contacts ORDER BY fingerprint')]

    def revoke(self, fp, reason):
        self.guard()
        if not isinstance(reason,str) or not 1 <= len(reason.strip()) <= 300:
            raise ValueError('Provide a revocation reason of 1–300 characters.')
        self.contact(fp)
        with self.db:
            self._set_policy(fp,'revoked',reason.strip())
            self.relay.audit('contact_revoked',dict(fingerprint=fp,reason=reason.strip()))

    def reactivate(self, fp, independently_verified_fingerprint):
        self.guard()
        if fp != independently_verified_fingerprint.strip().lower():
            raise ValueError('Independent fingerprint does not match contact.')
        if self.policy(fp)['state'] != 'revoked':
            raise ValueError('Contact is not revoked.')
        with self.db:
            self._set_policy(fp,'active','Explicitly reactivated after independent fingerprint check')
            self.relay.audit('contact_reactivated',fp)

    def contact(self, fp):
        row = self.db.execute('SELECT card FROM contacts WHERE fingerprint=?',(fp,)).fetchone()
        if not row:
            raise ValueError('Unknown sender or recipient. Verify and enroll the public contact card first.')
        if self.policy(fp)['state'] != 'active':
            raise ValueError('Contact revoked: new sends, incoming messages and acknowledgments are blocked.')
        card = json.loads(row[0])
        if digest(card['body']) != fp:
            raise ValueError('Stored contact fingerprint mismatch.')
        return card['body']

    def send(self, peer, text, ttl=3600):
        self.guard()
        if not isinstance(text,str) or not text.strip() or len(text.encode()) > 65536 or type(ttl) is not int or not 1 <= ttl <= 604800:
            raise ValueError('Use a 1–65536 byte message and lifetime of 1–604800 seconds.')
        body = self.contact(peer)
        now = time.time()
        header = dict(id=str(uuid.uuid4()), recipient=peer, sender=self.card()['fingerprint'],
                      purpose='aegis-offline-transfer-v1', created=now, expires=now+ttl, priority=2)
        envelope = pqc.seal(header,text.encode(),MLKEM768PublicKey.from_public_bytes(pqc.decode(body['kem'])),self.relay.signer)
        with self.db:
            self.db.execute('INSERT INTO transfers VALUES (?,?,?,?,?,?,?)',
                            (header['id'],'outgoing',peer,json.dumps(envelope),'exported',None,None))
            self.relay.audit('offline_exported',header['id'])
        return envelope

    def accept(self, envelope):
        self.guard()
        if len(pqc.wire(envelope)) > 250000:
            raise ValueError('Envelope exceeds limit.')
        h = envelope['header']
        me = self.card()['fingerprint']
        if h['purpose'] != 'aegis-offline-transfer-v1' or h['recipient'] != me:
            raise ValueError('Wrong recipient or purpose.')
        peer = self.contact(h['sender'])
        plaintext = pqc.open_envelope(envelope,self.kem,pqc.MLDSA65PublicKey.from_public_bytes(pqc.decode(peer['signing'])))
        now = time.time()
        if (type(h['created']) not in (int,float) or type(h['expires']) not in (int,float)
            or not math.isfinite(h['created']) or not math.isfinite(h['expires'])
            or not h['created'] <= now < h['expires'] or h['expires']-h['created'] > 604800):
            raise ValueError(f"Expired message or invalid timestamps. Local time={now:.0f}, sender-created={h['created']}, expires={h['expires']}. Check both device clocks.")
        uuid.UUID(h['id'])
        if len(plaintext) > 65536:
            raise ValueError('Plaintext exceeds message limit.')
        text = plaintext.decode()
        ack_body = dict(version=1,purpose='aegis-offline-ack',id=h['id'],envelope_sha256=digest(envelope),
                        sender=h['sender'],receiver=me,accepted_at=now)
        ack = dict(body=ack_body,signature=pqc.encode(self.relay.signer.sign(pqc.wire(ack_body),ACK_CONTEXT)))
        nonce = os.urandom(12)
        stored = nonce + self.relay.cipher.encrypt(nonce,plaintext,('offline-inbox:'+h['id']).encode())
        with self.db:
            if self.db.execute('SELECT 1 FROM transfers WHERE id=?',(h['id'],)).fetchone():
                raise ValueError('Replay rejected: transfer already recorded.')
            self.db.execute('INSERT INTO transfers VALUES (?,?,?,?,?,?,?)',
                            (h['id'],'incoming',h['sender'],json.dumps(envelope),'received',stored,json.dumps(ack)))
            self.relay.audit('offline_received',h['id'])
        return dict(id=h['id'],plaintext=text,ack=ack)

    def accept_ack(self, ack):
        self.guard()
        body = ack['body']
        row = self.db.execute("SELECT envelope,peer,status FROM transfers WHERE id=? AND direction='outgoing'",(body['id'],)).fetchone()
        if not row:
            raise ValueError('No matching outgoing transfer.')
        if (body['version'] != 1 or body['purpose'] != 'aegis-offline-ack' or body['receiver'] != row[1]
            or body['sender'] != self.card()['fingerprint'] or body['envelope_sha256'] != digest(json.loads(row[0]))):
            raise ValueError('Acknowledgment does not match this transfer.')
        contact = self.contact(row[1])
        pqc.MLDSA65PublicKey.from_public_bytes(pqc.decode(contact['signing'])).verify(pqc.decode(ack['signature']),pqc.wire(body),ACK_CONTEXT)
        if row[2] == 'acknowledged':
            raise ValueError('Acknowledgment replay rejected.')
        with self.db:
            self.db.execute("UPDATE transfers SET status='acknowledged',ack=? WHERE id=?",(json.dumps(ack),body['id']))
            self.relay.audit('offline_acknowledged',body['id'])
        return body['id']

    def history(self):
        return [dict(id=r[0],direction=r[1],peer=r[2],status=r[3]) for r in self.db.execute('SELECT id,direction,peer,status FROM transfers ORDER BY rowid DESC')]

    def inbox(self, mid):
        self.relay.ensure_unlocked()
        row = self.db.execute("SELECT body FROM transfers WHERE id=? AND direction='incoming'",(mid,)).fetchone()
        if not row:
            raise ValueError('Select a received message.')
        return self.relay.cipher.decrypt(row[0][:12],row[0][12:],('offline-inbox:'+mid).encode()).decode()

    def stored_file(self, mid, ack=False):
        row = self.db.execute('SELECT envelope,ack FROM transfers WHERE id=?',(mid,)).fetchone()
        if not row or not row[1 if ack else 0]:
            raise ValueError('No stored file available for this transfer.')
        return json.loads(row[1 if ack else 0])
