"""repo_sentinel: A CLI security tool for auditing GitHub organisations.

This package scans public repositories for accidental exposure of sensitive
content including credentials, PII, internal configuration markers, and
infrastructure fingerprints. It produces prioritised Markdown and CSV
remediation reports and provides a rich terminal dashboard.

Typical usage::

    $ repo-sentinel --org my-org --token ghp_xxxx

Or with the GITHUB_TOKEN environment variable set::

    $ repo-sentinel --org my-org
"""

__version__ = "0.1.0"
__author__ = "repo_sentinel contributors"
__license__ = "MIT"

__all__ = ["__version__", "__author__", "__license__"]
