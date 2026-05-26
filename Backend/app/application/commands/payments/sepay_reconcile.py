from __future__ import annotations

import re
from dataclasses import dataclass

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.payment import Payment

# Pattern: "PHONG {room_number} T{MM}/{YYYY}"
_CONTENT_RE = re.compile(
    r"PHONG\s+(\S+)\s+T(\d{2})/(\d{4})",
    re.IGNORECASE,
)


@dataclass
class SePayReconcileCommand:
    transfer_type: str | None
    content: str | None
    transfer_amount: float | None
    reference_code: str | None
    transaction_id: int | None


@dataclass
class SePayReconcileResult:
    ok: bool
    message: str


class SePayReconcileHandler:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def handle(self, cmd: SePayReconcileCommand) -> SePayReconcileResult:
        if cmd.transfer_type != "in":
            return SePayReconcileResult(True, "Đã bỏ qua giao dịch không phải tiền vào")

        # Idempotency: SePay docs state `id` is stable across retries/replays.
        # https://developer.sepay.vn/vi/sepay-webhooks/tich-hop-webhook
        # Check before any DB write so a retried webhook is a no-op.
        if cmd.transaction_id is not None:
            existing = await self.uow.payments.find_by_sepay_tx_id(cmd.transaction_id)
            if existing is not None:
                return SePayReconcileResult(
                    True,
                    f"Giao dịch SePay #{cmd.transaction_id} đã được đối soát trước đó",
                )

        if not cmd.content:
            return SePayReconcileResult(True, "Không có nội dung chuyển khoản để đối chiếu")

        match = _CONTENT_RE.search(cmd.content.upper())
        if not match:
            return SePayReconcileResult(True, "Nội dung chuyển khoản không đúng định dạng đối chiếu")

        room_number, month_str, year_str = match.group(1), match.group(2), match.group(3)
        month, year = int(month_str), int(year_str)

        room = await self.uow.rooms.find_by_number(room_number)
        if not room:
            return SePayReconcileResult(True, f"Không tìm thấy phòng {room_number}")

        contract = await self.uow.contracts.find_active_by_room(room.room_id)
        if not contract:
            return SePayReconcileResult(True, "Không tìm thấy hợp đồng đang hiệu lực cho phòng này")

        bill = await self.uow.bills.find_unpaid_by_contract_month(contract.contract_id, month, year)
        if not bill:
            return SePayReconcileResult(True, "Không tìm thấy hóa đơn chưa thanh toán cho kỳ này")

        bill.paid = 1
        await self.uow.bills.update(bill)
        saved_pay = await self.uow.payments.add(Payment(
            payment_id=None,
            bill_id=bill.bill_id,
            amount_paid=cmd.transfer_amount or 0,
            payment_method="Chuyển khoản VietQR",
            status=1,
            transaction_ref=cmd.reference_code or str(cmd.transaction_id or ""),
            sepay_tx_id=cmd.transaction_id,
            note=cmd.content,
        ))
        await AuditLogger(self.uow).log(
            action="SEPAY_RECONCILE",
            actor_id=None, actor_username="sepay-webhook", actor_ip=None,
            target_type="payment", target_id=saved_pay.payment_id,
            description=f"Đối soát SePay: phòng {room_number} kỳ {month:02d}/{year}, "
                        f"số tiền {(cmd.transfer_amount or 0):,.0f}đ (ref {cmd.reference_code})",
        )
        await self.uow.commit()
        return SePayReconcileResult(
            True,
            f"Đã ghi nhận thanh toán cho phòng {room_number} tháng {month}/{year}",
        )
