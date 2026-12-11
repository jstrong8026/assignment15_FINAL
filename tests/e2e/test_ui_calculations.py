from uuid import uuid4
from playwright.sync_api import Page, expect

def register_and_login(page: Page, base_url: str) -> None:
    """Create a new user, register them, and log in."""
    unique = uuid4().hex[:8]
    username = f"calc_user_{unique}"
    password = "SecurePass123!"

    page.goto(f"{base_url}/register")
    page.fill("#username", username)
    page.fill("#email", f"calc_{unique}@example.com")
    page.fill("#first_name", "Calc")
    page.fill("#last_name", "Tester")
    page.fill("#password", password)
    page.fill("#confirm_password", password)
    page.click("button[type=submit]")
    expect(page.locator("#successAlert")).to_be_visible()

    page.goto(f"{base_url}/login")
    page.fill("#username", username)
    page.fill("#password", password)
    page.click("button[type=submit]")
    page.wait_for_url(f"{base_url}/dashboard")


def create_calculation(page: Page, calc_type: str, inputs: str) -> None:
    """Fill in and submit a new calculation form"""
    page.select_option("#calcType", calc_type)
    page.fill("#calcInputs", inputs)
    page.click("#calculationForm button[type=submit]")


# test creating a calculation and viewing the details
def test_create_and_view_calculation(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    register_and_login(page, base_url)

    create_calculation(page, "addition", "10, 5")
    expect(page.locator("#successMessage")).to_contain_text("Calculation created successfully")

    # The new row should show up in the table
    first_row = page.locator("#calculationsTable tr").first
    expect(first_row).to_contain_text("addition")
    expect(first_row).to_contain_text("15")

    # Click View and check the details page
    first_row.locator(".view-calc").click()
    page.wait_for_url("**/dashboard/view/**")
    expect(page.locator("#calcType")).to_have_text("addition")
    expect(page.locator("#calcInputs")).to_have_text("10, 5")
    expect(page.locator("#calcResult")).to_have_text("15")


# test editing a calculation and checking the updated result
def test_edit_calculation(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    register_and_login(page, base_url)
    create_calculation(page, "multiplication", "2, 3")
    expect(page.locator("#successMessage")).to_be_visible()

    # Go to the Edit page from the dashboard
    page.locator("#calculationsTable tr").first.locator(".edit-calc").click()
    page.wait_for_url("**/dashboard/edit/**")

    # The form should be pre-filled, and the type locked
    expect(page.locator("#calcInputs")).to_have_value("2, 3")
    expect(page.locator("#calcType")).to_have_value("multiplication")
    expect(page.locator("#calcType")).not_to_be_editable()

    # Change the inputs and save
    page.fill("#calcInputs", "4, 5")
    page.click("#editForm button[type=submit]")
    expect(page.locator("#successMessage")).to_contain_text("New result: 20")

    # It should send us to the View page with the new result
    page.wait_for_url("**/dashboard/view/**")
    expect(page.locator("#calcResult")).to_have_text("20")


# test deleting a calculation
def test_delete_calculation_from_view_page(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    register_and_login(page, base_url)
    create_calculation(page, "subtraction", "9, 4")
    expect(page.locator("#successMessage")).to_be_visible()

    page.locator("#calculationsTable tr").first.locator(".view-calc").click()
    page.wait_for_url("**/dashboard/view/**")
    expect(page.locator("#calcResult")).to_have_text("5")

    # Click "OK" on the "Are you sure?" popup
    page.once("dialog", lambda dialog: dialog.accept())
    page.click("#deleteBtn")

    # We should be back on the dashboard with no calculations
    page.wait_for_url(f"{base_url}/dashboard")
    expect(page.locator("#calculationsTable")).to_contain_text("No calculations found")


# test divide by zero message
def test_divide_by_zero_shows_error_on_dashboard(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    register_and_login(page, base_url)

    post_requests = []
    page.on("request", lambda req: post_requests.append(req) if req.method == "POST" else None)

    create_calculation(page, "division", "10, 0")

    expect(page.locator("#errorAlert")).to_be_visible()
    expect(page.locator("#errorMessage")).to_have_text("Cannot divide by zero")
    assert post_requests == [], "Browser should block divide-by-zero before calling the API"
    
    
def test_edit_rejects_single_number(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    register_and_login(page, base_url)
    create_calculation(page, "addition", "1, 2")
    expect(page.locator("#successMessage")).to_be_visible()

    page.locator("#calculationsTable tr").first.locator(".edit-calc").click()
    page.wait_for_url("**/dashboard/edit/**")
    expect(page.locator("#calcInputs")).to_have_value("1, 2")

    # Track any PUT requests the page sends
    put_requests = []
    page.on("request", lambda req: put_requests.append(req) if req.method == "PUT" else None)

    page.fill("#calcInputs", "7")
    page.click("#editForm button[type=submit]")

    expect(page.locator("#errorMessage")).to_contain_text("at least two numbers")
    assert put_requests == [], "Page should not call the API with invalid input"


def test_header_shows_user_and_logout_works(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    register_and_login(page, base_url)

    # Logged-in nav is visible, logged-out nav is hidden
    expect(page.locator("#layoutUserWelcome")).to_contain_text("Welcome, calc_user_")
    expect(page.locator("#loggedOutNav")).to_be_hidden()

    page.once("dialog", lambda dialog: dialog.accept())
    page.click("#layoutLogoutBtn")

    page.wait_for_url(f"{base_url}/login")
    expect(page.locator("#loggedOutNav")).to_be_visible()
    token = page.evaluate("localStorage.getItem('access_token')")
    assert token is None


def test_logged_out_user_is_redirected_to_login(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    page.goto(f"{base_url}/dashboard")
    page.wait_for_url(f"{base_url}/login")


def test_user_cannot_view_another_users_calculation(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")

    # User A creates a calculation and grabs its View URL
    register_and_login(page, base_url)
    create_calculation(page, "addition", "1, 2")
    expect(page.locator("#successMessage")).to_be_visible()
    view_url = page.locator("#calculationsTable tr").first.locator(".view-calc").get_attribute("href")

    # Log out (clear the token) and log in as User B
    page.evaluate("localStorage.clear()")
    register_and_login(page, base_url)

    # User B tries to open User A's calculation
    page.goto(f"{base_url}{view_url}")
    expect(page.locator("#errorMessage")).to_contain_text("Calculation not found")
    expect(page.locator("#calcDetails")).to_be_hidden()


def test_dashboard_rejects_non_numeric_input(page: Page, fastapi_server: str):
    base_url = fastapi_server.rstrip("/")
    register_and_login(page, base_url)

    post_requests = []
    page.on("request", lambda req: post_requests.append(req) if req.method == "POST" else None)

    create_calculation(page, "addition", "5, abc")

    expect(page.locator("#errorMessage")).to_have_text("All inputs must be valid numbers")
    assert post_requests == []