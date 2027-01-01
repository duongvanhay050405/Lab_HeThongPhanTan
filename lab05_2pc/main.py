"""2PC cho chuyển tiền giữa 3 chi nhánh ngân hàng. asyncio: 1 coordinator + 3 participant
là socket server. WAL dạng dòng chữ, fsync. Vote ABORT theo ràng buộc số dư."""
import os as _os, sys as _sys
_os.environ["PYTHONUTF8"] = "1"          # tiến trình con trên Windows cũng in được tiếng Việt
_sys.stdout.reconfigure(encoding="utf-8")
import asyncio, os, shutil, sys
from pathlib import Path

WAL = Path(__file__).parent / "wal"
START = {"HaNoi": 1000, "DaNang": 500, "HCM": 800}

class Log:
    def __init__(self, name): self.path = WAL / f"{name}.wal"
    def write(self, *fields):
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(" ".join(map(str, fields)) + "\n"); f.flush(); os.fsync(f.fileno())
    def lines(self):
        return [l.split() for l in self.path.read_text(encoding="utf-8").splitlines()] if self.path.exists() else []

async def serve(handler, port=0):
    async def on_conn(r, w):
        reply = await handler(*(await r.readline()).decode().split())
        if reply is not None:
            w.write((reply + "\n").encode()); await w.drain()
        w.close()
    return await asyncio.start_server(on_conn, "127.0.0.1", port)

async def send(port, *words):
    try:
        r, w = await asyncio.wait_for(asyncio.open_connection("127.0.0.1", port), 1)
        w.write((" ".join(map(str, words)) + "\n").encode()); await w.drain()
        line = await asyncio.wait_for(r.readline(), 1)
        w.close()
        return line.decode().strip() or None
    except (OSError, asyncio.TimeoutError):
        return None

class Branch:
    def __init__(self, name, coord_port):
        self.name, self.coord, self.log = name, coord_port, Log(name)
        self.drop_decision = False

    async def start(self, port=0):
        self.balance, self.ready = START[self.name], {}        # RAM mất khi sập
        for rec in self.log.lines():                           # phát lại WAL
            kind, tx = rec[0], rec[1]
            if kind == "VOTE_COMMIT": self.ready[tx] = int(rec[2])
            elif kind == "GLOBAL_COMMIT": self.balance += self.ready.pop(tx)
            else: self.ready.pop(tx, None)
        self.server = await serve(self.handle, port)
        self.port = self.server.sockets[0].getsockname()[1]
        for tx in list(self.ready):
            print(f"[{self.name}] RECOVERY: {tx} còn READY -> hỏi coordinator")
            decision = await send(self.coord, "QUERY", tx)
            if decision and decision != "UNKNOWN": await self.handle(decision, tx)
        return self

    async def handle(self, kind, tx, *args):
        if kind == "VOTE_REQUEST":
            delta = int(args[0])
            reason = ("tài khoản đang khoá bởi " + next(iter(self.ready))) if self.ready else \
                     ("không đủ số dư" if self.balance + delta < 0 else None)
            if reason:
                self.log.write("VOTE_ABORT", tx)
                print(f"[{self.name}] {reason} -> Log VOTE_ABORT -> Reply VOTE_ABORT")
                return "VOTE_ABORT"
            self.log.write("VOTE_COMMIT", tx, delta); self.ready[tx] = delta
            print(f"[{self.name}] Log VOTE_COMMIT ({delta:+}) -> Reply VOTE_COMMIT")
            return "VOTE_COMMIT"
        if self.drop_decision:                    # tiêm lỗi: sập trước khi xử lý quyết định
            print(f"[{self.name}] *** CRASH: mất RAM, đóng cổng ***")
            self.server.close(); self.balance, self.ready = None, {}
            return None
        if tx in self.ready:
            self.log.write(kind, tx)
            delta = self.ready.pop(tx)
            if kind == "GLOBAL_COMMIT": self.balance += delta
            print(f"[{self.name}] Recv {kind} -> {'Apply' if kind == 'GLOBAL_COMMIT' else 'Rollback'} -> ACK")
        return "ACK"

class Coordinator:
    def __init__(self): self.log = Log("coordinator")
    async def start(self):
        self.server = await serve(self.handle)
        self.port = self.server.sockets[0].getsockname()[1]
    def decision(self, tx):
        return next((r[0] for r in self.log.lines() if r[1] == tx and r[0].startswith("GLOBAL")), None)
    async def handle(self, _, tx): return self.decision(tx) or "UNKNOWN"

    async def phase1(self, tx, changes, branches):
        self.log.write("START_2PC", tx)
        print(f"\n[COORD] {tx} Log START_2PC -> Multicast VOTE_REQUEST {changes}")
        return await asyncio.gather(*(send(branches[n].port, "VOTE_REQUEST", tx, d) for n, d in changes.items()))

    async def transfer(self, tx, changes, branches):
        votes = await self.phase1(tx, changes, branches)
        decision = "GLOBAL_COMMIT" if all(v == "VOTE_COMMIT" for v in votes) else "GLOBAL_ABORT"
        self.log.write(decision, tx)
        print(f"[COORD] votes={votes} -> Log {decision} -> Multicast")
        acks = await asyncio.gather(*(send(branches[n].port, decision, tx) for n in changes))
        print(f"[SYSTEM] {tx}: {decision}" + ("" if all(acks) else " (còn chi nhánh chưa ACK)"))
        return decision

    async def recover(self, branches):
        for rec in self.log.lines():
            if rec[0] == "START_2PC" and not self.decision(rec[1]):
                self.log.write("GLOBAL_ABORT", rec[1])
                print(f"[COORD] RECOVERY: {rec[1]} chưa quyết định -> presumed abort")
                await asyncio.gather(*(send(b.port, "GLOBAL_ABORT", rec[1]) for b in branches.values()))

async def main():
    shutil.rmtree(WAL, ignore_errors=True); WAL.mkdir()
    co = Coordinator(); await co.start()
    br = {n: await Branch(n, co.port).start() for n in START}
    bal = lambda: {n: b.balance for n, b in br.items()}
    total = sum(START.values())

    assert await co.transfer("T1", {"HaNoi": -300, "DaNang": 100, "HCM": 200}, br) == "GLOBAL_COMMIT"
    assert await co.transfer("T2", {"DaNang": -900, "HCM": 900}, br) == "GLOBAL_ABORT"
    print("[SYSTEM] DaNang (vừa vote ABORT) khởi động lại, dựng trạng thái từ WAL")
    br["DaNang"].server.close()
    br["DaNang"] = await Branch("DaNang", co.port).start()
    assert br["DaNang"].balance == 600 and not br["DaNang"].ready
    print("[DaNang] Số dư khôi phục:", br["DaNang"].balance)

    br["HCM"].drop_decision = True
    await co.transfer("T3", {"HaNoi": -100, "HCM": 100}, br)
    print("[SYSTEM] Khởi động lại HCM từ WAL")
    br["HCM"] = await Branch("HCM", co.port).start()

    await co.phase1("T4", {"HaNoi": -50, "DaNang": 50}, br)
    print("[COORD] *** CRASH sau phase 1 *** -> chi nhánh bị BLOCKED")
    assert await co.transfer("T5", {"HaNoi": -10, "HCM": 10}, br) == "GLOBAL_ABORT"
    co.log = Log("coordinator")
    await co.recover(br)

    print("\n[SYSTEM] Số dư cuối:", bal())
    assert bal() == {"HaNoi": 600, "DaNang": 600, "HCM": 1100} and sum(bal().values()) == total
    assert not any(b.ready for b in br.values())
    print("[SYSTEM] Tổng tiền bảo toàn, không còn khoá: PASS")
    co.server.close()
    for b in br.values(): b.server.close()

if __name__ == "__main__":
    asyncio.run(main())
