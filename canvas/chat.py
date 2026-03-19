"""AI chat route with SSE streaming via Lisette."""
import json
import re
import time
from urllib.parse import quote

from fasthtml.common import *
from lisette import AsyncChat

import cfg
from data import get_db, get_setting, datasources_prompt_fragment
from ui.chat import ChatMessage


def _extract_html(text: str) -> str:
    """Extract content between <html-output> tags."""
    m = re.search(r'<html-output>(.*?)</html-output>', text, re.DOTALL)
    if m:
        return m.group(1).strip()
    # Fallback: look for a full HTML doc
    m = re.search(r'(<!DOCTYPE html>.*?</html>)', text, re.DOTALL | re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return ""


def _extract_title(html: str) -> str:
    """Extract <title> from HTML."""
    m = re.search(r'<title>(.*?)</title>', html, re.IGNORECASE)
    if m:
        title = m.group(1).strip()
        return title[:60] if title else ""
    return ""


def connect_chat(app):
    rt = app.route

    @rt("/chat/{widget_id}", methods=["POST"])
    async def post_chat(widget_id: str, req):
        form = await req.form()
        message = form.get("message", "").strip()
        if not message:
            return ""

        # Update widget status to building
        db = get_db()
        db["widget"].update({"id": widget_id, "status": "building",
                              "updated_at": time.time()})

        # Encode message for URL
        encoded = quote(message)

        # Return: user message bubble + SSE trigger script
        return (
            ChatMessage(message, role="user"),
            Div(
                Span(cls="loading loading-dots loading-sm text-secondary"),
                id="streaming-bubble",
                cls="flex justify-start mb-3"
            ),
            # Kick off SSE stream client-side (avoids HTMX SSE extension complexity)
            Script(f"startChatStream({json.dumps(widget_id)}, {json.dumps(message)})")
        )

    @rt("/chat/{widget_id}/stream")
    async def get_chat_stream(widget_id: str, req):
        msg = req.query_params.get("msg", "")
        if not msg:
            return Response("data: {\"type\":\"error\",\"text\":\"No message\"}\n\n",
                            media_type="text/event-stream")

        db = get_db()
        try:
            w = db["widget"][widget_id]
        except Exception:
            return Response("data: {\"type\":\"error\",\"text\":\"Widget not found\"}\n\n",
                            media_type="text/event-stream")

        hist = []
        try:
            hist = json.loads(w["messages"] or "[]")
        except Exception:
            pass

        # Build system prompt with data sources
        ds_info = datasources_prompt_fragment()
        sp = cfg.WIDGET_SYSTEM_PROMPT.format(datasources=ds_info)

        # Get current model setting
        model = get_setting("model", cfg.MODEL)

        async def generate():
            try:
                chat = AsyncChat(model, sp=sp, hist=hist)
                full = ""

                response = await chat(msg, stream=True)
                async for chunk in response:
                    if hasattr(chunk, 'choices') and chunk.choices:
                        delta = chunk.choices[0].delta.content or ""
                        if delta:
                            full += delta
                            yield f"data: {json.dumps({'type': 'text', 'text': delta})}\n\n"

                # Extract and save
                html = _extract_html(full)
                title = _extract_title(html) if html else ""

                # Update chat history
                new_hist = hist + [
                    {"role": "user", "content": msg},
                    {"role": "assistant", "content": full}
                ]

                status = "ready" if html else "empty"
                db["widget"].update({
                    "id": widget_id,
                    "html": html,
                    "status": status,
                    "title": title or w["title"],
                    "messages": json.dumps(new_hist),
                    "updated_at": time.time(),
                })

                yield f"data: {json.dumps({'type': 'done', 'widget_id': widget_id, 'title': title or w['title'], 'status': status})}\n\n"

            except Exception as e:
                yield f"data: {json.dumps({'type': 'error', 'text': str(e)})}\n\n"
                # Reset widget status
                try:
                    db["widget"].update({"id": widget_id, "status": "empty",
                                         "updated_at": time.time()})
                except Exception:
                    pass

        return EventStream(generate())
