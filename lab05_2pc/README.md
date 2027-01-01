# Bài 5: Two-Phase Commit (2PC) Simulator

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 - Hệ thống Phân tán
- **Sinh viên:** Dương Văn Hay - MSSV N23DCCN087
- **Email trường:** n23dccn087@student.ptithcm.edu.vn

## Mô tả bài tập (như đề đã giao)
Chương 5 - Group 2 - Midterm Exam Labs

- **Ngôn ngữ / công nghệ:** Python, Java, or Go (Sockets + WAL)
- **Yêu cầu:** 1 Coordinator + 3 Participant socket servers with synchronous Write-Ahead Logging (WAL) and abort/reboot recovery.
- **Sản phẩm nộp:** Coordinator & participant code, WAL log files, failure injection trace, design report.

**Tiêu chí chấm:**

- 2PC Protocol & State Machines (40%): Correct VOTE_REQUEST, GLOBAL_COMMIT, and GLOBAL_ABORT state transitions.
- Stable Storage Write-Ahead Logging (30%): Synchronous append of state transitions to local WAL files before sending.
- Failure Injection & Log Recovery Test (20%): Simulates participant VOTE_ABORT and crash/reboot WAL recovery.
- Design Report & Documentation (10%): Well-structured documentation explaining blocking limits and recovery.

## Cài đặt và chạy
Cần Python 3.10 trở lên. Mở terminal tại thư mục `lab05_2pc`:

```
python main.py
```
Chỉ dùng thư viện chuẩn của Python, không cần cài thêm.


## Ảnh chụp màn hình
![Kết quả chạy bài 5](../images/bai05.png)

## Thiết kế
asyncio; 1 coordinator và 3 participant là socket server; WAL dạng dòng chữ, fsync trước khi trả lời. Participant vote ABORT khi thiếu số dư hoặc đang bị khoá.

    INIT -> VOTE_COMMIT (READY) -> GLOBAL_COMMIT | GLOBAL_ABORT
    INIT -> VOTE_ABORT

## Hoạt động và kết quả
T1 commit; T2 abort do số dư, DaNang reboot; T3 HCM sập khi READY rồi khôi phục; T4 coordinator sập (chi nhánh bị chặn, T5 bị abort vì khoá); recovery abort T4. Tổng tiền không đổi.

## Trình tự và WAL
| Bước | Coordinator ghi | Participant ghi |
|---|---|---|
| Pha 1 | START_2PC rồi gửi VOTE_REQUEST | VOTE_COMMIT hoặc VOTE_ABORT rồi trả lời |
| Pha 2 | GLOBAL_COMMIT hoặc GLOBAL_ABORT rồi gửi | ghi quyết định, áp dụng, trả ACK |

File WAL sinh ra trong thư mục `wal/`. Một giao dịch dùng tối đa 4 thông điệp cho mỗi participant.

## Khôi phục sau sự cố
- Participant khởi động lại: đọc lại WAL; giao dịch còn READY thì gửi QUERY hỏi coordinator.
- Coordinator khởi động lại: giao dịch có START_2PC mà chưa có quyết định thì abort (presumed abort).

## Giới hạn blocking
Participant đã vote commit không được tự quyết định. Khi coordinator sập sau pha 1, chi nhánh giữ khoá và các giao dịch sau bị abort (T4, T5). 3PC hoặc coordinator sao lưu bằng đồng thuận giảm được việc này, đổi lại tốn thêm thông điệp.

## Lưu ý, giới hạn
Sập được mô phỏng bằng đóng cổng và xoá trạng thái RAM, các node cùng một tiến trình Python. 2PC là giao thức blocking.
