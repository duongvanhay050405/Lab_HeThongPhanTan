# Bài 12: Distributed File System (NFS/HDFS) Simulator

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 - Hệ thống Phân tán
- **Sinh viên:** Dương Văn Hay - MSSV N23DCCN087
- **Email trường:** n23dccn087@student.ptithcm.edu.vn

## Mô tả bài tập (như đề đã giao)
Chương 12 - Group 1 - Attendance Labs

- **Ngôn ngữ / công nghệ:** Python, Java, or Go (Sockets)
- **Yêu cầu:** Socket-based VFS/Metadata Server and 3 Clients implementing NFS file handles, Close-to-Open TTL, and HDFS 2x chunks.
- **Sản phẩm nộp:** Server & client source code, RPC interaction console trace, design report.

**Tiêu chí chấm:**

- NFS File Handle & RPC VFS Lookup Implementation (30%): Opaque file handle generation and VFS path lookup table.
- Close-to-Open Caching & TTL Attribute Validation (30%): Client caching with mtime TTL expiration and cache invalidation.
- HDFS Chunk Slicing & Replication Recovery (25%): 2x chunk replication across simulated DataNodes and failure recovery.
- Code Quality, Documentation & Design Report (15%): Clean socket architecture, trace logs, and concise report.

## Cài đặt và chạy
Cần Python 3.10 trở lên. Mở terminal tại thư mục `lab12_dfs`:

```
python main.py
```
Chỉ dùng thư viện chuẩn của Python, không cần cài thêm.


## Ảnh chụp màn hình
![Kết quả chạy bài 12](../images/bai12.png)

## Thiết kế
XML-RPC. Một tiến trình server (VFS + NameNode), 3 tiến trình DataNode gửi heartbeat, 3 tiến trình client (sinh viên, giảng viên, người upload).

## Hoạt động và kết quả
Close-to-open + TTL 1 giây kiểm mtime. File chia block 48 byte, 2 bản; client đọc/ghi thẳng với DataNode. Mất heartbeat 1,5 giây thì sao chép lại.

## Lưu ý, giới hạn
Metadata chỉ ở RAM; chưa xử lý ghi block thất bại giữa chừng.
