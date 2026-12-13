from uuid import uuid4
from playwright.sync_api import Page, expect

PASSWORD = "SecurePass123!"
NEW_PASSWORD = "NewSecure456!"

def register_via_api(page: Page, base_url: str) -> dict:
    """Create a user through fastAPI and return details"""
    unique = uuid4().hex[:8]
    user = {
        "first_name": "Profile",
        "last_name": "Tester",
        "email": f"ui_profile_{unique}@example.com",
        "username": f"ui_profile_{unique}",
        "password": PASSWORD,
        "confirm_password": PASSWORD,
    }
    response = page.request.post(f"{base_url}/auth/register", data=user)
    assert response.status == 201, response.text()
    return user


def login_via_ui(page: Page, base_url: str, username: str, password: str) -> None:
    """Fill in and submit the login form."""
    page.goto(f"{base_url}/login")
    page.fill("#username", username)
    page.fill("#password", password)
    page.click("button[type=submit]")


def go_to_profile(page: Page, base_url: str) -> dict:
    """Log in a brand-new user and open the profile page from the header."""
    user = register_via_api(page, base_url)
    login_via_ui(page, base_url, user["username"], PASSWORD)
    page.wait_for_url(f"{base_url}/dashboard")
    page.click("#profileLink")
    page.wait_for_url(f"{base_url}/profile")
    expect(page.locator("#profileForm")).to_be_visible()   # wait for the profile to load
    return user

def test_change_password_then_relogin(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    user = go_to_profile(page, base_url)

    # Change the password
    page.fill("#currentPassword", PASSWORD)
    page.fill("#newPassword", NEW_PASSWORD)
    page.fill("#confirmNewPassword", NEW_PASSWORD)
    page.click("#passwordForm button[type=submit]")
    expect(page.locator("#successMessage")).to_contain_text("Password changed successfully")

    # We're logged out and sent to the login page
    page.wait_for_url(f"{base_url}/login")
    assert page.evaluate("localStorage.getItem('access_token')") is None

    # The OLD password no longer works
    login_via_ui(page, base_url, user["username"], PASSWORD)
    expect(page.locator("#errorMessage")).to_contain_text("Invalid username or password")

    # The NEW password does
    login_via_ui(page, base_url, user["username"], NEW_PASSWORD)
    page.wait_for_url(f"{base_url}/dashboard")


def test_wrong_current_password_shows_error(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    go_to_profile(page, base_url)

    page.fill("#currentPassword", "WrongPass999!")
    page.fill("#newPassword", NEW_PASSWORD)
    page.fill("#confirmNewPassword", NEW_PASSWORD)

    with page.expect_response(
        lambda r: r.url.endswith("/users/me/password") and r.request.method == "PUT"
    ) as response_info:
        page.click("#passwordForm button[type=submit]")

    assert response_info.value.status == 400
    expect(page.locator("#errorMessage")).to_have_text("Current password is incorrect")

    # Still logged in: a 400 must NOT log the user out
    assert page.url.endswith("/profile")
    assert page.evaluate("localStorage.getItem('access_token')") is not None


def test_password_form_validation_blocks_bad_input(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    go_to_profile(page, base_url)

    put_requests = []
    page.on("request", lambda req: put_requests.append(req) if req.method == "PUT" else None)

    # Weak new password
    page.fill("#currentPassword", PASSWORD)
    page.fill("#newPassword", "weakpass1!")
    page.fill("#confirmNewPassword", "weakpass1!")
    page.click("#passwordForm button[type=submit]")
    expect(page.locator("#errorMessage")).to_have_text(
        "Password must contain at least one uppercase letter")

    # Mismatched confirmation
    page.fill("#newPassword", NEW_PASSWORD)
    page.fill("#confirmNewPassword", "Different789!")
    page.click("#passwordForm button[type=submit]")
    expect(page.locator("#errorMessage")).to_have_text(
        "New password and confirmation do not match")

    assert put_requests == [], "Browser should block these before calling the API"


def test_profile_shows_user_info(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    user = go_to_profile(page, base_url)

    expect(page.locator("#firstName")).to_have_value("Profile")
    expect(page.locator("#lastName")).to_have_value("Tester")
    expect(page.locator("#profileUsername")).to_have_value(user["username"])
    expect(page.locator("#profileEmail")).to_have_value(user["email"])


def test_update_username_updates_header(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    go_to_profile(page, base_url)
    new_username = f"renamed_{uuid4().hex[:8]}"

    page.fill("#profileUsername", new_username)
    page.click("#profileForm button[type=submit]")

    expect(page.locator("#successMessage")).to_have_text("Profile updated successfully")
    expect(page.locator("#layoutUserWelcome")).to_have_text(f"Welcome, {new_username}!")

    # Still correct on another page (read from localStorage)
    page.click("text=Dashboard")
    page.wait_for_url(f"{base_url}/dashboard")
    expect(page.locator("#layoutUserWelcome")).to_have_text(f"Welcome, {new_username}!")


def test_duplicate_username_shows_error(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    other_user = register_via_api(page, base_url)    # someone who already has the name
    go_to_profile(page, base_url)

    page.fill("#profileUsername", other_user["username"])
    page.click("#profileForm button[type=submit]")

    expect(page.locator("#errorMessage")).to_have_text("Username is already taken")


def test_profile_form_validation(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    go_to_profile(page, base_url)

    # Nothing changed
    page.click("#profileForm button[type=submit]")
    expect(page.locator("#errorMessage")).to_have_text("No changes to save")

    # Invalid email
    page.fill("#profileEmail", "bob@nowhere")
    page.click("#profileForm button[type=submit]")
    expect(page.locator("#errorMessage")).to_have_text("Please enter a valid email address")

    # Username too short
    page.fill("#profileEmail", "bob@example.com")
    page.fill("#profileUsername", "ab")
    page.click("#profileForm button[type=submit]")
    expect(page.locator("#errorMessage")).to_have_text(
        "Username must be between 3 and 50 characters")


def test_profile_requires_login(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    page.goto(f"{base_url}/profile")
    page.wait_for_url(f"{base_url}/login")