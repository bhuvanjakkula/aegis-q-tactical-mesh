"""Bounded folder intake. Caller owns polling; no background threads or network."""
import hashlib
import itertools
import json
import os
from pathlib import Path
import tempfile
import time
from cryptography.exceptions import InvalidSignature, InvalidTag
from exchange import digest
import pqc
import wire_format


def atomic_export(folder, name, value):
    folder = Path(folder).resolve(strict=True)
    if not folder.is_dir() or Path(name).name != name or name in ('.','..'):
        raise ValueError('Choose an existing folder and a simple filename.')
    destination = folder / name
    encoded = pqc.wire(value)
    if destination.exists():
        if destination.is_symlink() or not destination.is_file() or destination.stat().st_size != len(encoded):
            raise ValueError('Output collision: existing file differs; it was preserved.')
        with destination.open('rb') as handle:
            if handle.read(len(encoded)+1) != encoded:
                raise ValueError('Output collision: existing file differs; it was preserved.')
        return destination
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=folder,prefix='.aegis-',suffix='.part',delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        # Hard-link publish is atomic and refuses to overwrite an existing destination.
        os.link(temporary,destination)
        return destination
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


class FolderIntake:
    def __init__(self, exchange, incoming, outgoing=None):
        self.exchange = exchange
        self.db = exchange.db
        self.incoming = Path(incoming).resolve(strict=True)
        self.outgoing = Path(outgoing).resolve(strict=True) if outgoing else None
        if not self.incoming.is_dir() or (self.outgoing and not self.outgoing.is_dir()):
            raise ValueError('Select existing folders.')
        if self.outgoing == self.incoming:
            raise ValueError('Incoming and receipt-output folders must differ.')
        self.stable = {}
        self.cursor = 0
        self.db.execute('''CREATE TABLE IF NOT EXISTS intake_jobs(
          folder TEXT NOT NULL, digest TEXT NOT NULL, filename TEXT NOT NULL,
          state TEXT NOT NULL, detail TEXT NOT NULL, updated REAL NOT NULL,
          PRIMARY KEY(folder,digest))''')
        self.db.commit()

    def remember(self, content_hash, path, state, detail):
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO intake_jobs VALUES (?,?,?,?,?,?)',
                            (str(self.incoming),content_hash,path.name,state,detail,time.time()))

    def events(self):
        return [dict(filename=r[0],state=r[1],detail=r[2],updated=r[3]) for r in self.db.execute(
            'SELECT filename,state,detail,updated FROM intake_jobs WHERE folder=? ORDER BY updated DESC LIMIT 100',
            (str(self.incoming),))]

    def retry_rejected(self):
        with self.db:
            self.db.execute("DELETE FROM intake_jobs WHERE folder=? AND state='rejected'",(str(self.incoming),))

    def tick(self):
        self.exchange.guard()
        outcomes = []
        # Bound enumeration and work so a flooded folder cannot monopolize the UI.
        with os.scandir(self.incoming) as directory:
            paths = [Path(e.path) for e in itertools.islice(directory,500)
                     if e.name.lower().endswith('.json') and e.is_file(follow_symlinks=False)]
        if not paths:
            return outcomes
        paths.sort()
        selected = (paths+paths)[self.cursor:self.cursor+min(10,len(paths))]
        self.cursor = (self.cursor+10) % len(paths)
        current = set(paths)
        self.stable = {k:v for k,v in self.stable.items() if k in current}
        for path in selected:
            try:
                before = path.stat()
                stamp = before.st_size,before.st_mtime_ns
                if self.stable.get(path) != stamp:
                    self.stable[path] = stamp
                    continue
                if path.is_symlink():
                    continue
                if before.st_size > 250000:
                    content_hash = hashlib.sha256(f'{path.name}:{stamp}'.encode()).hexdigest()
                    if not self.db.execute('SELECT 1 FROM intake_jobs WHERE folder=? AND digest=?',(str(self.incoming),content_hash)).fetchone():
                        self.remember(content_hash,path,'rejected','File exceeds 250 KB intake limit.')
                        outcomes.append((path.name,'rejected'))
                    continue
                with path.open('rb') as handle:
                    raw = handle.read(250001)
                after = path.stat()
                if stamp != (after.st_size,after.st_mtime_ns):
                    continue
                content_hash = hashlib.sha256(raw).hexdigest()
                old = self.db.execute('SELECT state FROM intake_jobs WHERE folder=? AND digest=?',
                                      (str(self.incoming),content_hash)).fetchone()
                if old and old[0] != 'receipt_pending':
                    continue
                try:
                    if len(raw)>250000:
                        raise ValueError('File exceeds limit.')
                    value = wire_format.loads(raw)
                    if 'header' in value:
                        mid = value['header']['id']
                        existing = self.db.execute('SELECT direction,envelope,ack FROM transfers WHERE id=?',(mid,)).fetchone()
                        if existing:
                            if existing[0] != 'incoming' or digest(json.loads(existing[1])) != digest(value):
                                raise ValueError('Duplicate ID with different content or direction.')
                            self.exchange.contact(value['header']['sender'])
                            receipt = json.loads(existing[2])
                        else:
                            receipt = self.exchange.accept(value)['ack']
                        if self.outgoing:
                            try:
                                atomic_export(self.outgoing,f"receipt-{mid}.json",receipt)
                            except (OSError,ValueError):
                                self.remember(content_hash,path,'receipt_pending','Message accepted; receipt write failed. Will retry.')
                                outcomes.append((path.name,'receipt_pending'))
                                continue
                        detail = 'Verified incoming message; receipt published.' if self.outgoing else 'Verified incoming message; export receipt manually.'
                        state = 'accepted'
                    elif value.get('body',{}).get('purpose') == 'aegis-offline-ack':
                        self.exchange.contact(value['body']['receiver'])
                        mid = value['body']['id']
                        existing = self.db.execute("SELECT status,ack FROM transfers WHERE id=? AND direction='outgoing'",(mid,)).fetchone()
                        if not existing or existing[0] != 'acknowledged':
                            self.exchange.accept_ack(value)
                        elif digest(json.loads(existing[1])) != digest(value):
                            raise ValueError('Receipt differs from previously verified acknowledgment.')
                        state,detail = 'acknowledged','Verified recipient receipt.'
                    else:
                        raise ValueError('Unsupported file. Contact cards require manual fingerprint enrollment.')
                    self.remember(content_hash,path,state,detail)
                    outcomes.append((path.name,state))
                except (ValueError,KeyError,TypeError,AttributeError,InvalidSignature,InvalidTag,RecursionError) as exc:
                    self.remember(content_hash,path,'rejected',f'{type(exc).__name__}: {str(exc)[:180]}')
                    outcomes.append((path.name,'rejected'))
            except OSError as exc:
                outcomes.append((path.name,f'folder I/O error: {exc}'))
        return outcomes
