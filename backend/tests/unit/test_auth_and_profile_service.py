import uuid
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import HTTPException

from app.core.security import hash_password
from app.domain.enums import UserRole
from app.services.auth_service import AuthService
from app.services.profile_service import ProfileService


@pytest.mark.asyncio
async def test_auth_register_rejects_duplicate_email() -> None:
    session = AsyncMock()
    svc = AuthService(session)
    svc.user_repo = MagicMock()
    svc.user_repo.get_by_email = AsyncMock(return_value=MagicMock(id=uuid.uuid4()))

    with pytest.raises(HTTPException) as exc:
        await svc.register(email="dup@example.com", password="Password@123", name="Asha")
    assert exc.value.status_code == 409


@pytest.mark.asyncio
async def test_auth_login_verifies_password_and_active_flag() -> None:
    session = AsyncMock()
    svc = AuthService(session)
    user = MagicMock(
        id=uuid.uuid4(),
        password_hash=hash_password("Correct@123"),
        role=UserRole.CITIZEN,
        is_active=True,
    )
    svc.user_repo = MagicMock()
    svc.user_repo.get_by_email = AsyncMock(return_value=user)
    svc.user_repo.store_refresh_token = AsyncMock()

    logged_user, access, refresh = await svc.login(
        email="user@example.com", password="Correct@123"
    )
    assert logged_user.id == user.id
    assert access
    assert refresh

    with pytest.raises(HTTPException) as bad_pw:
        await svc.login(email="user@example.com", password="WrongPassword")
    assert bad_pw.value.status_code == 401


@pytest.mark.asyncio
async def test_auth_refresh_rejects_invalid_token() -> None:
    session = AsyncMock()
    svc = AuthService(session)
    svc.user_repo = MagicMock()
    svc.user_repo.get_valid_refresh_token = AsyncMock(return_value=None)

    with pytest.raises(HTTPException) as exc:
        await svc.refresh(raw_refresh_token="invalid-token")
    assert exc.value.status_code == 401


@pytest.mark.asyncio
async def test_profile_service_get_and_update() -> None:
    session = AsyncMock()
    svc = ProfileService(session)
    user_id = uuid.uuid4()
    svc.repo = MagicMock()
    svc.repo.get_by_user_id = AsyncMock(return_value=None)

    with pytest.raises(HTTPException) as exc:
        await svc.get_profile(user_id)
    assert exc.value.status_code == 404

    updated_profile = MagicMock(user_id=user_id, state="Kerala", annual_income=150000)
    svc.repo.upsert = AsyncMock(return_value=updated_profile)
    res = await svc.update_profile(user_id, {"state": "Kerala", "annual_income": 150000})
    assert res.state == "Kerala"
    session.commit.assert_awaited_once()
