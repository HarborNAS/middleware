import pytest

from middlewared.service_exception import ValidationErrors
from middlewared.test.integration.assets.account import user
from middlewared.test.integration.assets.product import set_fips_available
from middlewared.test.integration.utils import call
from middlewared.utils.security import MAX_PASSWORD_HISTORY


TEST_HISTORY = 5
USERNAME = "historypwduser"
PASSWORD = "Canary"
REUSE_ERROR = "requires a password that does not match"


@pytest.fixture(scope="module")
def password_history():
    with set_fips_available(True):
        call("system.security.update", {"password_history_length": TEST_HISTORY}, job=True)
        try:
            yield
        finally:
            call("system.security.update", {"password_history_length": None}, job=True)


@pytest.fixture(scope="function")
def history_user(password_history):
    with user({
        "username": USERNAME,
        "full_name": USERNAME,
        "group_create": True,
        "password": PASSWORD,
    }) as created:
        yield created


def test_set_password_stores_usable_history(history_user):
    for i in range(TEST_HISTORY):
        call("user.set_password", {"username": USERNAME, "new_password": f"Canary{i}"})

    stored = call("user.get_instance", history_user["id"])["password_history"]
    assert len(stored) == TEST_HISTORY, str(stored)
    for i in range(TEST_HISTORY):
        with pytest.raises(ValidationErrors, match=REUSE_ERROR):
            call("user.set_password", {"username": USERNAME, "new_password": f"Canary{i}"})

    call("user.set_password", {"username": USERNAME, "new_password": PASSWORD})


def test_set_password_history_maximum(history_user):
    for i in range(MAX_PASSWORD_HISTORY + 2):
        call("user.set_password", {"username": USERNAME, "new_password": f"Canary{i}"})

    stored = call("user.get_instance", history_user["id"])["password_history"]
    assert len(stored) == MAX_PASSWORD_HISTORY, str(stored)
