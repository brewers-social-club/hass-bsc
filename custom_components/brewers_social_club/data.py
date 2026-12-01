"""Dependency-free data helpers for BSC payloads."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def nested(data: dict[str, Any], *path: str, default: Any = None) -> Any:
    """Read a nested dictionary value safely."""

    current: Any = data
    for key in path:
        if not isinstance(current, dict):
            return default
        current = current.get(key)
    return default if current is None else current


def items(data: dict[str, Any], module: str, key: str) -> list[dict[str, Any]]:
    """Return a list of dictionaries from a module payload."""

    value = nested(data, module, key, default=[])
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def active_items(values: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Filter archived or otherwise inactive BSC records."""

    hidden = {"archived", "cancelled", "closed", "distributed", "inactive"}
    return [
        item
        for item in values
        if item.get("active", True) is not False
        and str(item.get("status", "")).strip().lower() not in hidden
    ]


def first_number(data: dict[str, Any], paths: tuple[tuple[str, ...], ...]) -> float | None:
    """Return the first valid numeric metric among candidate paths."""

    for path in paths:
        value = nested(data, *path)
        if value is None:
            continue
        try:
            return float(value)
        except (TypeError, ValueError):
            continue
    return None


def first_datetime(data: dict[str, Any], paths: tuple[tuple[str, ...], ...]) -> datetime | None:
    """Return the first valid timestamp as an aware UTC datetime."""

    for path in paths:
        value = nested(data, *path)
        if value is None or value == "":
            continue
        try:
            if isinstance(value, datetime):
                parsed = value
            elif isinstance(value, (int, float)):
                seconds = float(value)
                if abs(seconds) >= 100_000_000_000:
                    seconds /= 1000
                parsed = datetime.fromtimestamp(seconds, tz=timezone.utc)
            else:
                text = str(value).strip()
                if text.endswith("Z"):
                    text = f"{text[:-1]}+00:00"
                parsed = datetime.fromisoformat(text)
        except (OverflowError, TypeError, ValueError):
            continue
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    return None


def controller_connected(controller: dict[str, Any]) -> bool:
    """Normalize RAPT connectivity fields."""

    for key in ("connected", "isConnected", "online"):
        if key in controller:
            return bool(controller[key])
    state = controller.get("connectionState", controller.get("status", ""))
    return str(state).strip().lower() in {"connected", "online"}


def controller_thermal_state(controller: dict[str, Any]) -> str | None:
    """Return the active RAPT heating/cooling mode from consecutive telemetry."""

    explicit = str(controller.get("thermalState") or "").strip().lower()
    aliases = {
        "heating": "chauffe",
        "chauffe": "chauffe",
        "cooling": "refroidissement",
        "refroidissement": "refroidissement",
        "idle": "repos",
        "resting": "repos",
        "repos": "repos",
    }
    if explicit in aliases:
        return aliases[explicit]

    connectivity_keys = ("connected", "isConnected", "online", "connectionState", "status")
    if any(key in controller for key in connectivity_keys) and not controller_connected(controller):
        return None

    latest = controller.get("latestTelemetry")
    previous = controller.get("previousTelemetry")
    if not isinstance(latest, dict) or not isinstance(previous, dict):
        return None

    latest_heating = first_number(latest, (("heatingRunTime",),))
    previous_heating = first_number(previous, (("heatingRunTime",),))
    latest_cooling = first_number(latest, (("coolingRunTime",),))
    previous_cooling = first_number(previous, (("coolingRunTime",),))
    if None in (latest_heating, previous_heating, latest_cooling, previous_cooling):
        return None

    heating_delta = latest_heating - previous_heating
    cooling_delta = latest_cooling - previous_cooling
    if heating_delta < 0 or cooling_delta < 0 or (heating_delta > 0 and cooling_delta > 0):
        return None
    if heating_delta > 0:
        return "chauffe"
    if cooling_delta > 0:
        return "refroidissement"
    return "repos"


def controller_linked_batch_name(controller: dict[str, Any]) -> str | None:
    """Return the display name of the Brewfather batch linked to a RAPT."""

    linked = controller.get("linkedBatch")
    if not isinstance(linked, dict):
        return None
    batch_name = str(linked.get("batchName") or "").strip()
    if batch_name and batch_name.casefold() not in {"batch", "brassin"}:
        return batch_name
    recipe_name = str(linked.get("recipeName") or "").strip()
    batch_number = str(linked.get("batchNo") or linked.get("batchNumber") or "").strip()
    if recipe_name:
        suffix = f"#{batch_number}" if batch_number else ""
        if suffix and suffix.casefold() not in recipe_name.casefold():
            return f"{recipe_name} {suffix}"
        return recipe_name
    for key in ("name", "batchNo", "batchNumber", "batchId"):
        value = str(linked.get(key) or "").strip()
        if value:
            return value
    return None
