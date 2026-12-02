# HƯỚNG DẪN CHẠY TECHSTORE DEVOPS FULL (WINDOWS)

**Phiên bản:** một dự án duy nhất, đã kèm dữ liệu demo tổng cộng 2,20 GiB (ảnh JPEG tối ưu + SQLite + nhật ký DevOps mô phỏng). **Không cần** tải thêm 7 ZIP dữ liệu, chạy installer, `db:setup`, hay seed lại database.

## A. Trong file ZIP có gì?

```
techstore-main/
├── BAT_DAU_TECHSTORE.cmd           <-- Nhấp đúp để khởi động trên Windows
├── BAT_DAU_TECHSTORE.ps1           <-- Script chạy cho Windows PowerShell
├── DUNG_TECHSTORE.cmd              <-- Nhấp đúp để dừng
├── HUONG_DAN_CHAY_WINDOWS.md       <-- Tài liệu này
├── .env.example
├── docker-compose.yml
├── Dockerfile                     <-- Frontend React + Nginx
├── nginx.conf
├── src/                           <-- React + Vite + TypeScript
├── backend/
│   ├── Dockerfile                 <-- Express API
│   ├── prisma/
│   │   ├── schema.prisma
│   │   └── data/
│   │       ├── techstore.db       <-- SQLite, 52,7 MiB
│   │       └── demo-manifest.json
│   ├── public/images/products/
│   │   ├── demo-gallery/          <-- 8.420 ảnh JPG, ~227,5 MiB sau tối ưu JPEG
│   │   └── (43 ảnh sản phẩm mẫu)
│   └── src/
├── data/devops/                  <-- Nhật ký truy cập mô phỏng để phân tích DevOps (~1,93 GiB)
└── scripts/                     <-- Script kiểm tra, backup, benchmark
```

Bộ dữ liệu tổng hợp bao gồm 4.253 sản phẩm, 12.002 người dùng, 40.000 đơn hàng, 40.000 đánh giá và 8.420 hình ảnh. **Dữ liệu giả lập, chỉ dùng kiểm thử/demo; không phải giao dịch hay log server thực tế.** Ảnh JPEG đã được giảm còn 480×480 pixel và mã hóa lại để có thể tải toàn bộ dự án trong một ZIP dung lượng nhỏ hơn. Số ảnh, tên đường dẫn và dữ liệu sản phẩm được giữ nguyên; độ phân giải gallery giảm xuống 480×480 để tạo một ZIP tải duy nhất.

## B. Yêu cầu trước khi chạy

1. Máy tính **Windows 10/11 64 bit** và **Docker Desktop** có Linux containers/WSL2 hoạt động.
2. Dung lượng trống khuyến nghị: **8 GB trở lên** để chứa ZIP, thư mục giải nén và Docker images; RAM khuyến nghị **8 GB trở lên**.
3. Internet cho **lần build Docker đầu tiên** (tải Node image và npm dependencies). Các lần sau có thể dùng cache.
4. **Không cần Python, Node.js hoặc npm cài trên Windows** nếu chạy bằng Docker. Python 3 chỉ cần khi muốn chạy script kiểm tra dữ liệu nâng cao.

Docker Desktop: https://www.docker.com/products/docker-desktop/

## C. Hướng dẫn dễ nhất: khởi động bằng nhấp đúp

1. Tải file **TechStore-1-FILE-FULL-2.2GiB.zip** về máy.
2. Dùng Windows Extract All hoặc 7-Zip để giải nén **toàn bộ** vào `D:\TechStore\`. Đường dẫn đầy đủ sau giải nén phải là `D:\TechStore\techstore-main\docker-compose.yml`.
3. Kiểm tra thư mục `D:\TechStore\techstore-main\backend\prisma\data\` có `techstore.db`, và `...\backend\public\images\products\demo-gallery\` có các thư mục `part-01` đến `part-06`.
4. Mở **Docker Desktop**, bảo đảm trạng thái **Engine running**.
5. Nhấp đúp `D:\TechStore\techstore-main\BAT_DAU_TECHSTORE.cmd`.
6. Script sẽ: (a) kiểm tra 8.420 ảnh, SQLite và log DevOps có mặt, (b) kiểm tra Docker, (c) tạo `.env` với JWT_SECRET ngẫu nhiên nếu chưa có, (d) dùng `docker compose up -d --build` để build/chạy 2 service. Nếu muốn kiểm tra toàn vẹn SQLite chuyên sâu, xem mục E.
7. Khi terminal báo hoàn tất, mở **http://localhost:8080** trên trình duyệt.

Nếu Windows hỏi quyền chạy script, chạy file `.cmd` trên máy bạn tin tưởng, hoặc sử dụng phương pháp PowerShell thủ công ở phần D.

**Tài khoản demo chỉ dùng trên máy local:**

- Admin: `admin@gmail.com` / `admin123`
- Người dùng: `user@gmail.com` / `123456`

Cẩn thận: mật khẩu demo là công khai, tuyệt đối không đưa hệ thống mở Internet khi giữ các tài khoản này.

## D. Cách chạy bằng PowerShell (thủ công)

Mở PowerShell, nhập lần lượt:

```powershell
cd D:\TechStore\techstore-main

# Chỉ chạy khi chưa có .env:
Copy-Item .env.example .env

# Mở .env và điền JWT_SECRET bằng chuỗi ngẫu nhiên dài:
notepad .env
```

Tạo chuỗi mật khẩu ngẫu nhiên trong PowerShell (sau đó dán vào `JWT_SECRET=` trong file `.env`):

```powershell
$bytes = New-Object byte[] 48
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$rng.GetBytes($bytes)
$rng.Dispose()
[Convert]::ToBase64String($bytes)
```

Sau khi lưu `.env`, chạy:

```powershell
docker compose up -d --build
docker compose ps
```

Kiểm tra:

```powershell
Invoke-RestMethod http://localhost:4000/api/ready
```

- Web: **http://localhost:8080**
- API: **http://localhost:4000**
- Backend readiness: **http://localhost:4000/api/ready**

Khi đã chạy lần đầu, chỉ cần mở Docker Desktop rồi dùng `docker compose up -d` để khởi động lại; không cần build lại nếu code không thay đổi.

## E. Kiểm tra đủ 2,2 GiB dữ liệu

Từ PowerShell tại thư mục dự án:

```powershell
# Có Python 3 thì kiểm tra tính toàn vẹn và số lượng bản ghi:
py scripts/verify_demo_dataset.py --samples 0

# Hoặc nếu máy dùng python thay cho py:
python scripts/verify_demo_dataset.py --samples 0
```

Đầu ra đạt yêu cầu có:

```
"sqlite_integrity": "ok"
"foreign_keys": "ok"
"image_files": 8420
"total_gib": 2.204
```

Bản startup `.cmd` **không yêu cầu Python**. Có thể chạy script kiểm tra chuyên sâu ở trên theo nhu cầu.

## F. Xử lý lỗi thường gặp

**`docker` is not recognized**: Cài Docker Desktop, khởi động lại terminal, mở Docker Desktop.

**Cannot connect to Docker daemon / Engine stopped**: Đợi Docker Desktop khởi động hoàn tất, bật WSL2/virtualization nếu phần mềm yêu cầu.

**Thiếu `techstore.db` hoặc thiếu ảnh**: Bạn đã giải nén chưa hết hoặc tải nhầm file `full-source` nhỏ. Hãy dùng bản **ONE-PROJECT 2,2 GiB**, giải nén lại từ đầu; không cần cài dữ liệu rời.

**Lỗi cổng `4000`/`8080` đã bị sử dụng**: Dừng ứng dụng đang chiếm cổng hoặc thay cổng host phía trái trong `docker-compose.yml`, ví dụ `8081:80` để mở `http://localhost:8081`. Nếu thay cổng frontend, cập nhật `FRONTEND_URL` và cấu hình payment return URL nếu đang dùng.

**Web không mở được**: Kiểm tra:

```powershell
docker compose ps
docker compose logs --tail=100 api
docker compose logs --tail=100 web
```

Nếu `api` không healthy, `web` sẽ không khởi động. Xem log API trước.

**Tải ảnh lỗi**: Kiểm tra thư mục `backend/public/images/products/` nằm đúng cùng cấp với `backend/prisma/`, do backend dùng Docker bind mount thư mục này.

**Lỗi tải thư viện trong quá trình build**: Kiểm tra Internet, rồi thử `docker compose up -d --build` lại. Docker build cần truy cập npm registry và Docker Hub ở lần đầu.

**Lỗi 403 khi dùng admin**: Đăng nhập bằng tài khoản Admin demo hoặc dùng user có quyền ADMIN. Không chuyển quyền bằng cách sửa frontend.

## G. Dừng, bật lại, sao lưu

```powershell
cd D:\TechStore\techstore-main

docker compose down                  # Dừng, không xóa database trong thư mục
docker compose up -d                  # Chạy lại
docker compose up -d --build          # Build lại nếu đã sửa code
docker compose logs -f api            # Xem log backend
```

Hoặc nhấp đúp `DUNG_TECHSTORE.cmd` để dừng.

**Không xóa** `backend/prisma/data/techstore.db` hoặc thư mục ảnh nếu muốn giữ dữ liệu. Không chạy `npm run db:seed:force` vì sẽ xóa và tạo lại dữ liệu nhỏ. Sao lưu trước khi sửa đổi database.

## H. Lưu ý quan trọng khi nộp đồ án DevOps

- Tệp ZIP FULL để **nộp và trình diễn trên máy local**; không nên `git push` nguyên 2,2 GiB ảnh/SQLite lên GitHub.
- `.gitignore` và `.dockerignore` đã hạn chế dữ liệu lớn trong repository/build context; Docker Compose mount trực tiếp ảnh và SQLite từ thư mục dự án.
- Các chức năng VNPay/MoMo, SMTP cần cấu hình merchant/SMTP để hoạt động thật. Không thêm các khóa bí mật vào ZIP nộp.
- Kiểm tra `docker compose ps`, trạng thái API, UI khách hàng, UI quản trị, dữ liệu demo và chụp màn hình làm bằng chứng.
- Hạn chế: Docker build và test end-to-end chưa thể chạy trong môi trường tạo gói này vì không có Docker Engine; phải kiểm tra trên máy Windows của nhóm.

## I. Dữ liệu log cho phần thuyết trình DevOps

Ngoài 8.420 ảnh sản phẩm và database SQLite, bản một file đi kèm `data/devops/nginx-access-simulated.jsonl` chứa hàng triệu bản ghi truy cập HTTP **do chương trình giả lập**. Log này phục vụ demo phân tích trạng thái HTTP, tỷ lệ lỗi, phân phối độ trễ và lưu trữ log; **không đại diện cho hiệu suất thực tế của ứng dụng**, và không được web/backend đọc khi phục vụ người dùng.

Phân tích nhanh 100.000 bản ghi mẫu (Python 3, không cần thêm thư viện):

```powershell
py scripts/analyze_devops_logs.py --limit 100000
```

Phân tích toàn bộ log: `py scripts/analyze_devops_logs.py --limit 0`.

Để tạo lại log với cùng tham số (chỉ dành cho nhà phát triển), dùng `py scripts/generate_devops_logs.py --force`. Không chạy lệnh này khi đang nộp hoặc trình diễn vì sẽ thay đổi dữ liệu gốc.
