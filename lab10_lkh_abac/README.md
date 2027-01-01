# Bài 10: Secure Group Multicast & ABAC Policy Simulator

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 - Hệ thống Phân tán
- **Sinh viên:** Dương Văn Hay - MSSV N23DCCN087
- **Email trường:** n23dccn087@student.ptithcm.edu.vn

## Mô tả bài tập (như đề đã giao)
Chương 10 - Group 2 - Midterm Exam Labs

- **Ngôn ngữ / công nghệ:** Python, Java, or Go (Sockets + AES-GCM)
- **Yêu cầu:** Key Controller managing LKH binary tree across 8 multicast clients (O(log N) Join/Leave), AES-256-GCM, and ABAC engine.
- **Sản phẩm nộp:** Key Server & client code, forward/backward secrecy verification trace, design report.

**Tiêu chí chấm:**

- LKH Binary Tree & Rekeying Logic (35%): Implements O(log N) Join (Forward Secrecy) and Leave (Backward Secrecy) rekeying.
- AES Multicast Encryption & Decryption (30%): Encrypts multicast payloads using AES-256-GCM with active root group key.
- ABAC Policy Engine Evaluation (25%): Enforces Subject, Action, and Time attributes before dispatching messages.
- Code Structure & Design Report (10%): Clean socket/tree implementation and verification checklist report.

## Cài đặt và chạy
Cần Python 3.10 trở lên. Mở terminal tại thư mục `lab10_lkh_abac`:

```
pip install -r requirements.txt
python main.py
```

## Ảnh chụp màn hình
![Kết quả chạy bài 10](../images/bai10.png)

## Thiết kế
Cây khoá đánh địa chỉ bằng chuỗi bit (gốc rỗng, lá 000..111). 8 client là 8 TIẾN TRÌNH nối qua TCP (multiprocessing.connection). Chính sách ABAC đọc từ policy.json.

## Hoạt động và kết quả
Join: 3 khối multicast + 4 unicast. Leave: 5 = 2h-1 khối.

## Khác slide mẫu
- Người rời không đọc được tin mới là forward secrecy (slide ghi "backward").
- Số khối khi rời là 5, slide ghi 6 = d*h.

## Danh sách kiểm chứng
| Yêu cầu | Dòng trong log |
|---|---|
| Join rekey, O(log N) | `[JOIN] client 7: 3 khối multicast + 4 khối unicast` |
| Leave rekey, O(log N) | `[LEAVE] client 6: 5 khối rekey` |
| Backward secrecy | client 7 không đọc được bản tin cũ |
| Forward secrecy | client 6 không giải mã được bản tin mới |
| ABAC: Subject | `sv` vai trò Subscriber bị DENY |
| ABAC: Action | hành động `delete` bị DENY |
| ABAC: Time | 07:59 và 18:01 bị DENY |

## Lưu ý, giới hạn
Khoá riêng phân phối trước; bản tin rekey chưa ký; thuộc tính chủ thể được tin là đúng.
