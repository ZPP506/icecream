import logging
import uvicorn
from src.config import settings
from src.gateway.app import create_app

logging.basicConfig(level=settings.log_level)
app = create_app()

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
