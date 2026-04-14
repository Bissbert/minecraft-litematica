"""Pytest configuration and fixtures."""
import pytest
from pathlib import Path

@pytest.fixture
def output_dir(tmp_path):
    """Temporary output directory for tests."""
    return tmp_path / "output"
