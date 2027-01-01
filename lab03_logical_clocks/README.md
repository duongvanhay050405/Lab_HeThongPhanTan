# Bài 3: Logical Clock Simulator

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 - Hệ thống Phân tán
- **Sinh viên:** Dương Văn Hay - MSSV N23DCCN087
- **Email trường:** n23dccn087@student.ptithcm.edu.vn

## Mô tả bài tập (như đề đã giao)
Chương 3 - Group 1 - Attendance Labs

- **Ngôn ngữ / công nghệ:** Python 3, Java, or Go (Threads + Queues)
- **Yêu cầu:** 3 concurrent thread processes (P0, P1, P2) communicating via thread-safe queues with Lamport & Vector clocks.
- **Sản phẩm nộp:** Executable source code, event execution log showing Lamport/Vector updates & conflicts.

**Tiêu chí chấm:**

- Lamport Clock Update Mechanics (25%): Correct max() and increment handling on local, send, and receive events.
- Vector Clock Merge Logic (35%): Correct component-wise max merge across size-3 integer arrays.
- Concurrency Conflict Detection (20%): Accurate evaluation of vector concurrency operator (||) and conflict logging.
- Code Quality & Logging Transparency (20%): Clean multi-threaded synchronization and detailed output traces.

## Cài đặt và chạy
Cần Python 3.10 trở lên. Mở terminal tại thư mục `lab03_logical_clocks`:

```
python main.py
```
Chỉ dùng thư viện chuẩn của Python, không cần cài thêm.


## Ảnh chụp màn hình
![Kết quả chạy bài 3](../images/bai03.png)

## Thiết kế
3 thread, mỗi máy có inbox queue và script queue; một output queue. Lớp VC bất biến. In sơ đồ không gian-thời gian.

    script queue -> [P0]  [P1]  [P2] <-> inbox queue
                       \    |    /
                        output queue -> báo cáo

## Hoạt động và kết quả
Lamport: L = max(L, Lm) + 1. Vector: max từng phần tử rồi tăng phần tử của mình. Log có phản ví dụ cho thấy L(a) < L(b) không suy ra a -> b.

## Lưu ý, giới hạn
python main.py <seed> để đổi kịch bản.
