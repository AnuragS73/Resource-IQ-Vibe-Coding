"""Sanitized environment and configuration error types."""

from enum import Enum


class ErrorCode(str, Enum):
    CONFIG_MISSING = "CONFIG_MISSING"
    CONFIG_INVALID = "CONFIG_INVALID"
    SQL_CONFIG = "SQL_CONFIG"
    SQL_CONNECTION = "SQL_CONNECTION"
    SQL_QUERY = "SQL_QUERY"
    DATASET_INCONSISTENT = "DATASET_INCONSISTENT"
    FILTER_INVALID = "FILTER_INVALID"
    FILTER_UNSUPPORTED = "FILTER_UNSUPPORTED"
    GROQ_CONFIG = "GROQ_CONFIG"
    GROQ_CONNECTION = "GROQ_CONNECTION"
    EMBEDDING_ERROR = "EMBEDDING_ERROR"
    CHROMA_ERROR = "CHROMA_ERROR"
    GRAPH_ERROR = "GRAPH_ERROR"
    TIMEOUT = "TIMEOUT"
    UNEXPECTED = "UNEXPECTED"


class ResourceIQError(Exception):
    def __init__(self, code: ErrorCode, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message

    def __repr__(self) -> str:
        return f"{type(self).__name__}(code={self.code.value}, message={self.message!r})"


class RetrievalConfigurationError(ResourceIQError):
    pass


class RetrievalConnectionError(ResourceIQError):
    pass


class RetrievalQueryError(ResourceIQError):
    pass


class DatasetConsistencyError(ResourceIQError):
    pass


class InvalidFilterError(ResourceIQError):
    pass


class UnsupportedFilterError(ResourceIQError):
    pass
