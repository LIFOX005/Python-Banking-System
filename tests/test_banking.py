
from decimal import Decimal
import pytest
from banking.system import (
    Bank,
    InsufficientFundsError,
    InvalidAmountError,
    AccountNotFoundError,
)


def test_deposit_and_balance():
    bank = Bank("PyBank")
    acct = bank.create_savings_account("Alice", Decimal("500.00"))
    acct.deposit(Decimal("150.00"))
    assert acct.balance == Decimal("650.00")
    assert len(acct.get_transaction_history()) == 2


def test_savings_minimum_balance_enforced():
    bank = Bank("PyBank")
    acct = bank.create_savings_account("Alice", Decimal("150.00"))
    with pytest.raises(InsufficientFundsError):
        acct.withdraw(Decimal("100.00"))


def test_checking_overdraft_allowed_within_limit():
    bank = Bank("PyBank")
    acct = bank.create_checking_account("Bob", Decimal("50.00"))
    acct.withdraw(Decimal("200.00"))
    assert acct.balance == Decimal("-150.00")


def test_invalid_negative_deposit():
    bank = Bank("PyBank")
    acct = bank.create_checking_account("Bob", Decimal("50.00"))
    with pytest.raises(InvalidAmountError):
        acct.deposit(Decimal("-10.00"))


def test_transfer_between_accounts():
    bank = Bank("PyBank")
    alice = bank.create_savings_account("Alice", Decimal("500.00"))
    bob = bank.create_checking_account("Bob", Decimal("100.00"))

    bank.transfer(alice.account_number, bob.account_number, Decimal("200.00"))
    assert alice.balance == Decimal("300.00")
    assert bob.balance == Decimal("300.00")


def test_missing_account_raises_error():
    bank = Bank("PyBank")
    with pytest.raises(AccountNotFoundError):
        bank.get_account("ACCT-000000")
