# repo_sentinel

> A CLI security tool that audits an organisation's GitHub repositories for accidental public exposure of sensitive content.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Overview

`repo_sentinel` scans every public repository in a GitHub organisation for dangerous patterns — hardcoded credentials, PII (NHS numbers, National Insurance numbers, email addresses), internal configuration markers, private hostnames, API keys, and infrastructure fingerprints.

It then generates a **prioritised CSV** and a **Markdown remediation checklist** so security teams can act fast, with each finding linking directly to the offending file on GitHub.

## Features

- **50+ compiled regex patterns** across six severity-graded categories
- **Pagination-aware** GitHub REST API client with automatic rate-limit back-off
- **Rich terminal dashboard** with live scan progress and severity heatmap
- **Zero-config quick start** via `GITHUB_TOKEN` environment variable
- **CSV + Markdown reports** with direct GitHub file links
- **CI-friendly** — exits with a non-zero code when critical findings are present
- **Optional `--config` YAML** for custom patterns and org-specific ignore lists

## Installation

### From PyPI

```bash
pip install repo-sentinel
```

### From source

```bash
git clone https://github.com/example/repo-sentinel.git
cd repo-sentinel
pip install -e ".[dev]"
```

## Quick Start

1. **Set your GitHub token** (requires `repo` and `read:org` scopes):

   ```bash
   export GITHUB_TOKEN=ghp_your_token_here
   ```

2. **Run the audit**:

   ```bash
   repo-sentinel --org my-organisation
   ```

3. **View the reports** generated in the current directory:
   - `sentinel_report_<timestamp>.md` — Markdown remediation checklist
   - `sentinel_report_<timestamp>.csv` — Machine-readable findings

## Usage

```
Usage: repo-sentinel [OPTIONS]

  Audit a GitHub organisation's public repositories for sensitive content.

Options:
  --org TEXT          GitHub organisation name to audit.  [required]
  --token TEXT        GitHub personal access token. Defaults to GITHUB_TOKEN
                      environment variable.
  --config PATH       Path to a YAML config file with custom patterns and
                      ignore lists.
  --output-dir PATH   Directory to write reports to. Defaults to current
                      directory.  [default: .]
  --severity [critical|high|medium|low]
                      Minimum severity level to report.  [default: low]
  --max-repos INT     Maximum number of repositories to scan. 0 = unlimited.
                      [default: 0]
  --no-markdown       Skip generating the Markdown report.
  --no-csv            Skip generating the CSV report.
  --fail-on-critical  Exit with code 1 if any CRITICAL findings are found.
  -v, --verbose       Enable verbose output.
  --version           Show the version and exit.
  --help              Show this message and exit.
```

## Configuration

Create a YAML configuration file to customise behaviour:

```yaml
# sentinel_config.yaml

# Additional regex patterns to apply
custom_patterns:
  - name: internal_jira_ref
    pattern: 'MYORG-\d{4,6}'
    severity: medium
    category: internal_markers
    description: Internal JIRA ticket reference

# File paths to ignore (glob patterns)
ignore_paths:
  - "**/tests/**"
  - "**/fixtures/**"
  - "**/*.md"

# Repositories to skip entirely
ignore_repos:
  - my-org/test-repo
  - my-org/sandbox

# Limit scan to specific file extensions
scan_extensions:
  - .py
  - .js
  - .ts
  - .env
  - .yaml
  - .yml
  - .json
  - .tf
  - .sh
```

Pass it with:

```bash
repo-sentinel --org my-org --config sentinel_config.yaml
```

## Severity Levels

| Level    | Description                                                              |
|----------|--------------------------------------------------------------------------|
| CRITICAL | Hardcoded credentials, private keys, tokens with confirmed write access  |
| HIGH     | API keys, OAuth secrets, database connection strings with credentials    |
| MEDIUM   | PII patterns (NHS numbers, NI numbers), internal hostnames               |
| LOW      | General email addresses, internal config markers, debug artefacts        |

## Pattern Categories

| Category                 | Examples                                                    |
|--------------------------|-------------------------------------------------------------|
| `credentials`            | Passwords, private keys, `.env` secrets                     |
| `api_keys`               | AWS keys, Stripe keys, SendGrid tokens                      |
| `pii`                    | NHS numbers, NI numbers, email addresses                    |
| `internal_markers`       | Internal hostnames, VPN references, intranet URLs           |
| `infrastructure`         | Terraform state, Kubernetes secrets, Docker registry creds  |
| `debug_artefacts`        | TODO comments with credentials, hard-coded test passwords   |

## Output Examples

### Terminal Dashboard

```
╭─────────────────────────────────────────────────────────╮
│              repo_sentinel v0.1.0                       │
│         Auditing organisation: my-organisation          │
╰─────────────────────────────────────────────────────────╯

Scanning repositories  ████████████████████ 100%  42/42

┌─────────────────────────┬──────────┬──────┬──────┬────────┬─────┐
│ Repository              │ CRITICAL │ HIGH │ MED  │ LOW    │ TOT │
├─────────────────────────┼──────────┼──────┼──────┼────────┼─────┤
│ my-org/backend-api      │    2     │  5   │  3   │   8    │ 18  │
│ my-org/infra-configs    │    1     │  3   │  7   │  12    │ 23  │
│ my-org/data-pipeline    │    0     │  2   │  1   │   4    │  7  │
└─────────────────────────┴──────────┴──────┴──────┴────────┴─────┘

✔ Scan complete. 42 repos scanned, 48 findings across 12 repos.
  Reports written to:
    sentinel_report_20240115_143022.md
    sentinel_report_20240115_143022.csv
```

### Markdown Report (excerpt)

```markdown
# repo_sentinel Remediation Report

Generated: 2024-01-15 14:30:22  
Organisation: my-organisation  
Total findings: 48  

## 🔴 CRITICAL (3 findings)

### 1. Hardcoded AWS Secret Key
- **Repository:** my-org/backend-api
- **File:** [config/settings.py](https://github.com/my-org/backend-api/blob/main/config/settings.py)
- **Line:** 42
- **Pattern:** `aws_secret_access_key`
- **Action:** Rotate the AWS key immediately, then remove from source and use environment variables or AWS Secrets Manager.

- [ ] Rotate credential
- [ ] Remove from repository history (`git filter-repo`)
- [ ] Add to `.gitignore`
```

## CI Integration

Add to your GitHub Actions workflow:

```yaml
- name: Run repo_sentinel audit
  run: |
    pip install repo-sentinel
    repo-sentinel --org ${{ github.repository_owner }} --fail-on-critical
  env:
    GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
```

## Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run tests with coverage
pytest --cov=repo_sentinel --cov-report=term-missing

# Lint
ruff check .

# Type check
mypy repo_sentinel
```

## Security Considerations

- The tool itself never stores or transmits your GitHub token beyond the GitHub API requests.
- Scan results are written locally and never uploaded anywhere.
- The tool only reads repository content — it never modifies anything.
- For maximum security, use a fine-grained personal access token with read-only access to `Contents` and `Metadata`.

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/new-pattern-category`)
3. Add tests for any new patterns or functionality
4. Run the full test suite (`pytest`)
5. Submit a pull request

When adding new patterns, please include:
- A clear name and description
- The appropriate severity level with justification
- At least one test case with a synthetic positive match
- At least one test case confirming no false positive on benign content

## Licence

MIT — see [LICENSE](LICENSE) for details.
