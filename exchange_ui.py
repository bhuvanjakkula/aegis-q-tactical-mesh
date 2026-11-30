import json
import tkinter as tk
from pathlib import Path
from tkinter import ttk, filedialog, messagebox, simpledialog
from exchange import Exchange, read_file
from live_delivery import FolderIntake, atomic_export


def open_exchange(root, relay):
    exchange = Exchange(relay)
    window = tk.Toplevel(root)
    window.title('AEGIS / Independent vault exchange')
    window.geometry('1180x900')
    frame = ttk.Frame(window,padding=20)
    frame.pack(fill='both',expand=True)
    ttk.Label(frame,text='POST-QUANTUM OFFLINE EXCHANGE',font=('Segoe UI',20,'bold')).pack(anchor='w')
    ttk.Label(frame,text='Real encrypted file exchange between separate vaults. Private keys stay in their own vault.').pack(anchor='w',pady=8)
    ttk.Label(frame,text='1. Exchange public cards.  2. Verify fingerprints independently.  3. Enroll.  4. Transfer encrypted files and signed receipts.').pack(anchor='w')
    ttk.Label(frame,text='Demo vault identities disappear on close. Use persistent vaults for repeatable exchange.').pack(anchor='w',pady=6)
    fp = ttk.Entry(frame)
    fp.insert(0,exchange.card()['fingerprint'])
    fp.config(state='readonly')
    fp.pack(fill='x',pady=8)
    row = ttk.Frame(frame)
    row.pack(fill='x')
    contacts = ttk.Combobox(frame,state='readonly',width=90)
    contacts.pack(fill='x',pady=12)
    text = tk.Text(frame,height=5,bg='#1c2a39',fg='#dce7ef',insertbackground='white',font=('Segoe UI',11))
    text.pack(fill='x')
    actions = ttk.Frame(frame)
    actions.pack(fill='x',pady=12)
    table = ttk.Treeview(frame,columns=('direction','status','peer'),show='headings',height=7)
    for column in ('direction','status','peer'):
        table.heading(column,text=column.upper())
    table.column('peer',width=600)
    table.pack(fill='both',expand=True)
    bottom = ttk.Frame(frame)
    bottom.pack(fill='x',pady=12)
    notice = ttk.Label(frame,text='No server or internet connection is required. Contact cards carry public keys only.',wraplength=1000)
    notice.pack(anchor='w')

    def refresh():
        selection = table.selection()
        peers = exchange.contacts()
        contacts['values'] = peers
        if contacts.get() not in peers:
            contacts.set('')
        if peers and not contacts.get():
            contacts.current(0)
        table.delete(*table.get_children())
        for item in exchange.history():
            table.insert('', 'end',iid=item['id'],values=(item['direction'],item['status'],item['peer']))
        for mid in selection:
            if table.exists(mid):
                table.selection_add(mid)

    def safe(fn):
        def run():
            try:
                fn()
                refresh()
            except Exception as exc:
                messagebox.showerror('Exchange operation stopped',str(exc),parent=window)
        return run

    def save(value,name):
        path = filedialog.asksaveasfilename(parent=window,initialfile=name,defaultextension='.json')
        if path:
            target = Path(path)
            atomic_export(target.parent,target.name,value)
            notice.config(text='File saved. Transfer status changes to acknowledged only after a verified recipient receipt is imported.')

    def enroll():
        path = filedialog.askopenfilename(parent=window,title='Select public contact card')
        if not path:
            return
        trusted = simpledialog.askstring('Verify contact','Enter the full fingerprint obtained independently from this contact (for example in person). Do not trust a fingerprint solely from the downloaded card.',parent=window)
        if trusted:
            exchange.enroll(read_file(path),trusted)
            notice.config(text='Contact enrolled against the fingerprint you supplied.')

    def send():
        peer = contacts.get()
        if not peer:
            raise ValueError('Enroll and select a contact first.')
        path = filedialog.asksaveasfilename(parent=window,initialfile='encrypted-transfer.json',defaultextension='.json')
        if not path:
            return
        envelope = exchange.send(peer,text.get('1.0','end').strip())
        target = Path(path)
        atomic_export(target.parent,target.name,envelope)
        text.delete('1.0','end')
        notice.config(text='Encrypted file saved. Sender cannot decrypt this recipient-only ciphertext. A verified receipt is required for acknowledgment.')

    def receive():
        path = filedialog.askopenfilename(parent=window,title='Select encrypted transfer')
        if path:
            result = exchange.accept(read_file(path))
            notice.config(text='Message authenticated, decrypted and stored encrypted in this vault. Select it to read or export its signed receipt.')

    def ack():
        path = filedialog.askopenfilename(parent=window,title='Select signed recipient receipt')
        if path:
            exchange.accept_ack(read_file(path))
            notice.config(text='Recipient signature verified and bound to the exact exported envelope. Transfer acknowledged.')

    def selected():
        items = table.selection()
        if not items:
            raise ValueError('Select a transfer first.')
        return items[0]

    def read():
        messagebox.showinfo('Authenticated received message',exchange.inbox(selected()),parent=window)

    def manage_contacts():
        dialog = tk.Toplevel(window)
        dialog.title('Contact containment / local revocation')
        dialog.geometry('1050x450')
        ttk.Label(dialog,text='Revocation blocks new sends, receives and receipts from a contact. Historical inbox messages stay readable.').pack(anchor='w',padx=15,pady=12)
        roster = ttk.Treeview(dialog,columns=('fingerprint','state','reason'),show='headings')
        for column in ('fingerprint','state','reason'):
            roster.heading(column,text=column.upper())
        roster.column('fingerprint',width=530)
        roster.column('state',width=90)
        roster.pack(fill='both',expand=True,padx=15)

        def populate():
            roster.delete(*roster.get_children())
            for contact in exchange.contact_statuses():
                roster.insert('', 'end',iid=contact['fingerprint'],values=(contact['fingerprint'],contact['state'],contact['reason']))

        def change(revoking):
            try:
                rows = roster.selection()
                if not rows:
                    raise ValueError('Select a contact first.')
                peer = rows[0]
                if revoking:
                    reason = simpledialog.askstring('Revoke contact','Reason (1–300 characters). This locally blocks further trust in this contact.',parent=dialog)
                    if not reason:
                        return
                    exchange.revoke(peer,reason)
                else:
                    trusted = simpledialog.askstring('Explicit reactivation','Enter the full fingerprint verified independently again. A compromised key should remain revoked; enroll a newly provisioned vault instead.',parent=dialog)
                    if not trusted:
                        return
                    exchange.reactivate(peer,trusted)
                populate()
                refresh()
            except Exception as exc:
                messagebox.showerror('Contact policy unchanged',str(exc),parent=dialog)

        buttons = ttk.Frame(dialog)
        buttons.pack(fill='x',padx=15,pady=10)
        ttk.Button(buttons,text='Revoke selected contact',command=lambda:change(True)).pack(side='left')
        ttk.Button(buttons,text='Reactivate after independent verification',command=lambda:change(False)).pack(side='left',padx=10)
        populate()

    ttk.Button(row,text='Export my public card',command=safe(lambda:save(exchange.card(),'public-contact.json'))).pack(side='left')
    ttk.Button(row,text='Enroll verified contact',command=safe(enroll)).pack(side='left',padx=8)
    ttk.Button(row,text='Manage / revoke contacts',command=safe(manage_contacts)).pack(side='left')
    ttk.Button(actions,text='Encrypt to selected contact',command=safe(send)).pack(side='left')
    ttk.Button(actions,text='Import encrypted message',command=safe(receive)).pack(side='left',padx=8)
    ttk.Button(actions,text='Import signed receipt',command=safe(ack)).pack(side='left')
    ttk.Button(bottom,text='Read selected received message',command=safe(read)).pack(side='left')
    ttk.Button(bottom,text='Export selected receipt',command=safe(lambda:save(exchange.stored_file(selected(),ack=True),'signed-receipt.json'))).pack(side='left',padx=8)
    ttk.Button(bottom,text='Re-export selected transfer',command=safe(lambda:save(exchange.stored_file(selected()),'encrypted-transfer.json'))).pack(side='left')
    live = ttk.LabelFrame(frame,text='LIVE DELIVERY / scans every 2 seconds while enabled',padding=10)
    live.pack(fill='x',pady=10)
    incoming = tk.StringVar()
    outgoing = tk.StringVar()
    monitor = {'agent':None,'running':False,'timer':None,'scans':0}
    status = ttk.Label(live,text='Paused. Select an incoming folder. Public contacts always require manual enrollment.',wraplength=1080)
    status.pack(anchor='w')
    for label,variable in [('Incoming files',incoming),('Receipt output (optional)',outgoing)]:
        line = ttk.Frame(live)
        line.pack(fill='x',pady=3)
        ttk.Label(line,text=label,width=24).pack(side='left')
        ttk.Entry(line,textvariable=variable,state='readonly').pack(side='left',fill='x',expand=True)
        def choose(var=variable):
            if monitor['running']:
                raise ValueError('Pause monitoring before changing folders.')
            path = filedialog.askdirectory(parent=window)
            if path:
                var.set(path)
        ttk.Button(line,text='Choose folder',command=safe(choose)).pack(side='left',padx=5)
    switches = ttk.Frame(live)
    switches.pack(fill='x',pady=5)

    def poll():
        if not monitor['running'] or not window.winfo_exists():
            return
        try:
            agent = monitor['agent']
            changes = agent.tick()
            monitor['scans'] += 1
            rows = agent.events()
            rejected = sum(r['state']=='rejected' for r in rows)
            pending = sum(r['state']=='receipt_pending' for r in rows)
            status.config(text=f"LIVE • {monitor['scans']} scans • {len(changes)} changes this scan • {rejected} rejected / {pending} receipt writes pending in latest 100 records")
            if changes:
                refresh()
                notice.config(text=' | '.join(f'{name}: {state}' for name,state in changes)[:1000])
        except Exception as exc:
            monitor['running'] = False
            status.config(text=f'MONITOR STOPPED: {exc}. Correct the problem, then start again.')
            return
        monitor['timer'] = window.after(2000,poll)

    def start():
        if monitor['running']:
            return
        if not incoming.get():
            raise ValueError('Choose an incoming folder first.')
        monitor['agent'] = FolderIntake(exchange,incoming.get(),outgoing.get() or None)
        monitor['running'] = True
        poll()

    def pause():
        monitor['running'] = False
        if monitor['timer']:
            window.after_cancel(monitor['timer'])
            monitor['timer'] = None
        status.config(text='Paused. Original files remain untouched. Intake progress is stored in this vault.')

    def retry():
        if not monitor['agent']:
            raise ValueError('Start monitoring a folder first.')
        monitor['agent'].retry_rejected()
        notice.config(text='Rejected content cleared from the intake ledger. It will be reconsidered on subsequent scans.')

    def ledger():
        if not monitor['agent']:
            raise ValueError('Start monitoring a folder first.')
        report = tk.Toplevel(window)
        report.title('Live intake events / latest 100')
        view = tk.Text(report,width=115,height=25,wrap='word')
        view.pack(fill='both',expand=True)
        view.insert('1.0',json.dumps(monitor['agent'].events(),indent=2))
        view.config(state='disabled')

    ttk.Button(switches,text='Start live intake',command=safe(start)).pack(side='left')
    ttk.Button(switches,text='Pause',command=safe(pause)).pack(side='left',padx=5)
    ttk.Button(switches,text='View intake events',command=safe(ledger)).pack(side='left')
    ttk.Button(switches,text='Retry rejected files',command=safe(retry)).pack(side='left',padx=5)

    def close():
        pause()
        window.destroy()
    window.protocol('WM_DELETE_WINDOW',close)
    refresh()
    return window
