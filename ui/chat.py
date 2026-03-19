"""Chat sidebar UI components."""
from fasthtml.common import *
from monsterui.all import *
import json


def ChatMessage(text: str, role: str = "user"):
    """A single chat message bubble."""
    is_user = role == "user"
    return Div(
        Div(
            Span("You" if is_user else "Lyca AI",
                 cls="text-xs font-semibold mb-1 block " +
                     ("text-primary" if is_user else "text-secondary")),
            P(text, cls="text-sm leading-relaxed whitespace-pre-wrap"),
            cls="max-w-[85%] rounded-lg px-3 py-2 " +
                ("bg-primary/10 text-base-content ml-auto" if is_user else
                 "bg-base-300 text-base-content")
        ),
        cls="flex " + ("justify-end" if is_user else "justify-start") + " mb-3"
    )


def ChatHistory(widget_id: str, messages: list):
    """Render existing chat history."""
    if not messages:
        return Div(
            P("Describe the widget you want to build.",
              cls="text-sm text-base-content/40 text-center mt-8"),
            id=f"messages-{widget_id}"
        )
    bubbles = []
    for m in messages:
        role = m.get("role", "user")
        content = m.get("content", "")
        # Only show first ~200 chars of assistant messages that are mostly HTML
        if role == "assistant" and "<html-output>" in content:
            # Show the widget was built
            bubbles.append(ChatMessage("✓ Widget built successfully.", role="assistant"))
        else:
            bubbles.append(ChatMessage(content[:800], role=role))
    return Div(*bubbles, id=f"messages-{widget_id}", cls="flex flex-col")


def ChatSidebar(widget_id: str, widget_title: str, messages_json: str):
    """Full chat sidebar for a widget."""
    messages = []
    try:
        messages = json.loads(messages_json or "[]")
    except Exception:
        pass

    return Div(
        # Header
        Div(
            Div(
                UkIcon("message-square", width=16, cls="text-primary"),
                Span(widget_title, cls="text-sm font-semibold ml-2 truncate max-w-[180px]"),
                cls="flex items-center"
            ),
            Button(
                UkIcon("x", width=16),
                cls="btn btn-ghost btn-xs",
                onclick="document.getElementById('chat-panel').innerHTML=''"
            ),
            cls="flex items-center justify-between px-4 py-3 border-b border-base-300"
        ),
        # Messages scroll area
        Div(
            ChatHistory(widget_id, messages),
            id=f"messages-{widget_id}",
            cls="flex-1 overflow-y-auto px-3 py-3 flex flex-col gap-1 scroll-smooth"
        ),
        # Input form
        Form(
            Div(
                Textarea(
                    placeholder="Describe the widget…",
                    name="message",
                    cls="textarea textarea-bordered textarea-sm flex-1 resize-none min-h-[60px] max-h-[120px]",
                    id=f"chat-input-{widget_id}",
                    onkeydown=f"if(event.key==='Enter'&&!event.shiftKey){{event.preventDefault();this.form.requestSubmit();}}"
                ),
                Button(
                    UkIcon("send", width=15),
                    cls="btn btn-primary btn-sm self-end",
                    type="submit"
                ),
                cls="flex gap-2 items-end"
            ),
            hx_post=f"/chat/{widget_id}",
            hx_target=f"#messages-{widget_id}",
            hx_swap="beforeend",
            hx_on__after_request=f"this.reset(); document.getElementById('chat-input-{widget_id}').focus()",
            cls="px-3 py-3 border-t border-base-300"
        ),
        cls="chat-panel-inner flex flex-col h-full bg-base-100 border-l border-base-300 w-80"
    )
