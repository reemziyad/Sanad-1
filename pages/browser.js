// GitHub Pages version: runs the Sanad Python package in the browser with Pyodide (offline rules mode)
// and answers the site's /ask and /status/... requests here instead of on a server. Loaded before app.js.
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.27.2/full/";

const GLUE = `
import json, os, sys
os.environ["LLM_PROVIDER"] = "offline"
os.environ["SANAD_LOG"] = "/tmp/requests.jsonl"
sys.path.insert(0, "/home/pyodide/app")

from concurrent.futures import TimeoutError as FutureTimeout
from pydantic import ValidationError
from sanad import Sanad, tools
from sanad.schemas import AskReply, AskRequest

class _InlinePool:  # browsers have no threads: run the lookup inline, keep the timeout behaviour
    def submit(self, fn, emergency_id):
        class _Result:
            def result(self, timeout=None):
                if timeout is not None and tools.SLOW_IDS.get(emergency_id, 0) > timeout:
                    raise FutureTimeout()
                return fn(emergency_id)
        return _Result()
tools._POOL = _InlinePool()

assistant = Sanad()

def ask(body):
    try:
        req = AskRequest(**json.loads(body))
    except (ValidationError, TypeError, ValueError) as e:
        return json.dumps([422, {"detail": str(e)}])
    return json.dumps([200, json.loads(AskReply(**assistant.answer(req.text, req.received)).model_dump_json())])

def status(emergency_id):
    result = tools.check_emergency_status(emergency_id)
    codes = {"invalid_arguments": 422, "unknown_report": 404, "timeout": 504}
    if "error" in result:
        return json.dumps([codes[result["error"]], {"detail": result}])
    return json.dumps([200, result])
`;

function loadScript(src) {
  return new Promise((ok, fail) => {
    const s = document.createElement("script");
    s.src = src; s.onload = ok; s.onerror = fail;
    document.head.appendChild(s);
  });
}

function notice(text, error) {
  let el = document.getElementById("pyload");
  if (!el) {
    el = document.createElement("div");
    el.id = "pyload";
    document.body.prepend(el);
  }
  el.className = "strip" + (error ? "" : " loading");
  el.textContent = text;
  if (!text) el.remove();
}

const sanadReady = (async () => {
  notice("جارٍ تحميل سند في المتصفح… · Loading Sanad in your browser…");
  await loadScript(PYODIDE + "pyodide.js");
  const py = await loadPyodide({indexURL: PYODIDE});
  await py.loadPackage("pydantic");
  const files = await (await fetch("py/manifest.json")).json();
  for (const path of files) {
    const text = await (await fetch("py/" + path)).text();
    py.FS.mkdirTree("/home/pyodide/app/" + path.split("/").slice(0, -1).join("/"));
    py.FS.writeFile("/home/pyodide/app/" + path, text);
  }
  py.runPython(GLUE);
  notice("");
  return py;
})().catch((e) => {
  console.error(e);
  notice("تعذر تحميل سند في المتصفح. · Could not load Sanad in this browser.", true);
  throw e;
});

const realFetch = window.fetch.bind(window);
window.fetch = async (url, opts = {}) => {
  const u = String(url);
  let call = null;
  if (u === "/ask") call = (py) => py.globals.get("ask")(opts.body || "{}");
  else if (u.startsWith("/status/")) call = (py) => py.globals.get("status")(decodeURIComponent(u.slice(8)));
  if (!call) return realFetch(url, opts);
  const [code, body] = JSON.parse(call(await sanadReady));
  return new Response(JSON.stringify(body), {status: code, headers: {"Content-Type": "application/json"}});
};
