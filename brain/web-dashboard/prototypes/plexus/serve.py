#!/usr/bin/env python3
"""Serve Plexus on the LAN, with the live Brain bridge behind it.

Plexus lives in brain/web-dashboard/public/plexus.html and ships inside the
Brain's Mission Deck. This is a stand-in host for looking at that one page in a
normal browser, with the same POST /api/bridge endpoint the deck provides,
talking to the Brain's bridge daemon over its Unix socket.

Same shape as prototypes/stillpoint/serve.py — no dependencies, no build step,
read-only against the Brain.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "stillpoint"))

import serve as base  # noqa: E402

base.PAGE = HERE.parents[1] / "public" / "plexus.html"
base.PORT = int(os.environ.get("PLEXUS_PORT", "8792"))
base.HOST = os.environ.get("PLEXUS_HOST", "0.0.0.0")

_orig_get = base.Handler.do_GET


def do_GET(self):
    if self.path in ("/", "/plexus", "/plexus.html"):
        if not base.PAGE.exists():
            self._send(500, b"plexus.html is missing", "text/plain")
            return
        self._send(200, base.PAGE.read_bytes(), "text/html; charset=utf-8")
        return
    _orig_get(self)


base.Handler.do_GET = do_GET

if __name__ == "__main__":
    if not base.PAGE.exists():
        sys.exit(f"missing {base.PAGE}")
    print(f"plexus: http://{base.HOST}:{base.PORT}/  (bridge socket {base.SOCK})", flush=True)
    base.ThreadingHTTPServer((base.HOST, base.PORT), base.Handler).serve_forever()
