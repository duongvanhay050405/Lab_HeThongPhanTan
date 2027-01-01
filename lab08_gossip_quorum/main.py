"""Kho hàng phân tán: 5 bản sao nói chuyện bằng UDP (asyncio datagram).
Quorum Gifford, gossip push-pull mỗi 2 giây, tombstone."""
import os as _os, sys as _sys
_os.environ["PYTHONUTF8"] = "1"          # tiến trình con trên Windows cũng in được tiếng Việt
_sys.stdout.reconfigure(encoding="utf-8")
import asyncio, itertools, json, multiprocessing as mp, random, sys, time

N, BASE, PERIOD = 5, 9850, 2.0

def newer(a, b): return b is None or a[:2] > b[:2]        # [version, writer, value, deleted_at]

class Replica(asyncio.DatagramProtocol):
    def __init__(self, i):
        self.i, self.store, self.gossip = i, {}, False
        self.rng = random.Random(i * 7)

    def connection_made(self, t): self.t = t
    def error_received(self, exc): pass            # Windows báo lỗi khi đích đã tắt

    def merge(self, entries):
        changed = [k for k, e in entries.items() if newer(e, self.store.get(k))]
        for k in changed: self.store[k] = entries[k]
        return changed

    def datagram_received(self, data, addr):
        m = json.loads(data)
        kind, reply = m["kind"], None
        if kind == "get": reply = {"entry": self.store.get(m["key"])}
        elif kind == "switch": self.gossip = m["on"]; reply = {"ok": 1}
        elif kind == "put": self.merge({m["key"]: m["entry"]}); reply = {"ok": 1}
        elif kind == "sync":                        # nhận PUSH, trả PULL
            mine = {k: e for k, e in self.store.items() if newer(e, m["store"].get(k))}
            self.report(self.merge(m["store"]), m["from"])
            self.t.sendto(json.dumps({"kind": "delta", "store": mine, "from": self.i}).encode(), addr)
        elif kind == "delta": self.report(self.merge(m["store"]), m["from"])
        if reply is not None:
            self.t.sendto(json.dumps({**reply, "rid": m["rid"]}).encode(), addr)

    def report(self, keys, peer):
        for k in keys:
            ver, _, val, dead = self.store[k]
            print(f"[GOSSIP] S{self.i} <-> S{peer}: S{self.i} nhận {k} v{ver} "
                  + ("TOMBSTONE" if dead else f"= {val}"))

    async def loop(self):
        while True:
            await asyncio.sleep(PERIOD * self.rng.uniform(0.8, 1.2))
            if self.gossip:
                peer = self.rng.choice([j for j in range(1, N + 1) if j != self.i])
                self.t.sendto(json.dumps({"kind": "sync", "store": self.store, "from": self.i}).encode(),
                              ("127.0.0.1", BASE + peer))

async def replica_main(i):
    loop = asyncio.get_running_loop()
    _, node = await loop.create_datagram_endpoint(lambda: Replica(i), ("127.0.0.1", BASE + i))
    await node.loop()

def run_replica(i):
    _sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    asyncio.SelectorEventLoop().run_until_complete(replica_main(i))

class QuorumProxy(asyncio.DatagramProtocol):
    """Proxy đứng giữa ứng dụng và 5 bản sao: gom quorum đọc/ghi."""
    ids = itertools.count(1)
    def __init__(self): self.waiting = {}
    def connection_made(self, t): self.t = t
    def error_received(self, exc): pass
    def datagram_received(self, data, addr):
        m = json.loads(data)
        f = self.waiting.pop(m["rid"], None)
        if f and not f.done(): f.set_result(m)

    async def ask(self, i, msg):
        rid = next(self.ids)
        f = self.waiting[rid] = asyncio.get_running_loop().create_future()
        self.t.sendto(json.dumps({**msg, "rid": rid}).encode(), ("127.0.0.1", BASE + i))
        try: return await asyncio.wait_for(f, 0.3)
        except asyncio.TimeoutError: return None

    async def quorum(self, key, need):
        """Hỏi song song cả N, lấy need câu trả lời (chọn ngẫu nhiên trong số còn sống)."""
        answers = await asyncio.gather(*(self.ask(i, {"kind": "get", "key": key}) for i in range(1, N + 1)))
        alive = [(i, a["entry"]) for i, a in enumerate(answers, 1) if a]
        if len(alive) < need: raise RuntimeError(f"không đủ quorum: cần {need}, còn {len(alive)}")
        return alive[:need]

def check_config(nr, nw):
    return nr + nw > N and nw * 2 > N

async def write(c, key, value, nw=3, delete=False):
    got = await c.quorum(key, nw)
    ver = 1 + max((e[0] for _, e in got if e), default=0)
    entry = [ver, 1, value, time.time() if delete else 0]
    for i, _ in got: await c.ask(i, {"kind": "put", "key": key, "entry": entry})
    print(f"[PROXY] {'DELETE' if delete else 'PUT'} {key} {'' if delete else value} (NW={nw}) -> ACK v{ver} từ "
          + ", ".join(f"S{i}" for i, _ in got))

async def read(c, key, nr=3):
    best = None
    for _, e in await c.quorum(key, nr):
        if e and newer(e, best): best = e
    return None if best is None or best[3] else best[2]

async def main():
    loop = asyncio.get_running_loop()
    procs = {i: mp.Process(target=run_replica, args=(i,), daemon=True) for i in range(1, N + 1)}
    for p in procs.values(): p.start()
    ct, c = await loop.create_datagram_endpoint(QuorumProxy, ("127.0.0.1", 0))
    for i in procs:                                   # chờ cả 5 tiến trình sẵn sàng
        for _ in range(100):
            if await c.ask(i, {"kind": "switch", "on": False}): break
            await asyncio.sleep(0.05)
        else: raise RuntimeError(f"S{i} không khởi động được")

    async def entries(key):
        out = {}
        for i in procs:
            if procs[i].is_alive():
                out[i] = (await c.ask(i, {"kind": "get", "key": key}))["entry"]
        return out
    async def show(key):
        e = await entries(key)
        return " ".join(f"S{i}:" + (f"v{x[0]}{'†' if x[3] else ''}" if x else "-") for i, x in e.items())
    async def gossip(on):
        for i in procs:
            if procs[i].is_alive(): await c.ask(i, {"kind": "switch", "on": on})
    async def converge(key):
        for _ in range(150):
            vals = list((await entries(key)).values())
            if vals[0] and all(v == vals[0] for v in vals): return
            await asyncio.sleep(0.2)
        raise AssertionError("không hội tụ")
    def kill(i): procs[i].kill(); procs[i].join()

    await write(c, "ao-thun", 40)
    print("Trước gossip:", await show("ao-thun"))
    assert await read(c, "ao-thun") == 40
    await gossip(True); await converge("ao-thun"); await gossip(False)
    print("Sau gossip:  ", await show("ao-thun"))

    await write(c, "ao-thun", None, delete=True)
    print("Trước gossip:", await show("ao-thun"))
    await gossip(True); await converge("ao-thun"); await gossip(False)
    print("Hội tụ tombstone:", await show("ao-thun"))
    assert await read(c, "ao-thun") is None

    kill(1); kill(2)
    await write(c, "quan-jean", 7)
    assert await read(c, "quan-jean") == 7
    print("Mất S1, S2: vẫn đọc/ghi được")
    kill(3)
    try: await write(c, "mu", 1); raise AssertionError("phải thất bại")
    except RuntimeError as e: print("Mất thêm S3:", e)

    for nr, nw in [(1, 5), (3, 3), (2, 4), (2, 2), (4, 2)]:
        print(f"NR={nr} NW={nw}: {'hợp lệ' if check_config(nr, nw) else 'SAI (cần NR+NW>5 và NW>2.5)'}")
    for p in procs.values(): p.kill()
    ct.close()

if __name__ == "__main__":
    # Windows: loop mặc định (Proactor) ngừng nhận UDP sau khi gửi tới bản sao đã tắt
    asyncio.SelectorEventLoop().run_until_complete(main())
