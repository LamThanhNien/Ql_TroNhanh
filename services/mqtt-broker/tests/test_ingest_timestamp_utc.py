from datetime import timedelta

from api.routes import normalize_ingest_payload


def test_ingest_keeps_utc_timezone_in_database():
    payload = {
        "device_id": "esp32-a",
        "ts": "2026-04-13T10:00:00Z",
        "e": 0.1,
        "e_total": 10.1,
        "w": 1.2,
        "w_total": 30.2,
    }

    records = normalize_ingest_payload(payload)

    assert len(records) == 1
    assert records[0]["ts"].tzinfo is not None
    assert records[0]["ts"].utcoffset() == timedelta(0)
