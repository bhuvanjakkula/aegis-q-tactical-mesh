import sys
import os
import urllib.parse
from http.server import BaseHTTPRequestHandler

# Ensure project root is in sys.path for serverless imports
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

os.environ["VERCEL"] = "1"

from c2_server import MasterC2Handler

class handler(MasterC2Handler):
    def _resolve_path(self):
        # 1. Prefer ?route= from vercel.json rewrite: /api/(.*) -> /api?route=$1
        if "?" in self.path:
            parsed = urllib.parse.urlparse(self.path)
            q = urllib.parse.parse_qs(parsed.query)
            if "route" in q and q["route"]:
                route_val = q["route"][0].lstrip("/")
                # Preserve any additional query params (e.g. token=)
                extra = {k: v for k, v in q.items() if k != "route"}
                qs = urllib.parse.urlencode(extra, doseq=True)
                self.path = f"/api/{route_val}" + (f"?{qs}" if qs else "")
                return

        # 2. Fallback to Vercel forwarded URI headers (ignoring bare /api)
        orig = self.headers.get("x-forwarded-uri") or self.headers.get("x-matched-path")
        if orig and orig.startswith("/api/") and orig != "/api/index":
            self.path = orig
            return

    def do_GET(self):
        self._resolve_path()
        super().do_GET()

    def do_POST(self):
        self._resolve_path()
        super().do_POST()
