# Tài liệu Tờ khai

Thư mục này chứa template + audit các tờ khai mà hệ thống xuất.

## Files

- `ct01.doc` — Mẫu CT01 chính thức (Tờ khai thay đổi thông tin cư trú) ban hành kèm Thông tư 66/2023/TT-BCA. Tham chiếu để so sánh field với output PDF do `Backend/app/application/services/ct01_export_service.py` sinh ra.
- `README.md` (file này) — Audit hiện trạng + danh sách field còn thiếu trên từng tờ khai.

## Tờ khai hệ thống đang xuất

| Mã mẫu | Tên | Sinh bởi | Endpoint |
|--------|-----|---------|----------|
| CT01 | Tờ khai thay đổi thông tin cư trú | `ct01_export_service.py` | `GET /residence/declarations/{id}/ct01.pdf` |
| 01/CNKD | Tờ khai thuế hộ kinh doanh, cá nhân kinh doanh | `tax_report_service.py` (`_render_01_tts`) | `GET /tax/declaration/primary.pdf` (khi business_code = 55203/5520/5590) |
| 01/BĐS | Tờ khai cho thuê BĐS | `tax_report_service.py` (same renderer) | `GET /tax/declaration/primary.pdf` (khi business_code = 6810) |
| 01/BK-BĐS | Phụ lục bảng kê cho thuê BĐS | `tax_report_service.py` (same renderer) | `GET /tax/declaration/01-bk-bds.pdf` |
| 01/TKN-CNKD | Tờ khai năm không phát sinh thuế | `tax_report_service.py` (same renderer) | `GET /tax/declaration/01-tkn-cnkd.pdf` |

Tất cả tờ khai thuế hiện dùng chung 1 hàm render (`_render_01_tts`) chỉ thay đổi title + layout chung. Đây là nguồn gốc của hầu hết gap dưới đây.

---

## Audit field — CT01 (Tờ khai cư trú)

### Field code đang điền

| # | Trên mẫu | Source field | Status |
|---|----------|--------------|--------|
| 1 | Họ, chữ đệm và tên (người kê khai) | `customer.full_name` (occupant đầu tiên) | ✓ |
| 2 | Ngày, tháng, năm sinh | `customer.date_of_birth` | ✓ |
| 3 | Giới tính | `customer.gender` | ✓ |
| 4 | Số định danh cá nhân (CCCD) | `customer.cccd` | ✓ |
| 5 | Số điện thoại liên hệ | `customer.phone` | ✓ |
| 6 | Email | `customer.email` | ✓ |
| 7 | Họ tên chủ hộ | `landlord_profile.full_name` | ✓ |
| 8 | Mối quan hệ với chủ hộ | `occupant.relationship_to_host` | ✓ |
| 9 | Số định danh chủ hộ | `landlord_profile.cccd` | ✓ |
| 10 | Nội dung đề nghị | `declaration.notes` (fallback "Đăng ký tạm trú …") | ✓ |
| 11 | Thành viên hộ gia đình | `declaration.occupants[]` | ✓ |

### Field còn thiếu trên CT01

| ⚠ | Trên mẫu | Vấn đề | Source cần thêm |
|---|----------|--------|-----------------|
| 1 | **Kính gửi (cơ quan đăng ký cư trú)** | PDF chỉ render gạch chân `____`, chưa nhận giá trị | Thêm field `target_authority` trên `ResidenceDeclaration` (VD: "Công an xã Đông Anh, TP Hà Nội") |
| 2 | **Địa danh + ngày tháng năm kê khai** | Render `……, ngày 21 tháng 5 năm 2026` với địa danh `……` rỗng | Thêm `place_of_filing` (city) — có thể derive từ `landlord_profile.permanent_address` hoặc `tax_business_province` |
| 3 | **Ngày khai tờ** | Cứng = `date.today()` | Thêm `declaration_date` trên entity nếu cần in lại sau (audit chính xác) |
| 4 | **CCCD ngày cấp / nơi cấp của chủ hộ** | Không hiển thị (CT01 không yêu cầu, nhưng landlord_profile đã có) | OK — bỏ qua nếu mẫu CT01 không cần |
| 5 | **Số điện thoại / email của chủ hộ** | Form thực tế cho phép ghi (mục 5, 6 đôi khi áp cho cả 2 bên) | `landlord_profile.phone/email` — hiện đang dùng cho declarer, chưa hiển thị cho chủ hộ |

---

## Audit field — 01/CNKD (Hộ kinh doanh)

### Field code đang điền

| # | Trên mẫu | Source | Status |
|---|----------|--------|--------|
| 1 | Họ tên người nộp thuế | `landlord_profile.full_name` | ✓ |
| 2 | Địa chỉ | `landlord_profile.permanent_address` (fallback `address`) | ✓ |
| 3 | Cơ quan thuế quản lý | `system_config.tax_authority_name` | ✓ |
| 4 | Mã cơ quan thuế | `system_config.tax_authority_code` | ✓ |
| 5 | Địa điểm kinh doanh | `system_config.tax_business_address` | ✓ |
| 6 | Quận/Huyện kinh doanh | `system_config.tax_business_district` | ✓ |
| 7 | Tỉnh/TP kinh doanh | `system_config.tax_business_province` | ✓ |
| 8 | Loại tờ khai (FIRST/SUPPLEMENT) | `system_config.tax_declaration_kind` | ✓ |
| 9 | Lần bổ sung | `system_config.tax_declaration_supplement_no` | ✓ |
| 10 | Mã ngành | `system_config.tax_business_code` | ✓ |
| 11 | Doanh thu kỳ | tổng từ bills | ✓ |
| 12 | Ngưỡng | `system_config.tax_threshold_vnd` | ✓ |
| 13 | Tỷ lệ GTGT | `tax_profile.vat_rate` (5%) | ✓ |
| 14 | Tỷ lệ TNCN | `tax_profile.pit_rate` (2% / 5%) | ✓ |
| 15 | Cơ sở tính TNCN | `system_config.tax_pit_basis` (EXCESS/FULL) | ✓ |
| 16 | Thuế GTGT phải nộp | `compute_tax()` | ✓ |
| 17 | Thuế TNCN phải nộp | `compute_tax()` | ✓ |
| 18 | Căn cứ pháp lý | `system_config.tax_law_reference` (default TT18/2026) | ✓ |

### Field còn thiếu trên 01/CNKD

| ⚠ | Trên mẫu chính thức | Vấn đề hiện tại | Source cần thêm |
|---|--------------------|------------------|-----------------|
| 1 | **Mã số thuế (MST)** của người nộp thuế | Code hiển thị `MST/CCCD: <cccd>` — gộp 2 field khác nhau. CCCD là định danh, MST mới là mã đăng ký thuế. | Render riêng dòng `MST: landlord_profile.tax_code` và dòng `CCCD: landlord_profile.cccd`. landlord_profile đã có cả 2 field — chỉ cần fix renderer. |
| 2 | **Số điện thoại người nộp thuế** | Không có | `landlord_profile.phone` |
| 3 | **Số fax / email** | Không có | `landlord_profile.email` |
| 4 | **Đại lý thuế (nếu có)**: Tên + MST + Hợp đồng | Không có | Cần model mới `TaxAgent` (optional). Hầu hết hộ KD nhỏ không có → có thể skip nếu config flag bật. |
| 5 | **Chỉ tiêu kê khai dạng mã** `[01]–[05]` | Bảng "II. XÁC ĐỊNH SỐ THUẾ" chưa đánh mã chỉ tiêu chính thức của cơ quan thuế (`[21]`, `[22]`, `[23]`, `[24]`, `[25]`, `[26]`). Mẫu chính thức yêu cầu code chỉ tiêu để máy quét OCR. | Bổ sung cột "Mã chỉ tiêu" trong calc_tbl. |
| 6 | **Cam kết** | Đã có 1 dòng generic, nhưng chưa có `địa danh, ngày … tháng … năm …` ở dòng cam kết | Render dòng "..., ngày dd tháng mm năm yyyy" trước signature block. |
| 7 | **Ô "Tên cơ quan thuế"** ở header | Header chỉ có quốc hiệu, không có ô cơ quan thuế phía trên cùng (theo mẫu). | Thêm header block trái: "Cơ quan thuế: ___ (nơi nộp tờ khai)". |
| 8 | **Lý do bổ sung** khi `tax_declaration_kind=SUPPLEMENT` | Chỉ ghi "Bổ sung lần N", không có textbox lý do. | Thêm `system_config.tax_supplement_reason` (text). |

---

## Audit field — 01/BĐS (Cho thuê BĐS)

Hiện dùng chung renderer với 01/CNKD → có **toàn bộ gap của 01/CNKD** + các gap đặc thù BĐS dưới đây.

| ⚠ | Trên mẫu chính thức | Vấn đề hiện tại |
|---|--------------------|------------------|
| 1 | **Tổng số hợp đồng cho thuê trong kỳ** | Không hiển thị explicit (suy ra từ table size) |
| 2 | **Loại BĐS cho thuê** (đất / nhà / văn phòng / nhà trọ) | Không có. Cần `landlord_profile.property_type` (enum). |
| 3 | **Tổng diện tích cho thuê** trong kỳ (m²) | Không có. Cần `room.area` (đã có sẵn) — chỉ cần SUM trong service. |
| 4 | **Thời điểm bắt đầu cho thuê** | Không có. Suy ra từ `contract.start_date` min. |
| 5 | **Phương thức nộp thuế** (khoán / theo từng lần phát sinh / kỳ tháng-quý) | Không có. Cần config field. |

---

## Audit field — 01/BK-BĐS (Phụ lục bảng kê)

⚠ **Đây là gap nghiêm trọng nhất.** Hiện renderer dùng cùng bảng với 01/CNKD nên BK-BĐS in ra **không đúng mẫu**.

### Bảng hiện tại (sinh bởi `_render_01_tts`)

| STT | HĐ | Phòng | Khách thuê | Doanh thu | VAT pass-through |

### Bảng mẫu chính thức 01/BK-BĐS yêu cầu

| STT | Số HĐ / Ngày HĐ | Tên + CCCD bên thuê | Địa chỉ BĐS cho thuê | Mục đích thuê | Diện tích (m²) | Từ ngày | Đến ngày | Số tháng thuê trong kỳ | Giá thuê / tháng | Doanh thu trong kỳ |

### Field còn thiếu

| ⚠ | Trên mẫu | Source cần thêm |
|---|----------|-----------------|
| 1 | Ngày ký HĐ | `contract.created_date` (đã có) — chỉ cần render |
| 2 | CCCD khách thuê | `customer.cccd` (đã có) — chỉ cần JOIN |
| 3 | Địa chỉ BĐS cho thuê | `landlord_profile.house_address` + `room.room_number` |
| 4 | Mục đích thuê | Cần `contract.purpose` (enum: ở / kinh doanh / khác) — **CHƯA CÓ** |
| 5 | Diện tích | `room.area` (đã có) |
| 6 | Từ ngày / Đến ngày | `contract.start_date` / `contract.end_date` (đã có) |
| 7 | Số tháng thuê trong kỳ | Compute từ overlap giữa kỳ + contract window |
| 8 | Giá thuê / tháng | `contract.deposit` không phải. Cần `contract.rent_amount` hoặc `room.price` (room đã có price) |

### Đề xuất fix

Tách `_render_01_bk_bds` riêng khỏi `_render_01_tts`. Bảng phụ lục có cấu trúc + cột hoàn toàn khác primary form.

---

## Audit field — 01/TKN-CNKD (Tờ khai không phát sinh)

Hiện dùng chung renderer → in ra giống 01/CNKD nhưng đổi title. Vấn đề:

| ⚠ | Trên mẫu | Vấn đề hiện tại |
|---|----------|------------------|
| 1 | **Lý do không phát sinh thuế** (text) | Không có field |
| 2 | **Kỳ kê khai = năm** (không có quarter option) | Code vẫn cho phép quarter param → có thể render sai |
| 3 | **Cam kết không có hoạt động kinh doanh** | Cam kết generic giống 01/CNKD |
| 4 | Bảng kê hợp đồng | KHÔNG nên có trên TKN — vì không phát sinh thuế thì lẽ ra không có bill |

---

## Tóm tắt các field cần thêm vào schema/config

| Field | Loại | Nơi lưu | Dùng cho |
|-------|------|---------|----------|
| `target_authority` | str | `residence_declarations` | CT01 — Kính gửi |
| `place_of_filing` | str | `residence_declarations` (hoặc derive) | CT01 — Địa danh ngày kê khai |
| `declaration_date` | date | `residence_declarations` | CT01 — In lại đúng ngày gốc |
| `tax_supplement_reason` | str | `system_config` | 01/CNKD — Lý do bổ sung |
| `property_type` | enum | `landlord_profile` | 01/BĐS — Loại BĐS |
| `tax_payment_method` | enum | `system_config` | 01/BĐS — Phương thức nộp (khoán/từng lần/kỳ) |
| `contract.purpose` | enum | `contracts` | 01/BK-BĐS — Mục đích thuê |
| `contract.rent_amount` | float | `contracts` | 01/BK-BĐS — Giá thuê/tháng (hiện dùng `room.price`) |
| `no_revenue_reason` | str | runtime param `/tax/declaration/01-tkn-cnkd.pdf?reason=` | 01/TKN-CNKD — Lý do không phát sinh |

## Việc cần làm để render đúng 100% mẫu chính thức

1. **Tách `_render_01_bk_bds`** riêng — cấu trúc bảng khác biệt nhất.
2. **Thêm cột mã chỉ tiêu `[21]`–`[26]`** vào calc_tbl của 01/CNKD + 01/BĐS.
3. **Sửa "MST/CCCD" thành 2 dòng riêng**: MST + CCCD.
4. **Thêm phone/email người nộp thuế** vào info_tbl.
5. **Thêm field `target_authority` + `place_of_filing` + `declaration_date`** cho `residence_declarations` (migration + entity + UI).
6. **Thêm field `contract.purpose` + `contract.rent_amount`** (migration + entity + UI).
7. **Thêm `tax_supplement_reason`** vào `system_config` + UI tab Thuế.
8. **Thêm dòng cam kết** với địa danh + ngày kê khai trước signature block.
9. **Tách `_render_01_tkn_cnkd`** — không render bảng kê, thêm field "lý do không phát sinh".
10. **Lấy ý kiến tax accountant VN** review mẫu trước khi nộp thực tế. Code mới chỉ là *configurable model*, không phải legal opinion.

## Reference

- `Backend/app/application/services/ct01_export_service.py` — CT01 renderer
- `Backend/app/application/services/tax_report_service.py` — All tax forms renderer
- `Backend/app/domain/entities/residence_declaration.py` — CT01 entity
- `Backend/app/domain/entities/landlord_profile.py` — chứa MST + CCCD + địa chỉ
- `Backend/app/infrastructure/database/models/config.py` — system_config với tax fields
