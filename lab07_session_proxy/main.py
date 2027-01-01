"""Ứng dụng -> Proxy (tiến trình riêng) -> 3 bản sao. Dùng XML-RPC.
Proxy giữ V_read, V_write cho từng phiên; bản sao lan truyền trễ, không tự đồng bộ."""
import os as _os, sys as _sys
_os.environ["PYTHONUTF8"] = "1"          # tiến trình con trên Windows cũng in được tiếng Việt
_sys.stdout.reconfigure(encoding="utf-8")
import multiprocessing as mp, random, socket, sys, time
from xmlrpc.client import ServerProxy
from xmlrpc.server import SimpleXMLRPCServer

REPLICAS = {"S1": 9711, "S2": 9712, "S3": 9713}
PROXY = 9710

def url(port): return ServerProxy(f"http://127.0.0.1:{port}", allow_none=True)
def covers(have, need): return all(have.get(k, 0) >= n for k, n in need.items())
def join(a, b): return {k: max(a.get(k, 0), b.get(k, 0)) for k in a.keys() | b.keys()}

def server(port):
    s = SimpleXMLRPCServer(("127.0.0.1", port), allow_none=True, logRequests=False)
    return s

def replica(name, port):
    log, vec, up = [], {}, [True]          # log: [origin, seq, lamport, key, value]
    def check():
        if not up[0]: raise ConnectionError("mất liên lạc")
    def version(): check(); return vec
    def write(key, value):
        check()
        vec[name] = vec.get(name, 0) + 1
        lam = 1 + max((w[2] for w in log), default=0)
        log.append([name, vec[name], lam, key, value])
        return vec
    def read(key):
        check()
        hits = [w for w in log if w[3] == key]
        return max(hits, key=lambda w: (w[2], w[0]))[4] if hits else None
    def since(v): check(); return [w for w in log if w[1] > v.get(w[0], 0)]
    def apply(entries):
        check()
        for w in sorted(entries, key=lambda w: (w[0], w[1])):
            if w[1] == vec.get(w[0], 0) + 1:      # chỉ áp liền mạch, không để lỗ hổng
                log.append(w); vec[w[0]] = w[1]
        return vec
    def set_up(flag): up[0] = flag; return True
    s = server(port)
    for f in (version, write, read, since, apply, set_up): s.register_function(f)
    s.serve_forever()

def proxy():
    sessions = {}
    def say(t): print(f"[PROXY] {t}", flush=True)
    def session(sid): return sessions.setdefault(sid, {"r": {}, "w": {}})

    def ensure(target, need):
        for attempt in range(1, 9):
            node = url(REPLICAS[target])
            have = node.version()
            if covers(have, need): return
            say(f"Validation Failed! {target} {have} < {need}")
            for other, port in REPLICAS.items():
                if other == target: continue
                try: missing = url(port).since(have)
                except Exception: say(f"{other} không trả lời"); continue
                if missing:
                    say(f"Fetch write set {[f'{w[0]}#{w[1]}' for w in missing]} từ {other} -> {target}")
                    have = node.apply(missing)
            if covers(have, need): return
            say(f"STALL lần {attempt}"); time.sleep(0.2)
        raise TimeoutError("không đủ dữ liệu cho phiên")

    def write(sid, target, key, value):
        s = session(sid)
        ensure(target, join(s["r"], s["w"]))
        s["w"] = join(s["w"], url(REPLICAS[target]).write(key, value))
        say(f"{sid}: write {key}={value!r} @ {target}, V_write={s['w']}")
        return True

    def read(sid, target, key):
        s = session(sid)
        ensure(target, join(s["r"], s["w"]))
        node = url(REPLICAS[target])
        value = node.read(key)
        s["r"] = join(s["r"], node.version())
        say(f"{sid}: read {key} @ {target} -> {value!r}, V_read={s['r']}")
        return value

    s = server(PROXY)
    s.register_function(write); s.register_function(read)
    s.serve_forever()

def wait(port):
    for _ in range(200):
        try: socket.create_connection(("127.0.0.1", port), 0.2).close(); return
        except OSError: time.sleep(0.05)
    raise RuntimeError(f"cổng {port} không mở")

def main():
    procs = [mp.Process(target=replica, args=(n, p), daemon=True) for n, p in REPLICAS.items()]
    procs.append(mp.Process(target=proxy, daemon=True))
    for p in procs: p.start()
    for port in [*REPLICAS.values(), PROXY]: wait(port)
    app = url(PROXY)

    print("=== Read-Your-Writes: đổi ảnh đại diện ===")
    app.write("lan", "S1", "avatar", "meo.png")
    assert app.read("lan", "S2", "avatar") == "meo.png"

    print("\n=== Monotonic Reads: đọc số dư điểm thưởng ===")
    app.write("shop", "S1", "diem", 100)
    assert app.read("nam", "S1", "diem") == 100
    assert app.read("nam", "S3", "diem") == 100

    print("\n=== Đối chứng: đọc thẳng bản sao, không qua proxy ===")
    app.write("shop", "S1", "diem", 250)
    print("[NO PROXY] S3 trả", url(REPLICAS["S3"]).read("diem"), "(cũ)")

    print("\n=== Bản sao nguồn mất liên lạc: proxy phải chờ ===")
    app.write("lan", "S1", "bio", "sinh vien PTIT")
    url(REPLICAS["S1"]).set_up(False)
    healer = mp.Process(target=heal, daemon=True); healer.start()
    assert app.read("lan", "S2", "bio") == "sinh vien PTIT"
    print("[CLIENT] Không lần đọc nào vi phạm bảo đảm phiên: PASS")
    for p in procs: p.kill()

def heal():
    time.sleep(0.7); print("[SYSTEM] S1 hồi phục", flush=True); url(REPLICAS["S1"]).set_up(True)

if __name__ == "__main__":
    main()
