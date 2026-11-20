"""Shared numeric input validation utilities.

These helpers validate numerical representation only. Physical-domain constraints
remain next to the equations that define them.
"""
from __future__ import annotations
import math
from collections.abc import Iterable

def require_finite(values: Iterable[object], *, name: str = "Input", message: str | None = None) -> None:
    """Raise ValueError when any supplied value cannot be represented as finite.

    Conversion errors are normalized to ValueError so callers get one stable
    validation contract for NaN, infinity, and non-numeric values.
    """
    try:
        finite = all(math.isfinite(float(value)) for value in values)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(message or f"{name} must contain finite numeric values") from exc
    if not finite:
        raise ValueError(message or f"{name} must contain finite numeric values")
