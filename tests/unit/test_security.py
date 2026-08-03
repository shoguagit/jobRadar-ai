import pytest
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from fastapi import HTTPException


class TestPasswordHashing:
    def test_hash_password_returns_string(self):
        hashed = hash_password("miPassword123")
        assert isinstance(hashed, str)

    def test_hash_is_not_plain_text(self):
        password = "miPassword123"
        hashed = hash_password(password)
        assert hashed != password

    def test_hash_starts_with_bcrypt_prefix(self):
        hashed = hash_password("test")
        assert hashed.startswith("$2b$")

    def test_verify_correct_password(self):
        password = "miPassword123"
        hashed = hash_password(password)
        assert verify_password(password, hashed) is True

    def test_verify_wrong_password(self):
        hashed = hash_password("correctPassword")
        assert verify_password("wrongPassword", hashed) is False

    def test_same_password_different_hashes(self):
        """bcrypt genera salt aleatorio — mismo password = hashes distintos."""
        password = "miPassword123"
        hash1 = hash_password(password)
        hash2 = hash_password(password)
        assert hash1 != hash2
        # pero ambos verifican correctamente
        assert verify_password(password, hash1) is True
        assert verify_password(password, hash2) is True


class TestJWT:
    def test_create_access_token(self):
        token = create_access_token(subject=1)
        assert isinstance(token, str)
        assert len(token) > 0

    def test_decode_valid_token(self):
        token = create_access_token(subject=42)
        payload = decode_token(token)
        assert payload["sub"] == "42"
        assert payload["type"] == "access"

    def test_decode_refresh_token(self):
        token = create_refresh_token(subject=1)
        payload = decode_token(token)
        assert payload["type"] == "refresh"

    def test_decode_invalid_token_raises(self):
        with pytest.raises(HTTPException) as exc:
            decode_token("token.invalido.aqui")
        assert exc.value.status_code == 401

    def test_token_with_extra_data(self):
        token = create_access_token(subject=1, extra_data={"role": "admin"})
        payload = decode_token(token)
        assert payload["role"] == "admin"