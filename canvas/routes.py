"""Dashboard CRUD and canvas page routes."""
import json
import time
from pathlib import Path

from fasthtml.common import *
from nanoid import generate as nanoid

from data import get_db
import cfg
from ui import TopNav, CanvasViewport, EmptyCanvas


def _get_tables():
    db = get_db()
    return db["dashboard"], db["widget"], db["text_block"]


def _first_or_create_dashboard(dashboards):
    rows = list(dashboards.rows)
    if rows:
        return rows[0]["id"]
    new_id = nanoid(size=8)
    dashboards.insert({"id": new_id, "title": "My Dashboard",
                        "created_at": time.time(), "updated_at": time.time()})
    return new_id


def connect_canvas(app):
    rt = app.route

    @rt("/")
    def get(req):
        dashboards, _, _ = _get_tables()
        first_id = _first_or_create_dashboard(dashboards)
        return RedirectResponse(f"/d/{first_id}", status_code=303)

    @rt("/d/{id}")
    def get(id: str):
        dashboards, widgets, text_blocks = _get_tables()
        try:
            d = dashboards[id]
        except Exception:
            return RedirectResponse("/", status_code=303)

        all_d = list(dashboards.rows_where(order_by="created_at"))
        ws = list(widgets.rows_where("dashboard_id=?", [id], order_by="created_at"))
        tbs = list(text_blocks.rows_where("dashboard_id=?", [id], order_by="created_at"))

        # Convert rows to simple namespaces for UI components
        class Row:
            def __init__(self, d): self.__dict__.update(d)

        d_obj = Row(dict(d))
        all_d_objs = [Row(dict(r)) for r in all_d]
        ws_objs = [Row(dict(w)) for w in ws]
        tbs_objs = [Row(dict(tb)) for tb in tbs]

        return (
            Title(f"Lyca — {d_obj.title}"),
            TopNav(all_d_objs, current_id=id),
            CanvasViewport(d_obj, ws_objs, tbs_objs)
        )

    @rt("/d", methods=["POST"])
    def post():
        dashboards, _, _ = _get_tables()
        new_id = nanoid(size=8)
        dashboards.insert({"id": new_id, "title": "New Dashboard",
                            "created_at": time.time(), "updated_at": time.time()})
        return Response("", headers={"HX-Redirect": f"/d/{new_id}"})

    @rt("/d/{id}", methods=["PATCH"])
    async def patch(id: str, req):
        form = await req.form()
        title = form.get("title", "Dashboard")
        dashboards, _, _ = _get_tables()
        dashboards.update({"id": id, "title": title, "updated_at": time.time()})
        return Span(title, id=f"dashboard-title-{id}", hx_swap_oob="true")

    @rt("/d/{id}", methods=["DELETE"])
    def delete(id: str):
        dashboards, widgets, text_blocks = _get_tables()
        # Delete all children
        for row in widgets.rows_where("dashboard_id=?", [id]):
            widgets.delete(row["id"])
        for row in text_blocks.rows_where("dashboard_id=?", [id]):
            text_blocks.delete(row["id"])
        dashboards.delete(id)
        # Redirect to another dashboard or home
        remaining = list(dashboards.rows)
        if remaining:
            return Response("", headers={"HX-Redirect": f"/d/{remaining[0]['id']}"})
        return Response("", headers={"HX-Redirect": "/"})

    @rt("/d/{id}/load-template/{tpl}", methods=["POST"])
    def post_load_template(id: str, tpl: str):
        """Load a built-in template (crypto, news) onto the dashboard."""
        tpl_path = Path(f"templates/{tpl}.json")
        if not tpl_path.exists():
            return Response("Template not found", status_code=404)

        _, widgets, _ = _get_tables()
        data = json.loads(tpl_path.read_text())

        for i, w_def in enumerate(data.get("widgets", [])):
            row = x = 60 + (i % 3) * 560
            y = 80 + (i // 3) * 400
            widgets.insert({
                "id": nanoid(size=8),
                "dashboard_id": id,
                "title": w_def.get("title", "Widget"),
                "description": w_def.get("description", ""),
                "html": w_def.get("html", ""),
                "messages": json.dumps([]),
                "status": "ready" if w_def.get("html") else "empty",
                "x": w_def.get("x", x),
                "y": w_def.get("y", y),
                "w": w_def.get("w", 520),
                "h": w_def.get("h", 360),
                "created_at": time.time(),
                "updated_at": time.time(),
            })

        return Response("", headers={"HX-Redirect": f"/d/{id}"})

    @rt("/settings")
    def get():
        from data import get_setting
        model = get_setting("model", cfg.MODEL)
        return Div(
            Div(
                H3("Settings", cls="text-base font-semibold"),
                Button(UkIcon("x", width=16), cls="btn btn-ghost btn-xs",
                       onclick="document.getElementById('modal-slot').innerHTML=''"),
                cls="flex items-center justify-between mb-4"
            ),
            Form(
                Div(
                    Label("AI Model", cls="label-text text-sm"),
                    Input(type="text", name="model", value=model,
                          placeholder="claude-sonnet-4-20250514",
                          cls="input input-bordered input-sm w-full font-mono"),
                    cls="form-control mb-3"
                ),
                Div(
                    Label("MCP Server URLs (one per line)", cls="label-text text-sm"),
                    Textarea(
                        get_setting("mcp_servers_text", ""),
                        name="mcp_servers_text",
                        placeholder="https://mcp.example.com",
                        cls="textarea textarea-bordered textarea-sm w-full h-20 font-mono text-xs"
                    ),
                    cls="form-control mb-3"
                ),
                Button("Save Settings", cls="btn btn-primary btn-sm w-full", type="submit"),
                hx_post="/settings",
                hx_swap="none",
                hx_on__after_request="document.getElementById('modal-slot').innerHTML=''"
            ),
            cls="p-4 max-w-md w-full"
        )

    @rt("/settings", methods=["POST"])
    async def post(req):
        form = await req.form()
        from data import set_setting
        set_setting("model", form.get("model", cfg.MODEL))
        set_setting("mcp_servers_text", form.get("mcp_servers_text", ""))
        return Response("", status_code=200)
