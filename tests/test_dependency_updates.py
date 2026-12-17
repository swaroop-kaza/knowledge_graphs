"""The weekly dependency report that replaces a bot's pull requests (scripts/check_dependency_updates.py)."""

from pathlib import Path

from scripts import check_dependency_updates as updates

PYPROJECT = """
[project]
dependencies = ["torch>=2.2,<2.16", "rdflib>=7.0", "mlx>=0.25,<1; sys_platform == 'darwin'", "unpinned"]

[dependency-groups]
dev = [{ include-group = "docs" }, "ruff>=0.5"]
docs = ["markdown-it-py==4.2.0", "torch>=2.2"]
"""
NEWEST = {"torch": "2.16.1", "rdflib": "7.4.0", "mlx": "1.2.0", "ruff": "0.15.0", "markdown-it-py": "4.3.0"}
SHA = "a" * 40


def _write(tmp_path: Path, workflows: dict[str, str]) -> tuple[Path, Path]:
    (tmp_path / "pyproject.toml").write_text(PYPROJECT, encoding="utf-8")
    folder = tmp_path / "workflows"
    folder.mkdir()
    for name, text in workflows.items():
        (folder / name).write_text(text, encoding="utf-8")
    return tmp_path / "pyproject.toml", folder


def _check(tmp_path, workflows=None, actions=None):
    pyproject, folder = _write(tmp_path, workflows or {})
    releases = actions or {}
    return updates.check(pyproject, folder, newest_package=NEWEST.get, newest_action=releases.get)


def test_only_releases_outside_the_allowed_range_need_a_person(tmp_path):
    report = _check(tmp_path)
    found = {u.name: (u.current, u.newest, u.where) for u in report.packages}
    # torch is capped, mlx is below 1, and the docs renderer is pinned exactly; rdflib and ruff are inside their ranges,
    # so CI already installs their newest release. A package with no range is never reported.
    assert found == {"torch": ("<2.16,>=2.2", "2.16.1", "dependencies"), "mlx": ("<1,>=0.25", "1.2.0", "dependencies"),
                     "markdown-it-py": ("==4.2.0", "4.3.0", "docs")}


def test_a_package_that_cannot_be_looked_up_is_named_not_dropped(tmp_path):
    pyproject, folder = _write(tmp_path, {})
    report = updates.check(pyproject, folder, newest_package=lambda name: None, newest_action=lambda repo: None)
    assert report.packages == [] and set(report.unchecked) == {"torch", "rdflib", "mlx", "ruff", "markdown-it-py"}


def test_a_pinned_action_with_a_newer_release_gets_the_line_to_pin_it_with(tmp_path):
    workflows = {
        "ci.yml": f"steps:\n  - uses: actions/checkout@{SHA} # v4.2.0\n  - uses: actions/setup-python@{SHA} # v6.0.0\n",
        "codeql.yml": f"steps:\n  - uses: actions/checkout@{SHA} # v4.2.0\n"
                      f"  - uses: github/codeql-action/init@{SHA} # v3.1.0\n  - uses: ./local-action\n",
    }
    newest = {"actions/checkout": ("v5.0.0", "b" * 40), "actions/setup-python": ("v6.0.0", "c" * 40),
              "github/codeql-action": ("v3.2.0", "d" * 40)}
    report = _check(tmp_path, workflows, newest)
    found = {u.name: (u.current, u.newest, u.where, u.pin) for u in report.actions}
    assert found == {
        "actions/checkout": ("v4.2.0", "v5.0.0", "ci.yml, codeql.yml", f"actions/checkout@{'b' * 40} # v5.0.0"),
        "github/codeql-action": ("v3.1.0", "v3.2.0", "codeql.yml", f"github/codeql-action@{'d' * 40} # v3.2.0"),
    }


def test_the_report_is_empty_when_everything_is_current_so_the_issue_closes(tmp_path):
    assert updates.render(updates.Report([], [], ["torch"])) == ""


def test_the_report_lists_packages_and_actions_in_tables(tmp_path):
    report = _check(tmp_path, {"ci.yml": f"- uses: actions/checkout@{SHA} # v4.2.0\n"},
                    {"actions/checkout": ("v5.0.0", "b" * 40)})
    body = updates.render(report)
    assert "## 🐍 Python packages" in body and "| `torch` | `<2.16,>=2.2` | **2.16.1** | dependencies |" in body
    assert "## ⚙️ GitHub Actions" in body and f"`actions/checkout@{'b' * 40} # v5.0.0`" in body


def test_the_newest_action_release_is_the_highest_version_tag(monkeypatch):
    tags = [{"name": "codeql-bundle-v2.27.7", "commit": {"sha": "1" * 40}},
            {"name": "v4.39.7", "commit": {"sha": "2" * 40}}, {"name": "v4", "commit": {"sha": "3" * 40}},
            {"name": "v4.39.10", "commit": {"sha": "4" * 40}}, {"name": "v3.30.1", "commit": {"sha": "5" * 40}}]
    monkeypatch.setattr(updates, "_get_json", lambda url: tags)
    assert updates.github_newest("github/codeql-action") == ("v4.39.10", "4" * 40)


def test_the_repository_itself_pins_every_action_in_the_form_the_report_reads():
    pins = updates.pinned_actions(updates.WORKFLOWS.glob("*.yml"))
    repos = {repo for repo, _ in pins}
    assert {"actions/checkout", "actions/setup-python", "github/codeql-action"} <= repos
