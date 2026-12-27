# Changelog

## 0.2.0rc2 / Unreleased

- Windows menu and standard-library review workflow for HTML, JSON and SARIF.
- Reviewer-controlled assessor packet preparation and saved JSON reproduction.
- Expected-case paired pass counts and percentage-point change. Scoring rules and bench.py exit codes remain unchanged.
- Current and baseline evidence shown together. The viewer checks reported metrics, comparison groups and paired counts against the rows.
- New tests for omitted answers, extra cases, mismatched results and packet contents. Reviewer guide in RESEARCH.md.

## 0.2.0rc1

- Optional exact SHA-256 checks over reviewer-defined text artifacts. Missing and changed artifacts have different verdicts.
- A three-case evidence control and a 36-case synthetic comparison suite with 48 records.
- Precision, recall, F1, coverage, unsupported fix counts, state agreement and optional confidence scoring.
- Same-key baseline comparison and a local HTML dashboard with filtering, evidence inspection and exports.
- SARIF 2.1.0 output for individual evaluations. No SARIF import.
- Cross-platform CI, browser checks and contribution policies.
- Input caps of 5,000 rows per file and 128 evidence references per case. Existing small reference-only reports still work. JSON adds fields.

## 0.1.0 prototype

- Reference-only scoring, four verdicts, synthetic examples, CLI and JSON output.
