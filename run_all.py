"""Chạy cả 12 bài, ghi output.log và đối chiếu từng yêu cầu của đề với log.
Dùng:  python run_all.py            (tất cả)
       python run_all.py lab05      (một bài)"""
import os, subprocess, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
CHECKS = {
 "lab01_latency_hiding": [("Kiểm tra ở server, đo độ trễ", "Server-only"), ("Luật gửi về client, giảm request", "request đăng ký: 4 -> 1")],
 "lab02_chord_dht": [("RPC client-server stub", "RPC end-to-end: PASS"), ("Node liên lạc qua socket", "tin đã đến"), ("Finger table", "Finger của"), ("Đổi địa chỉ vẫn nhắn được", "đổi địa chỉ"), ("Chịu lỗi", "Tin vẫn đến nhờ successor list"), ("O(log N)", "N=128")],
 "lab03_logical_clocks": [("3 tiến trình qua queue, sự kiện ngẫu nhiên", "rút tiền tại máy"), ("Lamport + vector", "Vector"), ("Phát hiện đồng thời", "CONFLICT DETECTED"), ("Merge đúng thứ tự", "đúng thứ tự: PASS")],
 "lab04_ring_election": [("Giết coordinator P5", "Kill coordinator P5"), ("Thông điệp OK", "Recv OK"), ("Phát hiện bằng timeout", "Timeout: coordinator P5"), ("Ring Election chọn P4", "công nhận P4: PASS"), ("P5 hồi phục", "công nhận P5: PASS")],
 "lab05_2pc": [("1 coordinator + 3 participant", "[HCM] Log VOTE_COMMIT"), ("Vote ABORT", "Reply VOTE_ABORT"), ("Reboot khôi phục từ log", "Số dư khôi phục"), ("Sập khi đang READY", "RECOVERY: T3"), ("Coordinator sập", "presumed abort"), ("Tính nguyên tử", "không còn khoá: PASS")],
 "lab06_quorum_kv": [("NR+NW>N, NW>N/2", "KHÔNG HỢP LỆ"), ("Đọc nhiều / ghi nhiều", "Ghi nhiều"), ("Chịu lỗi", "ghi bị chặn: PASS"), ("Đối chứng", "đã tái hiện")],
 "lab07_session_proxy": [("Proxy giữa client và 3 bản sao", "[PROXY]"), ("Phát hiện bản sao cũ", "Validation Failed"), ("Lấy write set", "Fetch write set"), ("Stall khi thiếu dữ liệu", "STALL"), ("Đảm bảo phiên", "bảo đảm phiên: PASS")],
 "lab08_gossip_quorum": [("Ghi theo quorum", "ACK v1 từ S1, S2, S3"), ("Gossip push-pull", "[GOSSIP]"), ("Tombstone", "Hội tụ tombstone"), ("Chịu lỗi", "không đủ quorum"), ("Kiểm tra NR, NW", "SAI (cần")],
 "lab09_secure_rpc": [("KDC cấp vé", "Tạo vé"), ("AES-CBC + HMAC", "HMAC OK"), ("Chống phát lại", "REPLAY nonce"), ("Toàn vẹn", "HMAC không khớp"), ("Tổng hợp", "4/4 tấn công bị chặn: PASS")],
 "lab10_lkh_abac": [("Join rekey", "[JOIN] client 7: 3 khối"), ("Leave rekey O(log N)", "[LEAVE] client 6: 5 khối"), ("AES-256-GCM", "AES-256-GCM"), ("Backward secrecy", "Backward secrecy"), ("Forward secrecy", "Forward secrecy"), ("ABAC vai trò và giờ", "ABAC chặn sai vai trò, sai hành động và ngoài giờ: PASS")],
 "lab11_rest_orders": [("JWT", "-> 401"), ("201 Created", "-> 201"), ("400", "-> 400"), ("404", "-> 404"), ("409", "-> 409"), ("HATEOAS", "links=self"), ("OpenAPI 3.0", "hợp lệ: PASS")],
 "lab12_dfs": [("File handle", "FileHandle"), ("Close-to-open + TTL", "TTL hết"), ("Nhân bản 2x", "(đủ 2 bản)"), ("Phát hiện DataNode chết", "mất heartbeat"), ("Nội dung sau khôi phục", "nội dung nguyên vẹn: PASS")],
}

def main():
    here = Path(__file__).parent
    want = sys.argv[1] if len(sys.argv) > 1 else ""
    failed = []
    for lab, checks in CHECKS.items():
        if want not in lab: continue
        try:
            p = subprocess.run([sys.executable, "-u", "main.py"], cwd=here / lab, capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=150,
                               env={**os.environ, "PYTHONUTF8": "1"})
            out, code = p.stdout + p.stderr, p.returncode
        except subprocess.TimeoutExpired:
            out, code = "quá 150 giây", -1
        (here / lab / "output.log").write_text(out, encoding="utf-8")
        missing = [req for req, text in checks if text not in out]
        ok = code == 0 and not missing
        print(f"{'ĐẠT ' if ok else 'LỖI '} {lab:<24} {len(checks) - len(missing)}/{len(checks)} yêu cầu", flush=True)
        for req in missing: print("       thiếu:", req)
        if code != 0:
            print("       " + "\n       ".join(out.strip().splitlines()[-4:]))
        if not ok: failed.append(lab)
    print("\nTẤT CẢ ĐẠT" if not failed else f"\nCòn lỗi: {', '.join(failed)}")
    sys.exit(bool(failed))

if __name__ == "__main__":
    main()
