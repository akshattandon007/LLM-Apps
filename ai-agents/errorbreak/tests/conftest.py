"""Pytest configuration for errorbreak."""


def pytest_configure(config):
    """Register custom markers."""
    config.addinivalue_line("markers", "integration: marks tests requiring API keys")
