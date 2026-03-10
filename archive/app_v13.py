"""
V13.0-Stable-Semantic FastAPI Application
Complete FastAPI app for production deployment.
"""

import logging
import sys
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Add current directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import the router from main_v13
from api.main_v13 import router

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="V13.0-Stable-Semantic Travel Itinerary API",
    description="Production travel itinerary engine with semantic search",
    version="13.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include the router
app.include_router(router, prefix="/api/v13", tags=["itinerary"])

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "V13.0-Stable-Semantic Travel Itinerary API",
        "version": "13.0.0",
        "docs": "/docs",
        "health": "/api/v13/health"
    }

@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": "v13.0-stable-semantic",
        "timestamp": "2024-01-01T00:00:00Z"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
