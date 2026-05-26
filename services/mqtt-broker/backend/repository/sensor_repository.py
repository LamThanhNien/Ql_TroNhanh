from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import func, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from database.orm_models import DeviceCumulative, SensorReading, format_utc_timestamp


def _ensure_utc(value: Optional[datetime]) -> datetime:
    if value is None:
        return datetime.now(timezone.utc)
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _to_float(value):
    return float(value) if value is not None else 0.0


def _apply_total_or_delta(
    current: Decimal,
    incoming_total: Optional[Decimal],
    delta: Decimal,
) -> Decimal:
    """Update a cumulative counter from an incoming reading.

    Devices report `electricity_total` / `water_total` as their internal absolute
    counter. Some firmware (e.g. ESP32 demo without NVS persistence) resets that
    counter to 0 after reboot/disconnect, so blindly overwriting the stored
    cumulative would erase real consumption. Treat any incoming total smaller
    than the stored cumulative as a device reset and fall back to delta-add.
    """
    current_dec = Decimal(str(current or 0))
    if incoming_total is None:
        return current_dec + delta
    incoming_dec = Decimal(str(incoming_total))
    if incoming_dec < current_dec:
        return current_dec + delta
    return incoming_dec


def get_or_create_cumulative(session, device_id: str) -> DeviceCumulative:
    row = session.get(DeviceCumulative, device_id)
    if row is None:
        row = DeviceCumulative(
            device_id=device_id,
            cumulative_electricity=Decimal("0"),
            cumulative_water=Decimal("0"),
            last_electricity=Decimal("0"),
            last_water=Decimal("0"),
            updated_at=datetime.now(timezone.utc),
        )
        session.add(row)
        session.flush()
    return row


def save_reading(
    session,
    device_id: str,
    electricity_delta: Decimal,
    water_delta: Decimal,
    message_id: str,
    timestamp: Optional[datetime] = None,
    electricity_total: Optional[Decimal] = None,
    water_total: Optional[Decimal] = None,
    return_status: bool = False,
):
    ts = _ensure_utc(timestamp)
    e_delta = max(electricity_delta, Decimal("0"))
    w_delta = max(water_delta, Decimal("0"))

    try:
        reading = SensorReading(
            device_id=device_id,
            message_id=message_id,
            electricity_delta=e_delta,
            water_delta=w_delta,
            electricity_total=electricity_total,
            water_total=water_total,
            time=ts,
        )
        session.add(reading)

        cum = get_or_create_cumulative(session, device_id)
        cum.cumulative_electricity = _apply_total_or_delta(
            cum.cumulative_electricity, electricity_total, e_delta
        )
        cum.cumulative_water = _apply_total_or_delta(
            cum.cumulative_water, water_total, w_delta
        )
        cum.last_electricity = e_delta
        cum.last_water = w_delta
        cum.updated_at = ts

        session.commit()
        print(f"[DB] Saved to DB: device={device_id} e_delta={e_delta} w_delta={w_delta} msg_id={message_id}")
        return "saved" if return_status else True
    except IntegrityError:
        session.rollback()
        print(f"[DB][WARN] Duplicate reading ignored: {message_id}")
        return "duplicate" if return_status else False
    except SQLAlchemyError as exc:
        session.rollback()
        print(f"[DB][ERROR] save_reading failed for {device_id}: {exc}")
        return "failed" if return_status else False


def save_readings_batch(session, records: list) -> dict:
    if not records:
        return {"saved": 0, "duplicates": 0, "failed": 0, "statuses": {}}

    saved = 0
    duplicates = 0
    failed = 0
    statuses = {}

    try:
        for record in records:
            device_id = record["device_id"]
            e_delta = max(record["e"], Decimal("0"))
            w_delta = max(record["w"], Decimal("0"))
            ts = _ensure_utc(record.get("ts"))

            session.add(
                SensorReading(
                    device_id=device_id,
                    message_id=record["message_id"],
                    electricity_delta=e_delta,
                    water_delta=w_delta,
                    electricity_total=record.get("e_total"),
                    water_total=record.get("w_total"),
                    time=ts,
                )
            )

            cum = get_or_create_cumulative(session, device_id)
            cum.cumulative_electricity = _apply_total_or_delta(
                cum.cumulative_electricity, record.get("e_total"), e_delta
            )
            cum.cumulative_water = _apply_total_or_delta(
                cum.cumulative_water, record.get("w_total"), w_delta
            )
            cum.last_electricity = e_delta
            cum.last_water = w_delta
            cum.updated_at = ts

        session.commit()
        saved = len(records)
        for record in records:
            statuses[record["message_id"]] = "saved"
    except IntegrityError:
        session.rollback()
        for record in records:
            status = save_reading(
                session,
                record["device_id"],
                record["e"],
                record["w"],
                record["message_id"],
                timestamp=record.get("ts"),
                electricity_total=record.get("e_total"),
                water_total=record.get("w_total"),
                return_status=True,
            )
            statuses[record["message_id"]] = status
            if status == "saved":
                saved += 1
            elif status == "duplicate":
                duplicates += 1
            else:
                failed += 1
    except SQLAlchemyError as exc:
        session.rollback()
        print(f"[DB][ERROR] save_readings_batch failed: {exc}")
        failed = len(records)
        for record in records:
            statuses[record["message_id"]] = "failed"

    return {"saved": saved, "duplicates": duplicates, "failed": failed, "statuses": statuses}


def get_latest_totals_by_device_from_sensor_data(session, device_id: str) -> Optional[dict]:
    try:
        row = (
            session.query(SensorReading)
            .filter(SensorReading.device_id == device_id)
            .order_by(SensorReading.time.desc())
            .first()
        )
        if not row:
            return None

        if row.electricity_total is not None or row.water_total is not None:
            total_elec = row.electricity_total
            total_water = row.water_total
        else:
            total_elec, total_water = (
                session.query(
                    func.sum(SensorReading.electricity_delta),
                    func.sum(SensorReading.water_delta),
                )
                .filter(SensorReading.device_id == device_id)
                .first()
            )

        return {
            "device_id": device_id,
            "cumulative_electricity": total_elec or 0.0,
            "cumulative_water": total_water or 0.0,
            "last_electricity": row.electricity_delta,
            "last_water": row.water_delta,
            "updated_at": format_utc_timestamp(row.time),
        }
    except SQLAlchemyError as exc:
        print(f"[DB][ERROR] get_latest_totals_by_device_from_sensor_data failed: {exc}")
        return None


def get_period_delta_sum(session, device_id: str, start: datetime, end: datetime) -> dict:
    """Sum electricity_delta + water_delta for a device within [start, end]."""
    try:
        row = (
            session.query(
                func.coalesce(func.sum(SensorReading.electricity_delta), 0),
                func.coalesce(func.sum(SensorReading.water_delta), 0),
            )
            .filter(
                SensorReading.device_id == device_id,
                SensorReading.time >= _ensure_utc(start),
                SensorReading.time <= _ensure_utc(end),
            )
            .first()
        )
        return {
            "device_id": device_id,
            "electricity_delta_sum": _to_float(row[0]) if row else 0.0,
            "water_delta_sum": _to_float(row[1]) if row else 0.0,
        }
    except SQLAlchemyError as exc:
        print(f"[DB][ERROR] get_period_delta_sum failed: {exc}")
        return {"device_id": device_id, "electricity_delta_sum": 0.0, "water_delta_sum": 0.0}


def get_cumulative_summary(session) -> list:
    try:
        rows = session.query(DeviceCumulative).all()
        return [row.to_dict() for row in rows]
    except SQLAlchemyError as exc:
        print(f"[DB][ERROR] get_cumulative_summary failed: {exc}")
        return []


def get_cumulative_by_device(session, device_id: str) -> Optional[dict]:
    try:
        row = session.get(DeviceCumulative, device_id)
        return row.to_dict() if row else None
    except SQLAlchemyError as exc:
        print(f"[DB][ERROR] get_cumulative_by_device failed: {exc}")
        return None


def _apply_history_filters(query, device_id: str = None, start_time: datetime = None, end_time: datetime = None):
    if device_id:
        query = query.filter(SensorReading.device_id == device_id)
    if start_time:
        query = query.filter(SensorReading.time >= _ensure_utc(start_time))
    if end_time:
        query = query.filter(SensorReading.time <= _ensure_utc(end_time))
    return query


def get_history(
    session,
    device_id: str = None,
    limit: int = 100,
    start_time: datetime = None,
    end_time: datetime = None,
) -> list:
    try:
        query = session.query(SensorReading)
        query = _apply_history_filters(query, device_id=device_id, start_time=start_time, end_time=end_time)
        query = query.order_by(SensorReading.time.desc())
        if limit:
            query = query.limit(limit)
        return [row.to_dict() for row in query.all()]
    except SQLAlchemyError as exc:
        print(f"[DB][ERROR] get_history failed: {exc}")
        return []


def get_all_data(session, limit: int = None) -> list:
    return get_history(session, limit=limit)


def get_data_by_device(session, device_id: str, limit: int = None) -> list:
    return get_history(session, device_id=device_id, limit=limit)


def get_distinct_devices(session) -> list:
    try:
        rows = session.query(SensorReading.device_id).distinct().all()
        return [row[0] for row in rows]
    except SQLAlchemyError as exc:
        print(f"[DB][ERROR] get_distinct_devices failed: {exc}")
        return []


def get_aggregation(session, device_id: str = None, period: str = "hourly") -> list:
    view_name = "sensor_hourly" if period == "hourly" else "sensor_daily"
    statement = (
        f"SELECT bucket, device_id, total_electricity, total_water, readings "
        f"FROM {view_name}"
    )
    params = {}
    if device_id:
        statement += " WHERE device_id = :device_id"
        params["device_id"] = device_id
    statement += " ORDER BY bucket, device_id"

    try:
        rows = session.execute(text(statement), params).mappings().all()
        results = []
        for row in rows:
            bucket = row["bucket"]
            if isinstance(bucket, datetime):
                bucket_str = format_utc_timestamp(_ensure_utc(bucket))
            else:
                bucket_str = str(bucket)
            results.append(
                {
                    "bucket": bucket_str,
                    "device_id": row["device_id"],
                    "total_electricity": _to_float(row["total_electricity"]),
                    "total_water": _to_float(row["total_water"]),
                    "readings": int(row["readings"]),
                }
            )
        return results
    except SQLAlchemyError as exc:
        print(f"[DB][ERROR] get_aggregation failed: {exc}")
        return []
