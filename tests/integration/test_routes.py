from uuid import uuid4
import pytest
from fastapi.testclient import TestClient

from app.main import app

@pytest.fixture
def client():
    with TestClient(app) as c: 
        yield c

def test_basic_route(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Welcome to the Calculations App" in response.text

def test_login_page_loads(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert "loginForm" in response.text

def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_register_page_loads(client):
    response = client.get("/register")
    assert response.status_code == 200
    assert "registrationForm" in response.text


def test_dashboard(client): 
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert "calculationForm" in response.text


def test_register_and_login_flow(client):
    unique = uuid4().hex[:8]
    user_data = {
        "first_name": "Route",
        "last_name": "Tester",
        "email": f"route_{unique}@example.com",
        "username": f"routetester_{unique}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }

    # Register the user
    reg = client.post("/auth/register", json=user_data)
    assert reg.status_code == 201, reg.text

    reg_data = reg.json()
    assert reg_data["username"] == user_data["username"]
    assert reg_data["email"] == user_data["email"]
    assert "password" not in reg_data

    #Log in with the registered user
    login_payload = {
        "username": user_data["username"],
        "password": user_data["password"],
    }
    login = client.post("/auth/login", json=login_payload)
    assert login.status_code == 200, login.text

    login_data = login.json()
    assert login_data["token_type"].lower() == "bearer"
    assert login_data["access_token"].count(".") == 2
    assert login_data["username"] == user_data["username"]


@pytest.fixture
def auth_headers(client): #register and login a user
    unique = uuid4().hex[:8]
    user_data = {
        "first_name": "Route",
        "last_name": "Tester",
        "email": f"route_{unique}@example.com",
        "username": f"routetester_{unique}",
        "password": "SecurePass123!",
        "confirm_password": "SecurePass123!",
    }
    #register user
    reg = client.post("/auth/register", json=user_data)
    assert reg.status_code == 201, reg.text

    #login user
    login = client.post("/auth/login", json={
        "username": user_data["username"],
        "password": user_data["password"],
    })
    assert login.status_code == 200, login.text

    #handle token and return headers
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_create_calculation(client, auth_headers):
    response = client.post("/calculations",
                           json={"type": "addition", "inputs": [10, 5]},
                           headers=auth_headers)
    assert response.status_code == 201, response.text
    assert response.json()["result"] == 15


def test_list_calculations(client, auth_headers):
    response = client.get("/calculations", headers=auth_headers)
    assert response.status_code == 200, response.text
    assert isinstance(response.json(), list)


def test_read_calculation(client, auth_headers):
    # First, create a calculation
    create_response = client.post("/calculations",
                                  json={"type": "addition", "inputs": [10, 5]},
                                  headers=auth_headers)
    assert create_response.status_code == 201, create_response.text
    calc_id = create_response.json()["id"]

    # Now, read the calculation
    read_response = client.get(f"/calculations/{calc_id}", headers=auth_headers)
    assert read_response.status_code == 200, read_response.text
    assert read_response.json()["result"] == 15


def test_update_calculation(client, auth_headers):
    # Create a calculation to update
    create_response = client.post("/calculations",
                                  json={"type": "addition", "inputs": [10, 5]},
                                  headers=auth_headers)
    assert create_response.status_code == 201, create_response.text
    calc_id = create_response.json()["id"]

    # Update the calculation
    update_response = client.put(f"/calculations/{calc_id}",
                                 json={"inputs": [20, 30]},
                                 headers=auth_headers)
    assert update_response.status_code == 200, update_response.text
    assert update_response.json()["result"] == 50


def test_update_calculation_division_by_zero_returns_400(client, auth_headers):
    # Create a calculation to update
    create = client.post("/calculations",
                         json={"type": "division", "inputs": [10, 2]},
                         headers=auth_headers)
    calc_id = create.json()["id"]

    response = client.put (f"/calculations/{calc_id}",
                           json={"inputs": [10, 0]},
                           headers=auth_headers)

    assert response.status_code == 400
    assert "divide by zero" in response.json()["detail"].lower()



def test_delete_calculation(client, auth_headers):
    # Create a calculation to delete
    create_response = client.post("/calculations",
                                  json={"type": "addition", "inputs": [10, 5]},
                                  headers=auth_headers)
    assert create_response.status_code == 201, create_response.text
    calc_id = create_response.json()["id"]

    # Delete the calculation
    delete_response = client.delete(f"/calculations/{calc_id}", headers=auth_headers)
    assert delete_response.status_code == 204, delete_response.text

    # Ensure the calculation is deleted
    read_response = client.get(f"/calculations/{calc_id}", headers=auth_headers)
    assert read_response.status_code == 404, read_response.text


def test_calculation_not_found(client, auth_headers):
    #Attempt to read a non-existent calculation
    non_existent_id = str(uuid4())
    response = client.get(f"/calculations/{non_existent_id}", headers=auth_headers)
    assert response.status_code == 404, response.text


def test_invalid_uuid_format(client, auth_headers):
    # Attempt to read a calculation with an invalid UUID format
    invalid_uuid = "12345-invalid-uuid"
    response = client.get(f"/calculations/{invalid_uuid}", headers=auth_headers)
    assert response.status_code == 400, response.text


def test_view_calculation_page_loads(client):
    response = client.get("/dashboard/view/abc123")
    assert response.status_code == 200
    assert "Calculation Details" in response.text
    assert '"abc123"' in response.text
    

def test_edit_calculation_page_loads(client):
    response = client.get("/dashboard/edit/abc123")
    assert response.status_code == 200
    assert "editForm" in response.text
    assert '"abc123"' in response.text


def test_profile_page_loads(client):
    response = client.get("/profile")
    assert response.status_code == 200
    assert "passwordForm" in response.text