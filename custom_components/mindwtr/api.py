"""Client for Mindwtr Cloud. Never retry mutations automatically."""
from urllib.parse import quote, urlsplit

from aiohttp import ClientError


class ApiError(Exception):
    pass


class Unauthorized(ApiError):
    pass


def base_url(value):
    parts = urlsplit(value.strip())
    if (parts.scheme != "https" or not parts.hostname or parts.username is not None
            or parts.query or parts.fragment or parts.port == 0):
        raise ValueError
    return parts.geturl().rstrip("/")


class Client:
    def __init__(self, session, url, token):
        self.session = session
        self.url = base_url(url) + "/v1/tasks"
        self.headers = {"Authorization": "Bearer " + token.strip()}

    async def request(self, method, suffix="", **kwargs):
        try:
            async with self.session.request(
                method, self.url + suffix, headers=self.headers,
                allow_redirects=False, timeout=15, **kwargs
            ) as response:
                if response.status in (401, 403):
                    raise Unauthorized
                if not 200 <= response.status < 300:
                    raise ApiError(f"HTTP {response.status}")
                result = await response.json()
                if not isinstance(result, dict):
                    raise ApiError("Invalid response")
                return result
        except (ClientError, TimeoutError, ValueError) as err:
            raise ApiError("Mindwtr request failed") from err

    async def tasks(self):
        items = {}
        offset = 0
        for _ in range(100):
            data = await self.request("GET", params={"all": 1, "limit": 100, "offset": offset})
            rows = data.get("tasks")
            if not isinstance(rows, list):
                raise ApiError("Missing tasks")
            for row in rows:
                if not isinstance(row, dict) or not row.get("id") or not row.get("title"):
                    raise ApiError("Invalid task")
                if row["id"] in items:
                    raise ApiError("Inconsistent pagination")
                items[row["id"]] = row
            offset += len(rows)
            if offset >= data.get("total", offset):
                return {k: v for k, v in items.items() if not v.get("deletedAt")
                        and v.get("status") not in ("archived", "cancelled")}
            if not rows:
                break
        raise ApiError("Incomplete task list")

    async def create(self, title, props):
        await self.request("POST", json={"title": title, "props": props})

    async def update(self, uid, changes):
        if uid in ("", ".", ".."):
            raise ApiError("Invalid id")
        path = "/" + quote(uid, safe="")
        if changes == {"status": "done"}:
            await self.request("POST", path + "/complete", json={})
        elif changes:
            await self.request("PATCH", path, json=changes)
