from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.api.schemas import ProfileResponse, ProfileUpdateRequest
from app.database.models import UserModel
from app.database.session import get_db_session
from app.services.profile_service import ProfileService

router = APIRouter(prefix="/profile", tags=["User Profile"])


@router.get("", response_model=ProfileResponse)
async def get_profile(
    current_user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> ProfileResponse:
    profile = await ProfileService(session).get_profile(current_user.id)
    return ProfileResponse.model_validate(profile)


@router.put("", response_model=ProfileResponse)
async def update_profile(
    payload: ProfileUpdateRequest,
    current_user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> ProfileResponse:
    profile = await ProfileService(session).update_profile(
        current_user.id, payload.model_dump(exclude_unset=True)
    )
    return ProfileResponse.model_validate(profile)
