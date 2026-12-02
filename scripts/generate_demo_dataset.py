#!/usr/bin/env python3
"""Create a *synthetic*, referentially valid TechStore SQLite + demo photo gallery.

Never run on real customer data. Images are demo mockups derived from the 43
user-supplied product images, NOT new manufacturer photography. The output is
stored outside git/Docker image build context and can be packaged separately.

Usage: python -m pip install -r scripts/requirements-demo.txt
       python scripts/generate_demo_dataset.py --target-gib 2.15 --force
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import random
import re
import shutil
import sqlite3
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
PHOTO_ROOT = ROOT / 'backend/public/images/products'
GALLERY = PHOTO_ROOT / 'demo-gallery'
DB_PATH = ROOT / 'backend/prisma/data/techstore.db'
SEED_PATH = ROOT / 'backend/prisma/seed.ts'
MANIFEST = ROOT / 'backend/prisma/data/demo-manifest.json'
FONT_PATH = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONT_BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
CAT = [
    ('laptop', 'Laptop', 'Laptop văn phòng, gaming, đồ họa'),
    ('dien-thoai', 'Điện thoại', 'Smartphone cao cấp và tầm trung'),
    ('may-tinh-bang', 'Máy tính bảng', 'Tablet Android và iPad'),
    ('man-hinh', 'Màn hình', 'Màn hình máy tính, gaming'),
    ('ban-phim', 'Bàn phím', 'Bàn phím cơ, văn phòng'),
    ('chuot', 'Chuột', 'Chuột gaming, không dây'),
    ('tai-nghe', 'Tai nghe', 'Tai nghe không dây, gaming'),
    ('webcam', 'Webcam', 'Webcam học online, livestream'),
    ('phu-kien', 'Phụ kiện', 'Sạc, cáp, hub, phụ kiện'),
]
SCHEMA = '''
PRAGMA foreign_keys=ON;
CREATE TABLE "User" ("id" TEXT PRIMARY KEY NOT NULL, "email" TEXT NOT NULL, "password" TEXT NOT NULL, "fullName" TEXT NOT NULL, "phone" TEXT NOT NULL DEFAULT '', "address" TEXT NOT NULL DEFAULT '', "city" TEXT NOT NULL DEFAULT '', "district" TEXT NOT NULL DEFAULT '', "role" TEXT NOT NULL DEFAULT 'USER', "isActive" BOOLEAN NOT NULL DEFAULT 1, "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE UNIQUE INDEX "User_email_key" ON "User"("email");
CREATE INDEX "User_role_isActive_idx" ON "User"("role", "isActive");
CREATE TABLE "Category" ("id" TEXT PRIMARY KEY NOT NULL, "name" TEXT NOT NULL, "slug" TEXT NOT NULL, "description" TEXT NOT NULL DEFAULT '');
CREATE UNIQUE INDEX "Category_slug_key" ON "Category"("slug");
CREATE TABLE "Product" ("id" TEXT PRIMARY KEY NOT NULL, "name" TEXT NOT NULL, "slug" TEXT NOT NULL, "categoryId" TEXT NOT NULL, "brand" TEXT NOT NULL, "price" INTEGER NOT NULL, "salePrice" INTEGER, "stock" INTEGER NOT NULL DEFAULT 0, "rating" REAL NOT NULL DEFAULT 4.5, "reviewCount" INTEGER NOT NULL DEFAULT 0, "description" TEXT NOT NULL DEFAULT '', "specs" TEXT NOT NULL DEFAULT '{}', "images" TEXT NOT NULL DEFAULT '[]', "isFeatured" BOOLEAN NOT NULL DEFAULT 0, "isBestSeller" BOOLEAN NOT NULL DEFAULT 0, "status" TEXT NOT NULL DEFAULT 'active', "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY("categoryId") REFERENCES "Category"("id") ON DELETE RESTRICT ON UPDATE CASCADE);
CREATE UNIQUE INDEX "Product_slug_key" ON "Product"("slug");
CREATE INDEX "Product_status_categoryId_createdAt_idx" ON "Product"("status", "categoryId", "createdAt");
CREATE INDEX "Product_brand_idx" ON "Product"("brand");
CREATE TABLE "ProductVariant" ("id" TEXT PRIMARY KEY NOT NULL, "productId" TEXT NOT NULL, "color" TEXT NOT NULL DEFAULT '', "configuration" TEXT NOT NULL DEFAULT '', "price" INTEGER, "stock" INTEGER NOT NULL DEFAULT 0, "sku" TEXT NOT NULL, "isActive" BOOLEAN NOT NULL DEFAULT 1, FOREIGN KEY("productId") REFERENCES "Product"("id") ON DELETE CASCADE ON UPDATE CASCADE);
CREATE UNIQUE INDEX "ProductVariant_sku_key" ON "ProductVariant"("sku");
CREATE INDEX "ProductVariant_productId_idx" ON "ProductVariant"("productId");
CREATE TABLE "Address" ("id" TEXT PRIMARY KEY NOT NULL, "userId" TEXT NOT NULL, "label" TEXT NOT NULL DEFAULT 'Nhà riêng', "fullName" TEXT NOT NULL, "phone" TEXT NOT NULL, "address" TEXT NOT NULL, "district" TEXT NOT NULL, "city" TEXT NOT NULL, "isDefault" BOOLEAN NOT NULL DEFAULT 0, "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY("userId") REFERENCES "User"("id") ON DELETE CASCADE ON UPDATE CASCADE);
CREATE INDEX "Address_userId_idx" ON "Address"("userId");
CREATE TABLE "Order" ("id" TEXT PRIMARY KEY NOT NULL, "userId" TEXT NOT NULL, "userName" TEXT NOT NULL, "userEmail" TEXT NOT NULL, "items" TEXT NOT NULL, "subtotal" INTEGER NOT NULL, "discount" INTEGER NOT NULL DEFAULT 0, "shippingFee" INTEGER NOT NULL DEFAULT 0, "total" INTEGER NOT NULL, "status" TEXT NOT NULL DEFAULT 'pending', "paymentMethod" TEXT NOT NULL DEFAULT 'cod', "paymentStatus" TEXT NOT NULL DEFAULT 'unpaid', "paidAt" DATETIME, "couponCode" TEXT, "shippingInfo" TEXT NOT NULL, "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, "updatedAt" DATETIME NOT NULL, FOREIGN KEY("userId") REFERENCES "User"("id") ON DELETE RESTRICT ON UPDATE CASCADE);
CREATE INDEX "Order_userId_createdAt_idx" ON "Order"("userId", "createdAt");
CREATE INDEX "Order_status_createdAt_idx" ON "Order"("status", "createdAt");
CREATE INDEX "Order_paymentStatus_createdAt_idx" ON "Order"("paymentStatus", "createdAt");
CREATE TABLE "OrderStatusLog" ("id" TEXT PRIMARY KEY NOT NULL, "orderId" TEXT NOT NULL, "status" TEXT NOT NULL, "changedBy" TEXT NOT NULL, "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY("orderId") REFERENCES "Order"("id") ON DELETE CASCADE ON UPDATE CASCADE);
CREATE INDEX "OrderStatusLog_orderId_createdAt_idx" ON "OrderStatusLog"("orderId", "createdAt");
CREATE TABLE "Coupon" ("id" TEXT PRIMARY KEY NOT NULL, "code" TEXT NOT NULL, "type" TEXT NOT NULL, "value" INTEGER NOT NULL, "minOrder" INTEGER NOT NULL DEFAULT 0, "maxDiscount" INTEGER, "usageLimit" INTEGER, "usedCount" INTEGER NOT NULL DEFAULT 0, "expiresAt" DATETIME, "isActive" BOOLEAN NOT NULL DEFAULT 1, "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE UNIQUE INDEX "Coupon_code_key" ON "Coupon"("code");
CREATE TABLE "Review" ("id" TEXT PRIMARY KEY NOT NULL, "productId" TEXT NOT NULL, "userId" TEXT NOT NULL, "rating" INTEGER NOT NULL, "comment" TEXT NOT NULL DEFAULT '', "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY("productId") REFERENCES "Product"("id") ON DELETE CASCADE ON UPDATE CASCADE, FOREIGN KEY("userId") REFERENCES "User"("id") ON DELETE CASCADE ON UPDATE CASCADE);
CREATE UNIQUE INDEX "Review_productId_userId_key" ON "Review"("productId", "userId");
CREATE INDEX "Review_productId_createdAt_idx" ON "Review"("productId", "createdAt");
CREATE INDEX "Review_userId_idx" ON "Review"("userId");
CREATE TABLE "Wishlist" ("id" TEXT PRIMARY KEY NOT NULL, "userId" TEXT NOT NULL, "productId" TEXT NOT NULL, "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY("userId") REFERENCES "User"("id") ON DELETE CASCADE ON UPDATE CASCADE, FOREIGN KEY("productId") REFERENCES "Product"("id") ON DELETE CASCADE ON UPDATE CASCADE);
CREATE UNIQUE INDEX "Wishlist_userId_productId_key" ON "Wishlist"("userId", "productId");
CREATE TABLE "PasswordReset" ("id" TEXT PRIMARY KEY NOT NULL, "userId" TEXT NOT NULL, "tokenHash" TEXT NOT NULL, "expiresAt" DATETIME NOT NULL, "usedAt" DATETIME, "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY("userId") REFERENCES "User"("id") ON DELETE CASCADE ON UPDATE CASCADE);
CREATE UNIQUE INDEX "PasswordReset_tokenHash_key" ON "PasswordReset"("tokenHash");
CREATE TABLE "Contact" ("id" TEXT PRIMARY KEY NOT NULL, "fullName" TEXT NOT NULL, "email" TEXT NOT NULL, "message" TEXT NOT NULL, "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX "Contact_createdAt_idx" ON "Contact"("createdAt");
'''


def parse_original_products():
    source = SEED_PATH.read_text(encoding='utf-8')
    rx = re.compile(r"\{ name: '([^']+)', cat: '([^']+)', brand: '([^']+)', price: (\d+), sale: (null|\d+), img: '([^']+)', featured: (true|false), best: (true|false) \}")
    items = []
    for name, cat, brand, price, sale, img, featured, best in rx.findall(source):
        if not (PHOTO_ROOT / img).is_file():
            raise RuntimeError(f'Missing source product photo: {img}')
        items.append(dict(name=name, cat=cat, brand=brand, price=int(price), sale=int(sale) if sale != 'null' else None,
                          img=img, featured=(featured == 'true'), best=(best == 'true')))
    if len(items) != 43:
        raise RuntimeError(f'Expected 43 original products; found {len(items)}')
    return items


def get_bcrypt_hash(password: str) -> str:
    output = subprocess.run(['htpasswd', '-nbBC', '10', 'demo', password], capture_output=True, text=True, check=True).stdout
    return output.strip().split(':', 1)[1].replace('$2y$', '$2a$')


def fonts():
    if not Path(FONT_PATH).exists():
        return (ImageFont.load_default(),) * 3
    return (ImageFont.truetype(FONT_BOLD, 27), ImageFont.truetype(FONT_BOLD, 35), ImageFont.truetype(FONT_PATH, 19))


def make_backgrounds(size=920, count=18):
    """Reusable genuine photographic-display backgrounds, not random junk bytes."""
    yy, xx = np.mgrid[0:size, 0:size]
    xx = xx.astype(np.float32) / size
    yy = yy.astype(np.float32) / size
    output = []
    rng = np.random.default_rng(2703)
    for index in range(count):
        rgb = [int(v) for v in ((29 + index * 13) % 86 + 24, (50 + index * 19) % 92 + 27, (73 + index * 11) % 85 + 31)]
        grad = (0.5 + 0.5 * np.cos((xx * 0.95 - yy * 1.2 + index / count) * np.pi))
        micrograin = rng.normal(0, 12, (size, size)).astype(np.float32)
        channels = [np.clip(rgb[j] + grad * (38 + j * 9) + micrograin, 0, 255).astype(np.uint8) for j in range(3)]
        out = Image.fromarray(np.stack(channels, axis=-1), 'RGB')
        draw = ImageDraw.Draw(out)
        for k in range(-size, size * 2, 85):
            draw.line((k, 0, k + size, size), fill=(95 + index % 11, 106 + index % 13, 130 + index % 13), width=1)
        output.append(out)
    return output


def render_demo_photo(background: Image.Image, source: Image.Image, label: str,
                      sku: str, brand: str, picture_index: int, fontset, seed: int):
    background = background.copy()
    draw = ImageDraw.Draw(background)
    font_label, font_title, font_small = fontset
    tint = [(220 + seed * 7) % 36 + 219, (190 + seed * 11) % 53 + 194, (180 + seed * 3) % 55 + 196]
    draw.rounded_rectangle((68, 122, 852, 755), radius=30, fill=(244, 244, 242), outline=(224, 226, 230), width=3)
    img = source.copy()
    if picture_index % 2:
        img = ImageEnhance.Contrast(img).enhance(1.07)
        img = ImageEnhance.Color(img).enhance(1.14)
    img = ImageOps.contain(img, (700, 555), Image.Resampling.LANCZOS)
    x = (920 - img.width) // 2
    y = 164 + (555 - img.height) // 2
    background.paste(img, (x, y))
    draw = ImageDraw.Draw(background)
    draw.text((72, 48), 'TECHSTORE  /  DEMO CATALOG', font=font_label, fill=(255, 255, 255))
    title = label if len(label) < 27 else label[:25] + '…'
    draw.text((76, 782), title, font=font_title, fill=(255, 255, 255))
    draw.text((76, 838), f'{brand}  |  {sku}  |  GÓC {picture_index + 1}', font=font_small, fill=(235, 239, 244))
    draw.text((615, 897), 'SYNTHETIC DEMO IMAGE', font=font_small, fill=(223, 233, 240))
    return background


def utc_iso(date):
    return date.strftime('%Y-%m-%dT%H:%M:%S.000Z')


def create_database(products_seed, gallery_catalog, rng: random.Random, user_count, order_count, review_count):
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA)
    cur = conn.cursor()
    now = dt.datetime(2026, 11, 30, 12, 0, tzinfo=dt.timezone.utc)
    base_date = dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc)
    def ran_date():
        return utc_iso(base_date + dt.timedelta(days=rng.randrange(1064), hours=rng.randrange(24), minutes=rng.randrange(60)))
    cat_ids = {}
    for slug, name, desc in CAT:
        cid = 'cat_' + slug
        cat_ids[slug] = cid
        cur.execute('INSERT INTO "Category" VALUES (?,?,?,?)', (cid, name, slug, desc))
    adm_hash = get_bcrypt_hash('admin123')
    user_hash = get_bcrypt_hash('123456')
    rows = [('demo_admin', 'admin@gmail.com', adm_hash, 'Quản trị viên', '0901234567', '', '', '', 'ADMIN', 1, ran_date()),
            ('demo_user', 'user@gmail.com', user_hash, 'Người dùng demo', '0912345678', '', '', '', 'USER', 1, ran_date())]
    for i in range(user_count):
        rows.append((f'demo_u{i:06d}', f'demo{i:06d}@example.test', user_hash, f'Khách hàng demo {i:06d}',
                     f'09{i%10}{(i*347)%10_000_000:07d}', 'Số 1 Đường Demo', 'Đà Nẵng', 'Hải Châu', 'USER', 1, ran_date()))
    cur.executemany('INSERT INTO "User" VALUES (?,?,?,?,?,?,?,?,?,?,?)', rows)
    conn.commit()
    rows = []
    all_products = []
    for i, b in enumerate(products_seed):
        pid = f'base_p{i:04d}'
        all_products.append({'id': pid, 'name': b['name'], 'price': b['sale'] or b['price'], 'img': f'/images/products/{b["img"]}', 'variantId': None})
        rows.append((pid, b['name'], f'base-{i:04d}-{b["img"][:-4]}', cat_ids[b['cat']], b['brand'], b['price'], b['sale'], 35,
                     4.5, 0, f'{b["name"]} - sản phẩm mẫu của TechStore.', json.dumps({'Bảo hành': '12 tháng', 'Loại': 'hàng mẫu'}, ensure_ascii=False),
                     json.dumps([f'/images/products/{b["img"]}']), int(b['featured']), int(b['best']), 'active', ran_date()))
    variants = []
    for i, prod in enumerate(gallery_catalog):
        b = products_seed[prod['base_idx']]
        pid = f'demo_p{i:06d}'
        name = f'{b["name"]} - Phiên bản demo {i+1:05d}'
        price = int(b['price'] * (0.85 + 0.03 * (i % 12))) // 1000 * 1000
        sale = int(price * 0.93) // 1000 * 1000 if i % 3 == 0 else None
        images = [f'/images/products/{rel}' for rel in prod['files']]
        stock = 10 + ((i * 23) % 140)
        v_id = None
        if i % 9 == 0:
            v_id = f'demo_v{i:06d}'
            variants.append((v_id, pid, 'Xám', '256 GB / Demo', None, stock, f'DEMO-SKU-{i:06d}', 1))
        rows.append((pid, name, f'demo-techstore-{i:06d}', cat_ids[b['cat']], b['brand'], price, sale, stock,
                     4.4, 0, f'Ảnh minh hoạ tổng hợp phục vụ đồ án DevOps. Gốc: {b["name"]}. KHÔNG phải sản phẩm bán thật.',
                     json.dumps({'Loại dữ liệu': 'DEMO tổng hợp', 'Bảo hành': 'Không áp dụng', 'Mã thử nghiệm': f'TS-{i:06d}'}, ensure_ascii=False),
                     json.dumps(images, ensure_ascii=False), int(i % 41 == 0), int(i % 17 == 0), 'active' if i % 37 else 'inactive', ran_date()))
        all_products.append({'id': pid, 'name': name, 'price': sale or price, 'img': images[0], 'variantId': v_id})
    cur.executemany('INSERT INTO "Product" VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', rows)
    if variants:
        cur.executemany('INSERT INTO "ProductVariant" VALUES (?,?,?,?,?,?,?,?)', variants)
    conn.commit()
    print(f'Created users: {user_count+2}, products: {len(all_products)}, variants: {len(variants)}', flush=True)
    cur.executemany('INSERT INTO "Coupon" VALUES (?,?,?,?,?,?,?,?,?,?,?)', [
        ('c1', 'GIAM10', 'percent', 10, 500000, 500000, 100000, 3, utc_iso(dt.datetime(2027,12,30,tzinfo=dt.timezone.utc)),1,utc_iso(now)),
        ('c2', 'FREESHIP', 'fixed', 30000, 0, None, 100000, 0, utc_iso(dt.datetime(2027,12,30,tzinfo=dt.timezone.utc)),1,utc_iso(now)),
        ('c3', 'SALE50K', 'fixed', 50000, 1000000, None, 100000, 0, utc_iso(dt.datetime(2027,12,30,tzinfo=dt.timezone.utc)),1,utc_iso(now)),
    ])
    # SQLite PRAGMA foreign_keys enforces complete referential integrity.
    orders = []
    logs = []
    statuses = ['pending', 'processing', 'shipping', 'delivered', 'delivered', 'delivered', 'cancelled']
    for i in range(order_count):
        customer_idx = rng.randrange(user_count)
        uid = f'demo_u{customer_idx:06d}'
        product = all_products[rng.randrange(len(all_products))]
        qty = 1 + i % 3
        subtotal = product['price'] * qty
        fee = 0 if subtotal > 5_000_000 else 30_000
        status = statuses[i % len(statuses)]
        payment = ['cod', 'transfer', 'vnpay', 'momo'][i % 4]
        paid = 'paid' if status == 'delivered' else 'unpaid'
        when = ran_date()
        item = {'productId': product['id'], 'productName': product['name'], 'productImage': product['img'], 'price': product['price'], 'quantity': qty}
        if product['variantId']:
            item.update({'variantId': product['variantId'], 'variantName': 'Xám · 256 GB / Demo'})
        info = {'fullName': f'Khách hàng demo {customer_idx:06d}', 'phone': '0900000000', 'email': f'demo{customer_idx:06d}@example.test',
                'address': 'Số 1 Đường Demo', 'city': 'Đà Nẵng', 'district': 'Hải Châu'}
        orders.append((f'demo_o{i:07d}', uid, info['fullName'], info['email'], json.dumps([item], ensure_ascii=False), subtotal, 0, fee,
                       subtotal + fee, status, payment, paid, when if paid == 'paid' else None, None,
                       json.dumps(info, ensure_ascii=False), when, when))
        logs.append((f'demo_log{i:07d}', f'demo_o{i:07d}', status, 'demo_admin', when))
        if len(orders) >= 2500:
            cur.executemany('INSERT INTO "Order" VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', orders)
            cur.executemany('INSERT INTO "OrderStatusLog" VALUES (?,?,?,?,?)', logs)
            conn.commit()
            orders.clear(); logs.clear()
    if orders:
        cur.executemany('INSERT INTO "Order" VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', orders)
        cur.executemany('INSERT INTO "OrderStatusLog" VALUES (?,?,?,?,?)', logs)
    conn.commit()
    print(f'Created orders: {order_count}', flush=True)
    reviews = []
    seen = set()
    review_sum = {}
    review_num = {}
    comment = ['Sản phẩm minh hoạ tốt cho bài tập DevOps.', 'Giao diện demo dễ thao tác.', 'Thử nghiệm tốc độ tìm kiếm.', 'Dữ liệu tổng hợp phục vụ kiểm thử.', 'Thích phần dashboard quản trị.']
    # ensure unique (productId, userId) to match @@unique in Prisma.
    while len(seen) < review_count:
        i = len(seen)
        product_idx = rng.randrange(len(all_products))
        user_idx = rng.randrange(user_count)
        prod = all_products[product_idx]
        pair = (prod['id'], user_idx)
        if pair in seen:
            continue
        seen.add(pair)
        rating = 3 + i % 3
        review_sum[prod['id']] = review_sum.get(prod['id'], 0) + rating
        review_num[prod['id']] = review_num.get(prod['id'], 0) + 1
        reviews.append((f'demo_r{i:07d}', prod['id'], f'demo_u{user_idx:06d}', rating, comment[i % len(comment)], ran_date()))
        if len(reviews) >= 3000:
            cur.executemany('INSERT INTO "Review" VALUES (?,?,?,?,?,?)', reviews)
            conn.commit()
            reviews.clear()
    if reviews:
        cur.executemany('INSERT INTO "Review" VALUES (?,?,?,?,?,?)', reviews)
    cur.executemany('UPDATE "Product" SET "rating"=?, "reviewCount"=? WHERE "id"=?',
                    [(round(review_sum[p] / review_num[p], 1), review_num[p], p) for p in review_num])
    wishlist = []
    for i in range(min(15000, user_count)):
        prod = all_products[(i * 47) % len(all_products)]
        wishlist.append((f'demo_w{i:07d}', f'demo_u{i:06d}', prod['id'], ran_date()))
    cur.executemany('INSERT INTO "Wishlist" VALUES (?,?,?,?)', wishlist)
    addresses = []
    for i in range(min(4500, user_count)):
        addresses.append((f'demo_a{i:06d}', f'demo_u{i:06d}', 'Nhà riêng', f'Khách demo {i:06d}', '0900000000',
                          'Số 1 Đường Demo', 'Hải Châu', 'Đà Nẵng', 1, ran_date()))
    cur.executemany('INSERT INTO "Address" VALUES (?,?,?,?,?,?,?,?,?,?)', addresses)
    contacts = []
    for i in range(1800):
        contacts.append((f'demo_c{i:06d}', f'Khách demo {i}', f'demo{i:06d}@example.test',
                         f'Câu hỏi giả lập số {i} để kiểm thử trang liên hệ.', ran_date()))
    cur.executemany('INSERT INTO "Contact" VALUES (?,?,?,?,?)', contacts)
    conn.commit()
    errors = list(cur.execute('PRAGMA foreign_key_check'))
    if errors:
        raise RuntimeError(f'Foreign-key violations: {errors[:3]}')
    if cur.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
        raise RuntimeError('SQLite integrity_check failed')
    conn.execute('PRAGMA wal_checkpoint(TRUNCATE)')
    conn.execute('VACUUM')
    conn.commit()
    size = DB_PATH.stat().st_size
    stats = {table: cur.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
             for table in ['User','Category','Product','ProductVariant','Order','OrderStatusLog','Coupon','Review','Wishlist','Address','Contact']}
    conn.close()
    print('SQLite integrity_check OK; bytes:', size, flush=True)
    return size, stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target-gib', type=float, default=2.15, help='Total image data target, in GiB (2.0 - 3.6)')
    parser.add_argument('--force', action='store_true', help='Delete previously generated demo-gallery + techstore.db')
    parser.add_argument('--resume', action='store_true', help='Reuse image files from interrupted generation')
    parser.add_argument('--max-products', type=int, default=16000)
    parser.add_argument('--users', type=int, default=12000)
    parser.add_argument('--orders', type=int, default=40000)
    parser.add_argument('--reviews', type=int, default=40000)
    args = parser.parse_args()
    if not 2.0 <= args.target_gib <= 3.6:
        parser.error('Target must be between 2.0 and 3.6 GiB')
    if (GALLERY.exists() or DB_PATH.exists()) and not (args.force or args.resume):
        parser.error('Dataset already exists. Pass --resume or --force.')
    if args.resume and DB_PATH.exists():
        parser.error('Database already exists. Backup/remove existing dataset before regenerating.')
    if args.force:
        if GALLERY.exists():
            shutil.rmtree(GALLERY)
        DB_PATH.unlink(missing_ok=True)
        MANIFEST.unlink(missing_ok=True)
    GALLERY.mkdir(parents=True, exist_ok=True)
    original = parse_original_products()
    photo_cache = [Image.open(PHOTO_ROOT / p['img']).convert('RGB') for p in original]
    backgrounds = make_backgrounds()
    fontset = fonts()
    target = round(args.target_gib * (1024**3))
    total_bytes = 0
    gallery = []
    counts = 0
    max_bytes_per_part = 380 * 1024**2
    part = 1
    part_bytes = 0
    rng = random.Random(762024)
    for i in range(args.max_products):
        base_idx = i % len(original)
        b = original[base_idx]
        sku = f'DEMO-{i:06d}'
        files = []
        for pic_idx in range(2):
            # Use a different backdrop and personalized SKU/label for each actual image file.
            bg = backgrounds[(i * 7 + pic_idx * 5) % len(backgrounds)]
            rel = f'demo-gallery/part-{part:02d}/demo-{i:06d}-{pic_idx+1}.jpg'
            fpath = PHOTO_ROOT / rel
            if not args.resume or not fpath.is_file() or fpath.stat().st_size < 40_000:
                art = render_demo_photo(bg, photo_cache[base_idx], b['name'], sku, b['brand'], pic_idx, fontset, i)
                fpath.parent.mkdir(parents=True, exist_ok=True)
                art.save(fpath, 'JPEG', quality=93, optimize=False, subsampling=0)
            byte_count = fpath.stat().st_size
            files.append(rel)
            total_bytes += byte_count
            part_bytes += byte_count
            counts += 1
            if part_bytes > max_bytes_per_part:
                part += 1
                part_bytes = 0
        gallery.append({'base_idx': base_idx, 'files': files})
        if i % 500 == 499:
            print(f'Generated {i+1:,} products, {counts:,} JPGs, {total_bytes / 1024**3:.3f} GiB', flush=True)
        if total_bytes >= target:
            break
    if total_bytes < target:
        raise RuntimeError(f'Only {total_bytes / (1024**3):.2f} GiB of photos generated. Increase --max-products.')
    for src in photo_cache:
        src.close()
    db_size, stats = create_database(original, gallery, rng, args.users, args.orders, args.reviews)
    inventory = []
    for p in sorted(GALLERY.glob('part-*')):
        n = len(list(p.glob('*.jpg')))
        size = sum(x.stat().st_size for x in p.glob('*.jpg'))
        inventory.append({'part': p.name, 'files': n, 'bytes': size})
    payload = {'type': 'synthetic-demo', 'generated_at': '2026-12-02', 'photo_source': '43 user-supplied product images, visually transformed',
               'photos': counts, 'gallery_products': len(gallery), 'photo_bytes': total_bytes, 'database_bytes': db_size,
               'total_bytes': total_bytes + db_size, 'tables': stats, 'shards': inventory,
               'notes': 'No real user personal data; NEVER import into production.'}
    MANIFEST.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(payload, ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    main()
