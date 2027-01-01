# Bài 1: Client-Server Form-Validation Split Layout

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 - Hệ thống Phân tán
- **Sinh viên:** Dương Văn Hay - MSSV N23DCCN087
- **Email trường:** n23dccn087@student.ptithcm.edu.vn

## Mô tả bài tập (như đề đã giao)
Chương 1 - Group 1 - Attendance Labs

- **Ngôn ngữ / công nghệ:** Architecture / Web (JS + HTTP)
- **Yêu cầu:** Design a client-server split architecture offloading input validation to the client to hide WAN latency.
- **Sản phẩm nộp:** Architecture diagram, latency-hiding rationale, client/server interface split.

**Tiêu chí chấm:**

- Architecture & Latency-Hiding Rationale (40%): Clear justification of client-side validation to minimize synchronous RTTs.
- Client-Server Split & Interface Design (35%): Well-defined boundary between client validation and server authoritative checks.
- Edge-Case & Security Considerations (25%): Addresses server-side re-validation to prevent client tampering.

## Cài đặt và chạy
Cần Python 3.10 trở lên. Mở terminal tại thư mục `lab01_latency_hiding`:

```
python main.py
```
Chỉ dùng thư viện chuẩn của Python, không cần cài thêm.


## Ảnh chụp màn hình
![Kết quả chạy bài 1](../images/bai01.png)

## Thiết kế
Server asyncio tự viết HTTP. Luật kiểm tra là dữ liệu (rules.json): client tải về một lần rồi tự kiểm tra; server vẫn kiểm tra lại.

## Hoạt động và kết quả
Sai định dạng được báo trong dưới 1 ms thay vì khoảng 300 ms. Request hợp lệ không nhanh hơn. Tổng thời gian tính cả 1 lần tải luật.

## Giả định sai được giảm nhẹ (Peter Deutsch)
- Latency is zero: giảm trực tiếp.
- Bandwidth is infinite, Transport cost is zero: bớt request vô ích.
- Network is secure: KHÔNG giảm; kiểm tra ở client bỏ qua được nên server kiểm tra lại.

## Lưu ý, giới hạn
Muốn thử trên trình duyệt: python server.py, mở http://127.0.0.1:8001/ và bỏ/chọn ô "Kiểm tra tại client". Cú pháp regex phải chạy được ở cả Python và JavaScript.

## Sơ đồ kiến trúc
```mermaid
sequenceDiagram
    participant C as Client (trình duyệt)
    participant S as Server
    C->>S: GET /rules (một lần)
    S-->>C: Luật kiểm tra (JSON)
    Note over C: Kiểm tra tại chỗ, sai thì báo ngay, không tốn RTT
    C->>S: POST /enroll (chỉ khi hợp lệ)
    Note over S: Kiểm tra lại bằng cùng bộ luật
    S-->>C: 200 thành công hoặc 400 kèm lỗi
```

## Phân chia giao diện client / server
| Thành phần | Trách nhiệm | Giao diện |
|---|---|---|
| Client | Tải luật, kiểm tra định dạng, báo lỗi ngay | gọi `GET /rules`, `POST /enroll` |
| Server | Nguồn quyết định cuối cùng, kiểm tra lại mọi request | trả `{"errors": [...]}` với mã 200 hoặc 400 |

Kiểm tra ở client chỉ để giảm độ trễ. Người dùng có thể sửa JavaScript hoặc gửi request trực tiếp, nên server không tin dữ liệu từ client.
