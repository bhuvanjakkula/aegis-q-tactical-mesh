import json
import os
import sys
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk, messagebox, simpledialog, filedialog
from core import Relay


class Application:
    def __init__(self, root, relay, idle_seconds=300):
        self.root, self.relay = root, relay
        self.idle_seconds = idle_seconds
        self.last_activity = time.monotonic()
        self.idle_timer = None
        root.title('AEGIS RELAY v0.8 / Reviewed prototype — supervised pilot')
        root.geometry('1200x850')
        root.minsize(1050, 740)
        root.configure(bg='#101823')
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('.', background='#101823', foreground='#dce7ef', fieldbackground='#1c2a39')
        style.configure('Treeview', background='#1c2a39', foreground='#dce7ef', fieldbackground='#1c2a39', rowheight=32)
        style.configure('TButton', padding=10)
        frame = ttk.Frame(root, padding=28)
        frame.pack(fill='both', expand=True)
        ttk.Label(frame, text='AEGIS / RELAY', font=('Segoe UI', 26, 'bold')).pack(anchor='w')
        protection = ttk.Frame(frame)
        protection.pack(fill='x',pady=4)
        ttk.Button(protection,text='Lock vault & close',command=self.close).pack(side='left')
        ttk.Label(protection,text='  Auto-lock after 5 minutes without keyboard/click activity. Lock closes all windows; reopen to unlock.').pack(side='left')
        ttk.Label(frame, text='Encrypted continuity for disconnected teams', font=('Segoe UI', 13)).pack(anchor='w', pady=(4, 18))
        ttk.Label(frame, text=('TEMPORARY DEMO VAULT  •  ' if '--demo' in sys.argv else 'PERSISTENT LOCAL VAULT  •  ') + 'ML-KEM-768 + ML-DSA-65 + AES-256-GCM  •  Local simulation').pack(anchor='w')
        self.stats = ttk.Label(frame, font=('Segoe UI', 15))
        self.stats.pack(anchor='w', pady=20)
        compose = ttk.LabelFrame(frame, text='Compose a protected message', padding=12)
        compose.pack(fill='x')
        line = ttk.Frame(compose)
        line.pack(fill='x')
        ttk.Label(line, text='Recipient').pack(side='left')
        self.recipient = ttk.Entry(line, width=30)
        self.recipient.insert(0, 'field-support')
        self.recipient.pack(side='left', padx=10)
        self.priority = ttk.Combobox(line, values=['1 · Urgent', '2 · Standard', '3 · Bulk'], state='readonly', width=18)
        self.priority.current(1)
        self.priority.pack(side='left', padx=10)
        ttk.Label(line, text='Lifetime (minutes)').pack(side='left')
        self.ttl = ttk.Entry(line, width=8)
        self.ttl.insert(0, '60')
        self.ttl.pack(side='left', padx=10)
        self.text = tk.Text(compose, height=4, bg='#1c2a39', fg='#dce7ef', insertbackground='white', relief='flat', font=('Segoe UI', 11))
        self.text.pack(fill='x', pady=12)
        ttk.Button(compose, text='Encrypt & queue', command=self.enqueue).pack(anchor='e')
        controls = ttk.Frame(frame)
        controls.pack(fill='x', pady=16)
        self.online = tk.BooleanVar(value=False)
        ttk.Checkbutton(controls, text='Delivery link online', variable=self.online).pack(side='left')
        ttk.Label(controls, text='Bytes per delivery window').pack(side='left', padx=12)
        self.budget = ttk.Entry(controls, width=10)
        self.budget.insert(0, '16384')
        self.budget.pack(side='left')
        ttk.Button(controls, text='Run delivery window', command=self.deliver).pack(side='left', padx=12)
        ttk.Button(controls, text='Export evidence', command=self.export).pack(side='right')
        self.table = ttk.Treeview(frame, columns=('recipient','priority','bytes','status'), show='headings', height=7)
        for name in ('recipient','priority','bytes','status'):
            self.table.heading(name, text=name.upper())
        self.table.pack(fill='both', expand=True)
        self.table.bind('<Double-1>', lambda event: self.inspect_selected())
        actions = ttk.Frame(frame)
        actions.pack(fill='x', pady=12)
        ttk.Button(actions, text='Inspect selected', command=self.inspect_selected).pack(side='left')
        ttk.Button(actions, text='Cancel selected', command=self.cancel_selected).pack(side='left', padx=8)
        ttk.Button(actions, text='Preview delivery plan', command=self.preview).pack(side='left')
        ttk.Button(actions, text='Verify audit chain', command=self.verify).pack(side='left', padx=8)
        ttk.Button(actions, text='View event timeline', command=self.timeline).pack(side='left')
        lab = ttk.Frame(frame)
        lab.pack(fill='x', pady=4)
        ttk.Button(lab, text='Open continuity intelligence lab', command=self.continuity_lab).pack(side='left')
        ttk.Button(lab, text='PQC security status', command=self.security).pack(side='left', padx=8)
        ttk.Button(lab, text='Export PQC-signed evidence', command=self.signed_evidence).pack(side='left')
        ttk.Button(lab, text='Independent vault exchange', command=self.exchange).pack(side='left', padx=8)
        self.notice = ttk.Label(frame, text='Queue messages offline, then enable the link to test recovery.', wraplength=1000)
        self.notice.pack(anchor='w', pady=12)
        root.protocol('WM_DELETE_WINDOW', self.close)
        self.refresh()
        root.bind_all('<KeyPress>',self.activity,add='+')
        root.bind_all('<ButtonPress>',self.activity,add='+')
        self.idle_timer = root.after(1000,self.check_idle)

    def activity(self,event=None):
        self.last_activity = time.monotonic()

    def check_idle(self):
        if time.monotonic()-self.last_activity >= self.idle_seconds:
            self.close()
            return
        self.idle_timer = self.root.after(1000,self.check_idle)

    def refresh(self):
        rows = self.relay.pending()
        self.table.delete(*self.table.get_children())
        for row in rows:
            self.table.insert('', 'end', iid=row['id'], values=(row['recipient'],row['priority'],row['bytes'],row['status']))
        self.stats.config(text=f"{sum(r['status']=='queued' for r in rows)} QUEUED     /     {sum(r['status']=='delivered' for r in rows)} DELIVERED     /     {sum(r['bytes'] for r in rows if r['status']=='queued')} BYTES PENDING")

    def enqueue(self):
        try:
            self.relay.enqueue(self.recipient.get(), self.text.get('1.0','end').strip(), self.priority.current()+1, int(self.ttl.get())*60)
            self.text.delete('1.0','end')
            self.notice.config(text='Encrypted locally. Routing metadata remains visible; message content is encrypted at rest.')
            self.refresh()
        except Exception as exc:
            messagebox.showerror('Message not queued', str(exc))

    def deliver(self):
        try:
            result = self.relay.advance(self.online.get(), int(self.budget.get()))
            self.notice.config(text=f'{len(result)} state changes. Delivery is simulated in this vault; no remote recipient is connected.')
            self.refresh()
        except Exception as exc:
            messagebox.showerror('Delivery stopped', str(exc))

    def export(self):
        path = filedialog.asksaveasfilename(defaultextension='.json', initialfile='aegis-evidence.json')
        if path:
            Path(path).write_text(json.dumps(self.relay.evidence(), indent=2), encoding='utf-8')
            self.notice.config(text='Evidence exported. Preserve its head hash independently to detect later changes.')

    def show_report(self, title, content):
        window = tk.Toplevel(self.root)
        window.title(title)
        window.geometry('850x560')
        view = tk.Text(window, bg='#1c2a39', fg='#dce7ef', wrap='word', padx=20, pady=20, font=('Consolas', 11))
        view.pack(fill='both', expand=True)
        view.insert('1.0', content)
        view.config(state='disabled')

    def selected(self):
        items = self.table.selection()
        if not items:
            raise ValueError('Select a message first.')
        return items[0]

    def inspect_selected(self):
        try:
            data = self.relay.inspect(self.selected())
            self.show_report('Authenticated message inspector', json.dumps(data, indent=2))
        except Exception as exc:
            messagebox.showerror('Inspection failed', str(exc))

    def cancel_selected(self):
        try:
            self.relay.cancel(self.selected())
            self.refresh()
            self.notice.config(text='Message cancelled. Its encrypted record and audit history are preserved.')
        except Exception as exc:
            messagebox.showerror('Cancellation failed', str(exc))

    def preview(self):
        try:
            data = self.relay.plan(int(self.budget.get()))
            self.show_report('Delivery planner / assumes link online', json.dumps(data, indent=2))
        except Exception as exc:
            messagebox.showerror('Planning failed', str(exc))

    def verify(self):
        data = self.relay.evidence()
        self.show_report('Audit integrity', f"Chain valid: {data['chain_valid']}\nEvents: {len(data['events'])}\nHead: {data['head']}\n\n{data['limitation']}")

    def timeline(self):
        self.show_report('Event timeline', json.dumps(self.relay.evidence()['events'], indent=2))

    def security(self):
        self.show_report('PQC security status / locally pinned keys', json.dumps(self.relay.security_status(), indent=2))

    def exchange(self):
        try:
            from exchange_ui import open_exchange
            open_exchange(self.root,self.relay)
        except Exception as exc:
            messagebox.showerror('Exchange unavailable',str(exc))

    def signed_evidence(self):
        import pqc
        path = filedialog.asksaveasfilename(initialfile='pqc-signed-evidence.json', defaultextension='.json')
        if path:
            try:
                bundle = pqc.sign_evidence(self.relay.evidence(), self.relay.signer)
                Path(path).write_text(json.dumps(bundle, indent=2), encoding='utf-8')
                self.notice.config(text='ML-DSA-65 signed evidence exported. Pin the signer fingerprint independently before verification.')
            except Exception as exc:
                messagebox.showerror('Export failed', str(exc))

    def continuity_lab(self):
        from datetime import datetime
        window = tk.Toplevel(self.root)
        window.title('Continuity intelligence / what can arrive before expiry?')
        window.geometry('1050x760')
        panel = ttk.Frame(window, padding=20)
        panel.pack(fill='both', expand=True)
        ttk.Label(panel, text='CONTINUITY INTELLIGENCE', font=('Segoe UI', 21, 'bold')).pack(anchor='w')
        ttk.Label(panel, text='Compare capacity recovery and outage exposure before changing the queue.').pack(anchor='w', pady=8)
        inputs = ttk.Frame(panel)
        inputs.pack(fill='x', pady=10)
        fields = []
        for title, initial in [('Bytes / window', '8192'), ('Spacing / seconds', '900'), ('Windows / 1–6', '4')]:
            ttk.Label(inputs, text=title).pack(side='left', padx=5)
            entry = ttk.Entry(inputs, width=9)
            entry.insert(0, initial)
            entry.pack(side='left', padx=5)
            fields.append(entry)
        chart = tk.Canvas(panel, height=135, bg='#1c2a39', highlightthickness=0)
        chart.pack(fill='x', pady=12)
        output = tk.Text(panel, bg='#1c2a39', fg='#dce7ef', wrap='word', font=('Consolas', 11), padx=15, pady=15)
        output.pack(fill='both', expand=True)
        state = {}

        def run():
            try:
                report = self.relay.continuity(*(int(e.get()) for e in fields))
                state['report'] = report
                chart.delete('all')
                total = max(1, len(report['baseline']['input']['messages']))
                lines = ['READ-ONLY EXACT ANALYSIS', 'Priority objective: maximize urgent count, then standard, then bulk.',
                         'All results depend on the window assumptions entered above.', '']
                for i, (name, key) in enumerate([('Baseline', 'baseline'), ('Double capacity', 'double_capacity'), ('First window lost', 'first_window_outage')]):
                    r = report[key]
                    n = len(r['allocations'])
                    y = 15 + i*38
                    chart.create_text(15, y+10, text=name, fill='#dce7ef', anchor='w')
                    chart.create_rectangle(180, y, 180+max(1, n/total*500), y+22, fill=['#54d6ba','#69a6ff','#e9b65c'][i], outline='')
                    chart.create_text(710, y+10, text=f'{n}/{total if report["baseline"]["input"]["messages"] else 0} scheduled', fill='#dce7ef', anchor='w')
                    lines += [name.upper(), f"  Scheduled urgent / standard / bulk: {r['delivered_by_priority']}",
                              f"  Exact search states: {r['states_evaluated']}"]
                    for a in r['allocations']:
                        when = datetime.fromtimestamp(a['at']).astimezone().isoformat(timespec='seconds')
                        lines.append(f"  Window {a['window']+1}: {a['recipient']} ({a['bytes']} B), {when}")
                    for b in r['blocked']:
                        lines.append(f"  BLOCKED {b['recipient']}: {b['reason']}")
                    lines.append('')
                lines += [f"Independent feasibility checks: {report['feasibility_verified']}",
                          f"Baseline input SHA-256: {report['baseline']['input_sha256']}", '', report['baseline']['limitation'],
                          'The feasibility checker checks assignments; it does not independently prove optimality.',
                          'Analysis never executes delivery. Export contains routing metadata, not message bodies.']
                output.config(state='normal')
                output.delete('1.0','end')
                output.insert('1.0', '\n'.join(lines))
                output.config(state='disabled')
            except Exception as exc:
                messagebox.showerror('Analysis stopped', str(exc), parent=window)

        def export_report():
            if 'report' not in state:
                return
            path = filedialog.asksaveasfilename(parent=window, initialfile='continuity-analysis.json', defaultextension='.json')
            if path:
                try:
                    Path(path).write_text(json.dumps(state['report'], indent=2), encoding='utf-8')
                except OSError as exc:
                    messagebox.showerror('Export failed', str(exc), parent=window)

        ttk.Button(inputs, text='Analyze', command=run).pack(side='left', padx=8)
        ttk.Button(panel, text='Export reproducible analysis', command=export_report).pack(anchor='e', pady=10)
        run()

    def close(self):
        if self.idle_timer:
            self.root.after_cancel(self.idle_timer)
            self.idle_timer = None
        # Destroy plaintext widgets and stop Tk polling before dropping vault references.
        self.root.destroy()
        self.relay.close()


if __name__ == '__main__':
    root = tk.Tk()
    root.withdraw()
    demo = '--demo' in sys.argv
    password = os.urandom(32).hex() if demo else simpledialog.askstring('Unlock Aegis Relay', 'Vault passphrase (12+ characters). First run creates a new vault.', show='*', parent=root)
    if password:
        try:
            vault_path = Path(__file__).with_name('vault.sqlite3')
            if '--vault' in sys.argv:
                vault_path = Path(sys.argv[sys.argv.index('--vault')+1]).resolve()
            relay = Relay(':memory:' if demo else vault_path, password)
            password = None
            if demo:
                relay.enqueue('medical-support', 'Request additional medical supplies at the support station.', 1, 1800)
                relay.enqueue('infrastructure-team', 'Water pump inspection completed. Follow-up maintenance requested.', 2, 7200)
                relay.enqueue('logistics', 'Routine inventory update: replacement filters and batteries available.', 3, 14400)
            application = Application(root, relay)
            root.deiconify()
            if '--lab' in sys.argv:
                root.after(100, application.continuity_lab)
            if '--exchange' in sys.argv:
                root.after(100, application.exchange)
            root.mainloop()
        except Exception as exc:
            messagebox.showerror('Could not open vault', str(exc))
            root.destroy()
    else:
        root.destroy()
