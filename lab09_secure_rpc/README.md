# Bài 9: Secure RPC & KDC Authentication Proxy Simulator

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 - Hệ thống Phân tán
- **Sinh viên:** Dương Văn Hay - MSSV N23DCCN087
- **Email trường:** n23dccn087@student.ptithcm.edu.vn

## Mô tả bài tập (như đề đã giao)
Chương 9 - Group 2 - Midterm Exam Labs

- **Ngôn ngữ / công nghệ:** Python, Java, or Go (Sockets + Crypto)
- **Yêu cầu:** 3 socket processes (KDC Daemon, Client, Secure Server) using Needham-Schroeder tickets, AES-CBC, HMAC-SHA256, and Nonces.
- **Sản phẩm nộp:** 3-process simulator code, encrypted/authenticated RPC trace log, security report.

**Tiêu chí chấm:**

- KDC Handshake & Ticket Generation (35%): Implements Needham-Schroeder ticket granting sequence and session key K_AB.
- AES Encryption & HMAC Channel Security (30%): Encrypts RPC payloads with AES-CBC and attaches HMAC-SHA256 integrity tags.
- Nonce Replay Mitigation (25%): Enforces nonce verification to detect and reject replayed RPC packets.
- Documentation & Code Structure (10%): Clean modular cryptographic code and security design report.

## Cài đặt và chạy
Cần Python 3.10 trở lên. Mở terminal tại thư mục `lab09_secure_rpc`:

```
pip install -r requirements.txt
python main.py
```

## Ảnh chụp màn hình
![Kết quả chạy bài 9](../images/bai09.png)

## Thiết kế
KDC và server là 2 tiến trình asyncio, client là tiến trình chính; khung nhị phân. AES-256-CBC + HMAC-SHA256; khoá từ mật khẩu bằng scrypt.

    A->KDC: A, B, R_A, MAC    KDC->A: {R_A, B, K, vé{K,A,exp}Kb}Ka
    A->B: vé    B->A: {R_B}K    A->B: {R_B-1}K    RPC: {method, nonce, time}K

## Hoạt động và kết quả
Nonce là bộ đếm tăng dần trong phiên: gói phát lại có nonce <= nonce cuối bị từ chối. Vé dùng một lần và có hạn (vá điểm yếu Denning-Sacco).

## Báo cáo bảo mật
| Tấn công | Biện pháp |
|---|---|
| Nghe lén | AES-256-CBC với IV ngẫu nhiên |
| Sửa gói tin | HMAC-SHA256, kiểm tra trước khi giải mã |
| Phát lại RPC | nonce tăng dần trong phiên |
| Phát lại vé | vé dùng một lần, hết hạn sau 30 giây |
| Đoán sai mật khẩu | KDC từ chối MAC không hợp lệ |

Khoá mã hoá và khoá MAC được dẫn xuất riêng từ cùng một khoá gốc.

## Lưu ý, giới hạn
Mật khẩu demo viết sẵn trong mã; trạng thái chống phát lại mất khi server khởi động lại.
