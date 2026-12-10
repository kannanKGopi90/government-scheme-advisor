from fastapi import APIRouter

from app.api.v1 import auth, chat, health, profile, schemes

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(schemes.router)
api_router.include_router(chat.router)
