"""Traceability tier: every registered technique traces to the taxonomy, the research and a test.

These checks make "implement each technique once" enforceable. A variant must

- name a real capability and one of its techniques (catalog/taxonomy.yaml),
- cite the catalog sources it implements, whenever the catalog has research on that technique,
- live in its capability's package,
- provide the methods of its role's port, and
- be exercised by at least one test.
"""

import gzip
import inspect
import json
import re
from importlib import import_module

import pytest

from knowledge_graphs.core import discover
from knowledge_graphs.core.registry import ROLES

from .capabilities.test_role_contracts import CONTRACT_ROLES
from .conftest import GENERATED, ROOT

REGISTRY = discover()
VARIANTS = REGISTRY.variants()


@pytest.fixture(scope="session")
def researched_techniques():
    """Techniques that at least one catalog source is classified under."""
    path = GENERATED / "sources.jsonl.gz"
    if not path.exists():
        pytest.skip("catalog not built — run `make research`")
    with gzip.open(path, "rt") as handle:
        return {technique for line in handle for technique in json.loads(line).get("techniques", [])}


@pytest.fixture(scope="session")
def test_sources():
    here = ROOT / "tests"
    return "\n".join(p.read_text() for p in here.rglob("*.py") if p.name != "test_traceability.py")


def test_registry_matches_taxonomy(taxonomy):
    assert REGISTRY.check_against({c.id: [t.id for t in c.techniques] for c in taxonomy.capabilities}) == []


@pytest.mark.parametrize("spec", VARIANTS, ids=lambda s: s.name)
def test_variant_cites_research_in_the_catalog(spec, catalog_ids, researched_techniques):
    if spec.technique in researched_techniques:
        assert spec.sources, f"{spec.name}: the catalog has research on {spec.technique!r}; cite what it implements"
    missing = [sid for sid in spec.sources if sid not in catalog_ids]
    assert not missing, f"{spec.name} cites sources not in the catalog: {missing}"


@pytest.mark.parametrize("spec", VARIANTS, ids=lambda s: s.name)
def test_variant_lives_in_its_capability_package(spec):
    package = f"knowledge_graphs.capabilities.{spec.capability}"
    assert spec.module.startswith(package + "."), f"{spec.name} belongs in {package}"


@pytest.mark.parametrize("spec", [v for v in VARIANTS if ROLES[v.role]], ids=lambda s: s.name)
def test_variant_provides_its_role_port(spec):
    module, protocol_name = ROLES[spec.role]
    protocol = getattr(import_module(module), protocol_name)
    methods = [name for name, value in vars(protocol).items() if inspect.isfunction(value) and not name.startswith("_")]
    missing = [name for name in methods if not callable(getattr(spec.factory, name, None))]
    assert not missing, f"{spec.name} is registered as a {spec.role} but lacks {protocol_name}.{missing}"


@pytest.mark.parametrize("spec", VARIANTS, ids=lambda s: s.name)
def test_variant_is_exercised_by_a_test(spec, test_sources):
    if spec.role in CONTRACT_ROLES:
        return  # tests/capabilities/test_role_contracts.py runs every variant of this role
    names = (re.escape(spec.factory.__name__), re.escape(spec.name))
    assert any(re.search(rf"\b{name}\b", test_sources) for name in names), (
        f"{spec.name}: no test mentions {spec.factory.__name__} or {spec.name!r}; add one to tests/"
    )
