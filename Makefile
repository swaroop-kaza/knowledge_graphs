BASE_PYTHON ?= python3
VENV ?= .venv
PORT ?= 8781

# Use the project virtualenv when it exists, otherwise BASE_PYTHON.
# Override with `make PYTHON=/path/to/python <target>`.
ifndef PYTHON
PYTHON = $(shell [ -x "$(VENV)/bin/python" ] && echo "$(VENV)/bin/python" || echo "$(BASE_PYTHON)")
endif
PYTHONPATH ?= src:.
export PYTHONPATH
# zizmor is a program, not a Python module: the project virtualenv's, else the one on PATH.
ZIZMOR ?= $(shell [ -x "$(VENV)/bin/zizmor" ] && echo "$(VENV)/bin/zizmor" || echo zizmor)
ZIZMOR_FORMAT ?= plain
UV ?= uv

.DEFAULT_GOAL := help
.PHONY: test-real all-checks atlas audit bench bench-compare check clean compile config-check docs-check docs doctor help install lock next notebook-check package-check product-smoke quality quickstart research security smoke test updates venv verify workflow-check

help:
	@echo "knowledge-graphs — common tasks"
	@echo ""
	@echo "Research → implementation"
	@echo "  make research      Ingest research/*.docx: catalog, intake report, work queue, atlas data"
	@echo "  make atlas         Serve the website (research, plan, guide and results) at http://127.0.0.1:$(PORT)/atlas/"
	@echo "  make next          Show the capabilities ready to implement, with their missing techniques"
	@echo "  make check         Validate the taxonomy and the implementation registry (fast)"
	@echo ""
	@echo "Build and test"
	@echo "  make install       Install the package and the dev tools"
	@echo "  make test          Run the fast tests (small stand-ins for models)"
	@echo "  make test-real     Run the real tier: real local models and services, no stand-ins"
	@echo "  make verify        check + test + product smoke"
	@echo "  make quickstart    Build sample graphs and print a summary"
	@echo "  make product-smoke Run construction and graph-bound evaluation"
	@echo "  make quality       Lint, types, dead code, duplicated code, configs, docs, notebooks"
	@echo "  make doctor        Check Python, models and services, and say how to fix what is missing"
	@echo ""
	@echo "Security (SECURITY.md)"
	@echo "  make security      ruff's security rules, pip-audit and zizmor together"
	@echo "  make audit         pip-audit: locked packages (requirements/ci.txt) with a published vulnerability"
	@echo "  make workflow-check zizmor: mistakes in the GitHub Actions workflows"
	@echo "  make updates       Dependency releases the ranges or the lock miss, and newer pinned actions"
	@echo "  make lock          Rewrite the hash-pinned requirements/*.txt that CI installs (needs uv)"
	@echo ""
	@echo "Benchmarks (docs/benchmarks.md)"
	@echo "  make bench BENCH=<id>               Run benchmarks/<id>/spec.yaml on its development split"
	@echo "  make bench BENCH=<id> ARGS=--dry-run Check its data, techniques and models; run nothing"
	@echo "  make bench BENCH=<id> ARGS='--split test'  The test split: once per spec version"
	@echo "  make bench-compare BENCH=<id> BEFORE=<run> AFTER=<run>  Each technique against its earlier self"
	@echo ""
	@echo "Documentation"
	@echo "  make docs          Regenerate docs/techniques.md, then compile docs and benchmark results into atlas/data/docs.json"
	@echo "  make docs-check    Check links, anchors and layout, and that techniques.md and atlas/data/docs.json are current"

# ---------------------------------------------------------------- research → implementation
research:
	$(PYTHON) -m knowledge_graphs.research build
	$(PYTHON) scripts/build_docs.py    # the rewritten pages get their navigation back

check:
	$(PYTHON) -m knowledge_graphs.research check

next:
	$(PYTHON) -m knowledge_graphs.research next

atlas:
	@echo "Atlas: http://127.0.0.1:$(PORT)/atlas/ (Findings, Concepts & techniques, Sources, Plan, Guide)"
	$(PYTHON) -m http.server $(PORT) --bind 127.0.0.1 --directory .

# ---------------------------------------------------------------- build and test
$(VENV)/bin/python:
	$(BASE_PYTHON) -m venv "$(VENV)"
	"$(VENV)/bin/python" -m pip install --upgrade pip

venv: $(VENV)/bin/python

install:
	$(PYTHON) -m pip install -e . --group all

compile:
	$(PYTHON) -m compileall -q src tests

test: compile
	PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 $(PYTHON) -m pytest -q

test-real: compile
	PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 $(PYTHON) -m pytest -q -m real tests/real

verify: check test product-smoke

quickstart:
	$(PYTHON) examples/quickstart.py

product-smoke:
	$(PYTHON) -m knowledge_graphs.cli.construct \
		--input examples/data_to_kg/sample.csv \
		--source-type csv \
		--config configs/data_to_kg_complete.example.yaml \
		--evaluation-suite configs/graph_evaluation_suite.sample_csv.yaml \
		--output data/processed/data_to_kg_csv_property_graph.json \
		--rdf-output data/processed/data_to_kg_csv_rdf.json \
		--evidence-output data/processed/data_to_kg_csv_evidence_graph.json \
		--neo4j-output data/processed/data_to_kg_csv_neo4j.cypher
	$(PYTHON) -m knowledge_graphs.cli.construct \
		--input examples/data_to_kg/sample.txt \
		--source-type text \
		--config configs/data_to_kg_complete.example.yaml \
		--evaluation-suite configs/graph_evaluation_suite.sample_text.yaml \
		--output data/processed/data_to_kg_text_property_graph.json \
		--rdf-output data/processed/data_to_kg_text_rdf.json \
		--evidence-output data/processed/data_to_kg_text_evidence_graph.json \
		--neo4j-output data/processed/data_to_kg_text_neo4j.cypher

smoke: product-smoke

config-check:
	$(PYTHON) scripts/check_config_examples.py

docs:
	$(PYTHON) scripts/build_docs.py

docs-check:
	$(PYTHON) scripts/check_markdown_docs.py
	$(PYTHON) scripts/build_docs.py --check

notebook-check:
	$(PYTHON) scripts/check_notebook_hygiene.py
	$(PYTHON) scripts/check_notebook_coverage.py

package-check:
	rm -rf build dist
	$(PYTHON) -m build
	$(PYTHON) -m twine check dist/*

quality:
	$(PYTHON) -m ruff check src tests scripts
	$(PYTHON) -m mypy src/knowledge_graphs
	$(PYTHON) -m vulture src tests
	$(PYTHON) scripts/check_duplication.py
	$(PYTHON) scripts/check_config_examples.py
	$(PYTHON) scripts/check_markdown_docs.py
	$(PYTHON) scripts/build_docs.py --check
	$(PYTHON) scripts/check_notebook_hygiene.py
	$(PYTHON) scripts/check_notebook_coverage.py

all-checks: quality verify

# ---------------------------------------------------------------- security (SECURITY.md)
security: audit workflow-check
	@# The bandit rules (S) are in the lint config; --select on the command line would drop its ignores.
	$(PYTHON) -m ruff check src tests scripts

# Vulnerabilities the audit skips: this code cannot reach them and no compatible fix exists yet. Each needs a row under
# "Accepted exceptions" in SECURITY.md; tests/test_repository_hygiene.py fails once the lock holds the fixed version.
AUDIT_EXCEPTIONS = CVE-2026-145808

# What CI installs, so the answer does not depend on this machine's environment.
audit:
	$(PYTHON) -m pip_audit -r requirements/ci.txt --require-hashes --disable-pip --progress-spinner off $(addprefix --ignore-vuln ,$(AUDIT_EXCEPTIONS))

# CI installs only these hash-pinned versions; run after changing a dependency in pyproject.toml (needs uv).
# --upgrade: without it uv keeps every version already in the file, so the lock would never move.
lock:
	$(UV) pip compile pyproject.toml --group dev --universal --python-version 3.11 --generate-hashes --upgrade -q -o requirements/ci.txt
	$(UV) pip compile requirements/tools.in -c requirements/ci.txt --universal --python-version 3.11 --generate-hashes --upgrade -q -o requirements/tools.txt

workflow-check:
	$(ZIZMOR) --no-progress --format $(ZIZMOR_FORMAT) .github/workflows

updates:
	$(PYTHON) scripts/check_dependency_updates.py

doctor:
	$(PYTHON) -m knowledge_graphs.cli.doctor

bench:
	@test -n "$(BENCH)" || { echo "usage: make bench BENCH=<id> [ARGS='--dry-run | --split test']"; $(PYTHON) -m knowledge_graphs.benchmarks list; exit 2; }
	$(PYTHON) -m knowledge_graphs.benchmarks run $(BENCH) $(ARGS)
	$(PYTHON) scripts/build_docs.py    # new reports get their navigation, and the atlas its results

bench-compare:
	@test -n "$(BENCH)" -a -n "$(BEFORE)" -a -n "$(AFTER)" || { echo "usage: make bench-compare BENCH=<id> BEFORE=<run folder> AFTER=<run folder>"; exit 2; }
	$(PYTHON) -m knowledge_graphs.benchmarks compare $(BENCH) $(BEFORE) $(AFTER)
	$(PYTHON) scripts/build_docs.py

clean:
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
	find . -type d -name "*.egg-info" -prune -exec rm -rf {} +
	rm -rf .mypy_cache .pytest_cache .ruff_cache build dist htmlcov
