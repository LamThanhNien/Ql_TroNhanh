"use client";

import { useRef } from "react";
import { Printer } from "lucide-react";
import { Button } from "@/components/ui/button";
import { formatCurrency } from "@/lib/utils";

interface ContractPreviewProps {
  data: {
    contract: {
      contract_id: number;
      start_date: string;
      end_date: string;
      deposit: number;
      duration_months: number;
      note?: string;
    };
    room: {
      room_number: string;
      price: number;
      area?: number;
      address?: string;
    };
    tenant: {
      full_name: string;
      cccd?: string;
      address?: string;
      phone?: string;
    };
    landlord: {
      full_name?: string;
      cccd?: string;
      cccd_issue_date?: string;
      cccd_issue_place?: string;
      address?: string;
      house_address?: string;
    };
  };
}

function numberToVietnamese(n: number): string {
  if (n === 0) return "không";
  const units = ["", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"];
  const teens = ["mười", "mười một", "mười hai", "mười ba", "mười bốn", "mười lăm", "mười sáu", "mười bảy", "mười tám", "mười chín"];

  function readTriple(num: number): string {
    const h = Math.floor(num / 100);
    const t = Math.floor((num % 100) / 10);
    const u = num % 10;
    let result = "";
    if (h > 0) result += units[h] + " trăm ";
    if (t === 1) result += teens[u] + " ";
    else if (t > 1) {
      result += units[t] + " mươi ";
      if (u === 1) result += "mốt ";
      else if (u === 5) result += "lăm ";
      else if (u > 0) result += units[u] + " ";
    } else if (h > 0 && u > 0) {
      result += "lẻ " + units[u] + " ";
    } else if (u > 0) {
      result += units[u] + " ";
    }
    return result.trim();
  }

  const billions = Math.floor(n / 1_000_000_000);
  const millions = Math.floor((n % 1_000_000_000) / 1_000_000);
  const thousands = Math.floor((n % 1_000_000) / 1_000);
  const remainder = n % 1_000;

  let result = "";
  if (billions > 0) result += readTriple(billions) + " tỷ ";
  if (millions > 0) result += readTriple(millions) + " triệu ";
  if (thousands > 0) result += readTriple(thousands) + " nghìn ";
  if (remainder > 0) result += readTriple(remainder);

  return result.trim().charAt(0).toUpperCase() + result.trim().slice(1) + " đồng";
}

function parseDate(dateStr: string) {
  const d = new Date(dateStr);
  return {
    day: d.getDate(),
    month: d.getMonth() + 1,
    year: d.getFullYear(),
  };
}

export function ContractPreview({ data }: ContractPreviewProps) {
  const printRef = useRef<HTMLDivElement>(null);
  const { contract, room, tenant, landlord } = data;
  const startDate = parseDate(contract.start_date);

  const handlePrint = () => {
    const printContent = printRef.current?.innerHTML ?? "";
    const win = window.open("", "_blank", "width=800,height=900");
    if (!win) return;
    win.document.write(`
      <html>
        <head>
          <title>Hợp Đồng Thuê Phòng #${contract.contract_id}</title>
          <style>
            body { font-family: "Times New Roman", serif; font-size: 13pt; color: #000; padding: 40px 60px; line-height: 1.8; }
            .center { text-align: center; }
            .bold { font-weight: bold; }
            .underline { text-decoration: underline; }
            .section-title { font-weight: bold; margin-top: 16px; margin-bottom: 4px; }
            .field { display: inline-block; min-width: 120px; border-bottom: 1px dotted #555; }
            table { width: 100%; border-collapse: collapse; margin: 12px 0; }
            th, td { border: 1px solid #000; padding: 6px 10px; text-align: center; font-size: 12pt; }
            th { background: #f0f0f0; font-weight: bold; }
            .signatures { display: flex; justify-content: space-between; margin-top: 40px; }
            .sig-block { text-align: center; width: 45%; }
            .sig-block .name { font-weight: bold; margin-top: 4px; }
          </style>
        </head>
        <body>${printContent}</body>
      </html>
    `);
    win.document.close();
    win.focus();
    win.print();
    win.close();
  };

  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <Button variant="outline" onClick={handlePrint}>
          <Printer className="mr-2 h-4 w-4" />
          In / Tải PDF
        </Button>
      </div>

      <div
        ref={printRef}
        className="rounded-lg border bg-white text-black p-8 font-serif text-sm leading-relaxed dark:bg-white dark:text-black"
        style={{ fontFamily: '"Times New Roman", Times, serif' }}
      >
        {/* Header */}
        <div className="text-center mb-6">
          <p className="font-bold text-base">CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM</p>
          <p className="font-bold underline">Độc lập – Tự do – Hạnh phúc</p>
          <p className="mt-6 font-bold text-lg">HỢP ĐỒNG THUÊ PHÒNG TRỌ</p>
          <p className="mt-4 italic">
            Hôm nay, ngày <span className="font-semibold">{startDate.day}</span> tháng{" "}
            <span className="font-semibold">{startDate.month}</span> năm{" "}
            <span className="font-semibold">{startDate.year}</span>, tại căn nhà số{" "}
            <span className="font-semibold">{landlord.house_address || "........................."}</span>. Chúng tôi ký tên dưới đây gồm có:
          </p>
        </div>

        {/* Party A */}
        <div className="mb-4">
          <p className="font-bold">BÊN CHO THUÊ PHÒNG TRỌ (gọi tắt là Bên A):</p>
          <p className="mt-1">
            Ông/bà: <span className="font-semibold">{landlord.full_name || "..................................."}</span>
          </p>
          <p>
            CMND/CCCD số: <span className="font-semibold">{landlord.cccd || "....................."}</span>
            &nbsp; cấp ngày: <span className="font-semibold">{landlord.cccd_issue_date || "..................."}</span>
            &nbsp; nơi cấp: <span className="font-semibold">{landlord.cccd_issue_place || "..................."}</span>
          </p>
          <p>
            Thường trú tại: <span className="font-semibold">{landlord.address || "................................................................................................."}</span>
          </p>
        </div>

        {/* Party B */}
        <div className="mb-4">
          <p className="font-bold">BÊN THUÊ PHÒNG TRỌ (gọi tắt là Bên B):</p>
          <p className="mt-1">
            Ông/bà: <span className="font-semibold">{tenant.full_name || "..................................."}</span>
          </p>
          <p>
            CMND/CCCD số: <span className="font-semibold">{tenant.cccd || "....................."}</span>
            &nbsp; cấp ngày: <span className="font-semibold">...........................</span>
            &nbsp; nơi cấp: <span className="font-semibold">...........................</span>
          </p>
          <p>
            Thường trú tại: <span className="font-semibold">{tenant.address || "................................................................................................."}</span>
          </p>
        </div>

        <p className="italic font-semibold mb-4">Sau khi thỏa thuận, hai bên thống nhất như sau:</p>

        {/* Section 1 */}
        <div className="mb-4">
          <p className="font-bold">1. Nội dung thuê phòng trọ</p>
          <p className="mt-1">
            Bên A cho Bên B thuê 01 phòng trọ số{" "}
            <span className="font-semibold">{room.room_number}</span> tại căn nhà số{" "}
            <span className="font-semibold">{landlord.house_address || "..................................."}</span>{" "}
            Với thời hạn là: <span className="font-semibold">{contract.duration_months}</span> tháng, giá thuê:{" "}
            <span className="font-semibold">{formatCurrency(room.price)}</span> đồng (Bằng chữ:{" "}
            <span className="font-semibold">{numberToVietnamese(room.price)}</span>). Chưa bao gồm chi phí: điện sinh hoạt, nước.
          </p>
        </div>

        {/* Section 2 */}
        <div className="mb-4">
          <p className="font-bold">2. Trách nhiệm Bên A</p>
          <p className="mt-1">Đảm bảo căn nhà cho thuê không có tranh chấp, khiếu kiện.</p>
          <p>Đăng ký với chính quyền địa phương về thủ tục cho thuê phòng trọ.</p>
        </div>

        {/* Section 3 */}
        <div className="mb-4">
          <p className="font-bold">3. Trách nhiệm Bên B</p>
          <p className="mt-1">
            Đặt cọc với số tiền là{" "}
            <span className="font-semibold">{formatCurrency(contract.deposit)}</span> đồng (Bằng chữ:{" "}
            <span className="font-semibold">{numberToVietnamese(contract.deposit)}</span>), thanh toán tiền thuê phòng hàng tháng + tiền điện + nước.
          </p>
          <p>
            Đảm bảo các thiết bị và sửa chữa các hư hỏng trong phòng trong khi sử dụng. Nếu không sửa chữa thì khi trả phòng, bên A sẽ trừ vào tiền đặt cọc, giá trị cụ thể được tính theo giá thị trường.
          </p>
          <p>
            Chỉ sử dụng phòng trọ vào mục đích ở, với số lượng tối đa không quá 04 người (kể cả trẻ em); không chứa các thiết bị gây cháy nổ, hàng cấm... cung cấp giấy tờ tùy thân để đăng ký tạm trú theo quy định, giữ gìn an ninh trật tự, nếp sống văn hóa đô thị.
          </p>
          <p>
            Không được tự ý cải tạo kiến trúc phòng hoặc trang trí ảnh hưởng tới tường, cột, nền... Nếu có nhu cầu trên phải trao đổi với bên A để được thống nhất.
          </p>
        </div>

        {/* Section 4 */}
        <div className="mb-6">
          <p className="font-bold">4. Điều khoản thực hiện</p>
          <p className="mt-1">
            Hai bên nghiêm túc thực hiện những quy định trên trong thời hạn cho thuê, nếu bên A lấy phòng phải báo cho bên B ít nhất 01 tháng, hoặc ngược lại.
          </p>
          <p>
            Sau thời hạn cho thuê <span className="font-semibold">{contract.duration_months}</span> tháng nếu bên B có nhu cầu hai bên tiếp tục thương lượng giá thuê để gia hạn hợp đồng.
          </p>
        </div>

        {/* Renewal table */}
        <table>
          <thead>
            <tr>
              <th>Số lần gia hạn</th>
              <th>Thời gian gia hạn (tháng)</th>
              <th>Từ ngày</th>
              <th>Đến ngày</th>
              <th>Giá thuê/tháng</th>
              <th>Ký tên</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>1</td>
              <td>&nbsp;</td>
              <td>&nbsp;</td>
              <td>&nbsp;</td>
              <td>&nbsp;</td>
              <td>&nbsp;</td>
            </tr>
            <tr>
              <td>2</td>
              <td>&nbsp;</td>
              <td>&nbsp;</td>
              <td>&nbsp;</td>
              <td>&nbsp;</td>
              <td>&nbsp;</td>
            </tr>
          </tbody>
        </table>

        {/* Signatures */}
        <div className="flex justify-between mt-10">
          <div className="text-center w-2/5">
            <p className="font-bold">Bên B</p>
            <p className="italic text-sm">(Ký, ghi rõ họ tên)</p>
            <div className="mt-16">
              <p className="font-semibold border-t border-black inline-block px-4 pt-1">
                {tenant.full_name}
              </p>
            </div>
          </div>
          <div className="text-center w-2/5">
            <p className="font-bold">Bên A</p>
            <p className="italic text-sm">(Ký, ghi rõ họ tên)</p>
            <div className="mt-16">
              <p className="font-semibold border-t border-black inline-block px-4 pt-1">
                {landlord.full_name || ""}
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
