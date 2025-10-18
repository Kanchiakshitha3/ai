#!/usr/bin/env python3
"""
Startup script for the Educator Administrative Assistant
"""
import uvicorn
import os
from app.config import settings

if __name__ == "__main__":
    # Run the FastAPI application
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=int(os.getenv("PORT", 8000)),
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
