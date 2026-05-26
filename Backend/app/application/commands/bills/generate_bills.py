"""Generate bills command + handler — bulk generate monthly bills for all active contracts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from app.application.services.audit_logger import AuditLogger
from app.application.unit_of_work import IUnitOfWork
from app.application.commands.iot.auto_fill_readings import (
    AutoFillReadingsCommand,
    AutoFillReadingsHandler,
)
from app.domain.entities.bill import Bill, BillDetail
from app.infrastructure.iot.mqtt_service_client import MqttServiceClient


@dataclass
class GenerateBillsCommand:
    month: int
    year: int
    actor_id: int | None = None
    actor_username: str | None = None
    actor_ip: str | None = None


class GenerateBillsHandler:
    def __init__(self, uow: IUnitOfWork, mqtt_client: MqttServiceClient | None = None):
        self.uow = uow
        self.mqtt = mqtt_client

    async def handle(self, cmd: GenerateBillsCommand) -> list[Bill]:
        # Snapshot IoT cumulative into utility_readings before building bills.
        # Keeps raw telemetry in TimescaleDB (source of truth); writes to
        # utility_readings only at bill-cycle close, avoiding duplication.
        if self.mqtt is not None:
            try:
                await AutoFillReadingsHandler(self.uow, self.mqtt).handle(
                    AutoFillReadingsCommand(month=cmd.month, year=cmd.year)
                )
            except Exception as exc:
                # Don't block bill generation if IoT service is unreachable;
                # fall back to manually entered utility_readings.
                print(f"[bills.generate] IoT auto-fill skipped: {exc!r}")

        contracts = await self.uow.contracts.find_all_active()
        config = await self.uow.config.get_config()
        electric_price = config.electric_price if config else 3500
        water_price = config.water_price if config else 15000

        generated = []
        for contract in contracts:
            # Skip if bill already exists
            existing = await self.uow.bills.find_by_contract_month(
                contract.contract_id, cmd.month, cmd.year
            )
            if existing:
                continue

            room = await self.uow.rooms.get(contract.room_id)
            if not room:
                continue

            bill = Bill(
                bill_id=None,
                contract_id=contract.contract_id,
                month=cmd.month,
                year=cmd.year,
                due_date=date(cmd.year, cmd.month, 1) + timedelta(days=35),
            )

            # Room rent
            bill.add_detail(BillDetail(
                detail_id=None, bill_id=None,
                type=BillDetail.TYPE_ROOM,
                description=f"Tiền phòng {room.room_number}",
                quantity=1, unit_price=room.price, amount=room.price,
            ))

            # Utility readings
            reading = await self.uow.utility_readings.find_by_room_month(
                room.room_id, cmd.month, cmd.year
            )
            if reading:
                e_usage = reading.electric_usage
                w_usage = reading.water_usage
                if e_usage > 0:
                    bill.add_detail(BillDetail(
                        detail_id=None, bill_id=None,
                        type=BillDetail.TYPE_ELECTRIC,
                        description="Tiền điện",
                        quantity=e_usage, unit_price=electric_price,
                        amount=e_usage * electric_price,
                    ))
                if w_usage > 0:
                    bill.add_detail(BillDetail(
                        detail_id=None, bill_id=None,
                        type=BillDetail.TYPE_WATER,
                        description="Tiền nước",
                        quantity=w_usage, unit_price=water_price,
                        amount=w_usage * water_price,
                    ))

            # Services — prefer per-room assignments with optional price override.
            # Fall back to the global service list when the room has no explicit
            # room_services rows (preserves legacy behaviour for un-migrated data).
            assignments = await self.uow.services.list_for_room(room.room_id)
            if assignments:
                for a in assignments:
                    price = a.assigned_price if a.assigned_price is not None else a.service.unit_price
                    bill.add_detail(BillDetail(
                        detail_id=None, bill_id=None,
                        type=BillDetail.TYPE_SERVICE,
                        description=a.service.service_name,
                        quantity=1, unit_price=price,
                        amount=price,
                    ))
            else:
                services_list, _ = await self.uow.services.list(page=1, page_size=100)
                for svc in services_list:
                    bill.add_detail(BillDetail(
                        detail_id=None, bill_id=None,
                        type=BillDetail.TYPE_SERVICE,
                        description=svc.service_name,
                        quantity=1, unit_price=svc.unit_price,
                        amount=svc.unit_price,
                    ))

            # Subtotal before VAT pass-through
            subtotal = sum(d.amount for d in bill.details)
            tax_mode = getattr(contract, "tax_mode", "LANDLORD_BEARS") or "LANDLORD_BEARS"
            if tax_mode == "TENANT_PASSTHROUGH" and config and config.tax_vat_rate > 0:
                vat = round(subtotal * config.tax_vat_rate, 0)
                if vat > 0:
                    bill.add_detail(BillDetail(
                        detail_id=None, bill_id=None,
                        type=BillDetail.TYPE_VAT,
                        description=f"VAT {int(config.tax_vat_rate * 100)}% (pass-through)",
                        quantity=1, unit_price=vat, amount=vat,
                    ))

            bill.calculate_total()
            saved = await self.uow.bills.add(bill)
            generated.append(saved)

        await AuditLogger(self.uow).log(
            action="GENERATE_BILLS",
            actor_id=cmd.actor_id, actor_username=cmd.actor_username, actor_ip=cmd.actor_ip,
            target_type="bill",
            description=f"Sinh hàng loạt {len(generated)} hóa đơn kỳ {cmd.month:02d}/{cmd.year}",
        )
        await self.uow.commit()
        return generated
