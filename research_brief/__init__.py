"""Chain public watch tools into one dated, cited brief."""

from .core import (
    DEFAULT_MAX_AGE_DAYS,
    GateError,
    build_brief,
    claims_rows,
    render_markdown,
    validate_claims,
    write_claims_jsonl,
)

__version__ = "0.1.0"

__all__ = [
    "DEFAULT_MAX_AGE_DAYS",
    "GateError",
    "build_brief",
    "claims_rows",
    "render_markdown",
    "validate_claims",
    "write_claims_jsonl",
]
