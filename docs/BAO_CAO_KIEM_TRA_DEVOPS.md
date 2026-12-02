# BÁO CÁO RÀ SOÁT TECHSTORE – ĐỒ ÁN KẾT THÚC MÔN DEVOPS

**Ngày kiểm tra:** 02/12/2026. **Phạm vi:** file ZIP `techstore-main.zip` do nhóm cung cấp và các thay đổi trong bản cập nhật. Tài liệu này phân biệt rõ **chức năng có mã nguồn**, **đã xác nhận dữ liệu bằng công cụ**, và **chưa được kiểm thử chạy thực tế**.

## 1. Kiến trúc đang có

| Tầng | Có trong mã nguồn | Vị trí |
|---|---|---|
| UI khách hàng | React 19, TypeScript, React Router, Vite, Tailwind CSS | `src/App.tsx`, `src/pages/` |
| UI quản trị | Quản lý bán hàng, dashboard Recharts, xuất báo cáo | `src/pages/admin/` |
| HTTP API | Express, Zod, JWT, bcrypt, rate limiting | `backend/src/routes`, `backend/src/app.ts` |
| CSDL | SQLite/Prisma, schema 12 model | `backend/prisma/schema.prisma` |
| Ảnh | 43 ảnh sản phẩm chuẩn + ảnh mở rộng demo | `backend/public/images/products` |
| Container | Dockerfiles frontend/backend, Docker Compose, Nginx | `Dockerfile`, `backend/Dockerfile`, `docker-compose.yml`, `nginx.conf` |
| CI/CD | GitHub Actions, GHCR, Trivy, Deploy Hook Render; Jenkinsfile | `.github/workflows/ci-cd.yml`, `Jenkinsfile` |

## 2. Chức năng đã có trong code (không đồng nghĩa đã kiểm thử E2E)

### Khách hàng
- Trang chủ, danh sách/chi tiết sản phẩm; tìm kiếm, lọc danh mục/thương hiệu/giá, sắp xếp và phân trang.
- Đăng ký, đăng nhập, đăng xuất; tài khoản cá nhân, đổi mật khẩu, quên/đặt lại mật khẩu (xem hạn chế SMTP bên dưới).
- Giỏ hàng, so sánh tối đa 4 sản phẩm, danh sách yêu thích, danh sách địa chỉ giao hàng.
- Checkout, mã giảm giá, tính phí ship phía server, kiểm tra/trừ tồn kho trong transaction.
- Đặt hàng COD/chuyển khoản, tích hợp VNPay/MoMo với callback/IPN có kiểm tra chữ ký (cần credentials thật để dùng).
- Lịch sử đơn, chi tiết/hủy đơn (tùy trạng thái), đánh giá sau khi mua, xem và chỉnh sửa đánh giá.
- Trang giới thiệu, liên hệ, chính sách, 404.

### Quản trị
- Dashboard: doanh thu, trạng thái đơn hàng, bán chạy, cơ cấu sản phẩm; xuất CSV doanh thu/đơn hàng.
- CRUD sản phẩm, upload ảnh, cấu hình SKU/biến thể/tồn kho; CRUD danh mục.
- Quản lý đơn hàng, tiến trình vận chuyển/thanh toán; quản lý người dùng và khóa tài khoản.
- Mã giảm giá, duyệt/xóa đánh giá, xem thông tin liên hệ.

### DevOps
- CI frontend lint/build, CI backend typecheck/Vitest, Trivy, build/push GHCR, gọi Render deploy hooks, liveness/readiness.
- Docker Compose phục vụ backend + frontend, volume cho SQLite và thư mục ảnh.
- Hỗ trợ backup SQLite nhất quán và script load smoke test bằng Python.

## 3. Bộ dữ liệu lớn mới

- 8.420 JPG minh họa có nội dung ảnh và nhãn SKU demo riêng, tạo bằng biến đổi 43 ảnh gốc. **Không phải ảnh chụp sản phẩm chính hãng mới.**
- 4.253 sản phẩm (43 gốc + 4.210 SKU demo), 9 danh mục; 468 biến thể.
- 12.002 user **giả lập**, 40.000 đơn, 40.000 đánh giá, 40.000 status log, 12.000 lượt yêu thích, 4.500 địa chỉ, 1.800 tin nhắn liên hệ.
- File SQLite ~52,7 MiB + 2,15 GiB ảnh = **2,20 GiB** dữ liệu trên đĩa (2.364.152.138 byte trước đóng gói ZIP).
- SQLite `integrity_check = ok`, `foreign_key_check` không có vi phạm; kiểm tra tất cả đường dẫn ảnh tham chiếu tới file hiện hữu; xác thực giải mã mẫu 100 ảnh.
- Dữ liệu được tách thành các ZIP nhỏ (~302–381 MiB) để tránh đưa hàng GB vào commit Git hoặc Docker build context.
- Tài khoản **chỉ cho demo**: `admin@gmail.com` / `admin123`, `user@gmail.com` / `123456`. Phải xóa/đổi trước khi triển khai công khai.

## 4. Những điểm đã điều chỉnh trong bản này

| Thay đổi | Ý nghĩa |
|---|---|
| `/api/ready` dùng truy vấn `SELECT 1` | Phân biệt process sống (`/api/health`) và DB sẵn sàng |
| Docker Compose yêu cầu `JWT_SECRET` | Không dùng secret mặc định đoán được từ repository |
| DB/ảnh dùng bind mount trong local Compose | Có thể import dữ liệu demo lớn và giữ dữ liệu sau khi khởi động lại container |
| Production mặc định không tự seed account demo | Tránh lộ mặc định `admin123` trên Render/production nếu chưa bật có chủ đích |
| Bảo vệ `status=all`/inactive của sản phẩm | Dữ liệu quản trị không còn lộ qua API công khai |
| Trivy scan exit-code 1 | Lỗi security HIGH/CRITICAL có bản vá làm CI thất bại |
| Deploy không bỏ qua thiếu API hook/readiness hỏng | Tránh pipeline màu xanh giả khi chưa triển khai được |
| Thêm chỉ mục vào Prisma schema | Hỗ trợ lọc sản phẩm, đơn hàng, đánh giá trên DB lớn |
| Dashboard chỉ lấy cột cần thiết + 8 đơn mới nhất | Giảm RAM/transfer trên 40.000 đơn hàng |
| `scripts/backup_sqlite.py` và `verify_demo_dataset.py` | Cho phép sao lưu nhất quán và đối chiếu dữ liệu demo |
| `scripts/load_smoke_test.py` | Cung cấp kịch bản kiểm thử áp lực nhẹ để demo |

## 5. Tồn tại cần xử lý trước khi gọi là production-ready

| Độ ưu tiên | Vấn đề | Ảnh hưởng / khuyến nghị |
|---|---|---|
| **P0** | Mật khẩu mặc định demo có công khai trong README/seed | Không dùng DB demo hay bật `ALLOW_DEMO_SEED` trên môi trường internet; tạo admin mạnh và khác biệt |
| **P0** | Đường dẫn reset password trong `auth.ts` hiện được in ra console; chưa gửi SMTP | Khách không nhận được email reset. Cần template mail, SMTP và hạn chế việc lộ token trong production logs |
| **P0** | Chưa kiểm thử tích hợp merchant VNPay/MoMo thật | IPN/mapping trạng thái cần thử với sandbox chính thức, HTTP timeout/retry và idempotency |
| **P1** | Không có quy trình migrate versioned Prisma migrations | `prisma db push` phù hợp demo nhưng không phù hợp thay đổi schema an toàn ở production; chuyển sang migration + backup + rollback |
| **P1** | SQLite đơn máy, files ảnh nằm local; không chia sẻ giữa replicas | Nếu cần scale 2+ API instances, chuyển PostgreSQL và object storage S3/MinIO |
| **P1** | Dashboard và CSV vẫn cần quét đơn hàng, bộ lọc tìm kiếm `%term%` | Với hàng triệu hàng, cần SQL aggregation, pagination/streaming CSV, full-text search/index phù hợp |
| **P1** | Thiếu kiểm thử E2E thật bằng Playwright/Cypress và tải thật bằng k6 | Bổ sung test user journey: đăng ký → giỏ → checkout → hủy/nhận hàng, và benchmark P95/RPS |
| **P1** | Chưa có monitoring tập trung và cảnh báo | Có healthcheck nhưng chưa Prometheus/Grafana, structured logs, alerting |
| **P1** | Chưa có job backup theo lịch, restore drill, RPO/RTO | Đã có script backup thủ công, cần cron/CI job và phục hồi thử nghiệm |
| **P1** | `trivy-action@master` chưa pin version/commit | Pin action SHA cụ thể, dùng Dependabot/CodeQL/SBOM và kiểm tra chính sách |
| **P1** | Render Deploy Hook trigger không bảo đảm service đang dùng SHA vừa build | Kiểm tra tag/digest image và release mới; nên dùng immutable digest, promotion/rollbacks |
| **P2** | Jenkinsfile dùng lệnh Windows `bat`, `docker compose down` gây downtime | Tài liệu agent Windows, có rollback/blue-green để hạn chế downtime |
| **P2** | Ảnh upload dựa vào MIME client, chưa xác thực nội dung file | Xác thực magic bytes/re-encode, chống upload nội dung giả mạo, quota, dọn file orphan |
| **P2** | Thông tin `Order.items` lưu JSON thay vì bảng `OrderItem` | Khó báo cáo, truy vấn bán chạy và đảm bảo tham chiếu khi lượng dữ liệu rất lớn |
| **P2** | Dữ liệu 2–4 GiB chưa hỗ trợ CDN, caching, phân quyền tải ảnh | Khi demo từ internet nên dùng object storage/CDN, giới hạn ảnh kích thước và cache |

## 6. Trạng thái kiểm thử

| Hạng mục | Kết quả |
|---|---|
| Giải nén ZIP nguồn, đối chiếu các page/API/schema/CI/CD | ✅ Đã rà soát tĩnh |
| SQLite `integrity_check` và `foreign_key_check` | ✅ Đạt |
| Đối chiếu số lượng bảng, mọi đường dẫn ảnh và giải mã mẫu JPG | ✅ Đạt |
| Đóng gói ZIP chia phần + SHA256 từng phần | ✅ Đạt (xem manifest đi kèm) |
| Frontend `npm ci`, build/lint | ⚠️ Chưa xác minh chạy: môi trường kiểm tra không phân giải được `registry.npmjs.org` |
| Backend `npm ci`, `tsc`, Vitest | ⚠️ Chưa xác minh chạy: thiếu dependencies, môi trường không truy cập npm |
| Docker Compose build và các container chạy thật | ⚠️ Chưa xác minh chạy: môi trường kiểm tra không có Docker |
| GitHub Actions → GHCR → Render | ⚠️ Không chạy live vì không có repository/credentials/deploy hook của nhóm |
| VNPay, MoMo, SMTP end-to-end | ⚠️ Chưa có merchant credentials và SMTP test server |

**Lưu ý chấm đồ án:** File ZIP 2,20 GiB không tự chứng minh throughput, HA hay độ hoàn thiện DevOps. Nên demo bằng ảnh chụp pipeline xanh, container logs, thống kê DB, kiểm thử hiệu năng thật và buổi restore DB. Bộ dữ liệu tổng hợp chỉ phục vụ phép thử, tuyệt đối không nhầm với số liệu kinh doanh thật.

## 7. Kịch bản demo trên máy nhóm

```bash
# 1. Sau khi giải nén code và toàn bộ các ZIP dataset vào cùng một thư mục:
python scripts/install_demo_data.py --archive-dir ./downloads
python scripts/verify_demo_dataset.py

# 2. Tạo .env ở thư mục gốc, cấu hình JWT_SECRET ngẫu nhiên và URL.
cp .env.example .env
# Mở .env để điền JWT_SECRET=chuỗi_dài_ngẫu_nhiên

docker compose up -d --build
curl -f http://localhost:4000/api/health
curl -f http://localhost:4000/api/ready

# 3. Backup SQLite (DB đang mở vẫn backup nhất quán).
python scripts/backup_sqlite.py --out ./backups/techstore-demo-backup.db

# 4. Kiểm tra hiệu năng ở localhost. Dùng ít worker để tránh rate limit.
python scripts/load_smoke_test.py --url http://localhost:4000 --requests 100 --workers 2
```

> Trên Windows dùng PowerShell thay vì `cp` nếu cần: `Copy-Item .env.example .env`. Để chạy ngoài Docker, file `backend/.env` phải chứa `DATABASE_URL=file:./data/techstore.db` và `JWT_SECRET` riêng.
