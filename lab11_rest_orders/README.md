# Bài 11: RESTful Order Management & OpenAPI Simulator

- **Trường:** Khoa Công nghệ Thông tin 2, Học viện Công nghệ Bưu chính Viễn thông - Phân viện Thành phố Hồ Chí Minh
- **Môn học phần:** INT1405 - Hệ thống Phân tán
- **Sinh viên:** Dương Văn Hay - MSSV N23DCCN087
- **Email trường:** n23dccn087@student.ptithcm.edu.vn

## Mô tả bài tập (như đề đã giao)
Chương 11 - Group 2 - Midterm Exam Labs

- **Ngôn ngữ / công nghệ:** Python (Flask/FastAPI), Java (Spring Boot), or Go (Gin)
- **Yêu cầu:** Richardson Level 2+ REST service (/api/v1/orders) with HTTP status codes, HATEOAS _links, JWT auth, and OpenAPI 3.0 YAML.
- **Sản phẩm nộp:** REST service code, OpenAPI 3.0 YAML spec, HTTP execution trace log.

**Tiêu chí chấm:**

- RESTful Resource Design & HTTP Verb Semantics (35%): Maps GET, POST, PUT, DELETE on /api/v1/orders with proper 2xx/4xx status codes.
- HATEOAS Hypermedia Links & State Transitions (25%): Embeds _links in responses for valid order transitions (Pay, Cancel, Ship).
- JWT Authentication Filter & Error Handling (25%): Validates Bearer JWT tokens and enforces 401/409 conflict handling.
- OpenAPI 3.0 Contract Specification & Documentation (15%): Exports valid OpenAPI 3.0 YAML contract and clear API documentation.

## Cài đặt và chạy
Cần Python 3.10 trở lên. Mở terminal tại thư mục `lab11_rest_orders`:

```
pip install -r requirements.txt
python main.py
```

## Ảnh chụp màn hình
![Kết quả chạy bài 11](../images/bai11.png)

## Thiết kế
FastAPI + uvicorn; OpenAPI sinh từ mã và xuất ra openapi.yaml (3.0.3); JWT HS256; _links theo trạng thái.

    NEW -> PAID -> SHIPPED;  NEW/PAID -> CANCELLED

## Hoạt động và kết quả
200/201/204, 400 (thay cho 422 mặc định), 401, 404, 409.

## Lưu ý, giới hạn
python app.py rồi mở http://127.0.0.1:8011/docs để thử bằng giao diện. Tài khoản student / demo-only. Dữ liệu nằm trong RAM.
