"""Nộp điểm thi qua Secure RPC. KDC và Server là 2 tiến trình asyncio, khung tin NHỊ PHÂN.
Chống phát lại bằng nonce là bộ đếm tăng dần trong mỗi phiên."""
import os as _os, sys as _sys
_os.environ["PYTHONUTF8"] = "1"          # tiến trình con trên Windows cũng in được tiếng Việt
_sys.stdout.reconfigure(encoding="utf-8")
import asyncio, hashlib, hmac, json, multiprocessing as mp, os, struct, sys, time
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

KDC, SRV, FRESH = 9910, 9911, 30
PASSWORDS = {"giangvien": "gv-demo-pass", "phongdaotao": "pdt-demo-pass"}    # khoá demo
def master(user, pw=None):
    return hashlib.scrypt((pw or PASSWORDS[user]).encode(), salt=user.encode(), n=2**14, r=8, p=1, dklen=32)

def derive(k, tag): return hashlib.sha256(tag + k).digest()
def tag(k, data): return hmac.digest(derive(k, b"mac"), data, "sha256")

def seal(k, obj):
    iv, pad = os.urandom(16), padding.PKCS7(128).padder()
    plain = pad.update(json.dumps(obj).encode()) + pad.finalize()
    enc = Cipher(algorithms.AES(derive(k, b"enc")), modes.CBC(iv)).encryptor()
    body = iv + enc.update(plain) + enc.finalize()
    return body + tag(k, body)

def unseal(k, blob):
    body, t = blob[:-32], blob[-32:]
    if len(body) < 32 or not hmac.compare_digest(t, tag(k, body)): raise ValueError("HMAC không khớp")
    dec = Cipher(algorithms.AES(derive(k, b"enc")), modes.CBC(body[:16])).decryptor()
    pad = padding.PKCS7(128).unpadder()
    return json.loads(pad.update(dec.update(body[16:]) + dec.finalize()) + pad.finalize())

# khung: 1 byte loại | 4 byte độ dài | nội dung
async def rpc(port, kind, payload):
    r, w = await asyncio.open_connection("127.0.0.1", port)
    w.write(struct.pack("!cI", kind, len(payload)) + payload); await w.drain()
    k, n = struct.unpack("!cI", await r.readexactly(5))
    data = await r.readexactly(n); w.close()
    if k == b"E": raise PermissionError(data.decode())
    return data

async def serve(port, handler):
    async def conn(r, w):
        try:
            k, n = struct.unpack("!cI", await r.readexactly(5))
            try: kind, out = b"O", handler(k, await r.readexactly(n))
            except (ValueError, KeyError) as e:
                kind, out = b"E", str(e).encode()
                print(f"[{'KDC' if port == KDC else 'SERVER'}] REJECT: {e}", flush=True)
            w.write(struct.pack("!cI", kind, len(out)) + out); await w.drain()
        except asyncio.IncompleteReadError:
            pass
        w.close()
    async with await asyncio.start_server(conn, "127.0.0.1", port) as s:
        await s.serve_forever()

def kdc():
    keys = {u: master(u) for u in PASSWORDS}
    def handle(_, data):
        body, t = data[:-32], data[-32:]
        req = json.loads(body)
        if not hmac.compare_digest(t, tag(keys[req["from"]], body)): raise ValueError("không xác thực được người gọi")
        session = os.urandom(32).hex()
        ticket = seal(keys[req["to"]], {"key": session, "user": req["from"], "exp": time.time() + FRESH})
        print(f"[KDC] Tạo vé cho {req['to']} | Session Key đã sinh", flush=True)
        return seal(keys[req["from"]], {"nonce": req["nonce"], "to": req["to"], "key": session, "ticket": ticket.hex()})
    asyncio.run(serve(KDC, handle))

def server():
    ks = master("phongdaotao")
    sessions, grades = {}, {}
    def handle(kind, data):
        if kind == b"T":
            t = unseal(ks, data)
            sid = hashlib.sha256(data).hexdigest()[:16]
            if time.time() > t["exp"]: raise ValueError("vé hết hạn")
            if sid in sessions: raise ValueError("vé bị phát lại")
            rb = int.from_bytes(os.urandom(6), "big")
            sessions[sid] = {"k": bytes.fromhex(t["key"]), "rb": rb, "last": 0, "ok": False, "user": t["user"]}
            print(f"[SERVER] Giải mã vé OK, gửi challenge R_B={rb}", flush=True)
            return sid.encode() + seal(sessions[sid]["k"], {"rb": rb})
        s = sessions[data[:16].decode()]
        msg = unseal(s["k"], data[16:])
        if kind == b"P":
            if msg.get("answer") != s["rb"] - 1: raise ValueError("challenge sai")
            s["ok"] = True
            print(f"[SERVER] Challenge Verified, người dùng = {s['user']}", flush=True)
            return seal(s["k"], {"ready": True})
        if not s["ok"] or "method" not in msg: raise ValueError("phiên chưa xác thực")
        if msg["nonce"] <= s["last"]: raise ValueError(f"REPLAY nonce {msg['nonce']}")
        if abs(time.time() - msg["time"]) > FRESH: raise ValueError("request quá cũ")
        s["last"] = msg["nonce"]
        if msg["method"] == "set_grade": grades[msg["sv"]] = msg["diem"]
        print(f"[SERVER] HMAC OK | {msg['method']}({msg['sv']}) thực thi", flush=True)
        return seal(s["k"], {"nonce": msg["nonce"], "diem": grades.get(msg["sv"])})
    asyncio.run(serve(SRV, handle))

class Client:
    async def connect(self, user, password):
        k, na = master(user, password), os.urandom(8).hex()
        body = json.dumps({"from": user, "to": "phongdaotao", "nonce": na}).encode()
        print(f"[CLIENT] Xin session key từ KDC (R_A={na})", flush=True)
        r = unseal(k, await rpc(KDC, b"K", body + tag(k, body)))
        assert r["nonce"] == na and r["to"] == "phongdaotao"
        self.k, self.ticket, self.n = bytes.fromhex(r["key"]), bytes.fromhex(r["ticket"]), 0
        c = await rpc(SRV, b"T", self.ticket)
        self.sid = c[:16]
        rb = unseal(self.k, c[16:])["rb"]
        unseal(self.k, await rpc(SRV, b"P", self.sid + seal(self.k, {"answer": rb - 1})))
        print("[CLIENT] Kênh an toàn đã thiết lập", flush=True)

    async def call(self, method, sv, diem=None):
        self.n += 1
        self.last = self.sid + seal(self.k, {"method": method, "sv": sv, "diem": diem, "nonce": self.n, "time": time.time()})
        print(f"[CLIENT] RPC {method}({sv}) nonce={self.n} (AES-CBC + HMAC)", flush=True)
        r = unseal(self.k, await rpc(SRV, b"R", self.last))
        assert r["nonce"] == self.n
        return r["diem"]

async def rejected(coro, label):
    print(f"\n--- {label} ---", flush=True)
    try: await coro
    except PermissionError as e: print("[CLIENT] Bị từ chối:", e, flush=True); return
    raise AssertionError(label + " không bị chặn")

async def scenario():
    for port in (KDC, SRV):
        for _ in range(100):
            try: _, w = await asyncio.open_connection("127.0.0.1", port); w.close(); break
            except OSError: await asyncio.sleep(0.05)
    c = Client()
    await c.connect("giangvien", PASSWORDS["giangvien"])
    assert await c.call("set_grade", "B22DCCN001", 9) == 9
    captured = c.last
    assert await c.call("get_grade", "B22DCCN001") == 9
    await rejected(rpc(SRV, b"R", captured), "Phát lại gói RPC")
    bad = bytearray(c.last); bad[40] ^= 1
    await rejected(rpc(SRV, b"R", bytes(bad)), "Sửa 1 bit")
    await rejected(rpc(SRV, b"T", c.ticket), "Phát lại vé")
    await rejected(Client().connect("giangvien", "mat-khau-doan"), "Sai mật khẩu")
    print("\n[SYSTEM] 4/4 tấn công bị chặn: PASS")

def main():
    ps = [mp.Process(target=f, daemon=True) for f in (kdc, server)]
    for p in ps: p.start()
    try: asyncio.run(scenario())
    finally:
        for p in ps: p.kill()

if __name__ == "__main__":
    main()
