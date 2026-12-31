"""The only frontend module that talks to the backend."""
import os
from pathlib import Path

import httpx

API_URL = os.getenv("BROWSEWISE_API_URL", "http://127.0.0.1:8000")
DATA_DIR = Path(os.getenv("BROWSEWISE_DATA_DIR") or Path(__file__).resolve().parents[1] / "data")


class ApiError(RuntimeError):
    pass


def request(method: str, path: str, raw: bool = False, **kwargs):
    token_file = DATA_DIR / ".api_token"
    token = token_file.read_text(encoding="utf-8").strip() if token_file.exists() else ""
    try:
        response = httpx.request(method, f"{API_URL}{path}", headers={"X-API-Token": token}, timeout=240, **kwargs)
    except httpx.HTTPError as exc:
        raise ApiError("Cannot reach the backend. Is the FastAPI server running?") from exc
    if response.is_error:
        try:
            detail = response.json()["detail"]
        except (ValueError, KeyError):
            detail = response.status_code
        raise ApiError(str(detail))
    if raw:
        return response.content
    return response.json() if response.content else None


def get(path: str, **params):
    return request("GET", path, params={k: v for k, v in params.items() if v is not None})


def post(path: str, body: dict | None = None, raw: bool = False):
    return request("POST", path, raw=raw, json=body)


def delete(path: str):
    return request("DELETE", path)
