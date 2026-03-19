"""Canvas UI components: CanvasViewport, WidgetCard, TextBlockEl."""
from fasthtml.common import *
from monsterui.all import *

from .common import BuildingPlaceholder, EmptyCanvas


def WidgetCard(w):
    """Draggable widget card with header, content area, and resize handle."""
    if w.status == 'building':
        content = BuildingPlaceholder(w.id)
    elif w.status == 'ready' and w.html:
        content = Iframe(
            src=f"/w/{w.id}/frame",
            sandbox="allow-scripts allow-same-origin allow-forms",
            cls="w-full h-full border-0",
            loading="lazy"
        )
    else:
        # Empty state — prompt user to open chat
        content = Div(
            Span(UkIcon("message-square", width=20), cls="text-base-content/20"),
            P("Open chat to describe this widget",
              cls="text-xs text-base-content/40 mt-2 text-center px-4"),
            cls="flex flex-col items-center justify-center h-full"
        )

    return Div(
        # ── Header ──────────────────────────────────────────────────────────
        Div(
            Div(
                UkIcon("grip-horizontal", width=16,
                       cls="drag-handle cursor-grab text-base-content/30 hover:text-base-content/70 transition-colors"),
                Span(
                    w.title,
                    cls="text-xs font-medium text-base-content/80 truncate max-w-[160px]",
                    id=f"widget-title-{w.id}"
                ),
                cls="flex items-center gap-2 flex-1 min-w-0"
            ),
            Div(
                # Chat button
                Button(
                    UkIcon("message-square", width=13),
                    cls="btn btn-ghost btn-xs opacity-60 hover:opacity-100",
                    title="Open chat",
                    hx_get=f"/w/{w.id}/chat",
                    hx_target="#chat-panel",
                    hx_swap="innerHTML"
                ),
                # Reload button
                Button(
                    UkIcon("refresh-cw", width=13),
                    cls="btn btn-ghost btn-xs opacity-60 hover:opacity-100",
                    title="Reload widget",
                    onclick=f"reloadWidget('{w.id}')"
                ),
                # Expand / fullscreen
                Button(
                    UkIcon("maximize-2", width=13),
                    cls="btn btn-ghost btn-xs opacity-60 hover:opacity-100",
                    title="Open in new tab",
                    onclick=f"window.open('/w/{w.id}/frame','_blank')"
                ),
                # Delete
                Button(
                    UkIcon("x", width=13),
                    cls="btn btn-ghost btn-xs opacity-60 hover:opacity-100 hover:text-error",
                    title="Delete widget",
                    hx_delete=f"/w/{w.id}",
                    hx_target=f"#widget-{w.id}",
                    hx_swap="outerHTML",
                    hx_confirm="Delete this widget?"
                ),
                cls="flex items-center gap-0 shrink-0"
            ),
            cls="flex items-center justify-between px-2 py-1 border-b border-base-300 bg-base-200/60 select-none h-8"
        ),
        # ── Content ─────────────────────────────────────────────────────────
        Div(
            content,
            cls="widget-content flex-1 overflow-hidden relative"
        ),
        # ── Root attrs ──────────────────────────────────────────────────────
        id=f"widget-{w.id}",
        cls="widget-card absolute flex flex-col bg-base-100 rounded-lg border border-base-300 shadow-xl overflow-hidden",
        style=f"left:{w.x}px; top:{w.y}px; width:{w.w}px; height:{w.h}px;",
        data_widget_id=w.id,
        data_x=str(w.x), data_y=str(w.y),
        data_w=str(w.w), data_h=str(w.h)
    )


def TextBlockEl(tb):
    """Inline-editable text block on the canvas."""
    return Div(
        Span(
            tb.text,
            contenteditable="true",
            cls="outline-none w-full h-full block",
            style=f"font-size:{tb.font_size}px",
            # Save on blur
            hx_trigger="blur",
            hx_patch=f"/tb/{tb.id}",
            hx_vals='{"text": ""}',  # JS fills in actual value
            hx_swap="none",
            onblur=f"htmx.ajax('PATCH','/tb/{tb.id}',{{values:{{text:this.innerText}},swap:'none'}})"
        ),
        # Delete handle
        Button(
            UkIcon("x", width=11),
            cls="absolute -top-2 -right-2 btn btn-circle btn-xs btn-error opacity-0 group-hover:opacity-100 transition-opacity",
            hx_delete=f"/tb/{tb.id}",
            hx_target=f"#tb-{tb.id}",
            hx_swap="outerHTML"
        ),
        id=f"tb-{tb.id}",
        cls="text-block absolute group text-base-content cursor-text select-text",
        style=f"left:{tb.x}px; top:{tb.y}px; width:{tb.w}px; min-height:{tb.h}px;",
        data_tb_id=tb.id,
        data_x=str(tb.x), data_y=str(tb.y)
    )


def CanvasViewport(dashboard, widgets, text_blocks):
    """The infinite canvas wrapper — contains the world div."""
    has_content = bool(widgets or text_blocks)
    return Div(
        # The world: all widgets positioned absolutely inside
        Div(
            *[WidgetCard(w) for w in widgets],
            *[TextBlockEl(tb) for tb in text_blocks],
            *([] if has_content else [EmptyCanvas(dashboard.id)]),
            id="canvas-world",
            cls="canvas-world relative",
            style="width: 4000px; height: 3000px; transform-origin: 0 0;"
        ),
        # Chat panel (slide-in from right)
        Div(id="chat-panel", cls="chat-panel"),
        # Modal slot
        Div(id="modal-slot"),
        id="canvas-viewport",
        cls="canvas-viewport fixed inset-0 top-12 overflow-hidden bg-base-200 cursor-default",
        # Grid dots background via CSS
        style="background-image: radial-gradient(circle, #374151 1px, transparent 1px); background-size: 24px 24px;"
    )
