"""Sanad as a web service and site (Day 4, Lab 4.4).

    uvicorn service:app --reload        # http://127.0.0.1:8000

Pages: /  (the assistant)   /readme  (project README)   /sources  (official sources)
API:   GET /health   POST /ask   GET /status/{emergency_id}
"""
import html
import json
from pathlib import Path

import markdown
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

from sanad import Sanad, __version__, llm
from sanad.knowledge import sections, sources
from sanad.schemas import AskReply, AskRequest
from sanad.tools import check_emergency_status

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"


def page(title: str, body: str, active: str) -> str:
    """The shared frame of the /readme and /sources pages."""
    nav = "".join(f'<a href="{href}" class="{"on" if key == active else ""}">{name}</a>'
                  for key, href, name in [("home", "/", "Assistant · المساعد"), ("readme", "/readme", "README"),
                                          ("sources", "/sources", "Sources · المصادر")])
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)} · Sanad</title>
<link rel="stylesheet" href="/static/style.css"></head><body>
<header class="top"><a class="brand" href="/"><span class="mark">سند</span> Sanad</a><nav>{nav}</nav></header>
<div class="strip">Emergency? Call <a href="tel:911">911</a> · <a href="tel:997">997</a> ambulance ·
<a href="tel:998">998</a> civil defense · <a href="tel:999">999</a> police</div>
<main class="doc">{body}</main></body></html>"""


def make_app(assistant: Sanad | None = None, status_timeout: float = 1.0) -> FastAPI:
    sanad = assistant or Sanad()
    app = FastAPI(title="Sanad", version=__version__,
                  description="Bilingual emergency-services assistant for Saudi Arabia (course prototype).")
    app.mount("/static", StaticFiles(directory=WEB), name="static")

    @app.get("/", include_in_schema=False)
    def home():
        return FileResponse(WEB / "index.html")

    @app.get("/readme", response_class=HTMLResponse, include_in_schema=False)
    def readme():
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        body = markdown.markdown(text, extensions=["tables", "fenced_code", "toc"])
        return page("README", body, "readme")

    @app.get("/sources", response_class=HTMLResponse, include_in_schema=False)
    def sources_page():
        src = sources()
        used: dict[str, list[str]] = {}
        for s in sections():
            if s["status"] == "in force" and s["lang"] == "en":
                for sid in s["sources"]:
                    used.setdefault(sid, []).append(s["ref"])
        rows = "".join(
            f"<tr><td><a href='{html.escape(v['url'])}' target='_blank' rel='noopener'>{html.escape(v['title'])}</a></td>"
            f"<td>{html.escape(v['publisher'])}</td><td>{html.escape(v['kind'])}</td>"
            f"<td>{', '.join(used.get(k, []))}</td><td>{v['checked']}</td></tr>"
            for k, v in src.items() if k != "project")
        secs = "".join(
            f"<tr><td><code>{s['ref']}</code></td><td>{html.escape(s['title'])}</td><td>{s['status']}</td></tr>"
            for s in sections() if s["lang"] == "en")
        body = (f"<h1>Official sources · المصادر</h1><p>Every answer Sanad gives cites a section of its knowledge "
                f"base, and every section names the sources below. Numbers come from the Communications, Space &amp; "
                f"Technology Commission's numbering table first.</p><table><thead><tr><th>Source</th><th>Publisher</th>"
                f"<th>Type</th><th>Used in</th><th>Checked</th></tr></thead><tbody>{rows}</tbody></table>"
                f"<h2>Knowledge sections</h2><table><thead><tr><th>Ref</th><th>Title</th><th>Status</th></tr></thead>"
                f"<tbody>{secs}</tbody></table>")
        return page("Sources", body, "sources")

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "version": __version__, **llm.describe()}

    @app.post("/ask", response_model=AskReply)
    def ask(req: AskRequest) -> AskReply:
        return AskReply(**sanad.answer(req.text, req.received))

    @app.get("/status/{emergency_id}")
    def status(emergency_id: str) -> dict:
        result = check_emergency_status(emergency_id, timeout=status_timeout)
        codes = {"invalid_arguments": 422, "unknown_report": 404, "timeout": 504}
        if "error" in result:
            raise HTTPException(status_code=codes[result["error"]], detail=result)
        return result

    return app


app = make_app()
