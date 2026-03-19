"""FastHTML app setup — headers, static, route mounting."""
from fasthtml.common import *
from monsterui.all import *

import cfg
from data import init_db

# ── App init ───────────────────────────────────────────────────────────────

hdrs = (
    *Theme.slate.headers(),
    Script(src="https://unpkg.com/htmx-ext-sse@2.2.2/sse.js"),
    Script(src="/static/js/surreal.js"),
    Script(src="/static/js/canvas.js", defer=True),
    Link(rel="stylesheet", href="/static/css/app.css"),
    Meta(name="viewport", content="width=device-width, initial-scale=1"),
)

app, rt = fast_app(
    hdrs=hdrs,
    static_path="static",
    live=True,
)

# ── Mount sub-routers ──────────────────────────────────────────────────────

def mount_routes():
    from canvas import connect as canvas_connect
    from datasources import connect as ds_connect
    canvas_connect(app)
    ds_connect(app)

mount_routes()
