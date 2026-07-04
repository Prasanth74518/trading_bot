"""Domain-specific exceptions for the trading bot."""


class TradingBotError(Exception):
    """Base exception for all trading bot errors."""


class ValidationError(TradingBotError):
    """Raised when user input fails validation."""


class ConfigurationError(TradingBotError):
    """Raised when API credentials or environment config is missing."""


class APIError(TradingBotError):
    """Raised when the Binance API returns an error response."""

    def __init__(self, message: str, status_code: int | None = None, code: int | None = None):
        super().__init__(message)
        self.status_code = status_code
        self.code = code


class NetworkError(TradingBotError):
    """Raised on network timeouts or connection failures."""
