import uuid

from app.database.models import SchemeModel
from app.services.eligibility_service import evaluate_scheme_eligibility


def test_evaluate_scheme_full_match() -> None:
    scheme = SchemeModel(
        id=uuid.uuid4(),
        slug="pm-kisan",
        title="PM-KISAN",
        level="central",
        eligible_categories=["OBC", "General"],
        eligible_occupations=["farmer"],
        eligible_genders=[],
        max_income=250000,
        min_age=18,
        max_age=75,
        is_active=True,
    )
    profile = {
        "age": 35,
        "occupation": "Farmer",
        "annual_income": 180000,
        "category": "OBC",
        "state": "Maharashtra",
    }
    result = evaluate_scheme_eligibility(scheme, profile)
    assert result.match_score == 1.0
    assert result.missing_criteria == []
    assert len(result.eligibility_reasons) >= 4


def test_evaluate_scheme_reports_missing_criteria() -> None:
    scheme = SchemeModel(
        id=uuid.uuid4(),
        slug="state-farmer-aid",
        title="State Farmer Aid",
        level="state",
        state="Karnataka",
        eligible_categories=[],
        eligible_occupations=["farmer"],
        eligible_genders=[],
        max_income=200000,
        is_active=True,
    )
    profile = {
        "state": "Maharashtra",
        "occupation": "farmer",
        "annual_income": 300000,
    }
    result = evaluate_scheme_eligibility(scheme, profile)
    assert result.match_score < 0.5
    assert len(result.missing_criteria) == 2
