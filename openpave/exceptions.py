"""openpave exception classes."""

__all__ = ['OpenpaveError']


class OpenpaveError(RuntimeError):
    """Base exception for all openpave errors."""
    def __init__(self, function: str, code: int):
        self.function = function
        self.code = code
        super().__init__(f"Error in {function}: code {code}")