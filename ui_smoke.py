"""Run manually on a desktop: python ui_smoke.py."""
import tkinter as tk
import time
from app import Application
from core import Relay
from exchange import Exchange
from exchange_ui import open_exchange

root = tk.Tk()
root.withdraw()
vault = Relay(':memory:','temporary UI smoke passphrase')
session = Exchange(vault)
application = Application(root,vault,idle_seconds=1)
window = open_exchange(root,vault)
root.update_idletasks()
assert window.winfo_exists()
application.last_activity = time.monotonic()-2
application.check_idle()
assert not vault.active
assert session.kem is None and vault.cipher is None and vault.signer is None
print('PASS: exchange controls initialized; idle lock closed windows and invalidated vault sessions.')
