from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)


def test_password_hashing_roundtrip() -> None:
    hashed = hash_password("StrongPass@123")
    assert hashed != "StrongPass@123"
    assert verify_password("StrongPass@123", hashed) is True
    assert verify_password("WrongPass", hashed) is False


def test_jwt_access_token_roundtrip() -> None:
    token = create_access_token(subject="user-123", role="citizen")
    payload = decode_access_token(token)
    assert payload["sub"] == "user-123"
    assert payload["role"] == "citizen"
    assert payload["type"] == "access"


def test_refresh_token_hashing() -> None:
    raw = generate_refresh_token()
    assert len(raw) > 20
    assert hash_refresh_token(raw) == hash_refresh_token(raw)
