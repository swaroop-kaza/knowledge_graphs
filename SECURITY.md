<!-- nav -->

[🏠 Home](README.md) · [💡 Findings](catalog/generated/findings.md) · [🧩 Concepts & techniques](catalog/generated/landscape.md) · [📚 Sources](catalog/generated/sources.md) · [🗺️ Plan](catalog/generated/plan.md) · **[📖 Guide](docs/README.md)**

<!-- /nav -->

# 🔒 Security policy

Thank you for helping keep this project and the people who use it safe. This page says how to report a vulnerability, what happens after you do, and which checks every change to the repository already passes.

## 📬 Reporting a vulnerability

Report security problems privately. Please do not open a public issue, pull request or discussion for them.

1. Open [**Report a vulnerability**](https://github.com/swaroop-kaza/knowledge_graphs/security/advisories/new) (the repository's *Security* tab, GitHub's private vulnerability reporting). Only you and the maintainer can see the report.
2. Say what is affected (the file, command or function, and the commit or version), how to reproduce it, and what an attacker could do with it.
3. If you have a fix in mind, describe it in the report; the advisory can carry a private fork for it.

| Step | What happens | Aim |
|---|---|---|
| ✉️ Acknowledged | the maintainer confirms the report has been read | within 7 days |
| 🔍 Assessed | the report is confirmed or declined, with the reason and a severity | within 14 days |
| 🛠️ Fixed | the fix is released on `main` and a GitHub security advisory is published | depends on the severity |
| 🙏 Credited | the advisory names you, unless you would rather it did not | with the advisory |

This is a project maintained by one person, so these are aims, not guarantees; you will always be told if a step takes longer.

## 🎯 Supported versions

| Version | Supported |
|---|---|
| ✅ `main` (0.2.x) | yes: every fix lands here |
| ❌ anything older | no: there are no backport branches before 1.0 |

## 🧭 Scope

- **✅ In scope:** the code in `src/`, `scripts/` and `atlas/`, the GitHub Actions workflows in `.github/workflows/`, and the documented commands (`make …`, `kg-construct`, `kg-llm`, `kg-doctor`).
- **⚠️ Local services:** the repository runs language models and graph databases on your own machine. The values in [`.env.example`](.env.example), such as the Neo4j password, are local development defaults; never expose those services to a network while they use them.
- **❌ Out of scope:** a vulnerability in a dependency that this project's code cannot reach (please report it upstream), and attacks that need control of the machine already.

## 🛡️ How the repository checks itself

| Check | What it catches | Where it runs |
|---|---|---|
| 🔎 [CodeQL](https://codeql.github.com/) | security and reliability bugs in the Python, the atlas's JavaScript and the workflows | every push and pull request, and weekly |
| 🐍 ruff's `S` rules ([bandit](https://bandit.readthedocs.io/)) | risky Python: shell commands, unsafe deserialisation, weak hashes, hard-coded secrets | `make quality`, and CI on every push |
| 📦 [pip-audit](https://pypi.org/project/pip-audit/) | a locked package (`requirements/ci.txt`) with a published vulnerability | `make audit`, and CI on every push and weekly |
| 🔒 Hash-pinned installs | a package file replaced on PyPI under the same version: CI installs only the versions and SHA-256 hashes in [`requirements/`](requirements/), which `make lock` writes from `pyproject.toml` | every CI job |
| 🧾 [Dependency review](https://github.com/actions/dependency-review-action) | a pull request that adds a vulnerable dependency | every pull request |
| ⚙️ [zizmor](https://docs.zizmor.sh/) | mistakes in the GitHub Actions workflows, such as unpinned actions or excess permissions | `make workflow-check`, and CI on every push |
| 📌 Repository hygiene tests | actions pinned to a full commit, every `pip install` pinned by hash, a lock that matches `pyproject.toml`, least-privilege workflow permissions, the licence and these policy files | `make test` ([`tests/test_repository_hygiene.py`](tests/test_repository_hygiene.py)) |
| 🏅 [OpenSSF Scorecard](https://scorecard.dev/) | supply-chain practices: pinning, permissions, branch rules, maintenance | weekly, and on every push to `main` |
| 🔑 Secret scanning with push protection | credentials in a commit, blocked before they reach GitHub | GitHub, on every push |
| 🔄 Dependency updates | new releases outside the allowed ranges or newer than the lock, and newer versions of the pinned actions, listed in one issue | weekly ([`scripts/check_dependency_updates.py`](scripts/check_dependency_updates.py)) |

`make security` runs the local ones together. [CONTRIBUTING.md](CONTRIBUTING.md) says what a pull request needs to pass.

### ⏳ Accepted exceptions

pip-audit skips only the vulnerabilities in this table (`AUDIT_EXCEPTIONS` in the [`Makefile`](Makefile)) and fails on every other one. An entry needs a flaw this project's code cannot reach and no fixed version it can install yet. A test fails once the lock holds the fixed version, so the entry has to go.

| Vulnerability | Package | Fixed in | Why it is accepted | Waiting for |
|---|---|---|---|---|
| [CVE-2026-145808](https://github.com/advisories/GHSA-p9cj-vqc4-6qf6) | `transformers` | 5.25.0 | the flaw is in the `transformers serve` web server, which nothing here starts, and the web framework it needs is not in the lock | a GLiNER release that allows it: 0.2.30 needs `transformers<5.23` |

<!-- pager -->

---

← [🤝 Contributing](CONTRIBUTING.md) · ↑ [📖 Guide](docs/README.md) · [🫶 Code of conduct](CODE_OF_CONDUCT.md) →

<!-- /pager -->
