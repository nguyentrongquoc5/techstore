# Báo cáo rà soát và sửa lỗi TechStore — 02/12/2026

## Đã xác minh và sửa

1. **Lỗi chặn chạy: thiếu `backend/prisma/data/techstore.db` trong ZIP đầu vào.** Đã tái tạo SQLite từ chính 8.420 hình trong gói, giữ nguyên schema, ID sản phẩm demo, tên ảnh và liên kết. Dùng `python scripts/recover_demo_database.py` để khôi phục trong tương lai nếu file DB bị mất (không ghi đè DB đang có).
2. **Lỗi API khi dùng Docker trên máy khác.** Đã đổi build argument `VITE_API_URL` từ `http://127.0.0.1:4000/api` thành `/api` để frontend đi qua Nginx reverse proxy cùng domain/port 8080.
3. **Lỗi API 404 khi chạy Vite development với `.env.example` (`/api`).** Đã thêm proxy `/api` và `/images` qua backend 4000.
4. **Trang sản phẩm giấu lỗi tải dữ liệu như trang trống.** Hiện thông báo lỗi rõ ràng và nút “Thử lại”; chống dữ liệu cũ ghi đè sau khi đổi bộ lọc nhanh.
5. **Không đóng gói `.env` có JWT secret trong bản phát hành.** Script khởi động Windows tự tạo `.env` từ `.env.example` và JWT ngẫu nhiên.

## Xác minh thực tế

- Chạy `python scripts/verify_demo_dataset.py --samples 80`: PASSED — SQLite integrity_check, foreign keys, đầy đủ 11 bảng, 8.463 tham chiếu ảnh, 8.420 gallery JPG, 80 ảnh mẫu giải mã đúng, kiểm tra log DevOps mô phỏng.
- Database: 12.002 User, 9 Category, 4.253 Product, 468 ProductVariant, 40.000 Order, 40.000 OrderStatusLog, 3 Coupon, 40.000 Review, 12.000 Wishlist, 4.500 Address, 1.800 Contact.
- Nhật ký `data/devops/nginx-access-simulated.jsonl` là **dữ liệu mô phỏng** 9.252.000 request, **không phải kết quả load test thật**.

## Những kiểm thử chưa thực hiện được ở môi trường sửa chữa

- `npm ci`, build frontend/backend và Vitest không thực hiện được do không tải được dependency từ npm registry. Docker Engine cũng không có trong môi trường hiện tại. Vì vậy không thể bảo đảm tuyệt đối “không bao giờ lỗi” hoặc tuyên bố đã kiểm thử trình duyệt / Docker end-to-end. Hãy chạy Docker Desktop và xác minh `/api/ready` trên máy Windows đích.
- Thanh toán VNPay/MoMo, gửi SMTP và deploy public cần merchant credentials, SMTP, mạng và thử nghiệm thực tế. Demo không được phát hành công khai với tài khoản/mật khẩu mẫu.

## Cách khởi chạy

1. Giải nén toàn bộ gói; không chạy trong ZIP.
2. Mở Docker Desktop trên Windows và chờ Engine Running.
3. Nhấp đúp `BAT_DAU_TECHSTORE.cmd` trong thư mục gốc.
4. Vào http://localhost:8080 và kiểm tra http://localhost:4000/api/ready (phải trả `{"ok":true,"database":"ready"}`).
5. Admin local demo `admin@gmail.com` / `admin123`; user `user@gmail.com` / `123456`. Đổi trước khi công khai.
6. Nếu gặp lỗi: `docker compose ps` và `docker compose logs --tail=150 api web`.

**Lưu ý:** dữ liệu là **synthetic demo**, không phải dữ liệu mua hàng thực tế; ảnh gallery 480×480 JPEG, không phải ảnh sản phẩm full-resolution. Bộ sản phẩm được phân trang (12 sản phẩm/trang) nên không tải 4.253 sản phẩm trong một lần để tránh treo trình duyệt.
