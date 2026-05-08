import logging

import uvicorn

from src.config import settings
from src.connector.app import create_connector_app

logging.basicConfig(level=settings.log_level)
app = create_connector_app()

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8787, reload=False)
