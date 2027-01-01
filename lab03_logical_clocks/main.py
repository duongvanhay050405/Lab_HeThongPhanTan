"""3 máy ATM (thread) đồng bộ giao dịch qua queue. Ghi sự kiện, sau đó phân tích quan hệ
happens-before và vẽ sơ đồ không gian-thời gian."""
import os as _os, sys as _sys
_os.environ["PYTHONUTF8"] = "1"          # tiến trình con trên Windows cũng in được tiếng Việt
_sys.stdout.reconfigure(encoding="utf-8")
import queue, random, sys, threading
from dataclasses import dataclass

N = 3

@dataclass(frozen=True)
class VC:
    v: tuple = (0,) * N
    def tick(self, i): return VC(tuple(x + (j == i) for j, x in enumerate(self.v)))
    def merge(self, o): return VC(tuple(map(max, self.v, o.v)))
    def __le__(self, o): return all(a <= b for a, b in zip(self.v, o.v))
    def concurrent(self, o): return not self <= o and not o <= self
    def __str__(self): return str(list(self.v))

@dataclass
class Event:
    proc: int; kind: str; lamport: int; vc: VC; msg: int = 0

def atm(i, inbox, out, script):
    """inbox: hàng đợi vào của 3 máy; out: hàng đợi log."""
    L, V, mid = 0, VC(), 0
    def record(kind, m=0): out.put(Event(i, kind, L, V, m))
    for action in iter(script.get, None):
        op, peer = action
        if op == "recv":
            try: m, lm, vm = inbox[i].get(timeout=0.2)
            except queue.Empty: continue
            if vm.concurrent(V): record("CONFLICT:" + str(vm), m)
            L, V = max(L, lm) + 1, V.merge(vm).tick(i); record("RECV", m)
        else:
            L, V = L + 1, V.tick(i)
            if op == "send":
                mid += 1; m = i * 100 + mid
                inbox[peer].put((m, L, V)); record("SEND", m)
            else:
                record("LOCAL")

def run(seed, steps):
    rng = random.Random(seed)
    inbox = [queue.Queue() for _ in range(N)]
    scripts = [queue.Queue() for _ in range(N)]
    out = queue.Queue()
    pending = [0] * N
    for _ in range(steps):                       # sinh kịch bản ngẫu nhiên
        i = rng.randrange(N)
        op = rng.choice(["local", "send", "recv"] if pending[i] else ["local", "send"])
        peer = rng.choice([p for p in range(N) if p != i])
        if op == "send": pending[peer] += 1
        if op == "recv": pending[i] -= 1
        scripts[i].put((op, peer))
    for i in range(N):
        for _ in range(pending[i]): scripts[i].put(("recv", None))
        scripts[i].put(None)
    ts = [threading.Thread(target=atm, args=(i, inbox, out, scripts[i])) for i in range(N)]
    for t in ts: t.start()
    for t in ts: t.join()
    events = []
    while not out.empty(): events.append(out.get())
    return events

def report(events):
    names = {"LOCAL": "rút tiền tại máy", "SEND": "gửi đồng bộ", "RECV": "nhận đồng bộ"}
    real = [e for e in events if not e.kind.startswith("CONFLICT")]
    # (L, proc) là một thứ tự toàn phần tương thích nhân quả
    for e in sorted(events, key=lambda e: (e.lamport, e.proc)):
        if e.kind.startswith("CONFLICT"):
            print(f"[P{e.proc}] CONFLICT DETECTED! {e.kind.split(':')[1]} || {e.vc}  (thư #{e.msg})")
    print("\n  L   " + "".join(f"{'P'+str(i):<14}" for i in range(N)) + "Vector")
    for e in sorted(real, key=lambda e: (e.lamport, e.proc)):
        cell = {"LOCAL": "*", "SEND": f"o--> #{e.msg}", "RECV": f"-->o #{e.msg}"}[e.kind]
        cols = "".join(f"{cell if i == e.proc else '|':<14}" for i in range(N))
        print(f"{e.lamport:>3}   {cols}{e.vc}  {names[e.kind]}")
    sends = {e.msg: e for e in real if e.kind == "SEND"}
    for e in real:
        if e.kind == "RECV":
            s = sends[e.msg]; assert s.lamport < e.lamport and s.vc <= e.vc and s.vc != e.vc
    conc = sum(a.vc.concurrent(b.vc) for k, a in enumerate(real) for b in real[k+1:])
    # Lamport không phát hiện được đồng thời: tìm một phản ví dụ
    ex = next(((a, b) for a in real for b in real if a.lamport < b.lamport and a.vc.concurrent(b.vc)), None)
    print(f"\nSự kiện: {len(real)}, số cặp đồng thời: {conc}. Mọi cặp send/recv đúng thứ tự: PASS")
    if ex:
        a, b = ex
        print(f"Phản ví dụ: L={a.lamport} < L={b.lamport} nhưng {a.vc} || {b.vc} "
              "=> L(a)<L(b) KHÔNG suy ra a -> b")

if __name__ == "__main__":
    report(run(int(sys.argv[1]) if len(sys.argv) > 1 else 11, 16))
