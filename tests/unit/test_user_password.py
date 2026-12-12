import pytest
from app.models.user import User

def make_user(password: str = "OldPass123!") -> User:
    """Build a User in memory with a hashed password for testing."""
    return User(
        first_name="Jimmy",
        last_name="Testcase",
        email="jimmy.testcase@example.com",
        username="jimmytestcase",
        password=User.hash_password(password),
    )

def test_change_password_with_correct_current_password():
    user = make_user("OldPass123!")

    user.change_password("OldPass123!", "NewPass456!")

    assert user.verify_password("NewPass456!")
    assert not user.verify_password("OldPass123!")


def test_change_password_with_incorrect_current_password():
    user = make_user("OldPass123!")
    original_hash = user.password

    with pytest.raises(ValueError, match="Current password is incorrect"):
        user.change_password("WrongPass999!", "NewPass456!")

    assert user.password == original_hash #nothing changed


def test_new_password_is_hashed_not_plain_text():
    user = make_user("OldPass123!")
    user.change_password("OldPass123!", "NewPass456!")

    assert user.password != "NewPass456!"
    assert user.password.startswith("$2") # bcrypt hash prefix


def test_change_password_updates_timestamp():
    user = make_user()
    user.updated_at = None

    user.change_password("OldPass123!", "NewPass456!")

    assert user.updated_at is not None


