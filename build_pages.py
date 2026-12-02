"""Build the GitHub Pages copy of the site into docs/.

    python build_pages.py

The same pages as the FastAPI site (assistant, README, sources), as static files. The assistant runs the
`sanad` package in the visitor's browser with Pyodide, offline rules mode (pages/browser.js).
Run it again after changing web/, sanad/, data/ or README.md, then commit docs/.
"""
import json
import shutil
from pathlib import Path

from fastapi.testclient import TestClient

from service import make_app

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs"


def relink(html: str) -> str:
    """Server paths -> paths that work under https://<user>.github.io/<repo>/."""
    for old, new in [('"/static/', '"'), ('href="/readme"', 'href="readme.html"'),
                     ('href="/sources"', 'href="sources.html"'), ('href="/"', 'href="./"')]:
        html = html.replace(old, new)
    return html


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "py").mkdir(parents=True)

    client = TestClient(make_app())
    for path, name in [("/readme", "readme.html"), ("/sources", "sources.html")]:
        r = client.get(path)
        r.raise_for_status()
        (OUT / name).write_text(relink(r.text), encoding="utf-8")

    index = (ROOT / "web" / "index.html").read_text(encoding="utf-8")
    index = index.replace('<script src="/static/app.js">', '<script src="browser.js"></script>\n<script src="app.js">')
    (OUT / "index.html").write_text(relink(index), encoding="utf-8")
    for name in ["app.js", "style.css"]:
        shutil.copy(ROOT / "web" / name, OUT / name)
    shutil.copy(ROOT / "pages" / "browser.js", OUT / "browser.js")

    files = sorted(p.relative_to(ROOT).as_posix() for p in
                   [*ROOT.glob("sanad/*.py"), *ROOT.glob("data/*.json")])
    for f in files:
        (OUT / "py" / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / f, OUT / "py" / f)
    (OUT / "py" / "manifest.json").write_text(json.dumps(files, indent=1), encoding="utf-8")
    (OUT / ".nojekyll").touch()  # serve files as they are, no Jekyll processing
    print(f"docs/: {len(list(OUT.rglob('*')))} files")


if __name__ == "__main__":
    main()
