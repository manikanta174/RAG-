import pytest
from app.core.security import (
    get_password_hash,
    verify_password,
    validate_password_strength,
    create_access_token,
    decode_token,
    encrypt_field,
    decrypt_field,
    mask_pan,
    mask_gstin,
    mask_account_number,
    generate_totp_secret,
    verify_totp_code
)

def test_password_hashing_and_verification():
    raw_pwd = "BankingSecurePassword@2026"
    hashed = get_password_hash(raw_pwd)
    assert hashed != raw_pwd
    assert verify_password(raw_pwd, hashed) is True
    assert verify_password("WrongPassword@123", hashed) is False

def test_password_strength_policy():
    valid, msg = validate_password_strength("Short1!")
    assert valid is False
    assert "8 characters" in msg

    valid, msg = validate_password_strength("nouppercase123!")
    assert valid is False
    assert "uppercase" in msg

    valid, msg = validate_password_strength("NOLOWERCASE123!")
    assert valid is False
    assert "lowercase" in msg

    valid, msg = validate_password_strength("NoDigitsHere!!")
    assert valid is False
    assert "number" in msg

    valid, msg = validate_password_strength("NoSpecialChar123")
    assert valid is False
    assert "special character" in msg

    valid, msg = validate_password_strength("StrongPass@123")
    assert valid is True
    assert msg == ""

def test_jwt_tokens():
    token = create_access_token(subject="user_123", role="OFFICER")
    assert token is not None
    payload = decode_token(token)
    assert payload is not None
    assert payload["sub"] == "user_123"
    assert payload["role"] == "OFFICER"

def test_field_level_encryption():
    secret_pan = "AAACA1234F"
    encrypted = encrypt_field(secret_pan)
    assert encrypted != secret_pan
    decrypted = decrypt_field(encrypted)
    assert decrypted == secret_pan

def test_data_masking():
    assert mask_pan("AAACA1234F") == "XXXXX1234X"
    assert mask_gstin("27AAACA1234F1Z5") == "27XXXXX1234F1Z5"
    assert mask_account_number("987654321098") == "XXXXXXXX1098"

def test_totp_two_factor():
    secret = generate_totp_secret()
    assert secret is not None
    assert len(secret) >= 16
    # An invalid code should fail
    assert verify_totp_code(secret, "000000") is False

def test_api_login(client):
    res = client.post("/api/v1/auth/login", json={
        "email": "officer@loanverify.nbfe.org",
        "password": "OfficerPassword@123"
    })
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["role"] == "OFFICER"
