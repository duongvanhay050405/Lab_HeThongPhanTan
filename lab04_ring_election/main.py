"""Bầu cử theo VÒNG (Ring Election): 5 tiến trình OS, TCP; giết coordinator P5."""
import os as _os, sys as _sys
_os.environ["PYTHONUTF8"] = "1"          # tiến trình con trên Windows cũng in được tiếng Việt
_sys.stdout.reconfigure(encoding="utf-8")
import multiprocessing as mp, socket, socketserver, struct, threading, time

IDS = [1, 2, 3, 4, 5]
BASE = 9450

def post(to, msg):
    """Gửi có xác nhận. Trả False nếu đích không nhận."""
    try:
        with socket.create_connection(("127.0.0.1", BASE + to), timeout=0.4) as s:
            s.settimeout(0.4)
            data = ",".join(map(str, msg)).encode()
            s.sendall(struct.pack("!H", len(data)) + data)
            return s.recv(1) == b"+"
    except OSError:
        return False

def node(me, log, recovered):
    state = {"leader": max(IDS), "participant": False}
    lock = threading.Lock()
    def say(t): log.put((me, t))

    def forward(msg):
        """Chuyển cho hàng xóm kế tiếp còn sống, bỏ qua node chết."""
        start = IDS.index(me)
        for k in range(1, len(IDS)):
            nxt = IDS[(start + k) % len(IDS)]
            say(f"Send {msg[0]} {list(msg[1:])} -> P{nxt}")
            if post(nxt, msg):
                say(f"Recv OK <- P{nxt}")
                return
            say(f"P{nxt} không trả lời, bỏ qua sang node kế")

    def elect():
        with lock:
            if state["participant"]: return
            state["participant"] = True
        say("Khởi xướng bầu cử")
        forward(("ELECTION", me))

    def on_message(msg):
        kind, ids = msg[0], msg[1:]
        if kind == "ELECTION":
            if me in ids:                        # thông điệp đi hết một vòng
                winner = max(ids)
                say(f"ELECTION đã đi hết vòng {ids} -> leader = P{winner}")
                state.update(leader=winner, participant=False)
                forward(("COORDINATOR", winner, me))
            else:
                state["participant"] = True
                forward(("ELECTION", *ids, me))
        else:
            winner, origin = ids
            if me != origin:
                state.update(leader=winner, participant=False)
                say(f"COORDINATOR: leader mới là P{winner}")
                forward(("COORDINATOR", winner, origin))

    class H(socketserver.BaseRequestHandler):
        def handle(self):
            head = self.request.recv(2)
            if len(head) < 2: return
            parts = self.request.recv(struct.unpack("!H", head)[0]).decode().split(",")
            msg = (parts[0], *map(int, parts[1:]))
            self.request.sendall(b"+")
            if msg[0] != "PING":
                threading.Thread(target=on_message, args=(msg,), daemon=True).start()

    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", BASE + me), H)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    say("sẵn sàng")
    if recovered:
        time.sleep(0.2); elect()
    while True:
        time.sleep(0.3 if me == 2 else 1.5)          # P2 kiểm tra dày nhất
        L = state["leader"]
        if L != me and not state["participant"] and not post(L, ("PING",)):
            say(f"Timeout: coordinator P{L} không phản hồi!")
            elect()

def watch(log, seconds):
    out, end = [], time.time() + seconds
    while time.time() < end:
        while not log.empty():
            p, t = log.get(); out.append((p, t)); print(f"[P{p}] {t}", flush=True)
        time.sleep(0.02)
    return out

def spawn(i, log, recovered=False):
    p = mp.Process(target=node, args=(i, log, recovered), daemon=True); p.start(); return p

def main():
    log = mp.Queue()
    procs = {i: spawn(i, log) for i in IDS}
    watch(log, 2)
    print("\n[SYSTEM] Kill coordinator P5")
    procs[5].kill(); procs[5].join()
    out = watch(log, 6)
    told = {p for p, t in out if "leader mới là P4" in t or "leader = P4" in t}
    assert told == {1, 2, 3, 4}, told
    print("[SYSTEM] P1..P4 đều công nhận P4: PASS")
    print("\n[SYSTEM] P5 hồi phục")
    procs[5] = spawn(5, log, True)
    out = watch(log, 4)
    told = {p for p, t in out if "leader mới là P5" in t or "leader = P5" in t}
    assert told == set(IDS), told
    print("[SYSTEM] Cả 5 node công nhận P5: PASS")
    for p in procs.values(): p.kill()

if __name__ == "__main__":
    main()
