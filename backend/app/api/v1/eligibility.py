from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.api.schemas import (
    EligibilityRecommendRequest,
    EligibilityRecommendResponse,
    SchemeRecommendationItem,
    SchemeResponse,
)
from app.database.models import UserModel
from app.database.session import get_db_session
from app.services.eligibility_service import EligibilityService

router = APIRouter(prefix="/eligibility", tags=["Eligibility"])


@router.post("/recommend", response_model=EligibilityRecommendResponse)
async def recommend_schemes(
    payload: EligibilityRecommendRequest,
    current_user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_db_session),
) -> EligibilityRecommendResponse:
    override = (
        payload.override_profile.model_dump(exclude_unset=True)
        if payload.override_profile
        else None
    )
    results = await EligibilityService(session).recommend(
        user_id=current_user.id,
        override_profile=override,
    )
    return EligibilityRecommendResponse(
        recommendations=[
            SchemeRecommendationItem(
                scheme=SchemeResponse.model_validate(item.scheme),
                match_score=item.match_score,
                eligibility_reasons=item.eligibility_reasons,
                missing_criteria=item.missing_criteria,
            )
            for item in results
        ]
    )
