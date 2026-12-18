<!-- nav -->

[🏠 Home](README.md) · [💡 Findings](catalog/generated/findings.md) · [🧩 Concepts & techniques](catalog/generated/landscape.md) · [📚 Sources](catalog/generated/sources.md) · [🗺️ Plan](catalog/generated/plan.md) · **[📖 Guide](docs/README.md)**

<!-- /nav -->

# 🤝 Contributing

Thank you for wanting to improve this project. Fixes, new techniques, better documentation, new research and bug reports are all welcome. This page says how to set up, which checks a change has to pass, and what a pull request needs.

By taking part you agree to follow the [code of conduct](CODE_OF_CONDUCT.md). Security problems are never reported in public: [SECURITY.md](SECURITY.md) says how to report one privately.

## 🧭 Before you start

- **💬 Talk first about large changes:** open an issue for a new technique, a new dependency or a change of design, so that no work is wasted. A small fix can go straight to a pull request.
- **🍴 Work in a fork:** only the maintainer can create branches in this repository, so fork it, make a branch there and open the pull request from it.
- **📖 Read the rules:** [the implementation pattern](docs/implementation-pattern.md) says where a technique goes and how it is tested; [the overview](docs/overview.md) explains how the parts fit together.

## 🧰 Set up

```bash
make venv && make install    # Python 3.11 or 3.12, the package and every development tool
make doctor                  # checks Python, models and services, and says how to fix what is missing
```

[docs/getting-started.md](docs/getting-started.md) has the full setup, including the local models and Neo4j.

## ✅ Checks a change must pass

Run them before you push; CI runs the same commands, and a pull request is merged only when they pass.

| Command | What it checks | Time |
|---|---|---|
| `make quality` | ruff (style, bugs and the `S` security rules), mypy, dead code, duplicated code, example configs, the docs and the notebooks | about 1 min |
| `make test` | the fast tests, with small stand-ins for models, including the repository hygiene tests | about 30 s |
| `make security` | pip-audit on the locked packages and zizmor on the workflows | about 30 s |
| `make test-real` | the real tier, when a model, provider, store or the construction workflow changed | about 20 s |
| `make docs` | rewrites the generated pages and the atlas's copy; commit what it changes | seconds |

[docs/testing.md](docs/testing.md) explains each test tier and where a stand-in for a model is allowed.

## 📝 Making the change

- **🧩 One technique, one place:** a technique is one variant behind its capability's port, tested against the capability's shared contract; never a second copy of something that exists.
- **📚 Docs with the code:** a change that alters behaviour updates the page that describes it, in the same pull request; each topic is written once, in Markdown, and `make docs` copies it to the atlas.
- **📦 Dependencies:** add a library only when a technique needs it, with a version range, in `pyproject.toml`; say why in the pull request. Then run `make lock` (it needs [uv](https://docs.astral.sh/uv/)) and commit the rewritten `requirements/*.txt`: CI installs only the versions and hashes they pin.
- **🔐 Nothing private:** never commit secrets, `.env` files, notebook outputs, local paths, personal data, downloaded datasets or model files.
- **✍️ Commits:** one logical change per commit, with a subject line that says what changed in the imperative ("Add …", "Fix …").

## 🚀 Opening the pull request

Fill in [the pull request template](.github/PULL_REQUEST_TEMPLATE.md): what changed and why, its effect on ids, schema, evidence or metrics, and the checks you ran with their results. The maintainer reviews every pull request; changes requested in review are pushed to the same branch.

## ⚖️ Licence

The project is licensed under the [Apache License 2.0](LICENSE). By contributing, you agree that your contribution is licensed under it too.

<!-- pager -->

---

← [🚦 Status](docs/status.md) · ↑ [📖 Guide](docs/README.md) · [🔒 Security policy](SECURITY.md) →

<!-- /pager -->
