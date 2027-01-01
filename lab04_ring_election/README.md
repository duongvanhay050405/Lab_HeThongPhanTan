# Bài 4: Distributed Leader Election Simulator

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 - Hệ thống Phân tán
- **Sinh viên:** Dương Văn Hay - MSSV N23DCCN087
- **Email trường:** n23dccn087@student.ptithcm.edu.vn

## Mô tả bài tập (như đề đã giao)
Chương 4 - Group 2 - Midterm Exam Labs

- **Ngôn ngữ / công nghệ:** Python, Java, or Go (Multi-threaded Sockets)
- **Yêu cầu:** 5 socket processes (P1..P5) implementing Bully or Ring election with coordinator crash injection (P5 terminated).
- **Sản phẩm nộp:** Executable simulator code, console election trace log, 2-page architectural design report.

**Tiêu chí chấm:**

- Election Protocol Logic (40%): Correct Bully Algorithm or Ring Election message state machine.
- Automated Failure Detection (30%): Timeout detection upon coordinator P5 crash and automatic re-election of P4.
- Execution Trace Output (20%): Clear console trace showing ELECTION, OK, and COORDINATOR messages.
- Design Report (10%): 2-page architectural design report covering message complexity and edge cases.

## Cài đặt và chạy
Cần Python 3.10 trở lên. Mở terminal tại thư mục `lab04_ring_election`:

```
python main.py
```
Chỉ dùng thư viện chuẩn của Python, không cần cài thêm.


## Ảnh chụp màn hình
![Kết quả chạy bài 4](../images/bai04.png)

## Thiết kế
5 tiến trình hệ điều hành P1..P5 (cổng 9451..9455), xếp vòng logic P1 -> P2 -> P3 -> P4 -> P5 -> P1. Đề cho chọn Bully hoặc Ring; bài này chọn Ring.

## Giả thiết
ID duy nhất; mọi tiến trình biết thứ tự vòng; lỗi kiểu dừng (crash-stop); tiến trình còn sống xác nhận trong 0,4 giây.

## Thành phần mỗi tiến trình
- TCP server đa luồng, khung tin: 2 byte độ dài + nội dung; xác nhận bằng 1 byte.
- Vòng lặp giám sát PING coordinator (P2 mỗi 0,3 giây, node khác 1,5 giây).
- Trạng thái: leader hiện tại và cờ participant.

## Giao thức
1. Node phát hiện lỗi đặt participant, gửi ELECTION [id mình] cho node kế.
2. Mỗi node thêm ID của mình vào danh sách rồi chuyển tiếp.
3. Node kế không xác nhận thì bỏ qua, gửi cho node sau nó.
4. Thấy ID mình trong danh sách nghĩa là đã đi hết vòng: chọn ID lớn nhất, gửi COORDINATOR một vòng.
5. COORDINATOR quay về nơi phát thì dừng.

## Diễn biến khi giết P5
P2 phát hiện; danh sách [2] -> [2,3] -> [2,3,4]; P4 thấy P5 không trả lời nên gửi sang P1; về P2 có [2,3,4,1], chọn P4. P5 hồi phục thì khởi xướng bầu cử và trở lại làm coordinator.

## So với Bully
Một cuộc bầu cử cần khoảng 2N thông điệp (một vòng ELECTION, một vòng COORDINATOR); Bully xấu nhất O(N^2). Đổi lại Ring phải chờ đi hết vòng, thời gian tỉ lệ với N.

## Hoạt động và kết quả
Nhiều node có thể khởi xướng cùng lúc: kết quả vẫn giống nhau nhưng tốn thêm thông điệp.

## Các loại thông điệp
| Thông điệp | Nội dung | Ý nghĩa |
|---|---|---|
| ELECTION | danh sách ID đã đi qua | thu thập các tiến trình còn sống |
| OK | 1 byte xác nhận | node kế đã nhận; không có OK thì bỏ qua node đó |
| COORDINATOR | leader mới, nơi phát | thông báo kết quả |
| PING | không có | kiểm tra coordinator còn sống |

## Độ phức tạp thông điệp
Khi P5 chết còn 4 tiến trình. Với một nơi khởi xướng: ELECTION đi 4 chặng, COORDINATOR đi 4 chặng, mỗi chặng kèm một OK, cộng các lần gửi hụt tới P5. Tổng là O(N). Nếu k tiến trình cùng khởi xướng thì khoảng 2kN, xấu nhất O(N^2), vì bài này không triệt tiêu các cuộc bầu cử trùng.

## Trường hợp biên
| Tình huống | Xử lý |
|---|---|
| Node kế đã chết | không có OK sau 0,4 giây, gửi cho node sau nó |
| Nhiều node cùng phát hiện lỗi | cùng cho một kết quả vì đều chọn ID lớn nhất |
| P5 hồi phục | P5 khởi xướng bầu cử và trở lại làm coordinator |
| Node chết khi đang giữ thông điệp | chưa xử lý, cần timeout để bầu lại |
| Phân vùng mạng | chưa xử lý, có thể có hai coordinator |

## Lưu ý, giới hạn
Mất thông điệp do node chết đúng lúc đang giữ nó thì cuộc bầu cử treo (chưa có timeout bầu lại). Phân vùng mạng có thể tạo hai coordinator.
