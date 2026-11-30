"""OS advisory exclusive lease for cooperating local vault processes."""
import os
from pathlib import Path


class VaultLease:
    def __init__(self,path):
        self.handle = None
        if str(path) == ':memory:':
            return
        target = Path(path).resolve()
        self.handle = open(str(target)+'.lock','a+b')
        try:
            self.handle.seek(0,os.SEEK_END)
            if self.handle.tell() == 0:
                self.handle.write(b'0')
                self.handle.flush()
            self.handle.seek(0)
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(self.handle.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(self.handle.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError:
            self.handle.close()
            self.handle = None
            raise ValueError('Vault is already open or cannot acquire its exclusive local lease. Close the other instance.') from None

    def close(self):
        if self.handle is not None:
            self.handle.close()
            self.handle = None
