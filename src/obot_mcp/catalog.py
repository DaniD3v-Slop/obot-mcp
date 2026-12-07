from dataclasses import dataclass
from typing import Any, Literal

import httpx

CATALOG = "default"
MARKER = ("createdBy", "obot-mcp")

Runtime = Literal["remote", "npx", "uvx", "containerized"]


class CatalogError(Exception):
    pass


@dataclass
class Entry:
    id: str
    name: str
    runtime: str
    source: str
    ours: bool


@dataclass
class Spec:
    name: str
    description: str
    runtime: Runtime
    url: str | None
    package: str | None
    image: str | None
    port: int | None
    path: str
    args: list[str]


class Catalog:
    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client
        self._base = f"/api/mcp-catalogs/{CATALOG}/entries"

    async def list(self) -> list[Entry]:
        body = await self._call("GET", self._base)
        return [to_entry(item) for item in body.get("items") or []]

    async def add(self, spec: Spec) -> Entry:
        return to_entry(await self._call("POST", self._base, json=manifest(spec)))

    async def remove(self, id: str) -> None:
        entry = to_entry(await self._call("GET", f"{self._base}/{id}"))
        if not entry.ours:
            raise CatalogError(f"{id} was not added through this tool; remove it in Obot")

        await self._call("DELETE", f"{self._base}/{id}")

    async def _call(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        response = await self._client.request(method, path, **kwargs)
        if response.is_error:
            raise CatalogError(f"Obot answered {response.status_code}: {response.text.strip()}")
        return response.json() if response.content else {}


def manifest(spec: Spec) -> dict[str, Any]:
    body: dict[str, Any] = {
        "name": spec.name,
        "shortDescription": spec.description,
        "description": spec.description,
        "icon": "",
        "runtime": spec.runtime,
        "metadata": dict([MARKER]),
    }

    match spec.runtime:
        case "remote":
            body["remoteConfig"] = {"fixedURL": need(spec.url, "url")}
        case "npx":
            body["npxConfig"] = {"package": need(spec.package, "package"), "args": spec.args}
        case "uvx":
            body["uvxConfig"] = {"package": need(spec.package, "package"), "args": spec.args}
        case "containerized":
            body["containerizedConfig"] = {
                "image": need(spec.image, "image"),
                "port": need(spec.port, "port"),
                "path": spec.path,
                "args": spec.args,
            }

    return body


def need[T](value: T | None, field: str) -> T:
    if value is None or value == "":
        raise CatalogError(f"`{field}` is required for this runtime")
    return value


def to_entry(item: dict[str, Any]) -> Entry:
    manifest = item.get("manifest") or {}
    runtime = manifest.get("runtime", "")
    config = manifest.get(f"{runtime}Config") or {}
    marker_key, marker_value = MARKER
    return Entry(
        id=item.get("id", ""),
        name=manifest.get("name", ""),
        runtime=runtime,
        source=config.get("fixedURL") or config.get("package") or config.get("image") or "",
        ours=(manifest.get("metadata") or {}).get(marker_key) == marker_value,
    )
