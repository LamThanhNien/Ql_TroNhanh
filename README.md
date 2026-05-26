# QuanLyTro — Hệ Quản Lý Nhà Trọ

Full-stack SaaS quản lý nhà trọ Việt Nam. Backend FastAPI (clean architecture + CQRS), frontend Next.js 16 (App Router + shadcn/ui), IoT stack MQTT + TimescaleDB với anomaly detection.

## Tính năng chính

### Quản lý cốt lõi
- **Tài khoản + phân quyền**: Admin (role 0), Landlord (1), Tenant (2). JWT access/refresh, `must_change_password` flow.
- **Phòng & hợp đồng**: vòng đời Draft → Landlord Signed → Active → Ended/Cancelled, OTP ký điện tử (pyotp).
- **Hóa đơn**: sinh tự động hàng tháng (tiền phòng + điện + nước + dịch vụ), VietQR payment, SePay webhook auto-reconcile, export CSV/PDF đơn lẻ + hàng loạt.
- **IoT điện/nước**: ESP32 → MQTT → TimescaleDB, auto-fill utility readings vào bill cycle, anomaly scoring.
- **CCCD QR scanner**: quét CCCD front-side (html5-qrcode) → auto-fill khách thuê.

### Tính năng mở rộng (VN 2026)
- **Xem người cùng thuê** (`/tenant/roommates`): tenant thấy người cùng phòng, privacy (phone mask, chỉ năm sinh).
- **Tạm trú tạm vắng CT01** (`/residence`): landlord thêm khách từ danh sách → toggle "đã đăng ký" → finalize → tự sinh PDF mẫu CT01 (Thông tư 55/2021/TT-BCA) cho công an phường. Tenant view trạng thái tại `/tenant/residence`.
- **Tự động thuế 2026** (`/tax`): Luật GTGT 48/2024 + Luật TNCN 2025 (hiệu lực 01/01/2026). Ngưỡng 500 triệu VND/năm, GTGT 5% × doanh thu + TNCN 5% × (doanh thu − 500tr). Dashboard doanh thu YTD + progress bar ngưỡng + cảnh báo near/over threshold + tải tờ khai 01/TTS-CNKD PDF + CSV doanh thu.
- **Pass-through VAT mỗi hợp đồng**: `tax_mode = LANDLORD_BEARS | TENANT_PASSTHROUGH`. Khi pass-through, bill generator tự thêm dòng "VAT 5%" vào hóa đơn tenant.

## Tech Stack

| Tầng | Công nghệ |
|---|---|
| Backend | Python 3.10+, FastAPI 0.115, SQLAlchemy 2.0 async, asyncpg, Alembic 1.14, ReportLab 4.2, slowapi, pyotp |
| Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind v4, shadcn/ui (Radix), TanStack Query 5, React Hook Form + Zod, html5-qrcode |
| Database | PostgreSQL 16 (main), PostgreSQL 16 + TimescaleDB (IoT telemetry) |
| IoT | Mosquitto MQTT broker, Flask control API (port 5000), ESP32 firmware (Arduino framework) |
| Tests | pytest, pytest-asyncio (backend) · Playwright (frontend E2E) |

## Kiến trúc Backend (Clean Architecture)

```
app/
  domain/                 # Pure business logic, no framework deps
    entities/             # Bill, Contract, Room, ResidenceDeclaration, ...
    value_objects/        # DateRange, Money
    events/               # Domain events (ContractSigned, BillPaid, ...)
    repositories/         # Repository interfaces (IBillRepository, ...)
  application/            # Use cases
    commands/             # Write-side (CreateContractCommand + Handler)
    queries/              # Read-side (GetMyRoomQuery + Handler)
    services/             # Cross-cutting services (BillExportService, TaxReportService, Ct01ExportService, OTPService)
    unit_of_work.py       # IUnitOfWork — transaction boundary
  infrastructure/
    database/
      models/             # SQLAlchemy ORM models
      repositories/       # SQLAlchemy implementations of domain interfaces
      unit_of_work.py     # SqlAlchemyUnitOfWork
    iot/                  # MQTT service client
    notifications/        # SMS notifier stub
  api/
    routers/              # Thin FastAPI routers: tenant, bills, contracts, residence, tax, iot, ...
    dependencies.py       # get_uow, get_current_user, require_role
  main.py                 # FastAPI app factory + lifespan (runs Alembic on startup)
```

Mọi API route delegate vào 1 Handler (command hay query). Router không chạm ORM trực tiếp — chỉ đi qua `IUnitOfWork.repo.method()`.

## Prerequisites

| Tool | Version | Cài |
|---|---|---|
| Python | ≥ 3.10 | https://www.python.org/downloads |
| Node.js | ≥ 18 (khuyến nghị 20 LTS) | https://nodejs.org |
| npm | ≥ 9 | đi kèm Node |
| Docker Desktop | ≥ 24 | https://docker.com/products/docker-desktop (cho DB + IoT) |
| PostgreSQL client (tuỳ chọn) | ≥ 16 | để psql vào DB |

Windows có launcher tự cài Python 3.11 + Node LTS qua `winget` nếu thiếu.

## Run — 3 cách

### Cách 1: Docker Compose (khuyến nghị, ít lỗi nhất)

Stack duy nhất cho tất cả: main DB, IoT DB, MQTT broker, backend, frontend.

```bash
# 1. Tạo env file
cp .env.dev.example .env.dev

# 2. Sửa SECRET_KEY thành chuỗi ngẫu nhiên ≥ 32 ký tự
#    python -c "import secrets; print(secrets.token_hex(32))"

# 3. Build + start
docker compose --env-file .env.dev up -d --build

# 4. Xem log
docker compose logs -f main-backend
```

Truy cập:
- Frontend: http://localhost:3000
- Backend API + docs: http://localhost:8001/docs
- IoT control API: http://localhost:5000
- Main DB: `localhost:5432` (user/pass từ `.env.dev`)
- IoT TimescaleDB: `localhost:5433`

Alembic migrations chạy tự động trong lifespan hook khi backend khởi động.

Tắt stack:
```bash
docker compose --env-file .env.dev down         # keep data
docker compose --env-file .env.dev down -v      # wipe DB volumes
```

### Cách 2: Windows one-click launcher

```bat
run-project.bat
```

Launcher:
1. Check + winget install Python/Node nếu thiếu
2. `pip install -r Backend/requirements.txt`
3. Copy `Backend/.env.example` → `Backend/.env` nếu thiếu
4. `npm install` trong `Frontend/`
5. Mở 2 terminal: backend (port 8001) + frontend (port 3000)
6. Nếu `services/mqtt-broker/.env` tồn tại → mở thêm terminal thứ 3 cho IoT (port 5000)

Launcher **không** tự start DB — bạn phải có PostgreSQL chạy sẵn (local hoặc Docker).

Preview mà không chạy:
```powershell
powershell -ExecutionPolicy Bypass -File run-project.ps1 -DryRun
```

### Cách 3: Chạy từng phần thủ công

#### 3a. PostgreSQL

Cần PostgreSQL 16 chạy tại `localhost:5432`. Tạo database + user:

```sql
CREATE USER quanlytro WITH PASSWORD 'quanlytro_dev';
CREATE DATABASE quanlytro OWNER quanlytro;
GRANT ALL PRIVILEGES ON DATABASE quanlytro TO quanlytro;
```

Hoặc chạy bằng Docker:
```bash
docker run -d --name qltro-db \
  -e POSTGRES_DB=quanlytro \
  -e POSTGRES_USER=quanlytro \
  -e POSTGRES_PASSWORD=quanlytro_dev \
  -p 5432:5432 postgres:16-alpine
```

#### 3b. Backend

```bash
cd Backend

# Virtual env
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

pip install -r requirements.txt

# Env file
cp .env.example .env
# Sửa DATABASE_URL + SECRET_KEY

# Chạy migrations (lifespan tự chạy, nhưng chạy tay cũng được)
python -m alembic upgrade head

# Start
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

Bootstrap admin tự tạo lần đầu khởi động (username `admin`, password `admin`, bắt buộc đổi ngay lần đăng nhập đầu tiên).

Seed dữ liệu mẫu (tuỳ chọn):
```bash
python seed_data.py
```

API docs: http://127.0.0.1:8001/docs

#### 3c. Frontend

```bash
cd Frontend
npm install

# Tuỳ chọn: tạo .env.local để override NEXT_PUBLIC_API_URL
# echo "NEXT_PUBLIC_API_URL=http://localhost:8001" > .env.local

npm run dev
```

Frontend dùng Next.js rewrites: `/api/v1/*` → backend `http://localhost:8001/api/v1/*`. Không cần CORS config ở dev.

Truy cập: http://localhost:3000

#### 3d. IoT / MQTT broker (tuỳ chọn)

```bash
cd services/mqtt-broker
cp .env.example .env
# Sửa DATABASE_URL trỏ về TimescaleDB

# Start TimescaleDB
docker compose -f docker-compose.timescaledb.yml up -d

pip install -r requirements.txt
alembic upgrade head

cd backend
python run.py
```

Control API: http://localhost:5000. Mosquitto listens `1883` (TCP).

Simulator thay cho ESP32 thật:
```bash
python services/mqtt-broker/simulate_mqtt.py
```

ESP32 thật: flash `services/mqtt-broker/Code_esp32/Esp32demo/`, set `USE_PROD 0`, sửa `config.dev.h` `MQTT_HOST` = LAN IP của laptop.

## Env Reference

### `Backend/.env`
| Key | Ví dụ | Ghi chú |
|---|---|---|
| `DATABASE_URL` | `postgresql+asyncpg://quanlytro:quanlytro_dev@localhost:5432/quanlytro` | Phải dùng driver `asyncpg` |
| `SECRET_KEY` | 64-hex random | JWT signing, ≥ 32 ký tự |
| `JWT_ALGORITHM` | `HS256` | |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | |
| `REFRESH_TOKEN_EXPIRE_DAYS` | `7` | |
| `UPLOAD_DIR` | `uploads` | Ảnh phòng, CT01 PDF, 01/TTS PDF |
| `MQTT_SERVICE_URL` | `http://mqtt-broker:5000` | Backend → IoT control API |

### Root `.env.dev` (cho Docker Compose)
| Key | Ghi chú |
|---|---|
| `MAIN_DB_NAME/USER/PASSWORD/URL` | Main PostgreSQL |
| `IOT_DB_NAME/USER/PASSWORD/URL` | TimescaleDB (`postgresql+psycopg2://...`) |
| `SECRET_KEY` | JWT |
| `NEXT_PUBLIC_API_URL` | Frontend → backend URL |
| `REQUIRE_MQTT_AUTH` | `false` dev, `true` prod |

### `Frontend/.env.local` (tuỳ chọn)
| Key | Ví dụ |
|---|---|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8001` |

## Default Account

| Username | Password | Role |
|---|---|---|
| admin | admin | Admin (role 0) |

Lần đầu login → bắt buộc đổi password. Tạo tài khoản landlord/tenant qua trang Admin → Accounts.

## Chạy tests

### Backend
```bash
cd Backend
python -m pytest -v                          # toàn bộ
python -m pytest tests/unit/ -v              # chỉ unit
python -m pytest tests/unit/test_tax_compute.py -v     # 1 file
```

Coverage hiện tại: accounts, rooms, contracts (lifecycle + entity), bills + payments, SePay webhook, utilities, services, notifications, dashboard, landlord profile, config, VietQR utils, **tax compute (VN 2026)**, **residence declaration lifecycle**, **roommate masking**.

### Frontend E2E (Playwright)
```bash
cd Frontend
npm run test:e2e          # headless
npm run test:e2e:ui       # UI mode
npm run test:e2e:headed   # thấy browser
```

## Build production

### Backend
Dùng `Backend/Dockerfile` hoặc:
```bash
cd Backend
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --workers 4
```

### Frontend
```bash
cd Frontend
npm run build
npm start           # port 3000
```

### Prod deploy (Dokploy)
Repo target: `qltro.online`. Workflow:
1. Dev: `docker compose --env-file .env.dev up -d --build`
2. Smoke test: `./scripts/smoke-test.sh`
3. Promote: `PROD_REPO=/path/to/quanlytro-prod ./scripts/promote-to-prod.sh`
4. Dokploy webhook pull + rebuild.

Prod overrides:
- `docker-compose.prod.yml`
- Env từ Dokploy UI (không commit)
- MQTT host: `mqtt.qltro.online:1883`, `REQUIRE_MQTT_AUTH=true`
- Frontend: `https://qltro.online`, backend: `https://qltro.online/api`

IoT onboarding (prod):
```bash
docker exec mqtt_broker python -m cli.seed_credential \
  --device-id D001 \
  --username esp32-d001 \
  --password "<strong-random>"
```
Flash ESP32 `config.prod.h` với MQTT_USER/PASS/DEVICE_ID tương ứng, `USE_PROD 1`. Revoke: set `revoked_at` trong bảng `mqtt_credentials`.

## Troubleshooting

| Triệu chứng | Nguyên nhân | Fix |
|---|---|---|
| `ModuleNotFoundError: app` | Chạy uvicorn sai thư mục | `cd Backend` trước khi chạy |
| Backend crash `asyncpg.InvalidPasswordError` | `DATABASE_URL` sai pass | Kiểm `Backend/.env` khớp Postgres |
| `alembic.util.CommandError: Can't locate revision` | DB có tables nhưng không có `alembic_version` | `alembic stamp head` rồi `alembic upgrade head` |
| Font tiếng Việt PDF bị mất dấu | Hệ thống thiếu DejaVuSans/Arial | Cài `fonts-dejavu-core` (Linux) hoặc chạy trên Windows (Arial có sẵn) |
| Frontend `ECONNREFUSED localhost:8001` | Backend chưa chạy | Start backend trước |
| CORS error | Gọi thẳng `http://localhost:8001` thay vì qua rewrite | Dùng `/api/v1/*` từ frontend |
| `psycopg2` import error (IoT) | Thiếu `libpq` | Linux: `apt install libpq-dev`; macOS: `brew install postgresql` |
| Tenant login xong bị redirect liên tục | `must_change_password=1` nhưng không chuyển trang | Đến `/change-password` đổi trước |
| MQTT broker không nhận kết nối ESP32 | Firewall chặn port 1883 | Mở inbound 1883; dev đặt `REQUIRE_MQTT_AUTH=false` |
| Migration mới không áp dụng | Lifespan chạy tự động chỉ khi start sạch | Chạy tay: `python -m alembic upgrade head` |
| `TaxReportService` số liệu = 0 | Bills cũ chưa có `subtotal_amount` | Service tự fallback `total_amount − vat_amount`; sinh bill mới sau migration |

## Project Structure

```
QuanLyTro/
├── Backend/                        # FastAPI + SQLAlchemy async + PostgreSQL
│   ├── app/
│   │   ├── main.py                 # App factory + lifespan (auto-migrate)
│   │   ├── domain/                 # Entities, VOs, events, repo interfaces
│   │   │   └── entities/           # Bill, Contract, Room, ResidenceDeclaration, ...
│   │   ├── application/
│   │   │   ├── commands/           # Write handlers (generate_bills, create_contract, residence/*)
│   │   │   ├── queries/            # Read handlers (get_my_roommates, residence/*)
│   │   │   ├── services/           # BillExportService, Ct01ExportService, TaxReportService
│   │   │   └── unit_of_work.py     # IUnitOfWork
│   │   ├── infrastructure/
│   │   │   ├── database/           # ORM models + SqlAlchemy repos + UoW impl
│   │   │   └── iot/                # MQTT service client
│   │   └── api/routers/            # tenant, bills, contracts, residence, tax, iot, ...
│   ├── alembic/versions/           # Migrations
│   ├── tests/                      # pytest (unit + integration)
│   ├── requirements.txt
│   └── .env.example
├── Frontend/                       # Next.js 16 + TS + Tailwind v4 + shadcn/ui
│   ├── app/
│   │   ├── (auth)/                 # Login, change-password
│   │   ├── (dashboard)/            # Admin + Landlord: rooms, bills, residence, tax, ...
│   │   └── tenant/                 # Tenant portal: bills, roommates, residence, requests, ...
│   ├── components/{layout,shared,ui}
│   ├── features/                   # Feature modules (contracts, bills, residence, tax, ...)
│   ├── lib/                        # auth, api client, utils
│   ├── e2e/                        # Playwright specs
│   └── package.json
├── services/
│   └── mqtt-broker/                # Flask control API + TimescaleDB + anomaly detection
│       ├── backend/
│       ├── Code_esp32/Esp32demo/   # ESP32 firmware
│       ├── simulate_mqtt.py        # Simulator
│       └── requirements.txt
├── docker-compose.yml              # Dev stack
├── .env.dev.example
├── run-project.bat                 # Windows launcher
├── run-project.ps1
└── seed_data.py
```

## Căn cứ pháp lý (Tax 2026)

- **Luật Thuế GTGT 48/2024/QH15** (hiệu lực 01/01/2026)
- **Luật Thuế TNCN 2025** (hiệu lực 01/01/2026)
- **Thông tư 40/2021/TT-BTC** (sửa đổi 2025) — mẫu 01/TTS-CNKD
- **Thông tư 55/2021/TT-BCA** — mẫu CT01 (tạm trú tạm vắng)

Công thức: nếu doanh thu năm > 500tr → GTGT = 5% × doanh thu + TNCN = 5% × (doanh thu − 500tr). Dưới ngưỡng: miễn. Bắt buộc kê khai tự nộp (không còn khoán), bỏ lệ phí môn bài.

## License

Proprietary — internal project.
