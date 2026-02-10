class BankingError(Exception):
    """Base class for all banking domain errors."""

    status_code = 400

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class AccountNotFoundError(BankingError):
    status_code = 404


class UnauthorizedAccountAccessError(BankingError):
    status_code = 403


class AccountNotActiveError(BankingError):
    status_code = 400


class InsufficientFundsError(BankingError):
    status_code = 400


class CurrencyMismatchError(BankingError):
    status_code = 400


class DailyTransferLimitExceededError(BankingError):
    status_code = 400


class DuplicateUserError(BankingError):
    status_code = 409
