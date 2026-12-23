import time

import pytest

from app.core.constants import ErrorCode
from app.core.exceptions import AppError
from app.core.security import create_token, decode_token, hash_password, verify_password
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services import auth_service


def test_password_hash_and_verify():
    hashed = hash_password("Secret@123", iterations=1000)
    assert hashed.startswith("pbkdf2_sha256$1000$")
    assert verify_password("Secret@123", hashed) is True
    assert verify_password("Wrong@123", hashed) is False
    assert verify_password("Secret@123", "not-a-valid-hash") is False


def test_token_roundtrip():
    token = create_token(7, "student")
    payload = decode_token(token)
    assert payload["sub"] == "7"
    assert payload["role"] == "student"
    assert abs(payload["iat"] - int(time.time())) <= 5
    assert payload["exp"] > payload["iat"]
    with pytest.raises(AppError) as exc:
        decode_token(token + "broken")
    assert exc.value.code == ErrorCode.UNAUTHORIZED


def test_register_and_login(db):
    result = auth_service.register(
        db, RegisterRequest(username="new_user", password="Secret@123", real_name=" 新同学 ")
    )
    assert result["token"]
    assert result["token_type"] == "Bearer"
    assert result["user"]["username"] == "new_user"
    assert result["user"]["real_name"] == "新同学"
    assert result["user"]["role"] == "student"
    assert "password" not in result["user"]
    assert "password_hash" not in result["user"]

    logged = auth_service.login(db, LoginRequest(username="new_user", password="Secret@123"))
    assert logged["user"]["username"] == "new_user"


def test_register_duplicate_username(db):
    auth_service.register(
        db, RegisterRequest(username="dup_user", password="Secret@123", real_name="甲")
    )
    with pytest.raises(AppError) as exc:
        auth_service.register(
            db, RegisterRequest(username="dup_user", password="Secret@123", real_name="乙")
        )
    assert exc.value.code == ErrorCode.USERNAME_EXISTS


def test_login_failure_same_error_for_unknown_and_wrong_password(db):
    auth_service.register(
        db, RegisterRequest(username="login_u", password="Secret@123", real_name="丙")
    )
    for request in [
        LoginRequest(username="login_u", password="Wrong@123"),
        LoginRequest(username="no_such_user", password="Secret@123"),
    ]:
        with pytest.raises(AppError) as exc:
            auth_service.login(db, request)
        assert exc.value.code == ErrorCode.LOGIN_FAILED


def test_register_schema_validation():
    with pytest.raises(ValueError):
        RegisterRequest(username="ab", password="Secret@123", real_name="甲")
    with pytest.raises(ValueError):
        RegisterRequest(username="bad-name", password="Secret@123", real_name="甲")
    with pytest.raises(ValueError):
        RegisterRequest(username="good_name", password="123", real_name="甲")
    with pytest.raises(ValueError):
        RegisterRequest(username="good_name", password="Secret@123", real_name="   ")


def test_auth_api_register_login_me(client, admin_headers):
    resp = client.post(
        "/api/v1/auth/register",
        json={"username": "api_user", "password": "Secret@123", "real_name": "接口用户"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    token = body["data"]["token"]

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["data"]["username"] == "api_user"

    bad = client.post("/api/v1/auth/login", json={"username": "api_user", "password": "wrong"})
    assert bad.status_code == 401
    assert bad.json() == {"code": 40102, "message": "用户名或密码错误", "data": None}

    unauth = client.get("/api/v1/auth/me")
    assert unauth.status_code == 401
    assert unauth.json()["code"] == 40101

    student_try_admin = client.get(
        "/api/v1/stats/overview", headers={"Authorization": f"Bearer {token}"}
    )
    assert student_try_admin.status_code == 403
    assert student_try_admin.json()["code"] == 40301
