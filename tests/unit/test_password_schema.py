import pytest
from pydantic import ValidationError

from app.schemas.user import PasswordUpdate, check_password_strength


# check_password_strength on its own 

def test_strong_password_passes():
    check_password_strength("NewPass123!")   # meets rules - should not raise


@pytest.mark.parametrize("weak_password, expected_message", [
    ("Ab1!", "at least 8 characters"),
    ("newpass123!", "uppercase"),
    ("NEWPASS123!", "lowercase"),
    ("NewPassword!", "digit"),
    ("NewPass1234", "special character"),
])
def test_weak_passwords_fail(weak_password, expected_message):
    with pytest.raises(ValueError, match=expected_message):
        check_password_strength(weak_password)


# PasswordUpdate schema 

def test_valid_password_update():
    data = PasswordUpdate(
        current_password="OldPass123!",
        new_password="NewPass123!",
        confirm_new_password="NewPass123!",
    )
    assert data.new_password == "NewPass123!"


def test_confirmation_must_match():
    with pytest.raises(ValidationError, match="do not match"):
        PasswordUpdate(
            current_password="OldPass123!",
            new_password="NewPass123!",
            confirm_new_password="Different123!",
        )


def test_new_password_must_differ_from_current():
    with pytest.raises(ValidationError, match="must be different"):
        PasswordUpdate(
            current_password="SamePass123!",
            new_password="SamePass123!",
            confirm_new_password="SamePass123!",
        )


def test_weak_new_password_rejected():
    with pytest.raises(ValidationError, match="uppercase"):
        PasswordUpdate(
            current_password="OldPass123!",
            new_password="weakpass123!",
            confirm_new_password="weakpass123!",
        )