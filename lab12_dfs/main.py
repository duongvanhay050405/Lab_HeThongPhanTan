"""Kho học liệu: XML-RPC. 1 server (VFS + NameNode), 3 DataNode là TIẾN TRÌNH riêng có heartbeat,
3 client là 3 tiến trình, đồng bộ bằng Event."""
import os as _os, sys as _sys
_os.environ["PYTHONUTF8"] = "1"          # tiến trình con trên Windows cũng in được tiếng Việt
_sys.stdout.reconfigure(encoding="utf-8")
import hashlib, multiprocessing as mp, shutil, sys, threading, time
from pathlib import Path
from socketserver import ThreadingMixIn
from xmlrpc.client import Binary, ServerProxy
from xmlrpc.server import SimpleXMLRPCServer

ROOT = Path(__file__).parent / "storage"
NAMENODE = 9960
DN_PORT = {f"DataNode_{i}": 9960 + i for i in (1, 2, 3)}
BLOCK, TTL, DEAD_AFTER = 48, 1.0, 1.5

class Server(ThreadingMixIn, SimpleXMLRPCServer): daemon_threads = True
def proxy(port): return ServerProxy(f"http://127.0.0.1:{port}", allow_none=True)
def say(t): print(t, flush=True)

def rpc_server(port, funcs):
    s = Server(("127.0.0.1", port), allow_none=True, logRequests=False)
    for f in funcs: s.register_function(f)
    return s

def datanode(name):
    d = ROOT / name; d.mkdir(parents=True)
    def put(bid, data): (d / bid).write_bytes(data.data); return True
    def get(bid): return Binary((d / bid).read_bytes())
    def copy_to(bid, port): return proxy(port).put(bid, get(bid))
    s = rpc_server(DN_PORT[name], [put, get, copy_to])
    def heartbeat():
        while True:
            try: proxy(NAMENODE).heartbeat(name)
            except OSError: pass
            time.sleep(0.3)
    threading.Thread(target=heartbeat, daemon=True).start()
    s.serve_forever()

def namenode():
    export = ROOT / "export"
    table, seen, dead, blocks, files = {}, {}, set(), {}, {}
    lock = threading.RLock()
    # ----- NFS / VFS -----
    def lookup(path):
        p = export / path
        fh = "0x" + hashlib.md5(f"{path}:{p.stat().st_ino}".encode()).hexdigest()[:6].upper()
        table[fh] = p; return fh
    def getattr_(fh):
        p = table[fh]
        if not p.exists(): raise FileNotFoundError("ESTALE")
        return str(p.stat().st_mtime_ns)          # XML-RPC không chở được số 64 bit
    def nfs_read(fh): return [table[fh].read_text(encoding="utf-8"), getattr_(fh)]
    def nfs_write(fh, data):
        time.sleep(0.02); table[fh].write_text(data, encoding="utf-8"); return getattr_(fh)
    def remove(path): (export / path).unlink(); return True
    # ----- HDFS -----
    def heartbeat(n):
        if n not in dead: seen[n] = time.monotonic()
        return True
    def live(): return [n for n in seen if n not in dead]
    def used(n): return sum(n in locs for locs in blocks.values())
    def allocate(name, index):
        with lock:
            if len(live()) < 2: raise RuntimeError("chưa đủ DataNode")
            bid = f"blk_{len(blocks) + 1}"
            blocks[bid] = sorted(live(), key=used)[:2]
            files.setdefault(name, []).append(bid)
            say(f"[HDFS_MASTER] {name}#{index} -> {bid} trên {blocks[bid]}")
            return [bid, [[n, DN_PORT[n]] for n in blocks[bid]]]
    def locate(name): return [[b, [DN_PORT[n] for n in blocks[b]]] for b in files[name]]
    def report(): return blocks
    def monitor():
        while True:
            time.sleep(0.2)
            for n in live():
                if time.monotonic() - seen[n] > DEAD_AFTER:
                    with lock:
                        dead.add(n); say(f"[HDFS_MASTER] {n} mất heartbeat -> DEAD")
                        for bid, locs in blocks.items():
                            if n not in locs: continue
                            locs.remove(n)
                            src = locs[0]
                            dst = min((m for m in live() if m not in locs), key=used)
                            proxy(DN_PORT[src]).copy_to(bid, DN_PORT[dst]); locs.append(dst)
                            say(f"[HDFS_MASTER] Re-replicate {bid}: {src} -> {dst} (đủ 2 bản)")
    s = rpc_server(NAMENODE, [lookup, nfs_read, nfs_write, remove, heartbeat, live, allocate, locate, report])
    s.register_function(getattr_, "getattr")
    threading.Thread(target=monitor, daemon=True).start()
    s.serve_forever()

class NFSFile:
    """with NFSFile(...) as f: mở = hỏi thuộc tính, đóng = đẩy dữ liệu (close-to-open)."""
    cache = {}                                     # theo từng tiến trình client
    def __init__(self, who, path):
        self.who, self.nn, self.path = who, proxy(NAMENODE), path
    def __enter__(self):
        self.fh = self.nn.lookup(self.path); self.dirty = False
        say(f"[{self.who}] LOOKUP '{self.path}' -> FileHandle {self.fh}")
        entry = self.cache.get(self.fh)
        if entry and entry["mtime"] == self.nn.getattr(self.fh):
            say(f"[{self.who}] OPEN: mtime khớp, dùng cache"); entry["at"] = time.monotonic()
        else:
            self._fetch(); say(f"[{self.who}] OPEN: tải nội dung, mtime={self.cache[self.fh]['mtime']}")
        return self
    def _fetch(self):
        data, mtime = self.nn.nfs_read(self.fh)
        self.cache[self.fh] = {"data": data, "mtime": mtime, "at": time.monotonic()}
    def read(self):
        e = self.cache[self.fh]
        if not self.dirty and time.monotonic() - e["at"] > TTL:
            m = self.nn.getattr(self.fh)
            if m != e["mtime"]:
                say(f"[{self.who}] TTL hết, mtime {e['mtime']} != {m} -> huỷ cache"); self._fetch()
            else:
                e["at"] = time.monotonic()
        value = self.cache[self.fh]["data"]
        say(f"[{self.who}] READ -> {value!r}")
        return value
    def write(self, data):
        self.cache[self.fh]["data"] = data; self.dirty = True
        say(f"[{self.who}] WRITE vào cache: {data!r}")
    def __exit__(self, *exc):
        if self.dirty:
            self.cache[self.fh].update(mtime=self.nn.nfs_write(self.fh, self.cache[self.fh]["data"]), at=time.monotonic())
            say(f"[{self.who}] CLOSE: flush lên server")

def student(ev):
    with NFSFile("SV", "thongbao.txt") as f:
        assert f.read() == "Thi ngay 10"
        ev["opened"].set(); ev["written"].wait(20)
        assert f.read() == "Thi ngay 10"           # còn trong TTL
        say("[SV] Trong TTL nên vẫn thấy bản cũ")
        time.sleep(TTL + 0.1)
        assert f.read() == "Doi sang ngay 12"

def teacher(ev):
    ev["opened"].wait(20)
    with NFSFile("GV", "thongbao.txt") as f:
        f.write("Doi sang ngay 12")
    ev["written"].set()

def uploader(ev, done):
    nn = proxy(NAMENODE)
    data = ("Slide bai giang he thong phan tan. " * 6).encode()
    for i in range(0, len(data), BLOCK):
        bid, targets = nn.allocate("slide.pdf", i // BLOCK)
        for _, port in targets: proxy(port).put(bid, Binary(data[i:i + BLOCK]))
    def download():
        out = b""
        for bid, ports in nn.locate("slide.pdf"):       # đọc trực tiếp từ DataNode
            for port in ports:
                try: out += proxy(port).get(bid).data; break
                except OSError: continue
            else: raise IOError("mất block " + bid)
        return out
    assert download() == data
    ev["uploaded"].set(); ev["killed"].wait(20)
    assert download() == data
    say("[UPLOADER] Đọc được ngay khi một DataNode vừa chết (dùng bản sao còn lại)")
    for _ in range(100):
        locs = nn.report().values()
        if all(len(l) == 2 and "DataNode_2" not in l for l in locs): break
        time.sleep(0.1)
    else: raise AssertionError("chưa khôi phục đủ 2 bản")
    assert download() == data
    say("[UPLOADER] Đã khôi phục 2 bản, nội dung nguyên vẹn: PASS")
    done.set()

def wait_until(fn):
    for _ in range(200):
        try:
            if fn(): return
        except OSError: pass
        time.sleep(0.05)
    raise RuntimeError("server không khởi động được")

def main():
    shutil.rmtree(ROOT, ignore_errors=True)
    (ROOT / "export").mkdir(parents=True)
    (ROOT / "export" / "thongbao.txt").write_text("Thi ngay 10", encoding="utf-8")
    nn = mp.Process(target=namenode, daemon=True); nn.start()
    nodes = {n: mp.Process(target=datanode, args=(n,), daemon=True) for n in DN_PORT}
    for p in nodes.values(): p.start()
    wait_until(lambda: len(proxy(NAMENODE).live()) == 3)
    ev = {k: mp.Event() for k in ("opened", "written", "uploaded", "killed", "done")}
    say("=== A. NFS: close-to-open + TTL ===")
    cs = [mp.Process(target=f, args=(ev,)) for f in (student, teacher)]
    for c in cs: c.start()
    for c in cs: c.join(30); assert c.exitcode == 0, "client NFS lỗi"
    say("\n=== B. HDFS: nhân bản 2x, phát hiện lỗi bằng heartbeat ===")
    up = mp.Process(target=uploader, args=(ev, ev["done"])); up.start()
    assert ev["uploaded"].wait(30)
    say("[SYSTEM] Kill tiến trình DataNode_2")
    nodes["DataNode_2"].kill(); nodes["DataNode_2"].join(); ev["killed"].set()
    up.join(30); assert up.exitcode == 0, "uploader lỗi"
    say("\n=== C. File handle cũ ===")
    n = proxy(NAMENODE); fh = n.lookup("thongbao.txt"); n.remove("thongbao.txt")
    try: n.getattr(fh); raise AssertionError
    except Exception as e:
        assert "ESTALE" in str(e); say(f"[CLIENT] GETATTR {fh} -> ESTALE")
    for p in [nn, *nodes.values()]: p.kill()

if __name__ == "__main__":
    main()
