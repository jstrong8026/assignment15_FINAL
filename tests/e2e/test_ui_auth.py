from uuid import uuid4
from playwright.sync_api import Page, expect

def test_register_with_valid_data(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    unique = uuid4().hex[:8]

    #Open registration page
    page.goto(f"{base_url}/register")

    #fill in fields and submit
    page.fill("#username", f"ui_user_{unique}")
    page.fill("#email", f"ui_{unique}@example.com")
    page.fill("#first_name", "UI")
    page.fill("#last_name", "Tester")
    page.fill("#password", "SecurePass123!")
    page.fill("#confirm_password", "SecurePass123!")
    page.click("button[type=submit]")

    expect(page.locator("#successAlert")).to_be_visible()
    expect(page.locator("#successMessage")).to_contain_text("Registration successful")


def test_register_with_short_password(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    unique = uuid4().hex[:8]

    #Open registration page
    page.goto(f"{base_url}/register")

    #fill in fields with a short password and submit
    page.fill("#username", f"ui_user_{unique}")
    page.fill("#email", f"ui_{unique}@example.com")
    page.fill("#first_name", "Shortpass")
    page.fill("#last_name", "Tester")
    page.fill("#password", "Hi1")
    page.fill("#confirm_password", "Hi1")

    requests_sent = []
    page.on("request", lambda req: requests_sent.append(req.url))
    page.click("button[type=submit]")

    expect(page.locator("#errorAlert")).to_be_visible()
    expect(page.locator("#errorMessage")).to_contain_text("Password must be at least 8 characters")
    assert not any("/auth/register" in url for url in requests_sent)


def test_login_with_valid_credentials(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    unique = uuid4().hex[:8]

    #open registration page to create user
    page.goto(f"{base_url}/register")

    #fill in fields and submit
    page.fill("#username", f"ui_user_{unique}")
    page.fill("#email", f"ui_{unique}@example.com")
    page.fill("#first_name", "UI")
    page.fill("#last_name", "Tester")
    page.fill("#password", "SecurePass123!")
    page.fill("#confirm_password", "SecurePass123!")
    page.click("button[type=submit]")

    expect(page.locator("#successAlert")).to_be_visible()

    #Now login with the newly created user
    page.goto(f"{base_url}/login")
    page.fill("#username", f"ui_user_{unique}")
    page.fill("#password", "SecurePass123!")
    page.click("button[type=submit]")

    expect(page.locator("#successMessage")).to_contain_text("Login successful")
    token = page.evaluate("localStorage.getItem('access_token')")
    assert token is not None, "Access token was not stored in localStorage"


def test_login_with_invalid_password(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    unique = uuid4().hex[:8]

    #open registration page to create user
    page.goto(f"{base_url}/register")

    #fill in fields and submit
    page.fill("#username", f"ui_user_{unique}")
    page.fill("#email", f"ui_{unique}@example.com")
    page.fill("#first_name", "UI")
    page.fill("#last_name", "Tester")
    page.fill("#password", "SecurePass123!")
    page.fill("#confirm_password", "SecurePass123!")
    page.click("button[type=submit]")

    expect(page.locator("#successAlert")).to_be_visible()

    #Now login with the newly created user
    page.goto(f"{base_url}/login")
    page.fill("#username", f"ui_user_{unique}")
    page.fill("#password", "WrongPass321!")
    with page.expect_response("**/auth/login") as response_info:
        page.click("button[type=submit]")

    assert response_info.value.status == 401
    expect(page.locator("#errorAlert")).to_be_visible()
    expect(page.locator("#errorMessage")).to_contain_text("Invalid username or password")