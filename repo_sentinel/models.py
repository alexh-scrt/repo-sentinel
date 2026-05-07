"""Core data models for repo_sentinel.

This module defines the typed dataclasses that form the contract between all
major components of the audit pipeline: Repo, Finding, and ReportEntry.

These structures are intentionally simple and serialisation-friendly so they
can be passed freely between the GitHub client, scanner engine, and reporter
without coupling those components to each other.

Example usage::

    from repo_sentinel.models import Repo, Finding, ReportEntry, Severity, Category

    repo = Repo(name="my-org/backend", url="https://github.com/my-org/backend")

    finding = Finding(
        repo=repo,
        file_path="config/settings.py",
        file_url="https://github.com/my-org/backend/blob/main/config/settings.py",
        line_number=42,
        line_content="SECRET_KEY = 'abc123'",
        pattern_name="hardcoded_secret_key",
        category=Category.CREDENTIALS,
        severity=Severity.CRITICAL,
        description="Hardcoded secret key detected.",
        remediation="Remove the secret key and use environment variables instead.",
    )
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional


class Severity(str, Enum):
    """Severity level for a security finding.

    Levels are ordered from most to least severe. The string values match
    the labels used in report output and CLI filtering options.
    """

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

    def __lt__(self, other: object) -> bool:
        """Support ordering so findings can be sorted by severity."""
        if not isinstance(other, Severity):
            return NotImplemented
        order = [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW]
        return order.index(self) > order.index(other)

    def __le__(self, other: object) -> bool:
        """Support ordering so findings can be sorted by severity."""
        if not isinstance(other, Severity):
            return NotImplemented
        order = [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW]
        return order.index(self) >= order.index(other)

    def __gt__(self, other: object) -> bool:
        """Support ordering so findings can be sorted by severity."""
        if not isinstance(other, Severity):
            return NotImplemented
        order = [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW]
        return order.index(self) < order.index(other)

    def __ge__(self, other: object) -> bool:
        """Support ordering so findings can be sorted by severity."""
        if not isinstance(other, Severity):
            return NotImplemented
        order = [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW]
        return order.index(self) <= order.index(other)

    @property
    def display_label(self) -> str:
        """Return a human-readable uppercase label for use in reports."""
        return self.value.upper()

    @property
    def emoji(self) -> str:
        """Return an emoji indicator for use in Markdown reports."""
        return {
            Severity.CRITICAL: "🔴",
            Severity.HIGH: "🟠",
            Severity.MEDIUM: "🟡",
            Severity.LOW: "🟢",
        }[self]

    @property
    def rich_colour(self) -> str:
        """Return a Rich colour string for terminal rendering."""
        return {
            Severity.CRITICAL: "bold red",
            Severity.HIGH: "red",
            Severity.MEDIUM: "yellow",
            Severity.LOW: "green",
        }[self]


class Category(str, Enum):
    """Category of a security finding.

    Categories map to the six major pattern groups in the pattern library.
    The string values are used as column names and report section headings.
    """

    CREDENTIALS = "credentials"
    API_KEYS = "api_keys"
    PII = "pii"
    INTERNAL_MARKERS = "internal_markers"
    INFRASTRUCTURE = "infrastructure"
    DEBUG_ARTEFACTS = "debug_artefacts"

    @property
    def display_label(self) -> str:
        """Return a human-readable label with spaces for use in reports."""
        return self.value.replace("_", " ").title()


@dataclass
class Repo:
    """Represents a GitHub repository discovered during the org scan.

    Attributes:
        name: Full repository name in ``owner/repo`` format.
        url: HTML URL of the repository on GitHub.
        default_branch: The repository's default branch name.
        description: Optional human-readable repository description.
        is_private: Whether the repository is private. Sentinel focuses on
            public repos but this flag is retained for completeness.
        language: Primary programming language as reported by GitHub.
        size_kb: Repository size in kilobytes as reported by GitHub.
        topics: List of topic tags attached to the repository.
    """

    name: str
    url: str
    default_branch: str = "main"
    description: Optional[str] = None
    is_private: bool = False
    language: Optional[str] = None
    size_kb: int = 0
    topics: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Validate required fields after initialisation."""
        if not self.name:
            raise ValueError("Repo.name must not be empty.")
        if not self.url:
            raise ValueError("Repo.url must not be empty.")
        if "/" not in self.name:
            raise ValueError(
                f"Repo.name must be in 'owner/repo' format, got: {self.name!r}"
            )

    @property
    def owner(self) -> str:
        """Return the organisation or user part of the repository name."""
        return self.name.split("/", 1)[0]

    @property
    def short_name(self) -> str:
        """Return just the repository name without the owner prefix."""
        return self.name.split("/", 1)[1]

    def blob_url(self, file_path: str, branch: Optional[str] = None) -> str:
        """Construct a direct GitHub blob URL for a file in this repository.

        Args:
            file_path: Path to the file within the repository, e.g.
                ``config/settings.py``. Leading slashes are stripped.
            branch: Branch name to link to. Defaults to ``self.default_branch``.

        Returns:
            Full GitHub URL pointing to the file blob.
        """
        ref = branch or self.default_branch
        clean_path = file_path.lstrip("/")
        return f"{self.url.rstrip('/')}/blob/{ref}/{clean_path}"

    def __str__(self) -> str:
        """Return the full repository name."""
        return self.name

    def __repr__(self) -> str:
        """Return an unambiguous representation of the Repo."""
        return f"Repo(name={self.name!r}, url={self.url!r})"


@dataclass
class Finding:
    """Represents a single security finding within a repository file.

    A Finding is produced by the scanner engine when a pattern rule matches
    content in a file. Multiple findings may exist for the same file or even
    the same line if several patterns match.

    Attributes:
        repo: The repository in which the finding was discovered.
        file_path: Path to the offending file relative to the repo root.
        file_url: Direct GitHub URL linking to the offending file.
        line_number: 1-based line number where the match was found.
            ``None`` if the match is at file level (e.g. path-only rules).
        line_content: The raw content of the matching line, stripped of
            leading/trailing whitespace. May be truncated for long lines.
        pattern_name: Machine-readable identifier of the matched rule.
        category: Broad category the pattern belongs to.
        severity: Severity level assigned by the pattern rule.
        description: Human-readable description of what was detected.
        remediation: Suggested remediation action for the security team.
        match_text: The specific substring that triggered the pattern match.
            May be ``None`` for path-based rules.
        discovered_at: UTC timestamp when the finding was created.
    """

    repo: Repo
    file_path: str
    file_url: str
    line_number: Optional[int]
    line_content: str
    pattern_name: str
    category: Category
    severity: Severity
    description: str
    remediation: str
    match_text: Optional[str] = None
    discovered_at: datetime = field(
        default_factory=lambda: datetime.now(tz=timezone.utc)
    )

    # Maximum number of characters to retain from line_content.
    _MAX_LINE_LENGTH: int = field(default=500, init=False, repr=False)

    def __post_init__(self) -> None:
        """Validate fields and truncate overly long line content."""
        if not self.file_path:
            raise ValueError("Finding.file_path must not be empty.")
        if not self.pattern_name:
            raise ValueError("Finding.pattern_name must not be empty.")
        if self.line_number is not None and self.line_number < 1:
            raise ValueError(
                f"Finding.line_number must be >= 1 if set, got: {self.line_number}"
            )
        # Truncate very long lines to avoid bloated reports.
        if len(self.line_content) > self._MAX_LINE_LENGTH:
            self.line_content = self.line_content[: self._MAX_LINE_LENGTH] + " …[truncated]"

    @property
    def severity_rank(self) -> int:
        """Return a numeric rank for sorting (lower = more severe).

        Returns:
            Integer rank where 0 is CRITICAL and 3 is LOW.
        """
        order = [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW]
        return order.index(self.severity)

    @property
    def location(self) -> str:
        """Return a human-readable location string for this finding.

        Returns:
            A string like ``config/settings.py:42`` or just ``config/settings.py``
            when no line number is available.
        """
        if self.line_number is not None:
            return f"{self.file_path}:{self.line_number}"
        return self.file_path

    def to_dict(self) -> dict[str, str | int | None]:
        """Serialise the finding to a flat dictionary suitable for CSV output.

        All values are converted to strings or ``None`` so that the caller
        does not need to handle mixed types when writing CSV rows.

        Returns:
            Ordered dictionary with string keys and primitive values.
        """
        return {
            "severity": self.severity.display_label,
            "category": self.category.display_label,
            "repository": self.repo.name,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "pattern_name": self.pattern_name,
            "description": self.description,
            "file_url": self.file_url,
            "match_text": self.match_text or "",
            "line_content": self.line_content,
            "remediation": self.remediation,
            "discovered_at": self.discovered_at.isoformat(),
        }

    def __str__(self) -> str:
        """Return a concise summary string of the finding."""
        return (
            f"[{self.severity.display_label}] {self.repo.name} "
            f"{self.location} — {self.pattern_name}"
        )

    def __repr__(self) -> str:
        """Return an unambiguous representation of the Finding."""
        return (
            f"Finding(repo={self.repo.name!r}, file={self.file_path!r}, "
            f"line={self.line_number!r}, pattern={self.pattern_name!r}, "
            f"severity={self.severity.value!r})"
        )


@dataclass
class ReportEntry:
    """A single row in the final remediation report.

    ReportEntry wraps a Finding with additional context needed for report
    generation, such as a sequential finding number and a pre-formatted
    Markdown action checklist. The reporter creates one ReportEntry per
    Finding after sorting and deduplication.

    Attributes:
        finding: The underlying Finding this entry represents.
        index: 1-based sequential position in the final report, assigned
            after findings are sorted by severity.
        checklist_items: Ordered list of Markdown checkbox action items
            that the security team should complete to remediate this finding.
            Pre-populated from the pattern rule but may be overridden.
    """

    finding: Finding
    index: int
    checklist_items: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Validate index and populate default checklist if none supplied."""
        if self.index < 1:
            raise ValueError(f"ReportEntry.index must be >= 1, got: {self.index}")
        if not self.checklist_items:
            self.checklist_items = self._default_checklist()

    def _default_checklist(self) -> list[str]:
        """Return a sensible default remediation checklist for the finding.

        The default items are derived from the finding's severity and category
        so that reports remain actionable even when the pattern library does not
        provide a bespoke checklist.

        Returns:
            List of plain-text action strings (without Markdown ``- [ ]`` prefix).
        """
        items: list[str] = []
        category = self.finding.category
        severity = self.finding.severity

        if category == Category.CREDENTIALS:
            items.append("Rotate the exposed credential immediately.")
            items.append("Remove the secret from the file and commit history.")
            items.append("Use `git filter-repo` or BFG Repo Cleaner to purge history.")
            items.append("Store the secret in a secrets manager (e.g. AWS Secrets Manager, Vault).")
            items.append("Add the secret pattern to the organisation's secret scanning rules.")

        elif category == Category.API_KEYS:
            items.append("Revoke the exposed API key from the issuing service.")
            items.append("Generate a new key and update all consumers securely.")
            items.append("Remove the key from source code and commit history.")
            items.append("Store the key in an environment variable or secrets manager.")

        elif category == Category.PII:
            items.append("Assess whether real personal data has been committed.")
            items.append("If real PII, notify your Data Protection Officer immediately.")
            items.append("Remove the PII from the repository and its history.")
            items.append("Review data handling processes to prevent recurrence.")

        elif category == Category.INTERNAL_MARKERS:
            items.append("Remove or obfuscate the internal reference.")
            items.append("Confirm no further internal infrastructure detail is exposed.")
            items.append("Review the file for additional sensitive internal context.")

        elif category == Category.INFRASTRUCTURE:
            items.append("Remove infrastructure credentials or configuration secrets.")
            items.append("Rotate any exposed service account keys or certificates.")
            items.append("Audit the infrastructure for signs of unauthorised access.")
            items.append("Store infrastructure secrets in a dedicated secrets manager.")

        elif category == Category.DEBUG_ARTEFACTS:
            items.append("Remove the debug artefact before the next release.")
            items.append("Verify no real credentials or PII are embedded in debug output.")
            items.append("Add a pre-commit hook or CI check to catch debug artefacts.")

        else:
            items.append("Investigate the flagged content.")
            items.append("Remove or remediate as appropriate.")

        if severity == Severity.CRITICAL:
            items.insert(0, "⚠️  CRITICAL: Treat this as an active incident — act immediately.")

        return items

    @property
    def markdown_checklist(self) -> str:
        """Render the checklist items as a Markdown task list string.

        Returns:
            Multi-line string where each item is formatted as ``- [ ] item``.
        """
        return "\n".join(f"- [ ] {item}" for item in self.checklist_items)

    def to_dict(self) -> dict[str, str | int | None]:
        """Serialise the report entry to a flat dictionary.

        Delegates to the underlying Finding's ``to_dict`` method and adds
        the report-level index.

        Returns:
            Flat dictionary suitable for writing as a CSV row.
        """
        data = self.finding.to_dict()
        data["index"] = self.index
        return data

    def __str__(self) -> str:
        """Return a concise string representation of the report entry."""
        return f"ReportEntry(#{self.index}: {self.finding})"

    def __repr__(self) -> str:
        """Return an unambiguous representation of the ReportEntry."""
        return (
            f"ReportEntry(index={self.index!r}, "
            f"finding={self.finding!r})"
        )


# Convenience type aliases used throughout the codebase.
Findings = list[Finding]
ReportEntries = list[ReportEntry]
Repos = list[Repo]

__all__ = [
    "Category",
    "Finding",
    "Findings",
    "Repo",
    "ReportEntries",
    "ReportEntry",
    "Repos",
    "Severity",
]
