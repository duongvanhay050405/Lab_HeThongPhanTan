# Bài 7: Client-Centric Session Proxy Simulator

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 - Hệ thống Phân tán
- **Sinh viên:** Dương Văn Hay - MSSV N23DCCN087
- **Email trường:** n23dccn087@student.ptithcm.edu.vn

## Mô tả bài tập (như đề đã giao)
Chương 7 - Group 1 - Attendance Labs

- **Ngôn ngữ / công nghệ:** Python, Java, or Go
- **Yêu cầu:** Client proxy between client apps and 3 replicated stores (S1, S2, S3) tracking session vectors (V_read, V_write).
- **Sản phẩm nộp:** Proxy & replica simulator code, stale-replica recovery trace, design report.

**Tiêu chí chấm:**

- Session Vector Tracking & Validation Logic (40%): Correct tracking and comparison of client V_read and V_write vectors.
- Monotonic Reads & Read-Your-Writes Enforcement (30%): Proxy enforces both session guarantees across replica switches.
- Stale Replica Write-Set Fetching & Recovery (20%): Proxy stalls and fetches missing write sets when routed to stale replica.
- Code Documentation & Design Report (10%): Clean code comments and clear explanation of session guarantee behavior.

## Cài đặt và chạy
Cần Python 3.10 trở lên. Mở terminal tại thư mục `lab07_session_proxy`:

```
python main.py
```
Chỉ dùng thư viện chuẩn của Python, không cần cài thêm.


## Ảnh chụp màn hình
![Kết quả chạy bài 7](../images/bai07.png)

## Thiết kế
Proxy và 3 bản sao là 4 tiến trình XML-RPC. Proxy giữ V_read, V_write (dạng từ điển) cho từng phiên; bản sao không tự đồng bộ.

## Hoạt động và kết quả
Trước khi đọc/ghi ở S, yêu cầu vector của S bao trùm max(V_read, V_write). Thiếu thì lấy write set từ bản sao khác; chưa đủ thì stall. Write được áp liền mạch theo từng nguồn.

## Lưu ý, giới hạn
Phiên nằm trong bộ nhớ proxy; sau 8 lần không đủ dữ liệu thì báo lỗi.
