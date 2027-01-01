"""Mini-DHT Chord bằng asyncio: tra cứu LẶP (người hỏi tự đi từng hop), nhắn tin theo tên."""
import os as _os, sys as _sys
_os.environ["PYTHONUTF8"] = "1"          # tiến trình con trên Windows cũng in được tiếng Việt
_sys.stdout.reconfigure(encoding="utf-8")
import asyncio, hashlib, json, math, random
import rpc_stub

M = 16
def key_of(s): return int(hashlib.sha256(s.encode()).hexdigest(), 16) % (1 << M)
def dist(a, b): return (b - a) % (1 << M)          # khoảng cách theo chiều kim đồng hồ

async def ask(to, **msg):
    r, w = await asyncio.wait_for(asyncio.open_connection("127.0.0.1", to), 1)
    try:
        w.write((json.dumps(msg) + "\n").encode()); await w.drain()
        line = await asyncio.wait_for(r.readline(), 1)
        if not line: raise ConnectionError
        return json.loads(line)
    finally:
        w.close()

class Peer:
    def __init__(self, name):
        self.name, self.id = name, key_of(name)
        self.fingers, self.succs, self.book, self.inbox = [], [], {}, []

    async def start(self):
        self.server = await asyncio.start_server(self.handle, "127.0.0.1", 0)
        self.port = self.server.sockets[0].getsockname()[1]
        return self

    def stop(self): self.server.close()
    def me(self): return [self.id, self.port]

    async def handle(self, r, w):
        m = json.loads(await r.readline())
        if m["op"] == "step":            # một bước định tuyến: trả lời, KHÔNG chuyển tiếp
            k = m["key"]
            if 0 < dist(self.id, k) <= dist(self.id, self.succs[0][0]):
                res = {"done": True, "owners": self.succs}
            else:
                ahead = [f for f in self.fingers + self.succs if 0 < dist(self.id, f[0]) < dist(self.id, k)]
                ahead.sort(key=lambda f: -dist(self.id, f[0]))
                res = {"done": False, "next": ahead}
        elif m["op"] == "put": self.book[m["name"]] = m["port"]; res = {}
        elif m["op"] == "get": res = {"port": self.book.get(m["name"])}
        else: self.inbox.append((m["sender"], m["text"])); res = {"ack": True}
        w.write((json.dumps(res) + "\n").encode()); await w.drain(); w.close()

async def lookup(entry_port, key):
    """Trả về (danh sách node giữ khoá, số hop)."""
    todo, hops, seen = [entry_port], 0, set()
    while todo:
        port = todo.pop(0)
        if port in seen: continue
        seen.add(port)
        try: res = await ask(port, op="step", key=key)
        except (OSError, asyncio.TimeoutError): continue       # node chết: thử ứng viên khác
        if res["done"]: return res["owners"], hops
        hops += 1
        todo = [p for _, p in res["next"]] + todo
    raise LookupError(key)

def build(peers):
    """Dựng successor list và finger table từ danh sách thành viên (bootstrap tĩnh)."""
    ring = sorted(peers, key=lambda p: p.id)
    for i, p in enumerate(ring):
        p.succs = [ring[(i + j) % len(ring)].me() for j in range(1, min(4, len(ring)))]
        p.fingers = []
        for b in range(M):
            start = (p.id + (1 << b)) % (1 << M)
            f = min(ring, key=lambda q: dist(start, q.id)).me()
            if f not in p.fingers: p.fingers.append(f)

async def publish(peers, who):
    owners, _ = await lookup(peers[0].port, key_of("ten:" + who.name))
    for _, port in owners:
        try: await ask(port, op="put", name=who.name, port=who.port)
        except (OSError, asyncio.TimeoutError): pass

async def message(entry, name, text):
    owners, hops = await lookup(entry.port, key_of("ten:" + name))
    for _, port in owners:
        try:
            addr = (await ask(port, op="get", name=name))["port"]
            if addr:
                await ask(addr, op="msg", sender=entry.name, text=text)
                return addr, hops
        except (OSError, asyncio.TimeoutError): continue
    raise LookupError(name)

async def main():
    rpc_stub.demo()
    names = ["an", "binh", "chi", "dung", "giang", "ha", "khoa", "linh", "minh", "nam"]
    peers = [await Peer(n).start() for n in names]
    build(peers)
    for p in peers: await publish(peers, p)
    ring = sorted(peers, key=lambda p: p.id)
    print("Vòng:", " -> ".join(f"{p.name}({p.id})" for p in ring))
    an = peers[0]
    print(f"Finger của {an.name}:", [next(p.name for p in peers if p.id == i) for i, _ in an.fingers])

    target = peers[7]
    port, hops = await message(an, "linh", "chao linh")
    print(f"\n[an] nhắn 'linh': {hops} hop, tới cổng {port}")
    assert target.inbox[-1] == ("an", "chao linh")

    target.stop(); peers.remove(target); old = target.port
    moved = await Peer("linh").start(); peers.append(moved); build(peers)
    await publish(peers, moved)
    port, _ = await message(an, "linh", "doi may roi ha")
    print(f"linh đổi địa chỉ {old} -> {port}, ID vẫn {moved.id}: tin đã đến")
    assert moved.inbox[-1][1] == "doi may roi ha"

    owners, _ = await lookup(an.port, key_of("ten:linh"))
    victim = next((p for p in peers if p.id == owners[0][0] and p not in (an, moved)), peers[3])
    victim.stop(); peers.remove(victim)
    print(f"\n[LỖI] {victim.name} chết, CHƯA sửa bảng định tuyến")
    await message(an, "linh", "van toi chu")
    assert moved.inbox[-1][1] == "van toi chu"
    print("Tin vẫn đến nhờ successor list và bản sao danh bạ")
    for p in peers: p.stop()

    print("\nKiểm chứng O(log N):")
    random.seed(5)
    for n in (8, 32, 128):
        ps = [await Peer(f"p{n}_{i}").start() for i in range(n)]
        build(ps)
        total = 0
        for _ in range(100):
            k = random.randrange(1 << M)
            owners, h = await lookup(random.choice(ps).port, k); total += h
            assert owners[0][0] == min(ps, key=lambda q: dist(k, q.id)).id
        print(f"  N={n:<4} hop trung bình {total/100:.2f}   log2(N)={math.log2(n):.0f}")
        for p in ps: p.stop()

if __name__ == "__main__":
    asyncio.run(main())
