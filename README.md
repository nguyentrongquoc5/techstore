> **Bản tải một file (single ZIP):** đã kèm 8.420 ảnh sản phẩm, SQLite và log kiểm thử DevOps tổng khoảng **2,20 GiB sau giải nén**. Ảnh JPEG được tối ưu còn 480×480 pixel để giảm kích thước tải xuống, giữ nguyên tên và liên kết database. Mở `HUONG_DAN_CHAY_WINDOWS.md`, sau đó nhấp đúp `BAT_DAU_TECHSTORE.cmd` trên Windows có Docker Desktop. Nhật ký trong `data/devops/` là dữ liệu mô phỏng, không phải log hay số liệu kiểm thử thật.

# TechStore – FULL DevOps Project (React + Express + Prisma/SQLite)

> **BẢN GỘP 1 DỰ ÁN:** Đã bao gồm database 52,7 MiB và toàn bộ **8.420 ảnh (~227,5 MiB đã tối ưu JPEG)** bên trong `backend/`, cùng **~1,93 GiB log DevOps mô phỏng** ở `data/devops/`. **Không cần tải 7 file ZIP dữ liệu riêng.**
> Hướng dẫn chi tiết: **[HUONG_DAN_CHAY_WINDOWS.md](HUONG_DAN_CHAY_WINDOWS.md)**.
> Trên Windows có Docker Desktop: nhấp đúp **`BAT_DAU_TECHSTORE.cmd`** để kiểm tra và chạy tự động.


Website bán thiết bị công nghệ: **Frontend React** + **Backend API** + **Database SQLite (Prisma)**.

## Công nghệ

| Tầng | Stack |
|------|--------|
| Frontend | React, Vite, TypeScript, Tailwind, React Router, Recharts |
| Backend | Node.js, Express, JWT, bcrypt |
| Database | SQLite + Prisma ORM |
| Ảnh | `backend/public/images/products/` |
| DevOps | Docker, docker-compose, Nginx, GitHub Actions |

## Tài khoản demo

- Admin: `admin@gmail.com` / `admin123`
- User: `user@gmail.com` / `123456`

## Ảnh sản phẩm

Bản FULL này có sẵn **43 ảnh sản phẩm mẫu** và **8.420 ảnh gallery** trong `backend/public/images/products/`. Không cần tải hoặc bổ sung ảnh thủ công. Xem thêm `backend/public/images/products/README_ANH.md` để biết tên các ảnh mẫu.

## Chạy local

### 1. Backend API

```bash
cd backend
npm install
npm run db:setup
npm run dev
```

API: http://localhost:4000

### 2. Frontend

```bash
# ở thư mục gốc techstore
npm install
npm run dev
```

Web: http://localhost:5173  
File `.env`: `VITE_API_URL=http://localhost:4000/api`

## Docker Compose

```bash
docker compose up -d --build
```

- Web: http://localhost:8080  
- API: http://localhost:4000  

## Các tính năng mở rộng

- Thanh toán VNPay và MoMo được xác minh bằng chữ ký callback/IPN; cổng chỉ hoạt động khi khai báo đủ biến merchant. Chạy API trực tiếp thì cấu hình `backend/.env` (xem `backend/.env.example`); Docker Compose đọc cấu hình từ `.env` ở thư mục gốc (xem `.env.example`). `VNPAY_RETURN_URL` và `MOMO_REDIRECT_URL` trỏ về `/thanh-toan/ket-qua`; callback MoMo và IPN VNPay cần URL backend công khai qua HTTPS và phải khai báo đúng trong trang merchant. Không đưa secret vào frontend hoặc commit lên Git.
- Email xác nhận đơn dùng SMTP. Cấu hình `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` và tùy chọn `SMTP_FROM`. Không cấu hình SMTP thì đơn vẫn được tạo, API trả `emailSent: false`.
- Biến thể sản phẩm (màu/cấu hình/SKU, giá tùy chọn, tồn kho riêng) quản lý trong form admin. Tồn kho biến thể được kiểm tra và trừ/hoàn cùng giao dịch đặt/hủy đơn.
- So sánh lưu trên trình duyệt (tối đa 4 sản phẩm); sổ địa chỉ và sửa/xóa đánh giá chỉ giới hạn cho chủ sở hữu.
- Admin có thể tạo/xóa user (user có lịch sử đơn cần khóa thay vì xóa) và tải CSV đơn hàng/doanh thu từ dashboard.

Sau khi cập nhật schema, chạy trong `backend`:

```bash
npm run db:generate
npm run db:push
```

## API chính

- `POST /api/auth/login` `register` `GET /me`
- `GET /api/products` `POST/PUT/DELETE` (admin)
- `GET /api/categories`
- `GET/POST /api/orders` `PATCH /orders/:id/status`
- `GET /api/users` (admin)
- `GET /api/stats/dashboard` (admin)
- Ảnh tĩnh: `GET /images/products/...`

## Cấu trúc

```
techstore/
├── backend/           # Express + Prisma
│   ├── prisma/        # schema + seed
│   ├── public/images/products/  # Ảnh SP
│   └── src/
├── src/               # React frontend
├── docker-compose.yml
└── Dockerfile         # Frontend Nginx
```

## DevOps / CI/CD (GitHub Actions + Render)

Pipeline đã được cập nhật đầy đủ cho báo cáo kết thúc môn:

- **CI**: Lint frontend, Prisma generate + type-check + Vitest backend, Trivy security scan
- **CD**: Build Docker image → push GHCR → trigger Render Deploy Hook + health check

Xem hướng dẫn chi tiết (bí mật, biến môi trường, Render setup, checklist báo cáo):

**[docs/HUONG_DAN_CI_CD_RENDER.md](docs/HUONG_DAN_CI_CD_RENDER.md)**

```bash
# Local full-stack giống production
docker compose up -d --build
```

## Bộ dữ liệu DEMO lớn đã nằm sẵn trong dự án (bổ sung 02/12/2026)

Bản FULL chứa sẵn **2,20 GiB** dữ liệu: **8.420 JPEG** (~227,5 MiB), SQLite **52,7 MiB** và **nhật ký DevOps mô phỏng** (~1,93 GiB), **4.253 sản phẩm**, **12.002 người dùng giả lập**, **40.000 đơn hàng**, **40.000 đánh giá**. Không phải dữ liệu thật.

- Database: `backend/prisma/data/techstore.db`.
- Ảnh: `backend/public/images/products/demo-gallery/part-01` ... `part-06`.
- Log giả lập cho demo DevOps: `data/devops/nginx-access-simulated.jsonl`; phân tích bằng `python scripts/analyze_devops_logs.py --limit 100000`. Log không đại diện hiệu năng đo thực tế.
- Không cần chạy installer `install_demo_data.py` hoặc `db:setup` nếu dùng bản FULL.
- Kiểm tra với Python (tùy chọn): `python scripts/verify_demo_dataset.py --samples 0`.
- Khởi động tự động Windows: `BAT_DAU_TECHSTORE.cmd` (tự tạo `.env` an toàn).
- Khởi động thủ công: tạo `.env` từ `.env.example`, điền `JWT_SECRET` đủ dài, rồi `docker compose up -d --build`.
- URL web: `http://localhost:8080`; API: `http://localhost:4000/api/ready`.
- Sao lưu SQLite: `python scripts/backup_sqlite.py --out ./backups/techstore-demo.db`.

**Lưu ý:** không chạy `npm run db:seed:force` vì sẽ xóa dữ liệu lớn để seed lại. Không chia sẻ tài khoản demo hoặc triển khai public với dữ liệu/credentials mẫu. Xem **[HUONG_DAN_CHAY_WINDOWS.md](HUONG_DAN_CHAY_WINDOWS.md)** để có các bước chạy và xử lý lỗi cụ thể.

**Báo cáo chức năng, thiếu sót, kiểm thử:** [docs/BAO_CAO_KIEM_TRA_DEVOPS.md](docs/BAO_CAO_KIEM_TRA_DEVOPS.md).
