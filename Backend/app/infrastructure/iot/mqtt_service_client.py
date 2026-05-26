"""Async HTTP client for the MQTT Broker microservice."""

from __future__ import annotations

import httpx

_TIMEOUT = 10.0


class MqttServiceClient:
    """Thin async wrapper around the MQTT Broker REST API."""

    def __init__(self, base_url: str):
        self._base_url = base_url.rstrip("/")

    async def _get(self, path: str, params: dict | None = None) -> dict | list | None:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            resp = await client.get(f"{self._base_url}{path}", params=params)
            if resp.status_code == 404:
                return None
            resp.raise_for_status()
            return resp.json()

    async def health_check(self) -> dict:
        result = await self._get("/api/health")
        return result if isinstance(result, dict) else {"status": "unreachable"}

    async def list_devices(self) -> list[dict]:
        result = await self._get("/api/devices")
        return result if isinstance(result, list) else []

    async def get_device(self, device_id: str) -> dict | None:
        return await self._get(f"/api/devices/{device_id}")

    async def get_device_latest(self, device_id: str) -> dict | None:
        return await self._get(f"/api/devices/{device_id}/latest")

    async def get_device_history(
        self,
        device_id: str,
        limit: int = 100,
        start_time: str | None = None,
        end_time: str | None = None,
    ) -> list[dict]:
        params: dict = {"limit": limit}
        if start_time:
            params["start_time"] = start_time
        if end_time:
            params["end_time"] = end_time
        result = await self._get(f"/api/devices/{device_id}/history", params=params)
        return result if isinstance(result, list) else []

    async def get_device_alerts(self, device_id: str) -> list[dict]:
        result = await self._get(f"/api/devices/{device_id}/alerts")
        return result if isinstance(result, list) else []

    async def get_cumulative_all(self) -> list[dict]:
        result = await self._get("/api/cumulative")
        return result if isinstance(result, list) else []

    async def get_cumulative_device(self, device_id: str) -> dict | None:
        return await self._get(f"/api/cumulative/{device_id}")

    async def get_aggregation(
        self, device_id: str | None = None, period: str = "hourly"
    ) -> list[dict]:
        params: dict = {"period": period}
        if device_id:
            params["device_id"] = device_id
        result = await self._get("/api/aggregation", params=params)
        return result if isinstance(result, list) else []

    async def get_period_delta(self, device_id: str, start: str, end: str) -> dict:
        result = await self._get(
            f"/api/devices/{device_id}/period-delta",
            params={"start": start, "end": end},
        )
        if isinstance(result, dict):
            return result
        return {"device_id": device_id, "electricity_delta_sum": 0.0, "water_delta_sum": 0.0}

    async def get_overview(self) -> dict:
        result = await self._get("/api/data")
        return result if isinstance(result, dict) else {}

    async def _post(self, path: str, json_body: dict | None = None) -> dict:
        async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
            resp = await client.post(f"{self._base_url}{path}", json=json_body or {})
            try:
                data = resp.json()
            except Exception:
                data = {}
            return {"status_code": resp.status_code, "body": data}

    async def ota_retrain_deploy(self, device_id: str, public_base: str | None = None, history_limit: int | None = None) -> dict:
        body: dict = {}
        if public_base:
            body["public_base"] = public_base
        if history_limit is not None:
            body["history_limit"] = history_limit
        return await self._post(f"/api/devices/{device_id}/retrain-deploy", body)

    async def ota_rollback(self, device_id: str, public_base: str | None = None) -> dict:
        body: dict = {}
        if public_base:
            body["public_base"] = public_base
        return await self._post(f"/api/devices/{device_id}/rollback", body)

    async def ota_reset_status(self, device_id: str) -> dict:
        return await self._post(f"/api/devices/{device_id}/reset-status", {})

    async def ota_list_deployments(self, device_id: str) -> dict | None:
        return await self._get(f"/api/devices/{device_id}/deployments")

    async def ota_deployment_status(self, deployment_id: str) -> dict | None:
        return await self._get(f"/api/ota/deployments/{deployment_id}")
