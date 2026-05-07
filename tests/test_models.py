"""Unit tests for repo_sentinel.models.

Verifies that Repo, Finding, and ReportEntry dataclasses behave correctly
under normal usage, edge cases, and invalid inputs.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from repo_sentinel.models import (
    Category,
    Finding,
    Repo,
    ReportEntry,
    Severity,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def sample_repo() -> Repo:
    """Return a minimal valid Repo instance."""
    return Repo(
        name="my-org/backend-api",
        url="https://github.com/my-org/backend-api",
        default_branch="main",
    )


@pytest.fixture()
def sample_finding(sample_repo: Repo) -> Finding:
    """Return a minimal valid Finding instance."""
    return Finding(
        repo=sample_repo,
        file_path="config/settings.py",
        file_url="https://github.com/my-org/backend-api/blob/main/config/settings.py",
        line_number=42,
        line_content="SECRET_KEY = 'abc123xyz'",
        pattern_name="hardcoded_secret_key",
        category=Category.CREDENTIALS,
        severity=Severity.CRITICAL,
        description="Hardcoded secret key detected.",
        remediation="Use environment variables instead.",
        match_text="abc123xyz",
    )


# ---------------------------------------------------------------------------
# Severity tests
# ---------------------------------------------------------------------------


class TestSeverity:
    """Tests for the Severity enum."""

    def test_values_are_lowercase_strings(self) -> None:
        assert Severity.CRITICAL.value == "critical"
        assert Severity.HIGH.value == "high"
        assert Severity.MEDIUM.value == "medium"
        assert Severity.LOW.value == "low"

    def test_display_label_is_uppercase(self) -> None:
        assert Severity.CRITICAL.display_label == "CRITICAL"
        assert Severity.LOW.display_label == "LOW"

    def test_emoji_returns_non_empty_string(self) -> None:
        for sev in Severity:
            assert isinstance(sev.emoji, str)
            assert len(sev.emoji) > 0

    def test_rich_colour_returns_string(self) -> None:
        for sev in Severity:
            assert isinstance(sev.rich_colour, str)

    def test_ordering_critical_is_greatest(self) -> None:
        assert Severity.CRITICAL > Severity.HIGH
        assert Severity.CRITICAL > Severity.MEDIUM
        assert Severity.CRITICAL > Severity.LOW

    def test_ordering_low_is_least(self) -> None:
        assert Severity.LOW < Severity.MEDIUM
        assert Severity.LOW < Severity.HIGH
        assert Severity.LOW < Severity.CRITICAL

    def test_ordering_equality(self) -> None:
        assert Severity.HIGH >= Severity.HIGH
        assert Severity.MEDIUM <= Severity.MEDIUM

    def test_sorted_descending_by_severity(self) -> None:
        items = [Severity.LOW, Severity.CRITICAL, Severity.MEDIUM, Severity.HIGH]
        result = sorted(items, reverse=True)
        assert result == [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW]

    def test_comparison_with_non_severity_returns_not_implemented(self) -> None:
        result = Severity.CRITICAL.__lt__("not_a_severity")
        assert result is NotImplemented

    def test_str_value_is_usable_as_dict_key(self) -> None:
        mapping = {sev: sev.display_label for sev in Severity}
        assert mapping[Severity.CRITICAL] == "CRITICAL"


# ---------------------------------------------------------------------------
# Category tests
# ---------------------------------------------------------------------------


class TestCategory:
    """Tests for the Category enum."""

    def test_values_are_lowercase_strings(self) -> None:
        assert Category.CREDENTIALS.value == "credentials"
        assert Category.API_KEYS.value == "api_keys"
        assert Category.PII.value == "pii"
        assert Category.INTERNAL_MARKERS.value == "internal_markers"
        assert Category.INFRASTRUCTURE.value == "infrastructure"
        assert Category.DEBUG_ARTEFACTS.value == "debug_artefacts"

    def test_display_label_replaces_underscores(self) -> None:
        assert Category.API_KEYS.display_label == "Api Keys"
        assert Category.INTERNAL_MARKERS.display_label == "Internal Markers"
        assert Category.DEBUG_ARTEFACTS.display_label == "Debug Artefacts"

    def test_display_label_is_title_case(self) -> None:
        assert Category.CREDENTIALS.display_label == "Credentials"


# ---------------------------------------------------------------------------
# Repo tests
# ---------------------------------------------------------------------------


class TestRepo:
    """Tests for the Repo dataclass."""

    def test_basic_construction(self, sample_repo: Repo) -> None:
        assert sample_repo.name == "my-org/backend-api"
        assert sample_repo.url == "https://github.com/my-org/backend-api"
        assert sample_repo.default_branch == "main"

    def test_defaults(self) -> None:
        repo = Repo(name="org/repo", url="https://github.com/org/repo")
        assert repo.default_branch == "main"
        assert repo.description is None
        assert repo.is_private is False
        assert repo.language is None
        assert repo.size_kb == 0
        assert repo.topics == []

    def test_owner_property(self, sample_repo: Repo) -> None:
        assert sample_repo.owner == "my-org"

    def test_short_name_property(self, sample_repo: Repo) -> None:
        assert sample_repo.short_name == "backend-api"

    def test_blob_url_with_default_branch(self, sample_repo: Repo) -> None:
        url = sample_repo.blob_url("config/settings.py")
        assert url == "https://github.com/my-org/backend-api/blob/main/config/settings.py"

    def test_blob_url_with_explicit_branch(self, sample_repo: Repo) -> None:
        url = sample_repo.blob_url("README.md", branch="develop")
        assert url == "https://github.com/my-org/backend-api/blob/develop/README.md"

    def test_blob_url_strips_leading_slash(self, sample_repo: Repo) -> None:
        url = sample_repo.blob_url("/config/settings.py")
        assert "/blob/main//" not in url
        assert url.endswith("/blob/main/config/settings.py")

    def test_str_returns_full_name(self, sample_repo: Repo) -> None:
        assert str(sample_repo) == "my-org/backend-api"

    def test_repr_includes_name_and_url(self, sample_repo: Repo) -> None:
        r = repr(sample_repo)
        assert "my-org/backend-api" in r
        assert "https://github.com" in r

    def test_empty_name_raises(self) -> None:
        with pytest.raises(ValueError, match="name must not be empty"):
            Repo(name="", url="https://github.com/org/repo")

    def test_empty_url_raises(self) -> None:
        with pytest.raises(ValueError, match="url must not be empty"):
            Repo(name="org/repo", url="")

    def test_name_without_slash_raises(self) -> None:
        with pytest.raises(ValueError, match="'owner/repo' format"):
            Repo(name="noslash", url="https://github.com/noslash")

    def test_topics_is_independent_list(self) -> None:
        repo1 = Repo(name="org/a", url="https://github.com/org/a")
        repo2 = Repo(name="org/b", url="https://github.com/org/b")
        repo1.topics.append("security")
        assert repo2.topics == []


# ---------------------------------------------------------------------------
# Finding tests
# ---------------------------------------------------------------------------


class TestFinding:
    """Tests for the Finding dataclass."""

    def test_basic_construction(self, sample_finding: Finding) -> None:
        assert sample_finding.file_path == "config/settings.py"
        assert sample_finding.line_number == 42
        assert sample_finding.severity == Severity.CRITICAL
        assert sample_finding.category == Category.CREDENTIALS

    def test_discovered_at_is_utc(self, sample_finding: Finding) -> None:
        assert sample_finding.discovered_at.tzinfo is not None
        assert sample_finding.discovered_at.tzinfo == timezone.utc

    def test_location_with_line_number(self, sample_finding: Finding) -> None:
        assert sample_finding.location == "config/settings.py:42"

    def test_location_without_line_number(self, sample_repo: Repo) -> None:
        finding = Finding(
            repo=sample_repo,
            file_path="config/settings.py",
            file_url="https://github.com/my-org/backend-api/blob/main/config/settings.py",
            line_number=None,
            line_content="",
            pattern_name="path_rule",
            category=Category.CREDENTIALS,
            severity=Severity.LOW,
            description="Path-based rule.",
            remediation="Review the file.",
        )
        assert finding.location == "config/settings.py"

    def test_severity_rank_ordering(self, sample_repo: Repo) -> None:
        def make_finding(sev: Severity) -> Finding:
            return Finding(
                repo=sample_repo,
                file_path="f.py",
                file_url="https://github.com/org/repo/blob/main/f.py",
                line_number=1,
                line_content="x",
                pattern_name="p",
                category=Category.API_KEYS,
                severity=sev,
                description="d",
                remediation="r",
            )

        findings = [
            make_finding(Severity.LOW),
            make_finding(Severity.CRITICAL),
            make_finding(Severity.MEDIUM),
        ]
        sorted_findings = sorted(findings, key=lambda f: f.severity_rank)
        assert sorted_findings[0].severity == Severity.CRITICAL
        assert sorted_findings[-1].severity == Severity.LOW

    def test_line_content_truncation(self, sample_repo: Repo) -> None:
        long_content = "A" * 600
        finding = Finding(
            repo=sample_repo,
            file_path="f.py",
            file_url="https://github.com/org/repo/blob/main/f.py",
            line_number=1,
            line_content=long_content,
            pattern_name="p",
            category=Category.CREDENTIALS,
            severity=Severity.HIGH,
            description="d",
            remediation="r",
        )
        assert len(finding.line_content) < 600
        assert "truncated" in finding.line_content

    def test_to_dict_keys(self, sample_finding: Finding) -> None:
        d = sample_finding.to_dict()
        expected_keys = {
            "severity", "category", "repository", "file_path",
            "line_number", "pattern_name", "description", "file_url",
            "match_text", "line_content", "remediation", "discovered_at",
        }
        assert set(d.keys()) == expected_keys

    def test_to_dict_severity_is_uppercase(self, sample_finding: Finding) -> None:
        assert sample_finding.to_dict()["severity"] == "CRITICAL"

    def test_to_dict_match_text_empty_string_when_none(self, sample_repo: Repo) -> None:
        finding = Finding(
            repo=sample_repo,
            file_path="f.py",
            file_url="https://u",
            line_number=1,
            line_content="x",
            pattern_name="p",
            category=Category.PII,
            severity=Severity.MEDIUM,
            description="d",
            remediation="r",
            match_text=None,
        )
        assert finding.to_dict()["match_text"] == ""

    def test_str_representation(self, sample_finding: Finding) -> None:
        s = str(sample_finding)
        assert "CRITICAL" in s
        assert "my-org/backend-api" in s
        assert "hardcoded_secret_key" in s

    def test_repr_representation(self, sample_finding: Finding) -> None:
        r = repr(sample_finding)
        assert "Finding(" in r
        assert "config/settings.py" in r

    def test_empty_file_path_raises(self, sample_repo: Repo) -> None:
        with pytest.raises(ValueError, match="file_path must not be empty"):
            Finding(
                repo=sample_repo,
                file_path="",
                file_url="https://u",
                line_number=1,
                line_content="x",
                pattern_name="p",
                category=Category.CREDENTIALS,
                severity=Severity.LOW,
                description="d",
                remediation="r",
            )

    def test_empty_pattern_name_raises(self, sample_repo: Repo) -> None:
        with pytest.raises(ValueError, match="pattern_name must not be empty"):
            Finding(
                repo=sample_repo,
                file_path="f.py",
                file_url="https://u",
                line_number=1,
                line_content="x",
                pattern_name="",
                category=Category.CREDENTIALS,
                severity=Severity.LOW,
                description="d",
                remediation="r",
            )

    def test_zero_line_number_raises(self, sample_repo: Repo) -> None:
        with pytest.raises(ValueError, match="line_number must be >= 1"):
            Finding(
                repo=sample_repo,
                file_path="f.py",
                file_url="https://u",
                line_number=0,
                line_content="x",
                pattern_name="p",
                category=Category.CREDENTIALS,
                severity=Severity.LOW,
                description="d",
                remediation="r",
            )

    def test_negative_line_number_raises(self, sample_repo: Repo) -> None:
        with pytest.raises(ValueError, match="line_number must be >= 1"):
            Finding(
                repo=sample_repo,
                file_path="f.py",
                file_url="https://u",
                line_number=-5,
                line_content="x",
                pattern_name="p",
                category=Category.CREDENTIALS,
                severity=Severity.LOW,
                description="d",
                remediation="r",
            )

    def test_none_line_number_is_valid(self, sample_repo: Repo) -> None:
        finding = Finding(
            repo=sample_repo,
            file_path="f.py",
            file_url="https://u",
            line_number=None,
            line_content="x",
            pattern_name="p",
            category=Category.CREDENTIALS,
            severity=Severity.LOW,
            description="d",
            remediation="r",
        )
        assert finding.line_number is None


# ---------------------------------------------------------------------------
# ReportEntry tests
# ---------------------------------------------------------------------------


class TestReportEntry:
    """Tests for the ReportEntry dataclass."""

    def test_basic_construction(self, sample_finding: Finding) -> None:
        entry = ReportEntry(finding=sample_finding, index=1)
        assert entry.index == 1
        assert entry.finding is sample_finding

    def test_default_checklist_populated_for_credentials(self, sample_finding: Finding) -> None:
        entry = ReportEntry(finding=sample_finding, index=1)
        assert len(entry.checklist_items) > 0
        # CRITICAL finding should have a warning as the first item.
        assert any("CRITICAL" in item or "immediately" in item.lower() for item in entry.checklist_items)

    def test_default_checklist_for_pii(self, sample_repo: Repo) -> None:
        finding = Finding(
            repo=sample_repo,
            file_path="data/export.csv",
            file_url="https://u",
            line_number=1,
            line_content="NHS 123 456 7890",
            pattern_name="nhs_number",
            category=Category.PII,
            severity=Severity.MEDIUM,
            description="NHS number detected.",
            remediation="Remove PII.",
        )
        entry = ReportEntry(finding=finding, index=2)
        assert any("PII" in item or "personal" in item.lower() for item in entry.checklist_items)

    def test_default_checklist_for_api_keys(self, sample_repo: Repo) -> None:
        finding = Finding(
            repo=sample_repo,
            file_path="app.py",
            file_url="https://u",
            line_number=5,
            line_content="stripe_key = 'sk_live_xxx'",
            pattern_name="stripe_secret_key",
            category=Category.API_KEYS,
            severity=Severity.HIGH,
            description="Stripe secret key detected.",
            remediation="Revoke the key.",
        )
        entry = ReportEntry(finding=finding, index=3)
        assert any("Revoke" in item or "key" in item.lower() for item in entry.checklist_items)

    def test_custom_checklist_items_preserved(self, sample_finding: Finding) -> None:
        custom = ["Do this first.", "Then do this."]
        entry = ReportEntry(finding=sample_finding, index=1, checklist_items=custom)
        assert entry.checklist_items == custom

    def test_markdown_checklist_format(self, sample_finding: Finding) -> None:
        entry = ReportEntry(
            finding=sample_finding,
            index=1,
            checklist_items=["Step one.", "Step two."],
        )
        md = entry.markdown_checklist
        assert "- [ ] Step one." in md
        assert "- [ ] Step two." in md

    def test_to_dict_includes_index(self, sample_finding: Finding) -> None:
        entry = ReportEntry(finding=sample_finding, index=7)
        d = entry.to_dict()
        assert d["index"] == 7

    def test_to_dict_includes_finding_fields(self, sample_finding: Finding) -> None:
        entry = ReportEntry(finding=sample_finding, index=1)
        d = entry.to_dict()
        assert d["severity"] == "CRITICAL"
        assert d["repository"] == "my-org/backend-api"

    def test_zero_index_raises(self, sample_finding: Finding) -> None:
        with pytest.raises(ValueError, match="index must be >= 1"):
            ReportEntry(finding=sample_finding, index=0)

    def test_negative_index_raises(self, sample_finding: Finding) -> None:
        with pytest.raises(ValueError, match="index must be >= 1"):
            ReportEntry(finding=sample_finding, index=-3)

    def test_str_representation(self, sample_finding: Finding) -> None:
        entry = ReportEntry(finding=sample_finding, index=5)
        s = str(entry)
        assert "#5" in s

    def test_repr_representation(self, sample_finding: Finding) -> None:
        entry = ReportEntry(finding=sample_finding, index=5)
        r = repr(entry)
        assert "ReportEntry(" in r
        assert "index=5" in r

    def test_default_checklist_for_infrastructure(self, sample_repo: Repo) -> None:
        finding = Finding(
            repo=sample_repo,
            file_path="terraform/main.tf",
            file_url="https://u",
            line_number=10,
            line_content="password = \"secret\"",
            pattern_name="terraform_secret",
            category=Category.INFRASTRUCTURE,
            severity=Severity.HIGH,
            description="Infrastructure secret.",
            remediation="Use TF vars.",
        )
        entry = ReportEntry(finding=finding, index=1)
        assert any(
            "infrastructure" in item.lower() or "secrets manager" in item.lower()
            for item in entry.checklist_items
        )

    def test_default_checklist_for_internal_markers(self, sample_repo: Repo) -> None:
        finding = Finding(
            repo=sample_repo,
            file_path="docs/config.md",
            file_url="https://u",
            line_number=3,
            line_content="See intranet.internal.example.com for details",
            pattern_name="internal_hostname",
            category=Category.INTERNAL_MARKERS,
            severity=Severity.MEDIUM,
            description="Internal hostname.",
            remediation="Redact.",
        )
        entry = ReportEntry(finding=finding, index=1)
        assert any(
            "internal" in item.lower() or "obfuscate" in item.lower()
            for item in entry.checklist_items
        )

    def test_default_checklist_for_debug_artefacts(self, sample_repo: Repo) -> None:
        finding = Finding(
            repo=sample_repo,
            file_path="src/main.py",
            file_url="https://u",
            line_number=99,
            line_content="# TODO: remove hardcoded password before release",
            pattern_name="debug_todo_credential",
            category=Category.DEBUG_ARTEFACTS,
            severity=Severity.LOW,
            description="Debug artefact.",
            remediation="Remove before release.",
        )
        entry = ReportEntry(finding=finding, index=1)
        assert any(
            "debug" in item.lower() or "artefact" in item.lower() or "pre-commit" in item.lower()
            for item in entry.checklist_items
        )
