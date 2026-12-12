
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import Dict, List
import uuid


class BankingError(Exception):
    """Base exception for all banking operations."""


class InvalidAmountError(BankingError):
    """Raised when a transaction amount is zero or negative."""


class InsufficientFundsError(BankingError):
    """Raised when a withdrawal exceeds available balance or limits."""


class AccountNotFoundError(BankingError):
    """Raised when an account number does not exist in the bank."""


class TransactionType(Enum):
    DEPOSIT = "DEPOSIT"
    WITHDRAWAL = "WITHDRAWAL"
    INTEREST = "INTEREST"


@dataclass(frozen=True)
class Transaction:
    transaction_type: TransactionType
    amount: Decimal
    balance_after: Decimal
    description: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    transaction_id: str = field(default_factory=lambda: uuid.uuid4().hex[:8].upper())

    def __str__(self) -> str:
        ts = self.timestamp.strftime("%Y-%m-%d %H:%M:%S UTC")
        return (
            f"[{ts}] {self.transaction_id} | {self.transaction_type.value:<10} | "
            f"${self.amount:>8.2f} | Balance: ${self.balance_after:>8.2f} | {self.description}"
        )


class BankAccount(ABC):
    def __init__(self, account_number: str, owner_name: str, initial_deposit: Decimal = Decimal("0.00")) -> None:
        if initial_deposit < Decimal("0.00"):
            raise InvalidAmountError("Initial deposit cannot be negative.")
        self._account_number = account_number
        self._owner_name = owner_name
        self._balance = Decimal("0.00")
        self._transactions: List[Transaction] = []

        if initial_deposit > Decimal("0.00"):
            self.deposit(initial_deposit, description="Initial deposit")

    @property
    def account_number(self) -> str:
        return self._account_number

    @property
    def owner_name(self) -> str:
        return self._owner_name

    @property
    def balance(self) -> Decimal:
        return self._balance

    def _validate_positive_amount(self, amount: Decimal) -> None:
        if amount <= Decimal("0.00"):
            raise InvalidAmountError("Transaction amount must be greater than zero.")

    def _record_transaction(
        self, transaction_type: TransactionType, amount: Decimal, description: str
    ) -> Transaction:
        tx = Transaction(
            transaction_type=transaction_type,
            amount=amount,
            balance_after=self._balance,
            description=description,
        )
        self._transactions.append(tx)
        return tx

    def deposit(self, amount: Decimal, description: str = "Cash deposit") -> Transaction:
        self._validate_positive_amount(amount)
        self._balance += amount
        return self._record_transaction(TransactionType.DEPOSIT, amount, description)

    @abstractmethod
    def withdraw(self, amount: Decimal, description: str = "Cash withdrawal") -> Transaction:
        pass

    def get_transaction_history(self) -> List[Transaction]:
        return list(self._transactions)


class SavingsAccount(BankAccount):
    def __init__(
        self,
        account_number: str,
        owner_name: str,
        initial_deposit: Decimal = Decimal("0.00"),
        minimum_balance: Decimal = Decimal("100.00"),
        annual_interest_rate: Decimal = Decimal("0.04"),
    ) -> None:
        super().__init__(account_number, owner_name, initial_deposit)
        self._minimum_balance = minimum_balance
        self._annual_interest_rate = annual_interest_rate

    def withdraw(self, amount: Decimal, description: str = "Savings withdrawal") -> Transaction:
        self._validate_positive_amount(amount)
        if self._balance - amount < self._minimum_balance:
            raise InsufficientFundsError(
                f"Withdrawal denied: balance cannot fall below ${self._minimum_balance:.2f}."
            )
        self._balance -= amount
        return self._record_transaction(TransactionType.WITHDRAWAL, amount, description)

    def apply_monthly_interest(self) -> Transaction:
        monthly_interest = (self._balance * (self._annual_interest_rate / Decimal("12"))).quantize(
            Decimal("0.01")
        )
        self._balance += monthly_interest
        return self._record_transaction(TransactionType.INTEREST, monthly_interest, "Monthly interest")


class CheckingAccount(BankAccount):
    def __init__(
        self,
        account_number: str,
        owner_name: str,
        initial_deposit: Decimal = Decimal("0.00"),
        overdraft_limit: Decimal = Decimal("200.00"),
    ) -> None:
        super().__init__(account_number, owner_name, initial_deposit)
        self._overdraft_limit = overdraft_limit

    def withdraw(self, amount: Decimal, description: str = "Checking withdrawal") -> Transaction:
        self._validate_positive_amount(amount)
        if self._balance - amount < -self._overdraft_limit:
            raise InsufficientFundsError(
                f"Withdrawal denied: exceeds overdraft limit of ${self._overdraft_limit:.2f}."
            )
        self._balance -= amount
        return self._record_transaction(TransactionType.WITHDRAWAL, amount, description)


class Bank:
    def __init__(self, name: str) -> None:
        self.name = name
        self._accounts: Dict[str, BankAccount] = {}

    def _generate_account_number(self) -> str:
        return f"ACCT-{uuid.uuid4().hex[:6].upper()}"

    def create_savings_account(
        self, owner_name: str, initial_deposit: Decimal = Decimal("0.00")
    ) -> SavingsAccount:
        acct_num = self._generate_account_number()
        account = SavingsAccount(acct_num, owner_name, initial_deposit)
        self._accounts[acct_num] = account
        return account

    def create_checking_account(
        self, owner_name: str, initial_deposit: Decimal = Decimal("0.00")
    ) -> CheckingAccount:
        acct_num = self._generate_account_number()
        account = CheckingAccount(acct_num, owner_name, initial_deposit)
        self._accounts[acct_num] = account
        return account

    def get_account(self, account_number: str) -> BankAccount:
        if account_number not in self._accounts:
            raise AccountNotFoundError(f"Account '{account_number}' not found.")
        return self._accounts[account_number]

    def transfer(self, from_acct_num: str, to_acct_num: str, amount: Decimal) -> None:
        source = self.get_account(from_acct_num)
        destination = self.get_account(to_acct_num)
        source.withdraw(amount, description=f"Transfer to {to_acct_num}")
        destination.deposit(amount, description=f"Transfer from {from_acct_num}")


if __name__ == "__main__":
    bank = Bank("PyBank")
    savings = bank.create_savings_account("Alice", Decimal("500.00"))
    checking = bank.create_checking_account("Bob", Decimal("100.00"))

    savings.deposit(Decimal("250.00"), "Paycheck")
    savings.apply_monthly_interest()
    bank.transfer(savings.account_number, checking.account_number, Decimal("200.00"))
    checking.withdraw(Decimal("350.00"), "Rent payment")

    print(f"--- {savings.owner_name}'s Savings ({savings.account_number}) ---")
    for tx in savings.get_transaction_history():
        print(tx)

    print(f"\n--- {checking.owner_name}'s Checking ({checking.account_number}) ---")
    for tx in checking.get_transaction_history():
        print(tx)
