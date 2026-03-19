"""Widget CRUD, layout persistence, and frame serving."""
import time
from fasthtml.common import *
from nanoid import generate as nanoid

from data import get_db
from ui.canvas import WidgetCard


def connect_widgets(app):
    rt = app.route

    @rt("/d/{dashboard_id}/widgets", methods=["POST"])
    def post(dashboard_id: str):
        db = get_db()
        widgets = db["widget"]

        # Offset each new widget slightly to avoid stacking
        count = widgets.count_where("dashboard_id=?", [dashboard_id])
        offset = count * 30

        wid = nanoid(size=8)
        row = {
            "id": wid,
            "dashboard_id": dashboard_id,
            "title": "New Widget",
            "description": "",
            "html": "",
            "messages": "[]",
            "status": "empty",
            "x": 120 + offset,
            "y": 80 + offset,
            "w": 520,
            "h": 360,
            "created_at": time.time(),
            "updated_at": time.time(),
        }
        widgets.insert(row)

        class W:
            def __init__(self, d): self.__dict__.update(d)

        return WidgetCard(W(row))

    @rt("/w/{id}/layout", methods=["PATCH"])
    async def patch(id: str, req):
        form = await req.form()
        db = get_db()
        widgets = db["widget"]
        update = {"id": id, "updated_at": time.time()}
        for key in ("x", "y", "w", "h"):
            val = form.get(key)
            if val is not None:
                try:
                    update[key] = int(float(val))
                except ValueError:
                    pass
        widgets.update(update)
        return Response("", status_code=200)

    @rt("/w/{id}/title", methods=["PATCH"])
    async def patch(id: str, req):
        form = await req.form()
        db = get_db()
        widgets = db["widget"]
        title = form.get("title", "")
        widgets.update({"id": id, "title": title, "updated_at": time.time()})
        return Span(title, id=f"widget-title-{id}", hx_swap_oob="true")

    @rt("/w/{id}", methods=["DELETE"])
    def delete(id: str):
        db = get_db()
        db["widget"].delete(id)
        return ""  # HTMX replaces element with empty string → removes it

    @rt("/w/{id}/frame")
    def get(id: str):
        db = get_db()
        try:
            w = db["widget"][id]
            html = w["html"]
        except Exception:
            html = ""

        if not html:
            html = """<!DOCTYPE html>
<html><body style="margin:0;background:#0f0f0f;color:#6b7280;display:flex;align-items:center;
justify-content:center;height:100vh;font-family:sans-serif;font-size:14px;">
No content yet. Open the chat panel to describe this widget.
</body></html>"""

        return HTMLResponse(html)

    @rt("/w/{id}/chat")
    def get(id: str):
        db = get_db()
        try:
            w = db["widget"][id]
        except Exception:
            return P("Widget not found", cls="text-sm text-error p-4")

        from ui.chat import ChatSidebar
        return ChatSidebar(
            widget_id=w["id"],
            widget_title=w["title"],
            messages_json=w["messages"]
        )
