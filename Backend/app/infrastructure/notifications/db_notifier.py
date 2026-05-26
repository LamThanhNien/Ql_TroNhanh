"""Database notifier — creates notification records in the DB via UoW."""

from __future__ import annotations

from app.application.unit_of_work import IUnitOfWork
from app.domain.entities.notification import Notification


class DbNotifier:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow

    async def notify(
        self,
        receiver_id: int,
        title: str,
        content: str,
        type: int = 0,
        reference_id: int | None = None,
        sender_id: int | None = None,
    ) -> Notification:
        notif = Notification(
            notification_id=None,
            receiver_id=receiver_id,
            title=title,
            content=content,
            type=type,
            sender_id=sender_id,
            reference_id=reference_id,
        )
        return await self.uow.notifications.add(notif)

    async def notify_tenant_bill(self, account_id: int, month: int, year: int, total: float, bill_id: int):
        await self.notify(
            account_id,
            title=f"Hóa đơn tháng {month}/{year} đã sẵn sàng",
            content=f"Hóa đơn tháng {month}/{year} của bạn đã sẵn sàng. Tổng: {total:,.0f} VNĐ",
            type=1, reference_id=bill_id,
        )

    async def notify_contract_sign_request(self, account_id: int, contract_id: int, room_number: str):
        await self.notify(
            account_id,
            title="Yêu cầu ký hợp đồng",
            content=f"Hợp đồng phòng {room_number} đang chờ bạn ký. Vui lòng kiểm tra và ký hợp đồng.",
            type=2, reference_id=contract_id,
        )

    async def notify_contract_signed(self, account_id: int, contract_id: int, room_number: str):
        await self.notify(
            account_id,
            title="Hợp đồng đã được ký thành công",
            content=f"Hợp đồng phòng {room_number} đã được cả hai bên ký thành công.",
            type=2, reference_id=contract_id,
        )

    async def notify_welcome(self, account_id: int, room_number: str):
        await self.notify(
            account_id,
            title="Chào mừng bạn đến nhà trọ!",
            content=f"Chào mừng bạn đến phòng {room_number}. Chúc bạn có trải nghiệm tốt!",
            type=0,
        )

    async def broadcast(self, accounts: list, title: str, content: str, type: int, sender_id: int | None):
        count = 0
        for account in accounts:
            await self.notify(
                receiver_id=account.account_id,
                title=title,
                content=content,
                type=type,
                sender_id=sender_id,
            )
            count += 1
        return count
