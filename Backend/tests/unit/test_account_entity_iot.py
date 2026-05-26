from app.domain.entities.account import Account


def test_account_defaults_iot_disabled():
    account = Account(
        account_id=1, username="u", password="p",
        full_name="f", role=Account.ROLE_LANDLORD,
    )
    assert account.iot_enabled == 0
    assert account.iot_is_enabled() is False


def test_account_iot_enable_disable_helpers():
    account = Account(
        account_id=1, username="u", password="p",
        full_name="f", role=Account.ROLE_LANDLORD,
    )
    account.enable_iot()
    assert account.iot_enabled == 1
    assert account.iot_is_enabled() is True
    account.disable_iot()
    assert account.iot_enabled == 0
    assert account.iot_is_enabled() is False
