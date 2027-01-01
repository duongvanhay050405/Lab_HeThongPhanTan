"""Kênh tin nội bộ: cây LKH đánh địa chỉ bằng chuỗi bit, mỗi client là MỘT TIẾN TRÌNH
(multiprocessing.connection qua TCP), chính sách ABAC đọc từ policy.json."""
import os as _os, sys as _sys
_os.environ["PYTHONUTF8"] = "1"          # tiến trình con trên Windows cũng in được tiếng Việt
_sys.stdout.reconfigure(encoding="utf-8")
import json, multiprocessing as mp, os, sys
from multiprocessing.connection import Client as Dial, Listener
from pathlib import Path
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

DEPTH = 3
POLICY = json.loads((Path(__file__).parent / "policy.json").read_text())
AUTH = b"lab10-demo"

def seal(k, data, label):
    n = os.urandom(12); return n + AESGCM(k).encrypt(n, data, label.encode())
def unseal(k, blob, label):
    try: return AESGCM(k).decrypt(blob[:12], blob[12:], label.encode())
    except InvalidTag: return None

def leaf(i): return format(i, f"0{DEPTH}b")          # "000".."111"; gốc là ""
def ancestors(node): return [node[:k] for k in range(len(node) - 1, -1, -1)]

def client(uid, port, own_key):
    """Tiến trình thành viên: chỉ biết khoá riêng và những gì giải mã được."""
    conn = Dial(("127.0.0.1", port), authkey=AUTH)
    conn.send(("HELLO", uid))
    keys, tape = {"own": own_key}, []
    def read(blob):
        return next((m.decode() for k in keys.values() if (m := unseal(k, blob, "data")) is not None), None)
    while True:
        kind, body = conn.recv()
        if kind == "REKEY":
            for node, under, blob in body:            # đã sắp từ dưới lên
                if under in keys and (k := unseal(keys[under], blob, node + "<" + under)):
                    keys[node] = k
            conn.send("ok")
        elif kind == "DATA":
            tape.append(body); conn.send(read(body))
        elif kind == "REPLAY_OLD":
            conn.send(read(tape[body]))
        else:
            return

class KeyServer:
    def __init__(self, n=8):
        self.listener = Listener(("127.0.0.1", 0), backlog=32, authkey=AUTH)
        port = self.listener.address[1]
        self.own = [AESGCM.generate_key(256) for _ in range(n)]
        self.procs = [mp.Process(target=client, args=(i, port, self.own[i]), daemon=True) for i in range(n)]
        self.conn, self.keys, self.members = {}, {}, set()
        for p in self.procs: p.start()
        for _ in range(n):
            c = self.listener.accept(); self.conn[c.recv()[1]] = c

    def used(self, node): return any(leaf(i).startswith(node) for i in self.members)

    def ask(self, kind, body, who=None):
        out = {}
        for i in sorted(self.conn) if who is None else [who]:
            self.conn[i].send((kind, body)); out[i] = self.conn[i].recv()
        return out

    def block(self, node, under, key):
        return (node, under, seal(key, self.keys[node], node + "<" + under))

    def join(self, uid):
        me = leaf(uid)
        old = {p: self.keys[p] for p in ancestors(me) if self.used(p)}
        self.members.add(uid)
        for node in [me, *ancestors(me)]: self.keys[node] = AESGCM.generate_key(256)
        multicast = [self.block(p, p, old[p]) for p in ancestors(me) if p in old]
        self.ask("REKEY", multicast)
        unicast, under, key = [], "own", self.own[uid]
        for node in [me, *ancestors(me)]:            # khoá sau bọc bằng khoá trước
            unicast.append(self.block(node, under, key)); under, key = node, self.keys[node]
        self.ask("REKEY", unicast, uid)
        return len(multicast), len(unicast)

    def leave(self, uid):
        me = leaf(uid)
        self.members.discard(uid); del self.keys[me]
        blocks = []
        for node in ancestors(me):
            if self.used(node):
                self.keys[node] = AESGCM.generate_key(256)
                blocks += [self.block(node, node + b, self.keys[node + b]) for b in "01" if self.used(node + b)]
            else:
                self.keys.pop(node, None)
        self.ask("REKEY", blocks)
        return len(blocks)

    def publish(self, subject, text, clock, action="multicast"):
        ok = (subject["role"] == POLICY["role"] and action == POLICY["action"] and POLICY["from"] <= clock <= POLICY["to"])
        print(f"[ABAC] subject={subject} action={action} time={clock} -> {'PERMIT' if ok else 'DENY'}")
        if not ok: return None
        got = self.ask("DATA", seal(self.keys[""], text.encode(), "data"))
        readers = [i for i, m in got.items() if m == text]
        print(f"[SERVER] Multicast AES-256-GCM, client giải mã được: {readers}")
        return readers

    def close(self):
        for c in self.conn.values(): c.send(("STOP", None))
        for p in self.procs: p.join(5)
        self.listener.close()

def main():
    ks = KeyServer()
    for i in range(7): ks.join(i)
    print(f"[SERVER] Cây LKH cao {DEPTH}, 7 thành viên (client 0..6), client 7 chưa vào")
    pub = {"name": "admin", "role": "Publisher"}
    assert ks.publish(pub, "ban tin 1", "09:00") == list(range(7))

    m, u = ks.join(7)
    print(f"\n[JOIN] client 7: {m} khối multicast + {u} khối unicast")
    assert ks.publish(pub, "ban tin 2", "10:30") == list(range(8))
    assert ks.ask("REPLAY_OLD", 0, 7)[7] is None
    print("[CHECK] Backward secrecy: client 7 không đọc được bản tin 1 đã ghi lại")

    n = ks.leave(6)
    print(f"\n[LEAVE] client 6: {n} khối rekey (2*h-1 = {2*DEPTH-1})")
    assert n == 2 * DEPTH - 1
    assert ks.publish(pub, "ban tin 3", "14:00") == [0, 1, 2, 3, 4, 5, 7]
    print("[CHECK] Forward secrecy: client 6 nhận được gói nhưng không giải mã được\n")

    assert ks.publish({"name": "sv", "role": "Subscriber"}, "x", "10:00") is None
    assert ks.publish(pub, "x", "07:59") is None
    assert ks.publish(pub, "x", "18:01") is None
    assert ks.publish(pub, "x", "10:00", action="delete") is None
    print("[CHECK] ABAC chặn sai vai trò, sai hành động và ngoài giờ: PASS")
    ks.close()

if __name__ == "__main__":
    main()
