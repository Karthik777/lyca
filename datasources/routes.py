"""CSV upload, DB connection, and data query routes."""
import csv
import io
import json
import re
import time
from pathlib import Path

from fasthtml.common import *
from nanoid import generate as nanoid

import cfg
from data import get_db
from ui.datasources import DataSourcePanel, DataSourceCard


def _infer_type(value: str) -> str:
    try:
        int(value); return "integer"
    except ValueError:
        pass
    try:
        float(value); return "float"
    except ValueError:
        pass
    return "string"


def connect_datasources(app):
    rt = app.route

    @rt("/datasources")
    def get():
        db = get_db()
        try:
            sources = list(db["data_source"].rows)
        except Exception:
            sources = []

        class DS:
            def __init__(self, d): self.__dict__.update(d)

        source_objs = [DS(s) for s in sources]
        from ui.common import Modal
        return Modal(DataSourcePanel(source_objs))

    @rt("/datasources/csv", methods=["POST"])
    async def post_csv(req):
        form = await req.form()
        file = form.get("file")
        name = form.get("name", "") or (file.filename if file else "CSV")

        if not file:
            return P("No file uploaded", cls="text-error text-sm")

        content = await file.read()
        # Save file
        safe_name = re.sub(r'[^\w.-]', '_', file.filename)
        fpath = cfg.UPLOADS_DIR / f"{nanoid(size=8)}_{safe_name}"
        fpath.write_bytes(content)

        # Parse schema from first few rows
        try:
            text = content.decode("utf-8-sig")  # Handle BOM
            reader = csv.DictReader(io.StringIO(text))
            rows_sample = []
            for i, row in enumerate(reader):
                if i >= 5: break
                rows_sample.append(row)
            cols = reader.fieldnames or []
            schema = []
            for c in cols:
                samples = [r.get(c, "") for r in rows_sample]
                typ = _infer_type(samples[0]) if samples else "string"
                schema.append({"name": c, "type": typ, "sample": samples[:3]})
        except Exception as e:
            schema = []

        ds_id = nanoid(size=8)
        db = get_db()
        db["data_source"].insert({
            "id": ds_id,
            "name": name,
            "type": "csv",
            "config": json.dumps({"path": str(fpath)}),
            "schema_cache": json.dumps(schema),
            "created_at": time.time(),
        })

        class DS:
            def __init__(self, d): self.__dict__.update(d)

        ds = DS({"id": ds_id, "name": name, "type": "csv",
                  "schema_cache": json.dumps(schema)})
        return DataSourceCard(ds)

    @rt("/datasources/db", methods=["POST"])
    async def post_db(req):
        form = await req.form()
        name = form.get("name", "Database")
        url = form.get("url", "").strip()

        if not url:
            return P("No connection URL provided", cls="text-error text-sm")

        # Determine type
        if url.startswith("sqlite"):
            ds_type = "sqlite"
        elif url.startswith("postgresql") or url.startswith("postgres"):
            ds_type = "postgres"
        elif url.startswith("mysql"):
            ds_type = "mysql"
        else:
            ds_type = "unknown"

        # Try to introspect schema
        schema = []
        try:
            import sqlalchemy as sa
            engine = sa.create_engine(url)
            with engine.connect() as conn:
                inspector = sa.inspect(engine)
                tables = inspector.get_table_names()
                for tbl in tables[:5]:  # limit to 5 tables
                    cols = inspector.get_columns(tbl)
                    for col in cols:
                        schema.append({
                            "name": f"{tbl}.{col['name']}",
                            "type": str(col['type']),
                            "sample": []
                        })
        except Exception as e:
            schema = [{"name": "connection_error", "type": "error", "sample": [str(e)]}]

        ds_id = nanoid(size=8)
        db = get_db()
        db["data_source"].insert({
            "id": ds_id,
            "name": name,
            "type": ds_type,
            "config": json.dumps({"url": url}),
            "schema_cache": json.dumps(schema),
            "created_at": time.time(),
        })

        class DS:
            def __init__(self, d): self.__dict__.update(d)

        ds = DS({"id": ds_id, "name": name, "type": ds_type,
                  "schema_cache": json.dumps(schema)})
        return DataSourceCard(ds)

    @rt("/datasources/{id}", methods=["DELETE"])
    def delete(id: str):
        db = get_db()
        try:
            ds = db["data_source"][id]
            # Delete uploaded file if CSV
            if ds["type"] == "csv":
                ds_cfg_del = json.loads(ds["config"])
                p = Path(ds_cfg_del.get("path", ""))
                if p.exists():
                    p.unlink(missing_ok=True)
        except Exception:
            pass
        try:
            db["data_source"].delete(id)
        except Exception:
            pass
        return ""

    @rt("/data/{id}/json")
    def get_json(id: str):
        db = get_db()
        try:
            ds = db["data_source"][id]
        except Exception:
            return JSONResponse({"error": "Not found"}, status_code=404)

        ds_cfg = json.loads(ds["config"])

        if ds["type"] == "csv":
            path = ds_cfg.get("path", "")
            try:
                with open(path, encoding="utf-8-sig") as f:
                    rows = list(csv.DictReader(f))
                return JSONResponse(rows)
            except Exception as e:
                return JSONResponse({"error": str(e)}, status_code=500)

        return JSONResponse({"error": f"JSON export not supported for type: {ds['type']}"}, status_code=400)

    @rt("/data/{id}/schema")
    def get_schema(id: str):
        db = get_db()
        try:
            ds = db["data_source"][id]
            return JSONResponse(json.loads(ds["schema_cache"] or "[]"))
        except Exception as e:
            return JSONResponse({"error": str(e)}, status_code=404)

    @rt("/data/{id}/query")
    def get_query(id: str, sql: str = ""):
        """Execute a read-only SQL query on a connected database."""
        if not sql.strip():
            return JSONResponse({"error": "No SQL provided"}, status_code=400)

        # Only allow SELECT
        stripped = sql.strip().upper()
        if not stripped.startswith("SELECT"):
            return JSONResponse({"error": "Only SELECT queries are allowed"}, status_code=403)

        # Block dangerous keywords
        dangerous = ["DROP", "DELETE", "INSERT", "UPDATE", "TRUNCATE", "ALTER", "CREATE"]
        for kw in dangerous:
            if re.search(r'\b' + kw + r'\b', sql, re.IGNORECASE):
                return JSONResponse({"error": f"Keyword '{kw}' not allowed"}, status_code=403)

        db_store = get_db()
        try:
            ds = db_store["data_source"][id]
        except Exception:
            return JSONResponse({"error": "Not found"}, status_code=404)

        ds_cfg = json.loads(ds["config"])

        try:
            import sqlalchemy as sa
            url = ds_cfg.get("url", "")
            if not url and ds["type"] == "sqlite":
                url = f"sqlite:///{ds_cfg.get('path', '')}"
            engine = sa.create_engine(url)
            with engine.connect() as conn:
                result = conn.execute(sa.text(sql))
                rows = [dict(row._mapping) for row in result]
            return JSONResponse(rows)
        except Exception as e:
            return JSONResponse({"error": str(e)}, status_code=500)

