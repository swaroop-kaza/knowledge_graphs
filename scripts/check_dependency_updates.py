"""List the dependency updates that need a person, for the weekly issue that replaces a bot's pull requests.

No bot opens branches or pull requests in this repository: the weekly *Dependency updates*
workflow runs this script and keeps one issue listing what to update by hand. CI installs only
the versions ``requirements/ci.txt`` pins by hash (``make lock`` writes it from ``pyproject.toml``),
so three kinds of update need a person:

- **a Python package whose newest release is outside the range ``pyproject.toml`` allows**
  (a new major version, or past a cap such as ``torch<2.16``): the range has to change, then
  ``make lock`` and the tests;
- **a Python package whose newest release is inside its range but newer than the lock**:
  ``make lock`` moves the lock to it, then the tests;
- **a GitHub Action with a newer release than the commit it is pinned to.** Every action is
  pinned to a full commit, with its version in a comment (``uses: owner/repo@<sha> # v1.2.3``),
  and the report gives the newer release's commit to pin instead.

Known vulnerabilities are a different check: ``make audit`` (pip-audit) fails on them.

    python scripts/check_dependency_updates.py                    # print the report
    python scripts/check_dependency_updates.py --output updates.md  # write it; empty when all is current

Set ``GITHUB_TOKEN`` for more GitHub API requests than an anonymous caller gets.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tomllib
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import InvalidVersion, Version

ROOT = Path(__file__).resolve().parents[1]
PYPROJECT = ROOT / "pyproject.toml"
LOCK = ROOT / "requirements" / "ci.txt"
LOCKED_GROUP = "dev"  # what `make lock` locks beside the package's own dependencies
WORKFLOWS = ROOT / ".github" / "workflows"
TIMEOUT = 20
_USES = re.compile(
    r"^\s*(?:-\s+)?uses:\s*(?P<repo>[\w.-]+/[\w.-]+)(?:/[\w./-]+)?@(?P<sha>[0-9a-f]{40})\s+#\s*(?P<version>v?\d+(?:\.\d+)*)\s*$",
    re.M,
)
_RELEASE_TAG = re.compile(r"^v?\d+\.\d+\.\d+$")
_LOCKED = re.compile(r"^(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)==(?P<version>[^\s;\\]+)", re.M)


@dataclass(frozen=True)
class Update:
    """One dependency a person has to update."""

    name: str
    current: str  # the range pyproject.toml allows, the version the lock pins, or the one an action is pinned to
    newest: str
    where: str  # the dependency group, or the workflows that pin the action
    pin: str = ""  # an action's newest release, as the line to pin it with


@dataclass(frozen=True)
class Report:
    packages: list[Update]  # newest release outside the range
    actions: list[Update]
    unchecked: list[str]
    locked: list[Update] = field(default_factory=list)  # newest release inside the range, newer than the lock


# ---------------------------------------------------------------- what the repository asks for


def requirements(pyproject: dict[str, Any]) -> list[tuple[Requirement, str]]:
    """Every requirement in ``pyproject.toml`` with the group it is in (``dependencies`` for the package's own)."""

    found = [(Requirement(entry), "dependencies") for entry in pyproject["project"].get("dependencies", [])]
    for group, entries in pyproject.get("dependency-groups", {}).items():
        found += [(Requirement(entry), group) for entry in entries if isinstance(entry, str)]
    return found


def locked_groups(pyproject: dict[str, Any]) -> set[str]:
    """The groups ``make lock`` covers: the package's own dependencies, and ``dev`` with every group it includes."""

    groups = pyproject.get("dependency-groups", {})
    covered, waiting = {"dependencies"}, [LOCKED_GROUP]
    while waiting:
        group = waiting.pop()
        if group not in covered:
            covered.add(group)
            waiting += [entry["include-group"] for entry in groups.get(group, []) if isinstance(entry, dict)]
    return covered


def locked_versions(lock: str) -> dict[str, list[str]]:
    """Every version ``requirements/ci.txt`` pins for a package (one per Python version where they differ)."""

    found: dict[str, list[str]] = {}
    for match in _LOCKED.finditer(lock):
        found.setdefault(canonicalize_name(match["name"]), []).append(match["version"])
    return found


def pinned_actions(workflows: Iterable[Path]) -> dict[tuple[str, str], list[str]]:
    """``(owner/repo, version)`` of every pinned action, with the workflow files that use it."""

    pins: dict[tuple[str, str], list[str]] = {}
    for workflow in sorted(workflows):
        for match in _USES.finditer(workflow.read_text(encoding="utf-8")):
            users = pins.setdefault((match["repo"], match["version"]), [])
            if workflow.name not in users:
                users.append(workflow.name)
    return pins


# ---------------------------------------------------------------- what needs a person


def _version(text: str) -> Version | None:
    try:
        return Version(text.removeprefix("v"))
    except InvalidVersion:
        return None


def _behind(locked: list[str], newest: str) -> bool:
    """Whether every locked version is older than ``newest`` (a package missing from the lock is behind too)."""

    newest_version = _version(newest)
    versions = [_version(version) for version in locked]
    return newest_version is not None and all(v is not None and v < newest_version for v in versions)


def package_updates(pyproject: dict[str, Any], locked: dict[str, list[str]], newest_release: Callable[[str], str | None],
                    unchecked: list[str]) -> tuple[list[Update], list[Update]]:
    """The packages whose newest release on PyPI is outside their range, and those the lock is behind on.

    Only a group the lock covers can be behind it; CI never installs the others (such as ``notebook``).
    """

    covered = locked_groups(pyproject)
    outside: list[Update] = []
    behind: list[Update] = []
    seen: set[str] = set()
    for requirement, group in sorted(requirements(pyproject), key=lambda entry: entry[1] not in covered):
        name = canonicalize_name(requirement.name)
        if name in seen:
            continue
        seen.add(name)
        newest = newest_release(requirement.name)
        if newest is None:
            unchecked.append(requirement.name)
        elif requirement.specifier and not requirement.specifier.contains(newest, prereleases=True):
            outside.append(Update(requirement.name, str(requirement.specifier), newest, group))
        elif group in covered and _behind(locked.get(name, []), newest):
            behind.append(Update(requirement.name, ", ".join(locked.get(name, [])) or "not locked", newest, group))
    return outside, behind


def action_updates(pins: dict[tuple[str, str], list[str]], newest_release: Callable[[str], tuple[str, str] | None],
                   unchecked: list[str]) -> list[Update]:
    """The pinned actions whose repository has a newer release, with the commit to pin instead."""

    updates: list[Update] = []
    for (repo, version), workflows in sorted(pins.items()):
        found = newest_release(repo)
        if found is None:
            unchecked.append(repo)
            continue
        tag, sha = found
        newest, pinned = _version(tag), _version(version)
        if newest is not None and pinned is not None and newest > pinned:
            updates.append(Update(repo, version, tag, ", ".join(workflows), pin=f"{repo}@{sha} # {tag}"))
    return updates


# ---------------------------------------------------------------- the registries


def _get_json(url: str) -> Any:
    headers = {"Accept": "application/json", "User-Agent": "dependency-updates-check"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)  # noqa: S310 (the URL is always one of the two https registries below)
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:  # noqa: S310
        return json.load(response)


def pypi_newest(name: str) -> str | None:
    """The newest release of a package on PyPI, or ``None`` when PyPI cannot be asked."""

    try:
        return str(_get_json(f"https://pypi.org/pypi/{name}/json")["info"]["version"])
    except (OSError, KeyError, ValueError):
        return None


def github_newest(repo: str) -> tuple[str, str] | None:
    """The newest ``vX.Y.Z`` tag of a repository and its commit, or ``None`` when GitHub cannot be asked."""

    try:
        tags = _get_json(f"https://api.github.com/repos/{repo}/tags?per_page=100")
    except (OSError, ValueError):
        return None
    releases = [(version, tag["name"], tag["commit"]["sha"]) for tag in tags
                if _RELEASE_TAG.match(tag["name"]) and (version := _version(tag["name"])) is not None]
    if not releases:
        return None
    _, name, sha = max(releases)
    return name, sha


# ---------------------------------------------------------------- the report


def check(pyproject: Path = PYPROJECT, workflows: Path = WORKFLOWS, lock: Path = LOCK, *,
          newest_package: Callable[[str], str | None] = pypi_newest,
          newest_action: Callable[[str], tuple[str, str] | None] = github_newest) -> Report:
    unchecked: list[str] = []
    data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    locked = locked_versions(lock.read_text(encoding="utf-8")) if lock.exists() else {}
    packages, behind = package_updates(data, locked, newest_package, unchecked)
    actions = action_updates(pinned_actions(workflows.glob("*.yml")), newest_action, unchecked)
    return Report(packages, actions, unchecked, behind)


def render(report: Report) -> str:
    """The issue's body as Markdown, or ``""`` when nothing needs a person."""

    if not report.packages and not report.locked and not report.actions:
        return ""
    lines = [
        "These dependencies have a newer release than the repository installs. Update them by hand, run "
        "`make quality test security`, and commit; the weekly *Dependency updates* workflow rewrites this list, and "
        "closes it once nothing is left. `make updates` runs the same check on your machine.",
    ]
    if report.packages:
        lines += ["", "## 🐍 Python packages outside their range", "",
                  "Change the range in `pyproject.toml`, then run `make lock`.", "",
                  "| Package | Allowed now | Newest | Group |", "|---|---|---|---|",
                  *(f"| `{u.name}` | `{u.current}` | **{u.newest}** | {u.where} |" for u in report.packages)]
    if report.locked:
        lines += ["", "## 🔒 Python packages behind the lock", "",
                  "Inside the allowed range, but newer than the version `requirements/ci.txt` pins, which is all CI "
                  + "installs. `make lock` moves the lock to them, and to the newest of what they depend on.", "",
                  "| Package | Locked | Newest | Group |", "|---|---|---|---|",
                  *(f"| `{u.name}` | {u.current} | **{u.newest}** | {u.where} |" for u in report.locked)]
    if report.actions:
        lines += ["", "## ⚙️ GitHub Actions", "",
                  "Pin the newer release by its commit, as every action here is pinned.", "",
                  "| Action | Pinned | Newest | Used in | Pin it with |", "|---|---|---|---|---|",
                  *(f"| `{u.name}` | {u.current} | **{u.newest}** | {u.where} | `{u.pin}` |" for u in report.actions)]
    if report.unchecked:
        lines += ["", f"Could not be checked this time: {', '.join(f'`{name}`' for name in report.unchecked)}."]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--output", type=Path, help="write the report here (an empty file when all is current)")
    args = parser.parse_args(argv)
    report = check()
    body = render(report)
    if args.output:
        args.output.write_text(body, encoding="utf-8")
    elif body:
        print(body, end="")
    total = len(report.packages) + len(report.locked) + len(report.actions)
    print(f"dependency-updates: {total} to make ({len(report.packages)} outside their range, "
          f"{len(report.locked)} behind the lock, {len(report.actions)} actions)"
          + (f"; {len(report.unchecked)} could not be checked" if report.unchecked else ""), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
