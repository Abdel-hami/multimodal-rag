from fastapi import APIRouter, Depends, Request, HTTPException
from sqlalchemy import text
from helpers.config import get_config, Config
from datetime import datetime
base_router = APIRouter(
    prefix="/api/v1",
    tags=["api_v1"],
)

@base_router.get("/")
async def root(config: Config = Depends(get_config)):
    return {
        "app_name": config.APP_NAME,
        "version": config.VERSION,
        "datetime": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),

    }

@base_router.get("/health")
async def health(request: Request):
    try:
        async with request.app.db_client() as session:
            await session.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "ok"}
