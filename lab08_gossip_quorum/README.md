# Bài 8: Distributed Gossip & Quorum KV Store Simulator

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 - Hệ thống Phân tán
- **Sinh viên:** Dương Văn Hay - MSSV N23DCCN087
- **Email trường:** n23dccn087@student.ptithcm.edu.vn

## Mô tả bài tập (như đề đã giao)
Chương 8 - Group 2 - Midterm Exam Labs

- **Ngôn ngữ / công nghệ:** Python, Java, or Go (TCP/UDP Sockets)
- **Yêu cầu:** 5 replica servers (S1..S5) combining Gifford Quorums (NR, NW), 2s Push-Pull Anti-Entropy gossip, and Tombstones.
- **Sản phẩm nộp:** Replica & proxy code, anti-entropy convergence & tombstone trace logs, design report.

**Tiêu chí chấm:**

- Gifford Quorum Voting Implementation (35%): Configurable NR/NW thresholds and highest-version read resolution.
- Anti-Entropy Sync Logic (30%): Periodic 2-second Push-Pull gossip synchronization between random peers.
- Tombstone Handling (25%): Death Certificates (is_tombstone) for reliable distributed key deletions.
- Documentation (10%): Clear code comments and architectural summary of convergence behavior.

## Cài đặt và chạy
Cần Python 3.10 trở lên. Mở terminal tại thư mục `lab08_gossip_quorum`:

```
python main.py
```
Chỉ dùng thư viện chuẩn của Python, không cần cài thêm.


## Ảnh chụp màn hình
![Kết quả chạy bài 8](../images/bai08.png)

## Thiết kế
5 bản sao là 5 tiến trình; bản sao và client dùng asyncio UDP. Quorum Gifford (mặc định NR=3, NW=3), gossip push-pull mỗi 2 giây, xoá bằng tombstone.

## Hoạt động và kết quả
NR+NW>N và NW>N/2. Mất 2 bản sao vẫn đọc/ghi được; mất 3 thì từ chối.

## Thành phần
- `Replica`: 5 tiến trình S1..S5, lưu `[version, writer, value, deleted_at]`.
- `QuorumProxy`: gom NR hoặc NW bản sao, đọc lấy phiên bản cao nhất.

## Hội tụ
Mỗi khoảng 2 giây, một bản sao chọn ngẫu nhiên một peer, đẩy dữ liệu của mình và nhận lại phần mới hơn (push-pull). Bản sao ngoài nhóm ghi nhận dữ liệu qua gossip; số vòng kỳ vọng tăng theo O(log N).

## Tombstone
Xoá khoá là ghi một phiên bản mới có `deleted_at` khác 0 (death certificate, tương đương cờ `is_tombstone`). Nhờ vậy bản sao cũ không làm khoá đã xoá sống lại.

## Lưu ý, giới hạn
Một bên ghi; chưa dọn tombstone quá hạn; UDP không gửi lại khi mất gói.
