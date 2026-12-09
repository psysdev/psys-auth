from fastapi import FastAPI 

from contextlib import asynccontextmanager

from app.db.database import Base,engine
from app.db import models

from app.routers.auth import router as auth_router
from app.routers.services import router as services_router

from app.routers.admin import router as admin_router
@asynccontextmanager
async def lifespan(app:FastAPI):
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(
    title = "PSYS Auth",
    description = "Headless Authentication service using fastapi and rs256",
    version = "0.1",
    lifespan=lifespan
)
app.include_router(auth_router)
app.include_router(admin_router)
# app.include_router(services_router)
@app.get("/health",tags=["Health"])
def health_check():
    return {"status":"ok"}