"""Data source UI components."""
from fasthtml.common import *
from monsterui.all import *
import json


def DataSourceCard(ds):
    """Card for a single data source."""
    schema = []
    try:
        schema = json.loads(ds.schema_cache or "[]")
    except Exception:
        pass

    icon = {"csv": "file-text", "sqlite": "database", "postgres": "database",
            "url": "link"}.get(ds.type, "database")

    cols_preview = ", ".join(c["name"] for c in schema[:5])
    if len(schema) > 5:
        cols_preview += f" +{len(schema)-5} more"

    return Div(
        Div(
            Div(
                UkIcon(icon, width=16, cls="text-primary"),
                Span(ds.name, cls="text-sm font-semibold ml-2 truncate"),
                Badge(ds.type.upper(), cls=BadgeT.ghost + " text-xs ml-auto"),
                cls="flex items-center"
            ),
            P(f"ID: {ds.id}", cls="text-xs text-base-content/40 font-mono mt-1"),
            P(cols_preview or "No schema cached",
              cls="text-xs text-base-content/50 mt-1 truncate"),
            cls="flex-1"
        ),
        Button(
            UkIcon("trash-2", width=13),
            cls="btn btn-ghost btn-xs text-error opacity-70 hover:opacity-100 self-start",
            hx_delete=f"/datasources/{ds.id}",
            hx_target=f"#ds-{ds.id}",
            hx_swap="outerHTML",
            hx_confirm="Delete this data source?"
        ),
        id=f"ds-{ds.id}",
        cls="flex items-start gap-2 p-3 rounded-lg border border-base-300 bg-base-200/50"
    )


def DataSourcePanel(sources):
    """Full data sources management panel (shown in modal)."""
    return Div(
        # Header
        Div(
            H3("Data Sources", cls="text-base font-semibold"),
            Button(UkIcon("x", width=16), cls="btn btn-ghost btn-xs",
                   onclick="document.getElementById('modal-slot').innerHTML=''"),
            cls="flex items-center justify-between mb-4"
        ),
        # Upload CSV
        Div(
            H4("Upload CSV", cls="text-sm font-medium mb-2"),
            Form(
                Div(
                    Input(type="text", name="name", placeholder="Dataset name",
                          cls="input input-bordered input-sm flex-1"),
                    cls="mb-2"
                ),
                Div(
                    Input(type="file", name="file", accept=".csv",
                          cls="file-input file-input-bordered file-input-sm w-full"),
                    cls="mb-2"
                ),
                Button("Upload", cls="btn btn-primary btn-sm w-full", type="submit"),
                hx_post="/datasources/csv",
                hx_encoding="multipart/form-data",
                hx_target="#ds-list",
                hx_swap="beforeend",
                hx_on__after_request="this.reset()"
            ),
            cls="mb-4 p-3 rounded-lg border border-base-300"
        ),
        # Connect database
        Div(
            H4("Connect Database", cls="text-sm font-medium mb-2"),
            Form(
                Div(
                    Input(type="text", name="name", placeholder="Connection name",
                          cls="input input-bordered input-sm w-full"),
                    cls="mb-2"
                ),
                Div(
                    Input(type="text", name="url",
                          placeholder="sqlite:///path.db  or  postgresql://user:pass@host/db",
                          cls="input input-bordered input-sm w-full font-mono text-xs"),
                    cls="mb-2"
                ),
                Button("Connect", cls="btn btn-secondary btn-sm w-full", type="submit"),
                hx_post="/datasources/db",
                hx_target="#ds-list",
                hx_swap="beforeend",
                hx_on__after_request="this.reset()"
            ),
            cls="mb-4 p-3 rounded-lg border border-base-300"
        ),
        # Existing sources list
        Div(
            H4("Connected Sources", cls="text-sm font-medium mb-2"),
            Div(
                *([DataSourceCard(s) for s in sources] if sources else
                  [P("No data sources yet.", cls="text-sm text-base-content/40 text-center py-4")]),
                id="ds-list",
                cls="flex flex-col gap-2"
            ),
        ),
        cls="p-4 max-w-lg w-full"
    )
