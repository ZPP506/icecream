# src/gateway/routes/connector.py
from fastapi import APIRouter, Request

from src.config import settings
from src.gateway.browser_relay import get_browser_relay

router = APIRouter(prefix="/connector")


@router.get("/status")
async def connector_status(request: Request, session_id: str | None = None):
    relay = get_browser_relay()
    connected = (
        relay is not None
        and session_id is not None
        and relay.is_connected(session_id)
    )
    return {"connected": connected, "session_id": session_id}


@router.get("/install-info")
async def connector_install_info():
    base = settings.connector_public_base_url.rstrip("/")
    ver = (settings.connector_package_version or "").strip()
    downloads: dict[str, str] | None = None
    oss = (settings.connector_oss_base_url or "").rstrip("/")
    if oss:
        # OSS 模式：文件直接放在 bucket 根目录
        downloads = {
            "mac_arm64":      f"{oss}/chatbot-connector-mac-arm64.tar.gz",
            "mac_x86_64":     f"{oss}/chatbot-connector-mac-x86_64.tar.gz",
            "mac_arm64_pkg":  f"{oss}/chatbot-connector-mac-arm64.pkg",
            "mac_x86_64_pkg": f"{oss}/chatbot-connector-mac-x86_64.pkg",
            "linux_x64":      f"{oss}/chatbot-connector-linux-x64.tar.gz",
            "windows_exe":    f"{oss}/chatbot-connector-windows.exe",
        }
    elif ver:
        pkg = f"{base}/-/packages/generic/chatbot-connector/{ver}/"
        downloads = {
            "mac_arm64":      f"{pkg}chatbot-connector-mac-arm64.tar.gz",
            "mac_x86_64":     f"{pkg}chatbot-connector-mac-x86_64.tar.gz",
            "mac_arm64_pkg":  f"{pkg}chatbot-connector-mac-arm64.pkg",
            "mac_x86_64_pkg": f"{pkg}chatbot-connector-mac-x86_64.pkg",
            "linux_x64":      f"{pkg}chatbot-connector-linux-x64.tar.gz",
            "windows_exe":    f"{pkg}chatbot-connector-windows.exe",
        }
    install_scripts = {
        "mac": f"{base}/-/raw/main/packaging/mac/install.sh",
        "linux": f"{base}/-/raw/main/packaging/linux/install.sh",
    }
    return {
        "connector_public_base_url": base,
        "connector_package_version": ver,
        "downloads": downloads,
        "install_scripts": install_scripts,
    }
