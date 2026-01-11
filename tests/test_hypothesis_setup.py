"""
Test to verify Hypothesis property-based testing is working correctly.
"""

from hypothesis import given, strategies as st


@given(st.integers())
def test_hypothesis_setup(x):
    """Test that Hypothesis is working with a simple property."""
    # Property: adding zero to any integer returns the same integer
    assert x + 0 == x