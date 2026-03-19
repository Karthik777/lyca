"""Entry point: python main.py"""
from fasthtml.common import serve
import data

data.init_db()

import app as _app  # noqa: F401 — mounts all routes

serve(port=5001, reload=True)
