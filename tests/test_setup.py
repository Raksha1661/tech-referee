"""
Test to verify the project setup is working correctly.
"""

import pytest
from tech_referee import __version__


def test_version():
    """Test that the version is correctly defined."""
    assert __version__ == "0.1.0"


def test_imports():
    """Test that core modules can be imported."""
    from tech_referee import cli
    assert cli is not None