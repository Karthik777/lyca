"""Text block CRUD routes."""
import time
from fasthtml.common import *
from nanoid import generate as nanoid

from data import get_db
from ui.canvas import TextBlockEl


def connect_text_blocks(app):
    rt = app.route

    @rt("/d/{dashboard_id}/text-blocks", methods=["POST"])
    def post(dashboard_id: str):
        db = get_db()
        text_blocks = db["text_block"]
        count = text_blocks.count_where("dashboard_id=?", [dashboard_id])
        offset = count * 20
        tb_id = nanoid(size=8)
        row = {
            "id": tb_id,
            "dashboard_id": dashboard_id,
            "text": "Double-click to edit",
            "font_size": 20,
            "x": 140 + offset,
            "y": 460 + offset,
            "w": 320,
            "h": 60,
            "created_at": time.time(),
            "updated_at": time.time(),
        }
        text_blocks.insert(row)

        class TB:
            def __init__(self, d): self.__dict__.update(d)

        return TextBlockEl(TB(row))

    @rt("/tb/{id}", methods=["PATCH"])
    async def patch(id: str, req):
        form = await req.form()
        db = get_db()
        text_blocks = db["text_block"]
        update = {"id": id, "updated_at": time.time()}
        for key in ("text", "font_size", "x", "y", "w", "h"):
            val = form.get(key)
            if val is not None:
                if key in ("font_size", "x", "y", "w", "h"):
                    try:
                        update[key] = int(float(val))
                    except ValueError:
                        pass
                else:
                    update[key] = val
        text_blocks.update(update)
        return Response("", status_code=200)

    @rt("/tb/{id}", methods=["DELETE"])
    def delete(id: str):
        db = get_db()
        db["text_block"].delete(id)
        return ""
