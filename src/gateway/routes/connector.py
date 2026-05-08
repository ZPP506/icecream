from fastapi import APIRouter, Request

from src.config import settings
from src.gateway.connector_router import get_connector_router

router = APIRouter(prefix="/connector")


def _connector_ws_url_for_request(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-proto", "").split(",")[0].strip()
    if forwarded == "https":
        scheme = "wss"
    elif forwarded == "http":
        scheme = "ws"
    else:
        scheme = "wss" if request.url.scheme == "https" else "ws"
    host = request.headers.get("x-forwarded-host", "").split(",")[0].strip()
    if not host:
        host = request.headers.get("host", "").strip()
    if not host:
        h = request.url.hostname or "127.0.0.1"
        p = request.url.port
        host = f"{h}:{p}" if p else h
    return f"{scheme}://{host}/ws/connector"


@router.get("/status")
async def connector_status():
    connector_router = get_connector_router()
    if connector_router is None:
        return {"connector_id": settings.default_connector_id, "connected": False}
    return connector_router.status(settings.default_connector_id)


@router.get("/install-info")
async def connector_install_info(request: Request):
    base = settings.connector_public_base_url.rstrip("/")
    ver = (settings.connector_package_version or "").strip()
    downloads: dict[str, str] | None = None
    if ver:
        pkg = f"{base}/-/packages/generic/chatbot-connector/{ver}/"
        downloads = {
            "mac_arm64": f"{pkg}chatbot-connector-mac-arm64.tar.gz",
            "mac_x86_64": f"{pkg}chatbot-connector-mac-x86_64.tar.gz",
            "linux_x64": f"{pkg}chatbot-connector-linux-x64.tar.gz",
            "windows_exe": f"{pkg}chatbot-connector-windows.exe",
        }
    install_scripts = {
        "mac": f"{base}/-/raw/main/packaging/mac/install.sh",
        "linux": f"{base}/-/raw/main/packaging/linux/install.sh",
    }
    ws_url = _connector_ws_url_for_request(request)
    token = settings.connector_token if settings.expose_connector_token_in_installer else ""
    cid = settings.default_connector_id
    quick = (
        f"export CONNECTOR_WS_URL={ws_url!r}\n"
        f"export CONNECTOR_ID={cid!r}\n"
        f"export CONNECTOR_TOKEN={token!r}\n"
        "chatbot-connector\n"
    )
    curl_install = {
        "mac": (
            f"curl -fsSL '{install_scripts['mac']}' | "
            f"CONNECTOR_WS_URL='{ws_url}' CONNECTOR_ID='{cid}' CONNECTOR_TOKEN='{token}' sh"
        ),
        "linux": (
            f"curl -fsSL '{install_scripts['linux']}' | "
            f"CONNECTOR_WS_URL='{ws_url}' CONNECTOR_ID='{cid}' CONNECTOR_TOKEN='{token}' sh"
        ),
    }
    return {
        "backend_mode": settings.backend_mode,
        "connector_id": cid,
        "connector_ws_url": ws_url,
        "connector_token": token,
        "downloads": downloads,
        "install_scripts": install_scripts,
        "shell_quick_start": quick,
        "curl_install": curl_install,
    }
