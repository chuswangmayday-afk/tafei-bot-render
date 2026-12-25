"""Webhook-mode tests for the Render deploy copy — run: python3 test_webhook.py
Mocks only: no real Telegram/model/Upstash calls."""
import json
import os
import tempfile
import threading
import time
import urllib.request
import urllib.error
from http.server import ThreadingHTTPServer
from pathlib import Path

os.environ["WEBHOOK_SECRET"] = "test-secret-123"
os.environ["TELEGRAM_BOT_TOKEN"] = "fake-token"
os.environ["DEEPSEEK_API_KEY"] = "fake-ds"
os.environ["GLM_API_KEY"] = "fake-glm"
os.environ["MIMO_API_KEY"] = "fake-mimo"
os.environ.pop("UPSTASH_REDIS_REST_URL", None)
os.environ.pop("UPSTASH_REDIS_REST_TOKEN", None)

import service as svc

# --- env credential adapter ---
assert svc.tg_surrogate() == "fake-token"
assert svc._auth_headers("custom.deepseek2", "api.deepseek.com") == {"Authorization": "Bearer fake-ds"}
assert svc._auth_headers("custom.glm", "open.bigmodel.cn") == {"Authorization": "Bearer fake-glm"}
assert svc._auth_headers("custom.mimo", "api.xiaomimimo.com") == {"api-key": "fake-mimo"}

# --- state fallback to local file when Upstash unset ---
assert not svc._upstash_configured()
tmp = Path(tempfile.mkdtemp())
svc.STATE = tmp / "state.json"
svc.save_state({"owner": 111, "memories": ["x"]})
loaded = svc.load_state()
assert loaded["owner"] == 111 and loaded["memories"] == ["x"], loaded

# --- webhook HTTP behaviour ---
st = svc.load_state()
st.update(owner=111, allowed=[], full_admins=[], offset=0)
sent, tg_calls = [], []
svc.send = lambda chat_id, text, **k: sent.append((chat_id, text)) or 1
svc.tg = lambda method, payload=None, timeout=70: tg_calls.append((method, payload)) or {"ok": True, "result": True}

dispatched = []
def dispatch(upd):
    dispatched.append(upd)
    threading.Thread(target=svc.handle_update, args=(st, upd), daemon=True).start()

server = ThreadingHTTPServer(("127.0.0.1", 0), svc.make_webhook_handler(st, dispatch))
port = server.server_address[1]
threading.Thread(target=server.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{port}"

def req(method, path, body=None, headers=None):
    r = urllib.request.Request(base + path, method=method,
                               data=json.dumps(body).encode() if body is not None else None,
                               headers={"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(r, timeout=5) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())

# health check
code, body = req("GET", "/")
assert code == 200 and body["ok"] and body["state"] == "local-file", (code, body)
code, _ = req("GET", "/health")
assert code == 200

update = {"update_id": 1001, "message": {
    "message_id": 5, "date": int(time.time()), "text": "1+2*3",
    "chat": {"id": 111, "type": "private"},
    "from": {"id": 111, "username": "owner", "first_name": "O"}}}

# wrong / missing secret rejected, nothing dispatched
code, _ = req("POST", "/webhook", update, {"X-Telegram-Bot-Api-Secret-Token": "wrong"})
assert code == 403 and not dispatched
code, _ = req("POST", "/webhook", update)
assert code == 403 and not dispatched

# correct secret: accepted and processed end-to-end (instant arithmetic reply)
code, body = req("POST", "/webhook", update,
                 {"X-Telegram-Bot-Api-Secret-Token": "test-secret-123"})
assert code == 200 and body["ok"]
for _ in range(50):
    if sent:
        break
    time.sleep(0.1)
assert sent and sent[-1][0] == 111 and sent[-1][1].endswith("7"), sent
assert st["offset"] == 1002

# setup-webhook: bad key refused, good key calls setWebhook with secret token
code, _ = req("GET", "/setup-webhook?key=nope")
assert code == 403 and not tg_calls
os.environ["PUBLIC_URL"] = "https://tafei-telegram-bot.onrender.com"
code, body = req("GET", "/setup-webhook?key=test-secret-123")
assert code == 200 and body["ok"], (code, body)
method, payload = tg_calls[-1]
assert method == "setWebhook"
assert payload["url"] == "https://tafei-telegram-bot.onrender.com/webhook"
assert payload["secret_token"] == "test-secret-123"
assert payload["allowed_updates"] == ["message", "callback_query"]

# delete-webhook (rollback) also key-guarded
code, _ = req("GET", "/delete-webhook?key=nope")
assert code == 403
code, body = req("GET", "/delete-webhook?key=test-secret-123")
assert code == 200 and tg_calls[-1][0] == "deleteWebhook"

server.shutdown()
print("ALL WEBHOOK TESTS PASS")
