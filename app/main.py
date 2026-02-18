from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.database import engine, Base
from app.api.endpoints import orders, inbound, outbound, partners, analytics, upload
from app.core.config import settings
import datetime

# Create database tables (for development - use migrations in production)
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title="OspreyAI EDI Platform",
    description="Enterprise EDI Platform for Grocery & Retail Supply Chain",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# Configure CORS - UPDATED with port 8080
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:8080",        # ← YOUR FRONTEND PORT
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:8080",        # ← YOUR FRONTEND PORT
        "https://edi-nexus-dash.lovable.app",
        "http://192.168.1.168",
        "https://ospreyai.cloud"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(orders.router, prefix="/api/orders", tags=["Orders"])
app.include_router(inbound.router, prefix="/api/inbound", tags=["Inbound EDI"])
app.include_router(outbound.router, prefix="/api/outbound", tags=["Outbound EDI"])
app.include_router(partners.router, prefix="/api/partners", tags=["Partners"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])
app.include_router(upload.router, prefix="/api/upload", tags=["EDI Upload"])

@app.get("/")
def root():
    return {
        "message": "OspreyAI EDI Backend Running",
        "version": "1.0.0",
        "status": "healthy",
        "endpoints": {
            "docs": "/docs",
            "redoc": "/redoc",
            "openapi": "/openapi.json",
            "orders": "/api/orders",
            "inbound": "/api/inbound",
            "outbound": "/api/outbound",
            "partners": "/api/partners",
            "analytics": "/api/analytics",
            "upload": "/api/upload"
        }
    }

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "database": "connected",
        "timestamp": datetime.datetime.now().isoformat()
    }

# Startup event
@app.on_event("startup")
async def startup_event():
    print("="*50)
    print("🚀 OspreyAI EDI Platform Starting...")
    print(f"📡 Server: http://{settings.VM_HOST}:{settings.VM_PORT}")
    print(f"📚 Documentation: http://localhost:8000/docs")
    print("="*50)

# Shutdown event
@app.on_event("shutdown")
async def shutdown_event():
    print("👋 OspreyAI EDI Platform Shutting Down...")