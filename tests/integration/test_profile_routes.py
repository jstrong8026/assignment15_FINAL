from uuid import uuid4
import pytest
from fastapi.testclient import TestClient

from app.main import app

OLD_PASSWORD = "SecurePass123!"
NEW_PASSWORD = "NewSecure456!"


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def registered_user(client):
    """Register and log in a user. Returns their username and auth headers."""
    unique = uuid4().hex[:8]
    username = f"profile_{unique}"
    reg = client.post("/auth/register", json={
        "first_name": "Profile",
        "last_name": "Tester",
        "email": f"profile_{unique}@example.com",
        "username": username,
        "password": OLD_PASSWORD,
        "confirm_password": OLD_PASSWORD,
    })
    assert reg.status_code == 201, reg.text

    login = client.post("/auth/login", json={"username": username, "password": OLD_PASSWORD})
    assert login.status_code == 200, login.text
    token = login.json()["access_token"]

    return {"username": username, "headers": {"Authorization": f"Bearer {token}"}}


def login_status(client, username, password):
    """Try to log in and return just the status code."""
    return client.post("/auth/login", json={"username": username, "password": password}).status_code


def test_change_password_success(client, registered_user):
    response = client.put("/users/me/password", json={
        "current_password": OLD_PASSWORD,
        "new_password": NEW_PASSWORD,
        "confirm_new_password": NEW_PASSWORD,
    }, headers=registered_user["headers"])

    assert response.status_code == 200, response.text
    assert "updated successfully" in response.json()["message"]

    # The old password no longer works, and the new one does
    assert login_status(client, registered_user["username"], OLD_PASSWORD) == 401
    assert login_status(client, registered_user["username"], NEW_PASSWORD) == 200


def test_change_password_wrong_current_password(client, registered_user):
    response = client.put("/users/me/password", json={
        "current_password": "WrongPass999!",
        "new_password": NEW_PASSWORD,
        "confirm_new_password": NEW_PASSWORD,
    }, headers=registered_user["headers"])

    assert response.status_code == 400
    assert response.json()["detail"] == "Current password is incorrect"
    # The password was NOT changed
    assert login_status(client, registered_user["username"], OLD_PASSWORD) == 200


def test_change_password_confirmation_mismatch(client, registered_user):
    response = client.put("/users/me/password", json={
        "current_password": OLD_PASSWORD,
        "new_password": NEW_PASSWORD,
        "confirm_new_password": "Different789!",
    }, headers=registered_user["headers"])

    assert response.status_code == 422
    assert "do not match" in response.text


def test_change_password_weak_new_password(client, registered_user):
    response = client.put("/users/me/password", json={
        "current_password": OLD_PASSWORD,
        "new_password": "weakpassword",
        "confirm_new_password": "weakpassword",
    }, headers=registered_user["headers"])

    assert response.status_code == 422
    assert "uppercase" in response.text


def test_change_password_requires_login(client):
    response = client.put("/users/me/password", json={
        "current_password": OLD_PASSWORD,
        "new_password": NEW_PASSWORD,
        "confirm_new_password": NEW_PASSWORD,
    })

    assert response.status_code == 401