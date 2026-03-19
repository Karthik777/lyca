"""Shared UI components: NavBar, Dashboard Picker, Placeholders."""
from fasthtml.common import *
from monsterui.all import *


def DashboardPicker(dashboards, current_id: str):
    """Dropdown of all dashboards + new dashboard button."""
    options = [
        Option(d.title, value=d.id, selected=(d.id == current_id))
        for d in dashboards
    ]
    return Div(
        Select(
            *options,
            cls="select select-sm select-bordered max-w-xs",
            onchange="window.location.href='/d/'+this.value",
        ),
        cls="flex items-center gap-2"
    )


def TopNav(dashboards, current_id: str):
    """Fixed top navigation bar."""
    return Nav(
        Div(
            A(
                Span("⬡", cls="text-primary text-xl"),
                Span("Lyca", cls="font-bold text-lg ml-1"),
                href="/", cls="flex items-center hover:opacity-80 transition-opacity"
            ),
            cls="flex items-center"
        ),
        Div(
            DashboardPicker(dashboards, current_id),
            # Add new dashboard
            Button(
                UkIcon("plus", width=14), "Dashboard",
                cls="btn btn-ghost btn-sm",
                hx_post="/d",
                hx_target="body",
                hx_swap="none",
                hx_on__after_request="window.location.href=event.detail.xhr.getResponseHeader('HX-Redirect')||window.location.href"
            ),
            cls="flex items-center gap-2"
        ),
        Div(
            Button(
                UkIcon("layout-grid", width=15), " Widget",
                cls="btn btn-primary btn-sm gap-1",
                hx_post=f"/d/{current_id}/widgets",
                hx_target="#canvas-world",
                hx_swap="beforeend"
            ),
            Button(
                UkIcon("type", width=15),
                cls="btn btn-ghost btn-sm",
                title="Add text block",
                hx_post=f"/d/{current_id}/text-blocks",
                hx_target="#canvas-world",
                hx_swap="beforeend"
            ),
            Button(
                UkIcon("database", width=15),
                cls="btn btn-ghost btn-sm",
                title="Data sources",
                hx_get="/datasources",
                hx_target="#modal-slot",
                hx_swap="innerHTML"
            ),
            Button(
                UkIcon("settings", width=15),
                cls="btn btn-ghost btn-sm",
                title="Settings",
                hx_get="/settings",
                hx_target="#modal-slot",
                hx_swap="innerHTML"
            ),
            cls="flex items-center gap-1"
        ),
        cls="fixed top-0 left-0 right-0 z-50 flex items-center justify-between px-4 h-12 border-b border-base-300 bg-base-100/95 backdrop-blur-sm"
    )


def BuildingPlaceholder(widget_id: str = ""):
    """DaisyUI skeleton shimmer shown while AI is building."""
    return Div(
        Div(cls="skeleton h-3 w-2/3 mb-3"),
        Div(cls="skeleton h-40 w-full mb-2"),
        Div(cls="skeleton h-3 w-full mb-1"),
        Div(cls="skeleton h-3 w-4/5"),
        Div(
            Span(cls="loading loading-spinner loading-sm text-primary"),
            Span("Building…", cls="text-xs text-base-content/50 ml-2"),
            cls="flex items-center mt-4"
        ),
        cls="skeleton-placeholder p-4 flex flex-col h-full",
        id=f"building-{widget_id}" if widget_id else None
    )


def EmptyCanvas(dashboard_id: str):
    """Shown when dashboard has no widgets."""
    return Div(
        Div(
            Span("⬡", cls="text-6xl text-primary/30"),
            H3("Your canvas is empty", cls="mt-4 text-xl font-semibold text-base-content/60"),
            P("Add a widget and describe what you want to monitor.",
              cls="text-sm text-base-content/40 mt-1 max-w-xs text-center"),
            Div(
                Button(
                    UkIcon("plus", width=16), " Add Widget",
                    cls="btn btn-primary",
                    hx_post=f"/d/{dashboard_id}/widgets",
                    hx_target="#canvas-world",
                    hx_swap="beforeend",
                    # Also hide this empty state
                    hx_on__after_request="document.getElementById('empty-canvas')?.remove()"
                ),
                cls="mt-6 flex gap-3"
            ),
            cls="flex flex-col items-center"
        ),
        id="empty-canvas",
        cls="absolute inset-0 flex items-center justify-center pointer-events-none"
    )


def Modal(content, id="modal-content"):
    """Generic modal wrapper (DaisyUI dialog)."""
    return Div(
        Div(
            content,
            cls="modal-box max-w-2xl"
        ),
        cls="modal modal-open",
        id=id,
        onclick="if(event.target===this)this.remove()"
    )
