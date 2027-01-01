"""Đăng ký học phần. Server gửi LUẬT kiểm tra (rules.json) về client; client tự kiểm tra,
server vẫn kiểm tra lại bằng cùng bộ luật. Viết bằng asyncio, không dùng framework."""
import asyncio, json, re, sys
from pathlib import Path

RULES = json.loads((Path(__file__).parent / "rules.json").read_text(encoding="utf-8"))
RTT = 0.3

def check(rules, data):
    return [r["message"] for r in rules if not re.fullmatch(r["pattern"], str(data.get(r["field"], "")))]

PAGE = """<!doctype html><meta charset="utf-8"><title>Đăng ký học phần</title>
<h2>Đăng ký học phần</h2>
<label><input type="checkbox" id="hide" checked> Kiểm tra tại client</label>
<form id="f"><p><input name="mssv" placeholder="MSSV"></p>
<p><input name="monhoc" placeholder="Mã môn"></p>
<p><input name="tinchi" placeholder="Số tín chỉ"></p><button>Đăng ký</button></form><pre id="out"></pre>
<script>
let rules = [];
fetch("/rules").then(r => r.json()).then(x => rules = x);
f.onsubmit = async ev => {
  ev.preventDefault();
  const d = Object.fromEntries(new FormData(f)), t0 = performance.now();
  let errors = hide.checked ? rules.filter(r => !new RegExp(r.pattern).test(d[r.field])).map(r => r.message) : [];
  let where = "client";
  if (!errors.length) {
    where = "server";
    errors = (await (await fetch("/enroll", {method: "POST", body: JSON.stringify(d)})).json()).errors;
  }
  out.textContent = (errors.join("\\n") || "Đăng ký thành công") +
    `\\nTrả lời bởi ${where} sau ${(performance.now() - t0).toFixed(1)} ms`;
};
</script>"""

async def handle(reader, writer):
    try:
        method, path, _ = (await reader.readline()).decode().split()
        length = 0
        while (line := await reader.readline()) not in (b"\r\n", b""):
            name, _, value = line.decode().partition(":")
            if name.lower() == "content-length": length = int(value)
        body = await reader.readexactly(length)
        await asyncio.sleep(RTT)                          # giả lập WAN
        status, ctype = "200 OK", "application/json"
        if method == "POST" and path == "/enroll":
            errors = check(RULES, json.loads(body))
            status = "400 Bad Request" if errors else status
            out = json.dumps({"errors": errors})
        elif path == "/rules":
            out = json.dumps(RULES)
        else:
            out, ctype = PAGE, "text/html"
        data = out.encode()
        writer.write(f"HTTP/1.1 {status}\r\nContent-Type: {ctype}; charset=utf-8\r\n"
                     f"Content-Length: {len(data)}\r\nConnection: close\r\n\r\n".encode() + data)
        await writer.drain()
    except (ValueError, asyncio.IncompleteReadError, ConnectionError):
        pass
    finally:
        writer.close()

async def serve():
    srv = await asyncio.start_server(handle, "127.0.0.1", 8001)
    print("Mở http://127.0.0.1:8001/  (Ctrl+C để dừng)")
    async with srv:
        await srv.serve_forever()

if __name__ == "__main__":
    asyncio.run(serve())
