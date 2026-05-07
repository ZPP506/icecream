import sys
import logging
import uvicorn
from src.config import settings
from src.gateway.app import create_app

logging.basicConfig(level=settings.log_level)
app = create_app()

if __name__ == "__main__":
    is_frozen = getattr(sys, "frozen", False)
    if is_frozen:
        uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)
    else:
        uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
