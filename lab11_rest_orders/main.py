"""Chạy uvicorn thật, gọi qua HTTP, xuất openapi.yaml và kiểm tra hợp lệ."""
import os as _os, sys as _sys
_os.environ["PYTHONUTF8"] = "1"          # tiến trình con trên Windows cũng in được tiếng Việt
_sys.stdout.reconfigure(encoding="utf-8")
import json, sys, threading, time, urllib.request, urllib.error
from pathlib import Path
import uvicorn, yaml
from openapi_spec_validator import validate
from app import create_app

token = None
def call(method, path, expect, body=None, auth=True):
    req = urllib.request.Request("http://127.0.0.1:8011" + path, method=method,
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    if auth: req.add_header("Authorization", f"Bearer {auth if isinstance(auth, str) else token}")
    try:
        with urllib.request.urlopen(req) as r: code, raw = r.status, r.read()
    except urllib.error.HTTPError as e: code, raw = e.code, e.read()
    d = json.loads(raw) if raw else {}
    info = " ".join(str(x) for x in (d.get("status"), d.get("detail")) if x)
    if "_links" in d: info += " links=" + ",".join(d["_links"])
    print(f"[HTTP {method} {path}] -> {code} {info}")
    assert code == expect, (code, expect)
    return d

def main():
    global token
    app = create_app()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8011, log_level="critical"))
    t = threading.Thread(target=server.run, daemon=True); t.start()
    for _ in range(100):
        if server.started: break
        time.sleep(0.05)
    assert server.started, "không mở được cổng 8011"
    p = "/api/v1/orders"
    call("GET", p, 401, auth=False)
    call("GET", p, 401, auth="abc")
    call("POST", "/api/v1/auth/token", 401, {"username": "student", "password": "sai"}, auth=False)
    token = call("POST", "/api/v1/auth/token", 200, {"username": "student", "password": "demo-only"}, auth=False)["access_token"]
    a = call("POST", p, 201, {"item": "laptop", "quantity": 1})
    b = call("POST", p, 201, {"item": "chuot", "quantity": 2})
    call("POST", p, 400, {"item": "  ", "quantity": 1})
    call("POST", p, 400, {"item": "x", "quantity": "2"})
    A, B = f"{p}/{a['id']}", f"{p}/{b['id']}"
    call("GET", B, 200)
    call("PUT", B, 200, {"item": "chuot", "quantity": 3})
    call("POST", B + "/ship", 409)
    call("POST", B + "/pay", 200)
    call("DELETE", B, 409)
    call("POST", B + "/ship", 200)
    call("POST", A + "/cancel", 200)
    call("DELETE", A, 204)
    call("GET", A, 404)
    call("GET", p, 200)
    spec = app.openapi()
    validate(spec)
    (Path(__file__).parent / "openapi.yaml").write_text(yaml.safe_dump(spec, sort_keys=False, allow_unicode=True), encoding="utf-8")
    print(f"[SPEC] Đã xuất openapi.yaml (OpenAPI {spec['openapi']}), hợp lệ: PASS")
    server.should_exit = True; t.join()

if __name__ == "__main__":
    main()
