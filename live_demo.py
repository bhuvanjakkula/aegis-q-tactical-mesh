"""Interactive real local crypto/file-delivery demonstration; no remote messaging."""
import json
import tempfile
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk
from core import Relay
from exchange import Exchange
from live_delivery import FolderIntake, atomic_export


class LiveDemo:
    def __init__(self, root):
        self.root = root
        self.temp = tempfile.TemporaryDirectory(prefix='aegis-live-')
        self.folder = Path(self.temp.name).resolve()
        assert self.folder.parent == Path(tempfile.gettempdir()).resolve()
        self.afolder,self.bfolder = self.folder/'alice-incoming',self.folder/'bob-incoming'
        self.afolder.mkdir()
        self.bfolder.mkdir()
        self.a = Relay(':memory:','temporary alice live demonstration')
        self.b = Relay(':memory:','temporary bob live demonstration')
        self.alice,self.bob = Exchange(self.a),Exchange(self.b)
        ac,bc = self.alice.card(),self.bob.card()
        self.peer = bc['fingerprint']
        self.alice.enroll(bc,self.peer)
        self.bob.enroll(ac,ac['fingerprint'])
        self.ai = FolderIntake(self.alice,self.afolder)
        self.bi = FolderIntake(self.bob,self.bfolder,self.afolder)
        self.paused,self.count,self.scans = False,0,0
        self.timer = None
        self.last_activity = time.monotonic()
        root.bind_all('<KeyPress>',lambda event:setattr(self,'last_activity',time.monotonic()),add='+')
        root.bind_all('<ButtonPress>',lambda event:setattr(self,'last_activity',time.monotonic()),add='+')
        root.title('AEGIS RELAY v0.8 / Live two-vault operations')
        root.geometry('1180x800')
        root.configure(bg='#101823')
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('.',background='#101823',foreground='#dce7ef',fieldbackground='#1c2a39')
        style.configure('TButton',padding=9)
        frame = ttk.Frame(root,padding=25)
        frame.pack(fill='both',expand=True)
        ttk.Label(frame,text='AEGIS / LIVE OPERATIONS',font=('Segoe UI',25,'bold')).pack(anchor='w')
        ttk.Label(frame,text='Two independent vaults • actual PQC envelopes • actual folder delivery • verified recipient receipts').pack(anchor='w',pady=8)
        ttk.Label(frame,text='Local demonstration only. Temporary keys and files. Test contacts are enrolled by the demo harness.').pack(anchor='w')
        self.stats = ttk.Label(frame,font=('Segoe UI',15,'bold'))
        self.stats.pack(anchor='w',pady=20)
        buttons = ttk.Frame(frame)
        buttons.pack(fill='x',pady=8)
        ttk.Button(buttons,text='Send support request',command=self.send).pack(side='left')
        ttk.Button(buttons,text='Pause / resume delivery',command=self.toggle).pack(side='left',padx=8)
        ttk.Button(buttons,text='Inject damaged file',command=self.corrupt).pack(side='left')
        ttk.Button(buttons,text='Show crypto status',command=self.crypto).pack(side='left',padx=8)
        ttk.Button(buttons,text='Lock & close demo',command=self.close).pack(side='left')
        containment = ttk.Frame(frame)
        containment.pack(fill='x',pady=4)
        ttk.Button(containment,text='Revoke Alice at receiver',command=self.revoke_sender).pack(side='left')
        ttk.Button(containment,text='Restore test contact (demo)',command=self.restore_sender).pack(side='left',padx=8)
        ttk.Label(containment,text='  Auto-lock after 5 minutes without keyboard/click activity.').pack(side='left')
        self.log = tk.Text(frame,bg='#1c2a39',fg='#dce7ef',font=('Consolas',11),wrap='word',padx=15,pady=15,state='disabled')
        self.log.pack(fill='both',expand=True,pady=12)
        ttk.Label(frame,text='Try: pause delivery → send requests → resume. Requests remain pending until Bob accepts and Alice verifies the signed receipts.',wraplength=1100).pack(anchor='w')
        self.write('Initialized distinct vault keys and separate incoming folders. No external service is connected.')
        root.protocol('WM_DELETE_WINDOW',self.close)
        self.send()
        self.poll()

    def write(self, text):
        self.log.config(state='normal')
        self.log.insert('end',f"{time.strftime('%H:%M:%S')}  {text}\n")
        # Bound the on-screen log even if the demo runs for a long time.
        if int(self.log.index('end-1c').split('.')[0]) > 250:
            self.log.delete('1.0','30.0')
        self.log.see('end')
        self.log.config(state='disabled')

    def send(self):
        self.count += 1
        text = f'Support request {self.count}: replacement water-treatment filters and backup batteries needed.'
        envelope = self.alice.send(self.peer,text)
        path = atomic_export(self.bfolder,f"message-{envelope['header']['id']}.json",envelope)
        self.write(f"ALICE encrypted request {self.count}: {path.stat().st_size} bytes; ML-KEM-768 + ML-DSA-65. Waiting for Bob's receipt.")

    def toggle(self):
        self.paused = not self.paused
        self.write('Delivery PAUSED; files and outgoing records remain queued.' if self.paused else 'Delivery RESUMED; stable files will be processed automatically.')

    def corrupt(self):
        name = f'damaged-{time.time_ns()}.json'
        atomic_export(self.bfolder,name,dict(header=dict(id='damaged-demo-file')))
        self.write(f'Injected malformed local test file {name}. No valid message was modified.')

    def crypto(self):
        self.write(f"ALICE signer: {self.a.security_status()['signer_sha256']}")
        self.write(f"BOB signer:   {self.b.security_status()['signer_sha256']}")
        self.write('Private key seeds are different; no recipient private key was shared. Inbox plaintext is encrypted at rest.')

    def revoke_sender(self):
        fp = self.alice.card()['fingerprint']
        if self.bob.policy(fp)['state'] == 'revoked':
            self.write('Alice is already revoked at Bob. New messages remain blocked.')
            return
        self.bob.revoke(fp,'Demo: sender device reported compromised')
        self.write('BOB revoked Alice locally. Send another request to observe automatic rejection.')

    def restore_sender(self):
        fp = self.alice.card()['fingerprint']
        if self.bob.policy(fp)['state'] != 'revoked':
            self.write('Test contact is already active.')
            return
        # Demo only: identity is known directly to this in-process harness.
        self.bob.reactivate(fp,fp)
        self.bi.retry_rejected()
        self.write('Demo harness re-verified the known local test identity. Rejected files will be reconsidered. Real contacts require independent verification.')

    def poll(self):
        if time.monotonic()-self.last_activity >= 300:
            self.close()
            return
        try:
            self.scans += 1
            if not self.paused:
                for label,agent in [('BOB',self.bi),('ALICE',self.ai)]:
                    for name,state in agent.tick():
                        self.write(f'{label} intake: {name} → {state}')
            outgoing = self.alice.history()
            received = self.bob.history()
            acknowledged = sum(r['status']=='acknowledged' for r in outgoing)
            rejected = sum(r['state']=='rejected' for r in self.bi.events())
            self.stats.config(text=f"{'PAUSED' if self.paused else 'LIVE'}   |   {len(outgoing)-acknowledged} PENDING   |   {len(received)} RECEIVED   |   {acknowledged} ACKNOWLEDGED   |   {rejected} REJECTED   |   SCAN {self.scans}")
        except Exception as exc:
            self.paused = True
            self.write(f'Delivery stopped: {type(exc).__name__}: {exc}')
        self.timer = self.root.after(1000,self.poll)

    def close(self):
        if self.timer:
            self.root.after_cancel(self.timer)
        self.a.close()
        self.b.close()
        self.root.destroy()
        self.temp.cleanup()


if __name__ == '__main__':
    root = tk.Tk()
    demo = LiveDemo(root)
    root.mainloop()
