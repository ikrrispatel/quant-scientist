from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from quant_scientist.statistics import risk_metrics


@given(
    st.lists(
        st.floats(min_value=-0.05, max_value=0.05, allow_nan=False, allow_infinity=False),
        min_size=3,
        max_size=100,
    )
)
def test_risk_metrics_never_reports_more_observations_than_input(values: list[float]) -> None:
    result = risk_metrics(values)
    assert result["n"] == len(values)
