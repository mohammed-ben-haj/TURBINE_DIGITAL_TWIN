import math
import pytest

from core.numeric_validation import require_finite

def test_require_finite_accepts_finite_numeric_values():
    require_finite((1, 2.5, "3.0"), name="test")

@pytest.mark.parametrize("values", [(math.nan,), (math.inf,), ("not-a-number",), (None,)])
def test_require_finite_rejects_non_finite_or_non_numeric_values(values):
    with pytest.raises(ValueError, match="finite numeric values"):
        require_finite(values, name="test")
