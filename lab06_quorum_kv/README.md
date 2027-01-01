# Bài 6: Quorum-Based Key-Value Store (Voting Rules)

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 - Hệ thống Phân tán
- **Sinh viên:** Dương Văn Hay - MSSV N23DCCN087
- **Email trường:** n23dccn087@student.ptithcm.edu.vn

## Mô tả bài tập (như đề đã giao)
Chương 6 - Group 1 - Attendance Labs

- **Ngôn ngữ / công nghệ:** Python, Java, or Go
- **Yêu cầu:** Implement and validate Gifford's quorum inequalities (NR + NW > N and NW > N/2) across simulated read/write configs.
- **Sản phẩm nộp:** Quorum validator script, read-heavy vs. balanced test cases, console trace.

**Tiêu chí chấm:**

- Gifford Quorum Inequality Validation (45%): Correct enforcement of NR + NW > N and NW > N/2 overlap rules.
- Read/Write Configuration Tests (35%): Demonstrates read-heavy, write-heavy, and crash-tolerance scenarios.
- Documentation & Trace Output (20%): Clear console output and concise explanation of quorum trade-offs.

## Cài đặt và chạy
Cần Python 3.10 trở lên. Mở terminal tại thư mục `lab06_quorum_kv`:

```
python main.py
```
Chỉ dùng thư viện chuẩn của Python, không cần cài thêm.


## Ảnh chụp màn hình
![Kết quả chạy bài 6](../images/bai06.png)

## Thiết kế
Một tiến trình, N bản sao trong bộ nhớ, mỗi khoá có số phiên bản. Ghi vào NW bản sao; đọc NR bản sao và lấy phiên bản lớn nhất.

## Đánh đổi
| Cấu hình (N=5) | Đọc | Ghi | Phù hợp |
|---|---|---|---|
| NR=1, NW=5 | rẻ, chịu 4 node chết | đắt, không chịu node chết | đọc nhiều |
| NR=2, NW=4 | chịu 3 node chết | chịu 1 node chết | cân bằng |
| NR=3, NW=3 | chịu 2 node chết | chịu 2 node chết | ghi nhiều |

NR + NW > N: mọi nhóm đọc giao mọi nhóm ghi. NW > N/2: hai nhóm ghi luôn giao nhau.

## Giới hạn
Mô phỏng tuần tự, chưa xử lý ghi đồng thời hay khoá hai pha.
