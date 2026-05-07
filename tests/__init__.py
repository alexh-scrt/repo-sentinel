"""Test suite for repo_sentinel.

This package contains unit and integration tests for all major components
of the repo_sentinel CLI tool, including the scanner engine, GitHub API
client, reporter, and pattern library.

Tests use pytest conventions with the test_ prefix and avoid live API calls
by using httpx mock transports and synthetic fixture data.
"""
