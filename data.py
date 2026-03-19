"""fastlite data models and database initialization."""
import time
import json
from dataclasses import dataclass, field
from pathlib import Path
from fastlite import database

import cfg

_db = None

def get_db():
    global _db
    if _db is None:
        _db = database(cfg.DB_PATH)
    return _db

# ── Table dataclasses ──────────────────────────────────────────────────────

@dataclass
class Dashboard:
    id: str
    title: str = "New Dashboard"
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

@dataclass
class Widget:
    id: str
    dashboard_id: str
    title: str = "New Widget"
    description: str = ""
    html: str = ""
    messages: str = "[]"
    status: str = "empty"   # empty | building | ready
    x: int = 120
    y: int = 80
    w: int = 520
    h: int = 360
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

@dataclass
class TextBlock:
    id: str
    dashboard_id: str
    text: str = "Double-click to edit"
    font_size: int = 20
    x: int = 100
    y: int = 100
    w: int = 320
    h: int = 60
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

@dataclass
class DataSource:
    id: str
    name: str
    type: str           # csv | sqlite | postgres | url
    config: str = "{}"  # JSON: path, url, table, etc.
    schema_cache: str = "[]"  # JSON: [{name, type, sample}]
    created_at: float = field(default_factory=time.time)

@dataclass
class AppSetting:
    key: str
    value: str = ""

# ── Table accessors ────────────────────────────────────────────────────────

def init_db():
    db = get_db()
    db.create(Dashboard, pk="id", if_not_exists=True)
    db.create(Widget, pk="id", if_not_exists=True)
    db.create(TextBlock, pk="id", if_not_exists=True)
    db.create(DataSource, pk="id", if_not_exists=True)
    db.create(AppSetting, pk="key", if_not_exists=True)
    return db

def get_tables():
    db = get_db()
    return (
        db["dashboard"],
        db["widget"],
        db["text_block"],
        db["data_source"],
        db["app_setting"],
    )

# ── Helpers ────────────────────────────────────────────────────────────────

def get_setting(key: str, default=None):
    db = get_db()
    try:
        return db["app_setting"][key].value
    except Exception:
        return default

def set_setting(key: str, value: str):
    db = get_db()
    try:
        db["app_setting"].upsert(AppSetting(key=key, value=value), pk="key")
    except Exception:
        db["app_setting"].insert(AppSetting(key=key, value=value), replace=True)

def datasources_prompt_fragment():
    """Return a human-readable list of datasources for the system prompt."""
    db = get_db()
    try:
        sources = list(db["data_source"].rows)
        if not sources:
            return "None currently. User can upload CSVs or connect databases via the Data Sources panel."
        lines = []
        for s in sources:
            schema = json.loads(s.get("schema_cache", "[]"))
            cols = ", ".join(c["name"] for c in schema[:8])
            lines.append(f"- [{s['type'].upper()}] id={s['id']} name={s['name']} columns: {cols}")
        return "\n".join(lines)
    except Exception:
        return "None."
