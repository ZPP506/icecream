from src.config import settings


def connector_identity() -> tuple[str, str]:
    return settings.connector_id, settings.connector_token
