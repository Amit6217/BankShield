"""
BankShield Custom Exceptions.

Defines application-specific exceptions for consistent error handling.
"""


class BankShieldError(Exception):
    """Base exception for all BankShield errors."""

    def __init__(self, message: str = "An error occurred in BankShield"):
        self.message = message
        super().__init__(self.message)


class DataIngestionError(BankShieldError):
    """Raised when data ingestion fails."""

    def __init__(self, message: str = "Data ingestion failed"):
        super().__init__(message)


class DataValidationError(BankShieldError):
    """Raised when data validation fails."""

    def __init__(self, message: str = "Data validation failed", errors: list | None = None):
        self.errors = errors or []
        super().__init__(message)


class DataTransformationError(BankShieldError):
    """Raised when data transformation fails."""

    def __init__(self, message: str = "Data transformation failed"):
        super().__init__(message)


class DatabaseLoadError(BankShieldError):
    """Raised when database loading fails."""

    def __init__(self, message: str = "Database loading failed"):
        super().__init__(message)


class ModelNotFoundError(BankShieldError):
    """Raised when a required ML model artifact is not found."""

    def __init__(self, message: str = "Model artifact not found"):
        super().__init__(message)


class ModelPredictionError(BankShieldError):
    """Raised when model prediction fails."""

    def __init__(self, message: str = "Model prediction failed"):
        super().__init__(message)


class TransactionNotFoundError(BankShieldError):
    """Raised when a requested transaction is not found."""

    def __init__(self, transaction_id: str):
        super().__init__(f"Transaction not found: {transaction_id}")
        self.transaction_id = transaction_id


class InvalidTransactionError(BankShieldError):
    """Raised when transaction data is invalid."""

    def __init__(self, message: str = "Invalid transaction data"):
        super().__init__(message)
