"""The repository's own safety rules (SECURITY.md): pinned actions, least-privilege workflows, the policy files."""

import ast
import re
import sys
import tomllib
from importlib.metadata import packages_distributions
from pathlib import Path

import pytest
import yaml
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version

from knowledge_graphs.common.http import request

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("*.yml"))
_USES = re.compile(r"^\s*(?:-\s+)?uses:\s*(\S+)(.*)$", re.M)
_PINNED = re.compile(r"^[\w.-]+/[\w./-]+@[0-9a-f]{40}$")


def _workflow(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["on"] = data.pop(True, data.get("on"))  # YAML 1.1 reads the key `on` as true
    return data


def test_there_are_workflows_to_check():
    assert {path.name for path in WORKFLOWS} >= {"ci.yml", "codeql.yml", "security.yml"}


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda path: path.name)
def test_every_action_is_pinned_to_a_full_commit_with_its_version_beside_it(path):
    """A tag can be moved to other code after a review; a commit cannot. The comment says which release it is."""

    for target, rest in _USES.findall(path.read_text(encoding="utf-8")):
        if target.startswith("./"):
            continue
        assert _PINNED.match(target), f"{path.name}: {target} is not pinned to a full commit"
        assert re.match(r"\s+#\s*v\d+(\.\d+)*\s*$", rest), f"{path.name}: {target} has no `# vX.Y.Z` comment"


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda path: path.name)
def test_every_workflow_starts_read_only_and_widens_permissions_per_job(path):
    workflow = _workflow(path)
    assert workflow.get("permissions") == {"contents": "read"}, f"{path.name}: set `permissions: contents: read`"
    for name, job in workflow["jobs"].items():
        assert "write-all" not in str(job.get("permissions", "")), f"{path.name}: job {name} asks for write-all"


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda path: path.name)
def test_no_workflow_keeps_the_checkout_token_or_runs_untrusted_pull_request_code(path):
    workflow = _workflow(path)
    assert "pull_request_target" not in (workflow["on"] or {}), f"{path.name}: pull_request_target runs with secrets"
    for name, job in workflow["jobs"].items():
        for step in job.get("steps", []):
            if str(step.get("uses", "")).startswith("actions/checkout@"):
                assert (step.get("with") or {}).get("persist-credentials") is False, (
                    f"{path.name}: job {name} leaves the token in .git/config; set persist-credentials: false"
                )


_PIP_INSTALL = re.compile(r"\bpip install\b(?P<args>[^\n]*)")
_LOCK_ENTRY = re.compile(r"^(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)==(?P<version>[^\s;\\]+)(?:\s*;\s*(?P<marker>[^\\]+?))?\s*\\$", re.M)
LOCKS = {name: ROOT / "requirements" / f"{name}.txt" for name in ("ci", "tools")}


def _locked(name: str) -> dict[str, list[tuple[str, str]]]:
    """``{package: [(version, marker), ...]}`` from ``requirements/<name>.txt``."""

    found: dict[str, list[tuple[str, str]]] = {}
    for match in _LOCK_ENTRY.finditer(LOCKS[name].read_text(encoding="utf-8")):
        found.setdefault(canonicalize_name(match["name"]), []).append((match["version"], (match["marker"] or "").strip()))
    return found


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda path: path.name)
def test_every_pip_install_in_a_workflow_is_pinned_by_hash(path):
    """A version number can be re-published under another file; a hash cannot (OpenSSF Scorecard's Pinned-Dependencies)."""

    for match in _PIP_INSTALL.finditer(path.read_text(encoding="utf-8")):
        args = match["args"].split()
        hashed = "--require-hashes" in args and "-r" in args and args[args.index("-r") + 1].startswith("requirements/")
        this_repository = args == ["--no-deps", "-e", "."]  # its dependencies come from the hashed lock before it
        assert hashed or this_repository, f"{path.name}: `pip install{match['args']}` is not pinned by hash"


@pytest.mark.parametrize("name", sorted(LOCKS))
def test_every_locked_package_has_an_exact_version_and_its_hashes(name):
    text = LOCKS[name].read_text(encoding="utf-8")
    entries = [line for line in text.splitlines() if line and not line.startswith((" ", "#"))]
    assert entries and all(_LOCK_ENTRY.match(line) for line in entries), f"{name}.txt has an entry with no exact version"
    assert text.count("--hash=sha256:") >= len(entries)


def test_the_lock_holds_every_requirement_at_a_version_its_range_allows():
    """``make lock`` after a change to pyproject.toml keeps CI on the dependencies it declares."""

    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    groups = pyproject["dependency-groups"]

    def expand(entries: list) -> list[str]:
        return [item for entry in entries
                for item in (expand(groups[entry["include-group"]]) if isinstance(entry, dict) else [entry])]

    locked = _locked("ci")
    for entry in pyproject["project"]["dependencies"] + expand(groups["dev"]):
        requirement = Requirement(entry)
        versions = locked.get(canonicalize_name(requirement.name))
        assert versions, f"{requirement.name} is not in requirements/ci.txt: run `make lock`"
        for version, _marker in versions:
            assert requirement.specifier.contains(version, prereleases=True), \
                f"requirements/ci.txt locks {requirement.name}=={version}, outside {requirement.specifier}: run `make lock`"


def test_every_module_imported_at_the_top_of_a_file_is_installed_in_ci():
    """A package that is on one machine by chance passes there and stops pytest in CI, before any test runs."""

    owners, locked = packages_distributions(), set(_locked("ci"))
    own = {"knowledge_graphs", "scripts", "tests", *(path.stem for path in (ROOT / "scripts").glob("*.py"))}
    missing = []
    for path in sorted(path for folder in ("src", "tests", "scripts") for path in (ROOT / folder).rglob("*.py")):
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            names = [alias.name for alias in node.names] if isinstance(node, ast.Import) else (
                [node.module or ""] if isinstance(node, ast.ImportFrom) and not node.level else [])
            for module in {name.partition(".")[0] for name in names} - own - sys.stdlib_module_names:
                if not {canonicalize_name(owner) for owner in owners.get(module, ())} & locked:
                    missing.append(f"{path.relative_to(ROOT)}:{node.lineno} imports {module}")
    assert not missing, "declare it in pyproject.toml and run `make lock`, or import it where it is used: " + "; ".join(missing)


def test_make_lock_moves_the_lock_to_the_newest_allowed_versions():
    """Without ``--upgrade`` uv keeps the versions already in the file, and the weekly issue could never close."""

    commands = [line for line in (ROOT / "Makefile").read_text(encoding="utf-8").splitlines() if "pip compile" in line]
    assert len(commands) == len(LOCKS) and all("--upgrade" in line and "--generate-hashes" in line for line in commands)


def test_the_tools_lock_uses_the_versions_of_the_main_lock():
    ci, tools = _locked("ci"), _locked("tools")
    wanted = {canonicalize_name(line.strip()) for line in (ROOT / "requirements" / "tools.in").read_text(encoding="utf-8").splitlines()
              if line.strip() and not line.startswith("#")}
    assert wanted <= set(tools)
    for name, pins in tools.items():
        assert {version for version, _ in pins} <= {version for version, _ in ci.get(name, [])}, f"{name}: run `make lock`"


_EXCEPTION_ROW = re.compile(r"^\| \[(?P<id>(?:CVE|GHSA|PYSEC)-[\w-]+)\]\([^)]+\) \| `(?P<package>[^`]+)` \| (?P<fixed>[\w.]+) \|", re.M)


def test_every_audit_exception_is_explained_and_ends_when_the_fix_is_locked():
    """An ignored vulnerability is easy to forget: it has to go as soon as ``make lock`` brings in the fixed version."""

    ignored = re.search(r"^AUDIT_EXCEPTIONS\s*=(.*)$", (ROOT / "Makefile").read_text(encoding="utf-8"), re.M)
    explained = {row["id"]: row for row in _EXCEPTION_ROW.finditer((ROOT / "SECURITY.md").read_text(encoding="utf-8"))}
    assert ignored and set(ignored[1].split()) == set(explained), "Makefile and SECURITY.md list different exceptions"

    locked = _locked("ci")
    for name, row in explained.items():
        versions = [Version(version) for version, _marker in locked.get(canonicalize_name(row["package"]), [])]
        assert any(version < Version(row["fixed"]) for version in versions), (
            f"{name} no longer applies to requirements/ci.txt: remove it from the Makefile and SECURITY.md"
        )


def test_no_workflow_skips_a_vulnerability_by_itself():
    """The Makefile's list is the only one, so an exception cannot be added without its reason."""

    for path in WORKFLOWS:
        assert not re.search(r"--ignore-vuln|AUDIT_EXCEPTIONS", path.read_text(encoding="utf-8")), path.name


def test_no_bot_opens_pull_requests():
    """Updates are listed in one issue and made by hand (dependency-updates.yml), so every commit has a person behind it."""

    assert not (ROOT / ".github" / "dependabot.yml").exists()
    assert not (ROOT / "renovate.json").exists()


@pytest.mark.parametrize("name", ["LICENSE", "SECURITY.md", "CONTRIBUTING.md", "CODE_OF_CONDUCT.md"])
def test_the_files_an_open_source_project_needs_exist(name):
    assert (ROOT / name).is_file(), f"{name} is missing"


def test_the_licence_file_is_the_licence_pyproject_declares():
    declared = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["license"]
    assert declared == "Apache-2.0"
    assert "Apache License" in (ROOT / "LICENSE").read_text(encoding="utf-8").splitlines()[0]


def test_the_code_owner_is_the_account_that_owns_the_repository():
    """A code owner that is not a GitHub account is silently ignored, and nobody is asked to review."""

    owners = {match for line in (ROOT / ".github" / "CODEOWNERS").read_text(encoding="utf-8").splitlines()
              if line.strip() and not line.startswith("#") for match in re.findall(r"@([\w-]+)", line)}
    repository = re.search(r"github\.com/([\w-]+)/knowledge_graphs/security",
                           (ROOT / "SECURITY.md").read_text(encoding="utf-8"))
    assert repository and owners == {repository.group(1)}


@pytest.mark.parametrize("url", ["file:///etc/passwd", "ftp://example.org/x", "/etc/passwd"])
def test_the_http_helper_only_requests_web_addresses(url):
    with pytest.raises(ValueError, match="only http and https"):
        request(url)
