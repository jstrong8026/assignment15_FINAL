from uuid import uuid4
import pytest
import requests
from tests.e2e.test_fastapi_calculator import register_and_login

@pytest.fixture
def base_url(fastapi_server: str) -> str:
    return fastapi_server.rstrip("/")

@pytest.fixture
def auth_headers(base_url):
    user_data = {
        "first_name": "Error",
        "last_name": "McFailure",
        "email": f"error_{uuid4()}@example.com",
        "username": f"error_user_{uuid4()}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }
    token_data = register_and_login(base_url, user_data)
    return {"Authorization": f"Bearer {token_data['access_token']}"}


def test_create_calculation_invalid_type(base_url, auth_headers):
    payload = {"type": "modulus", "inputs": [10, 3]}
    response = requests.post(f"{base_url}/calculations",
                             json=payload, headers=auth_headers)
    assert response.status_code == 422, response.text
    assert "Type must be one of" in response.text


def test_list_calculations_without_auth_header(base_url):
    #no authorization header sent
    response = requests.get(f"{base_url}/calculations")
    assert response.status_code == 401, response.text
    assert response.json()["detail"] == "Not authenticated"


def test_list_calculations_with_invalid_token(base_url):
    invalid_headers = {"Authorization": "Bearer invalidtoken123"} #intentionally bad header
    response = requests.get(f"{base_url}/calculations", 
                            headers=invalid_headers)
    assert response.status_code == 401, response.text
    assert response.json()["detail"] == "Could not validate credentials"


def test_create_divide_by_zero_calculation(base_url, auth_headers):
    payload = {"type": "division", "inputs": [10, 0]}
    response = requests.post(f"{base_url}/calculations",
                             json=payload, headers=auth_headers)
    assert response.status_code == 422, response.text
    assert "Cannot divide by zero" in response.text


def test_create_calculation_with_insufficient_inputs(base_url, auth_headers):
    payload = {"type": "addition", "inputs": [10]}
    response = requests.post(f"{base_url}/calculations",
                             json=payload, headers=auth_headers)
    assert response.status_code == 422, response.text
    assert "List should have at least 2 items after validation, not 1" in response.text


def test_send_same_user_email_data_twice(base_url):
    user_data = {
        "first_name": "Duplicate",
        "last_name": "User",
        "email": f"error_{uuid4()}@example.com",
        "username": f"error_user_{uuid4()}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }
    # First registration should succeed
    response1 = requests.post(f"{base_url}/auth/register", json=user_data)
    assert response1.status_code == 201, response1.text

    # Second registration with the same email should fail
    response2 = requests.post(f"{base_url}/auth/register", json=user_data)
    assert response2.status_code == 400, response2.text
    assert "Username or email already exists" in response2.text


def test_login_with_wrong_password(base_url):
    user_data = {
        "first_name": "Wrong",
        "last_name": "Password",
        "email": f"wrongpass_{uuid4()}@example.com",
        "username": f"wrongpass_{uuid4()}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }
    #create a real user
    reg = requests.post(f"{base_url}/auth/register", json=user_data)
    assert reg.status_code == 201, reg.text

    #real user, wrong password
    login_payload = {"username": user_data["username"], "password": "WrongPass123!"}
    response = requests.post(f"{base_url}/auth/login",
                             json=login_payload)
    assert response.status_code == 401, response.text
    assert "Invalid username or password" in response.text


def test_passwords_do_not_match(base_url):
    user_data = {
        "first_name": "Mismatch",
        "last_name": "User",
        "email": f"mismatch_{uuid4()}@example.com",
        "username": f"mismatch_{uuid4()}",
        "password": "WrongPass123!",
        "confirm_password": "SecurePass123!",
    }
    response = requests.post(f"{base_url}/auth/register",
                             json=user_data)
    assert response.status_code == 422, response.text
    assert "Passwords do not match" in response.text


def test_registration_with_missing_fields(base_url):
    user_data = {
        "first_name": "Missing",
        "last_name": "Fields",
        # Missing email and username
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }
    response = requests.post(f"{base_url}/auth/register", json=user_data)
    assert response.status_code == 422, response.text
    assert "Field required" in response.text


def test_calculation_not_found(base_url, auth_headers):
    # Attempt to retrieve a calculation with a non-existent ID
    non_existent_id = str(uuid4())
    response = requests.get(f"{base_url}/calculations/{non_existent_id}",
                            headers=auth_headers)
    assert response.status_code == 404, response.text
    assert "Calculation not found" in response.text


def test_invalid_uuid_format(base_url, auth_headers):
    # Attempt to retrieve a calculation with an invalid UUID format
    invalid_uuid = "12345-invalid-uuid"
    response = requests.get(f"{base_url}/calculations/{invalid_uuid}",
                            headers=auth_headers)
    assert response.status_code == 400, response.text
    assert "Invalid calculation id format." in response.text


def test_update_calculation_with_invalid_inputs(base_url, auth_headers):
    # Create a valid calculation to edit
    create = requests.post(f"{base_url}/calculations",
                           json={"type": "addition", "inputs": [1, 2]},
                           headers=auth_headers)
    assert create.status_code == 201, create.text
    calc_id = create.json()["id"]

    # Intentionally update with only one input to trigger validation error
    response = requests.put(f"{base_url}/calculations/{calc_id}",
                            json={"inputs": [4]},
                            headers=auth_headers)

    assert response.status_code == 422, response.text
    assert "at least 2 items" in response.text


def test_userA_creates_and_userB_cannot_edit(base_url):
    # Register and login User A
    userA_data = {
        "first_name": "User",
        "last_name": "A",
        "email": f"userA_{uuid4()}@example.com",
        "username": f"userA_{uuid4()}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }
    tokenA = register_and_login(base_url, userA_data)

    # User A creates a calculation
    create_response = requests.post(f"{base_url}/calculations",
                                    json={"type": "addition", "inputs": [1, 2]},
                                    headers={"Authorization": f"Bearer {tokenA['access_token']}"})
    assert create_response.status_code == 201, create_response.text
    calc_id = create_response.json()["id"]

    # Register and login User B
    userB_data = {
        "first_name": "User",
        "last_name": "B",
        "email": f"userB_{uuid4()}@example.com",
        "username": f"userB_{uuid4()}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }
    tokenB = register_and_login(base_url, userB_data)

    # User B attempts to edit User A's calculation
    edit_response = requests.put(f"{base_url}/calculations/{calc_id}",
                                 json={"inputs": [3, 4]},
                                 headers={"Authorization": f"Bearer {tokenB['access_token']}"})
    
    assert edit_response.status_code == 404, edit_response.text
    assert edit_response.json()["detail"] == "Calculation not found."

    # User A's calculation remains unchanged
    check = requests.get(f"{base_url}/calculations/{calc_id}",
                         headers={"Authorization": f"Bearer {tokenA['access_token']}"})
    assert check.status_code == 200, check.text
    assert check.json()["inputs"] == [1, 2]
