# Bài 2: Communication & Naming Lab (RPC / DNS)

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 - Hệ thống Phân tán
- **Sinh viên:** Dương Văn Hay - MSSV N23DCCN087
- **Email trường:** n23dccn087@student.ptithcm.edu.vn

## Mô tả bài tập (như đề đã giao)
Chương 2 - Group 1 - Attendance Labs

- **Ngôn ngữ / công nghệ:** Python / C / Linux CLI (dig, BIND)
- **Yêu cầu:** Configure a basic RPC client-server stub or test DNS hierarchical zone and record resolution.
- **Sản phẩm nộp:** RPC stub or DNS zone config, query trace output, short verification summary.

**Tiêu chí chấm:**

- RPC Stub / DNS Zone Configuration (40%): Correctly configured RPC marshaling stub or DNS resource records (A, NS, CNAME).
- Resolution & Query Trace Verification (40%): Demonstrated iterative/recursive resolution or end-to-end RPC call trace.
- Short Lab Summary (20%): Concise explanation of naming/communication behavior observed.

## Cài đặt và chạy
Cần Python 3.10 trở lên. Mở terminal tại thư mục `lab02_chord_dht`:

```
python main.py
```
Chỉ dùng thư viện chuẩn của Python, không cần cài thêm.


## Ảnh chụp màn hình
![Kết quả chạy bài 2](../images/bai02.png)

## Thiết kế
asyncio; tra cứu LẶP (người hỏi tự đi từng hop); ID = SHA-256(tên) mod 2^16; finger table, successor list, danh bạ sao trên nhiều node.

## Hoạt động và kết quả
Đổi địa chỉ chỉ cần đăng ký lại, ID không đổi. Node chết: thử ứng viên khác, đọc bản sao. Số hop tăng cỡ log N.

## RPC stub
`rpc_stub.py`: client stub tra tên dịch vụ, đóng gói lời gọi `add(2, 3)` (4 byte độ dài + JSON), server stub giải gói, gọi hàm và trả kết quả. Trace nằm ở đầu `output.log`.

## Lưu ý, giới hạn
Finger table được dựng từ danh sách thành viên đã biết (bootstrap tĩnh), không có giao thức join/stabilize chạy nền. Các node là các server trong một tiến trình.
