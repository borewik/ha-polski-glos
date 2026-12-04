"""Home Assistant Supervisor discovery registration for Wyoming."""

import asyncio
import json
import logging
import os
import socket
import urllib.error
import urllib.request

_LOGGER = logging.getLogger(__name__)

SUPERVISOR_URL = "http://supervisor"
REQUEST_TIMEOUT_SECONDS = 10.0


def _supervisor_request(
    method: str,
    path: str,
    token: str,
    payload: dict | None = None,
) -> dict:
    """Perform a synchronous HTTP request to the Supervisor API."""
    url = f"{SUPERVISOR_URL}{path}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
        body = response.read().decode("utf-8")
        return json.loads(body) if body else {}


def _resolve_addon_hostname(token: str) -> str:
    """Resolve the add-on container hostname via Supervisor API with local fallback."""
    try:
        info = _supervisor_request("GET", "/addons/self/info", token)
        hostname = info.get("data", {}).get("hostname")
        if isinstance(hostname, str) and hostname.strip():
            return hostname.strip()
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as err:
        _LOGGER.debug(
            "Nie udało się pobrać hostname z Supervisor API (%s), użycie socket.gethostname()",
            err,
        )
    return socket.gethostname()


def _register_sync(token: str, port: int) -> bool:
    hostname = _resolve_addon_hostname(token)
    uri = f"tcp://{hostname}:{port}"
    payload = {
        "service": "wyoming",
        "config": {
            "uri": uri,
        },
    }
    response = _supervisor_request("POST", "/discovery", token, payload=payload)
    _LOGGER.info(
        "Zarejestrowano usługę Wyoming discovery w Supervisorze (%s): %s",
        uri,
        response.get("result", "ok"),
    )
    return True


async def register_wyoming_discovery(port: int) -> bool:
    """Register the Wyoming TCP endpoint in Supervisor Discovery if running under HAOS."""
    token = os.environ.get("SUPERVISOR_TOKEN", "").strip()
    if not token:
        _LOGGER.debug(
            "Brak zmiennej SUPERVISOR_TOKEN – pominięto rejestrację Supervisor Discovery"
        )
        return False

    try:
        return await asyncio.to_thread(_register_sync, token, port)
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as err:
        _LOGGER.warning(
            "Nie udało się zarejestrować Wyoming discovery w Supervisorze: %s",
            err,
        )
        return False
