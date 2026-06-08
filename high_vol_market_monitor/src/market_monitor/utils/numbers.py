"""Numeric utility helpers shared across scoring modules."""

from __future__ import annotations

import math


def has_nan(*values: float) -> bool:
    """Return True if any value is NaN or inf.

    Used by scoring modules to guard against missing indicator data.
    """
    return any(math.isnan(v) or math.isinf(v) for v in values)
