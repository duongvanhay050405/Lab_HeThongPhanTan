"""Đo: gửi thẳng lên server so với kiểm tra bằng luật đã tải về client. Không cần Node.js."""
import os as _os, sys as _sys
_os.environ["PYTHONUTF8"] = "1"          # tiến trình con trên Windows cũng in được tiếng Việt
_sys.stdout.reconfigure(encoding="utf-8")
import asyncio, json, time, urllib.request, urllib.error
import server

CASES = [("MSSV sai", {"mssv": "123", "monhoc": "INT1405", "tinchi": "3"}),
         ("mã môn sai", {"mssv": "B22DCCN001", "monhoc": "HTPT", "tinchi": "3"}),
         ("tín chỉ sai", {"mssv": "B22DCCN001", "monhoc": "INT1405", "tinchi": "30"}),
         ("hợp lệ", {"mssv": "B22DCCN001", "monhoc": "INT1405", "tinchi": "3"})]
URL = "http://127.0.0.1:8001"

def fetch(path, data=None):
    try:
        with urllib.request.urlopen(URL + path, None if data is None else json.dumps(data).encode()) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return json.load(e)

def timed(fn, *a):
    t = time.perf_counter(); r = fn(*a); return r, (time.perf_counter() - t) * 1000

async def main():
    srv = await asyncio.start_server(server.handle, "127.0.0.1", 8001)
    async with srv:
        rules, load = await asyncio.to_thread(timed, fetch, "/rules")
        print(f"RTT giả lập {server.RTT*1000:.0f} ms. Tải luật về client một lần: {load:.0f} ms\n")
        print(f"{'Trường hợp':<14}{'Server-only':>13}{'Client trước':>15}")
        a_sum, b_sum, sent = 0, load, 0
        for name, d in CASES:
            res, a = await asyncio.to_thread(timed, fetch, "/enroll", d)
            errs, b = timed(server.check, rules, d)
            assert bool(errs) == bool(res["errors"])
            if not errs:
                _, extra = await asyncio.to_thread(timed, fetch, "/enroll", d); b += extra; sent += 1
            a_sum += a; b_sum += b
            print(f"{name:<14}{a:>10.1f} ms{b:>12.3f} ms")
        print(f"\nTổng (tính cả lần tải luật): {a_sum:.0f} ms -> {b_sum:.0f} ms; request đăng ký: {len(CASES)} -> {sent}")
        assert b_sum < a_sum and sent == 1

if __name__ == "__main__":
    asyncio.run(main())
