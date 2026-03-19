"""CORS proxy route — lets widget iframes fetch external APIs that block cross-origin requests.

Usage from widget HTML:
    fetch('/proxy?url=' + encodeURIComponent('https://api.example.com/data'))

Security:
- Only allows http:// and https:// URLs
- Blocks private/loopback addresses
- 15-second timeout on upstream requests
- No request body forwarding (GET only for now)
"""
import re
import httpx
from fasthtml.common import *


_BLOCKED_HOSTS = re.compile(
    r'^(localhost|127\.\d+\.\d+\.\d+|::1|0\.0\.0\.0|10\.\d+\.\d+\.\d+|'
    r'172\.(1[6-9]|2\d|3[01])\.\d+\.\d+|192\.168\.\d+\.\d+)$',
    re.IGNORECASE
)


def connect_proxy(app):
    rt = app.route

    @rt("/proxy")
    async def get(url: str = ""):
        if not url:
            return Response("Missing ?url= parameter", status_code=400)

        # Only allow http/https
        if not url.startswith(("http://", "https://")):
            return Response("Only http/https URLs allowed", status_code=400)

        # Block private addresses
        try:
            from urllib.parse import urlparse
            host = urlparse(url).hostname or ""
            if _BLOCKED_HOSTS.match(host):
                return Response("Private/loopback addresses not allowed", status_code=403)
        except Exception:
            return Response("Invalid URL", status_code=400)

        try:
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                resp = await client.get(
                    url,
                    headers={
                        "User-Agent": "lyca-dashboard/1.0",
                        "Accept": "application/json, text/plain, */*",
                    }
                )
            return Response(
                content=resp.content,
                status_code=resp.status_code,
                headers={
                    "Content-Type": resp.headers.get("content-type", "application/octet-stream"),
                    "Access-Control-Allow-Origin": "*",
                    "Cache-Control": "no-store",
                    "X-Proxied-By": "lyca",
                }
            )
        except httpx.TimeoutException:
            return Response("Upstream request timed out", status_code=504)
        except Exception as e:
            return Response(f"Proxy error: {e}", status_code=502)
