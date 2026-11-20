#!/usr/bin/env python3
"""Fail when the test count quoted in tracked documentation goes stale.

The repository quotes its synthetic-test count in more than one place: the
README's validation line and the software verification record. A quoted
number that no longer matches the number of tests pytest actually collects
is a documentation defect, because a reader who trusts it will believe the
suite covers a different number of tests than it does.

This guard therefore collects the suite with pytest, scans every tracked
Markdown file for test-count claims, and exits non-zero when any claim
disagrees with the collected count. It also refuses to pass vacuously: a
run in which no claim was found at all is a failure, and so is a run in
which the README stopped quoting a count altogether.

Dated historical records are exempt. ``docs/RESULTS.md`` Table 6 records
the validation of issue #4 at ``main`` @ ``bb80c67`` on 2026-10-21, and
that count states what was true at that revision; it is a historical fact
and is not rewritten when a later revision changes the suite. The exempt
files and the reason for each exemption are declared in
``HISTORICAL_EXEMPTIONS`` and are printed on every run, so an exemption is
never silent.

Usage:
    python tools/check_test_count.py
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

# Repository root, derived from the location of this file.
REPO_ROOT = Path(__file__).resolve().parent.parent

# Tracked documentation whose test-count claims must not be rewritten,
# mapped to the reason the file is exempt. The reason is printed on every
# run so that an exemption is always visible to a reader of the log.
HISTORICAL_EXEMPTIONS = {
    "docs/RESULTS.md": (
        "Table 6 is the dated validation record of issue #4 at main @ "
        "bb80c67 (2026-10-21); it states what was true at that revision "
        "and is not rewritten when a later revision changes the suite."
    ),
}

# Patterns that quote a test count, with the kind of claim each one makes.
# A "ratio" pattern carries two numbers (numerator and denominator) and
# both must equal the collected count; a "single" pattern carries one.
COUNT_PATTERNS = (
    (re.compile(r"\b(\d+)\s*/\s*(\d+)\s+synthetic tests pass\b"), "ratio"),
    (re.compile(r"\b(\d+)\s+tests collected\b"), "single"),
    (re.compile(r"\b(\d+)\s+passed\b"), "single"),
    (re.compile(r"\b(\d+)\s*/\s*(\d+)\s+pass\b"), "ratio"),
    (re.compile(r"\b(\d+)\s+tests\b"), "single"),
)

# Documentation that must quote a count for the guard to have anything to
# check. Without this the guard could be satisfied by deleting the claims.
REQUIRED_CLAIM_FILES = ("README.md",)


def collect_test_count() -> int:
    """Return the number of tests pytest collects in the repository.

    Returns:
        int: The number of collected tests.

    Raises:
        SystemExit: If pytest cannot be run, or if its output does not
            report a collected-test count (which is what a collection
            error looks like).
    """
    command = [sys.executable, "-m", "pytest", "--collect-only", "-q"]
    completed = subprocess.run(
        command, cwd=REPO_ROOT, capture_output=True, text=True)
    output = completed.stdout + completed.stderr
    match = re.search(r"(\d+) tests? collected", output)
    if match is None:
        raise SystemExit(
            "could not read a collected-test count from pytest output; the "
            "suite most likely failed to import.\n" + output)
    return int(match.group(1))


def tracked_markdown_files() -> list:
    """Return the Markdown files tracked by git.

    Returns:
        list[Path]: Absolute paths of the tracked Markdown files.

    Raises:
        SystemExit: If git cannot be queried.
    """
    completed = subprocess.run(
        ["git", "ls-files", "*.md"], cwd=REPO_ROOT,
        capture_output=True, text=True)
    if completed.returncode != 0:
        raise SystemExit("git ls-files failed:\n" + completed.stderr)
    return [REPO_ROOT / line for line in completed.stdout.splitlines() if line]


def find_claims(path: Path) -> list:
    """Find every test-count claim in one Markdown file.

    Args:
        path: Absolute path of the Markdown file to scan.

    Returns:
        list[tuple]: One ``(line_number, counts, snippet)`` tuple per
        claim, where ``counts`` is the list of numbers the claim quotes.
    """
    claims = []
    text = path.read_text(encoding="utf-8")
    for line_number, line in enumerate(text.splitlines(), start=1):
        for pattern, _kind in COUNT_PATTERNS:
            for match in pattern.finditer(line):
                counts = [int(group) for group in match.groups()]
                claims.append((line_number, counts, match.group(0).strip()))
    return claims


def main() -> int:
    """Check every tracked test-count claim against the collected count.

    Returns:
        int: ``0`` when every claim agrees with the collected count, ``1``
        otherwise.
    """
    collected = collect_test_count()
    print(f"collected test count: {collected}")

    mismatches = []
    checked_files = []
    exempted_files = []

    for path in tracked_markdown_files():
        relative = path.relative_to(REPO_ROOT).as_posix()
        claims = find_claims(path)
        if relative in HISTORICAL_EXEMPTIONS:
            exempted_files.append(relative)
            print(f"exempt: {relative} ({len(claims)} claim(s) not checked)")
            print(f"  reason: {HISTORICAL_EXEMPTIONS[relative]}")
            continue
        if not claims:
            continue
        checked_files.append(relative)
        for line_number, counts, snippet in claims:
            if all(count == collected for count in counts):
                continue
            mismatches.append((relative, line_number, snippet, counts))

    for relative in REQUIRED_CLAIM_FILES:
        if relative not in checked_files:
            mismatches.append(
                (relative, 0, "no test-count claim found", []))

    for relative, line_number, snippet, counts in mismatches:
        location = relative
        if line_number:
            location = f"{relative}:{line_number}"
        print(
            f"MISMATCH: {location} quotes {counts} but the suite collects "
            f"{collected} tests: {snippet!r}")

    if mismatches:
        print(
            f"{len(mismatches)} test-count claim(s) disagree with the "
            f"collected count; update the documentation or fix the suite.")
        return 1

    print(
        f"OK: every test-count claim in {len(checked_files)} file(s) matches "
        f"the collected count ({collected}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
