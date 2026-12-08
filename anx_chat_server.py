import os
import asyncio, json, os, sqlite3, time, uuid
import aiohttp
from aiohttp import web

PORT = int(os.environ.get("ANX_PORT", "1121"))
OLLAMA = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
DB_PATH = os.path.expanduser("~/ArcaneXus/06_Ledger/chat_history.db")
UI_PATH = os.path.expanduser("~/ArcaneXus/ui/index.html")
DOCTRINE_PATH = os.path.expanduser("~/ArcaneXus/INTENT.md")
try:
    with open(DOCTRINE_PATH, encoding="utf-8") as f:
        MORNINGSTAR_DOCTRINE = f.read().strip()
except OSError:
    MORNINGSTAR_DOCTRINE = "Capture intent before action. Require evidence. Never execute model-generated commands."
COUNCIL = [
    ("Executive", "anx-executive:latest"),
    ("Explorer", "anx-explorer:latest"),
    ("Validator", "anx-validator:latest"),
    ("Economist", "anx-economist:latest"),
    ("Orchestrator", "anx-orchestrator:latest"),
    ("Chronicle", "anx-chronicle:latest"),
]

def db_init():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with sqlite3.connect(DB_PATH) as c:
        c.execute("CREATE TABLE IF NOT EXISTS chats(id TEXT PRIMARY KEY, title TEXT, model TEXT, updated INTEGER)")
        c.execute("CREATE TABLE IF NOT EXISTS msgs(id INTEGER PRIMARY KEY AUTOINCREMENT, cid TEXT, role TEXT, content TEXT, ts INTEGER)")

def db_save(cid, title, model, role, content):
    now = int(time.time())
    with sqlite3.connect(DB_PATH) as c:
        c.execute("INSERT OR IGNORE INTO chats(id,title,model,updated) VALUES(?,?,?,?)", (cid, title[:60], model, now))
        c.execute("UPDATE chats SET updated=?, model=? WHERE id=?", (now, model, cid))
        c.execute("INSERT INTO msgs(cid,role,content,ts) VALUES(?,?,?,?)", (cid, role, content, now))

@web.middleware
async def cors_mw(req, handler):
    if req.method == "OPTIONS":
        resp = web.Response(status=204)
    else:
        resp = await handler(req)
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return resp

async def index(req):
    if os.path.exists(UI_PATH):
        return web.FileResponse(UI_PATH)
    return web.Response(text="MorningStar UI missing", status=404)

async def health(req):
    models = []
    ollama_ok = False
    model_required = os.environ.get("ANX_HEALTH_MODEL", "morningstar:latest")
    error = None
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{OLLAMA}/api/tags", timeout=aiohttp.ClientTimeout(total=3)) as upstream:
                if upstream.status == 200:
                    data = await upstream.json()
                    models = [m.get("name", "") for m in data.get("models", []) if isinstance(m, dict)]
                    ollama_ok = True
                else:
                    error = f"ollama_http_{upstream.status}"
    except Exception as exc:
        error = type(exc).__name__
    model_ok = model_required in models
    db_ok = False
    try:
        with sqlite3.connect(DB_PATH, timeout=1) as conn:
            conn.execute("SELECT 1").fetchone()
        db_ok = True
    except Exception:
        pass
    ready = ollama_ok and model_ok and db_ok
    body = {
        "status": "ok" if ready else "degraded",
        "service": "online",
        "port": PORT,
        "ollama": ollama_ok,
        "required_model": model_required,
        "model_available": model_ok,
        "chat_db": db_ok,
        "models": models,
    }
    if error:
        body["ollama_error"] = error
    return web.json_response(body, status=200 if ready else 503)

async def list_chats(req):
    with sqlite3.connect(DB_PATH) as c:
        rows = c.execute("SELECT id,title,model,updated FROM chats ORDER BY updated DESC LIMIT 50").fetchall()
    return web.json_response([{"id": r[0], "title": r[1], "model": r[2], "updated": r[3]} for r in rows])

async def get_chat(req):
    cid = req.match_info["cid"]
    with sqlite3.connect(DB_PATH) as c:
        rows = c.execute("SELECT role,content,ts FROM msgs WHERE cid=? ORDER BY id ASC", (cid,)).fetchall()
    return web.json_response([{"role": r[0], "content": r[1], "ts": r[2]} for r in rows])

async def del_chat(req):
    cid = req.match_info["cid"]
    with sqlite3.connect(DB_PATH) as c:
        c.execute("DELETE FROM msgs WHERE cid=?", (cid,))
        c.execute("DELETE FROM chats WHERE id=?", (cid,))
    return web.json_response({"deleted": cid})

async def stream_ollama(resp, session, model, messages):
    acc = []
    doctrine_path = os.path.join(os.environ.get("ANX_HOME", os.path.expanduser("~/ArcaneXus")), "INTENT.md")
    with open(doctrine_path, "r", encoding="utf-8") as f:
        doctrine = f.read()
    safe_messages = [m for m in messages if isinstance(m, dict) and m.get("role") != "system"]
    payload = {"model": model, "messages": [{"role": "system", "content": doctrine}] + safe_messages, "stream": True, "think": False}
    async with session.post(f"{OLLAMA}/api/chat", json=payload, timeout=aiohttp.ClientTimeout(total=180)) as r:
        async for raw in r.content:
            line = raw.decode("utf-8", errors="ignore").strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
                tok = obj.get("message", {}).get("content", "")
                if tok:
                    acc.append(tok)
                    await resp.write((json.dumps({"token": tok}) + "\n").encode())
                if obj.get("done"):
                    break
            except Exception:
                pass
    return "".join(acc)

async def chat(req):
    body = await req.json()
    cid = body.get("chat_id") or str(uuid.uuid4())[:8]
    model = body.get("model") or "morningstar:latest"
    council = bool(body.get("council", False))
    prompt = (body.get("prompt") or "").strip()
    history = body.get("messages") or [{"role": "user", "content": prompt}]
    if not prompt and history:
        prompt = history[-1].get("content", "")
    db_save(cid, prompt or "New Chat", model, "user", prompt)

    resp = web.StreamResponse(status=200, headers={"Content-Type": "application/x-ndjson"})
    await resp.prepare(req)
    await resp.write((json.dumps({"chat_id": cid}) + "\n").encode())

    full_reply = []
    async with aiohttp.ClientSession() as session:
        if council:
            for seat, mname in COUNCIL:
                hdr = f"\n### [{seat}]\n"
                full_reply.append(hdr)
                await resp.write((json.dumps({"token": hdr}) + "\n").encode())
                try:
                    part = await stream_ollama(resp, session, mname, [{"role": "user", "content": prompt}])
                    full_reply.append(part + "\n")
                except Exception as e:
                    err = f"\n_(seat error: {e})_\n"
                    full_reply.append(err)
                    await resp.write((json.dumps({"token": err}) + "\n").encode())
        else:
            try:
                ans = await stream_ollama(resp, session, model, history)
                full_reply.append(ans)
            except Exception as e:
                err = f"Error reaching Ollama: {e}"
                full_reply.append(err)
                await resp.write((json.dumps({"token": err}) + "\n").encode())

    final_text = "".join(full_reply).strip()
    if final_text:
        db_save(cid, prompt or "New Chat", model, "assistant", final_text)
    await resp.write((json.dumps({"done": True, "chat_id": cid}) + "\n").encode())
    await resp.write_eof()
    return resp

db_init()
app = web.Application(middlewares=[cors_mw])
app.router.add_get("/", index)
app.router.add_get("/api/health", health)
app.router.add_get("/api/chats", list_chats)
app.router.add_get("/api/chats/{cid}", get_chat)
app.router.add_delete("/api/chats/{cid}", del_chat)
app.router.add_post("/api/chat", chat)

if __name__ == "__main__":
    web.run_app(app, host="127.0.0.1", port=PORT)
