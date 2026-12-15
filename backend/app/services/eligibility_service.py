from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import SchemeModel, UserProfileModel
from app.repositories.chat_repo import ChatRepository
from app.repositories.eligibility_repo import EligibilityRepository
from app.repositories.profile_repo import ProfileRepository


@dataclass(slots=True)
class EvaluatedScheme:
    scheme: SchemeModel
    match_score: float
    eligibility_reasons: list[str]
    missing_criteria: list[str]


def evaluate_scheme_eligibility(
    scheme: SchemeModel, profile: dict[str, Any]
) -> EvaluatedScheme:
    """Evaluate a scheme against citizen profile attributes deterministically."""
    reasons: list[str] = []
    missing: list[str] = []
    checks_total = 0
    checks_passed = 0

    # 1. Level / State check
    if scheme.level == "central" or not scheme.state:
        reasons.append("Available across all Indian states (Central Scheme).")
    else:
        checks_total += 1
        user_state = (profile.get("state") or "").strip().lower()
        if user_state and user_state == scheme.state.strip().lower():
            checks_passed += 1
            reasons.append(f"Matches your state: {scheme.state}.")
        else:
            missing.append(f"Restricted to residents of {scheme.state}.")

    # 2. Income cap check
    if scheme.max_income is not None:
        checks_total += 1
        user_income = profile.get("annual_income")
        if user_income is not None and user_income <= scheme.max_income:
            checks_passed += 1
            reasons.append(f"Annual income (₹{user_income:,}) is within cap (₹{scheme.max_income:,}).")
        elif user_income is None:
            missing.append(f"Requires annual income ≤ ₹{scheme.max_income:,} (income not set).")
        else:
            missing.append(f"Annual income exceeds cap of ₹{scheme.max_income:,}.")

    # 3. Age check
    if scheme.min_age is not None or scheme.max_age is not None:
        checks_total += 1
        user_age = profile.get("age")
        min_ok = scheme.min_age is None or (user_age is not None and user_age >= scheme.min_age)
        max_ok = scheme.max_age is None or (user_age is not None and user_age <= scheme.max_age)
        if user_age is not None and min_ok and max_ok:
            checks_passed += 1
            reasons.append(f"Age ({user_age}) meets scheme age criteria.")
        elif user_age is None:
            missing.append("Age criteria apply (age not set in profile).")
        else:
            missing.append(
                f"Age must be between {scheme.min_age or 0} and {scheme.max_age or 'any'}."
            )

    # 4. Category check
    if scheme.eligible_categories:
        checks_total += 1
        user_cat = (profile.get("category") or "").strip().lower()
        allowed = {c.strip().lower() for c in scheme.eligible_categories}
        if user_cat and user_cat in allowed:
            checks_passed += 1
            reasons.append(f"Category ({profile.get('category')}) is eligible.")
        else:
            missing.append(
                f"Targeted at categories: {', '.join(scheme.eligible_categories)}."
            )

    # 5. Occupation check
    if scheme.eligible_occupations:
        checks_total += 1
        user_occ = (profile.get("occupation") or "").strip().lower()
        allowed_occ = {o.strip().lower() for o in scheme.eligible_occupations}
        if user_occ and user_occ in allowed_occ:
            checks_passed += 1
            reasons.append(f"Occupation ({profile.get('occupation')}) matches target group.")
        else:
            missing.append(
                f"Targeted at occupations: {', '.join(scheme.eligible_occupations)}."
            )

    # 6. Gender check
    if scheme.eligible_genders:
        checks_total += 1
        user_gender = (profile.get("gender") or "").strip().lower()
        allowed_genders = {g.strip().lower() for g in scheme.eligible_genders}
        if user_gender and user_gender in allowed_genders:
            checks_passed += 1
            reasons.append(f"Gender ({profile.get('gender')}) is eligible.")
        else:
            missing.append(f"Targeted at: {', '.join(scheme.eligible_genders)}.")

    score = 1.0 if checks_total == 0 else round(checks_passed / checks_total, 2)
    return EvaluatedScheme(
        scheme=scheme,
        match_score=score,
        eligibility_reasons=reasons,
        missing_criteria=missing,
    )


def _profile_to_dict(profile: UserProfileModel | None, overrides: dict[str, Any] | None) -> dict[str, Any]:
    data: dict[str, Any] = {}
    if profile is not None:
        data = {
            "name": profile.name,
            "age": profile.age,
            "gender": profile.gender,
            "occupation": profile.occupation,
            "state": profile.state,
            "annual_income": profile.annual_income,
            "category": profile.category,
        }
    if overrides:
        for k, v in overrides.items():
            if v is not None:
                data[k] = v
    return data


class EligibilityService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.elig_repo = EligibilityRepository(session)
        self.profile_repo = ProfileRepository(session)
        self.chat_repo = ChatRepository(session)

    async def recommend(
        self,
        *,
        user_id: uuid.UUID,
        override_profile: dict[str, Any] | None = None,
    ) -> list[EvaluatedScheme]:
        profile_model = await self.profile_repo.get_by_user_id(user_id)
        profile_dict = _profile_to_dict(profile_model, override_profile)

        schemes = await self.elig_repo.list_active_schemes()
        evaluated = [evaluate_scheme_eligibility(s, profile_dict) for s in schemes]
        evaluated.sort(key=lambda item: item.match_score, reverse=True)
        top_results = evaluated[:10]

        snapshot_items = [
            {
                "scheme_id": str(item.scheme.id),
                "title": item.scheme.title,
                "match_score": item.match_score,
                "eligibility_reasons": item.eligibility_reasons,
                "missing_criteria": item.missing_criteria,
            }
            for item in top_results
        ]
        await self.elig_repo.save_recommendation(
            user_id=user_id,
            profile_snapshot=profile_dict,
            recommended_schemes=snapshot_items,
        )
        await self.chat_repo.log_analytics_event(
            user_id=user_id,
            event_type="eligibility_check",
            metadata={"matched_count": len(top_results)},
        )
        await self.session.commit()
        return top_results
