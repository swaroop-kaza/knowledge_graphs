import pytest

from knowledge_graphs.research.taxonomy import FACETS, build_order, validate


def test_catalog_taxonomy_is_sound(raw_taxonomy, taxonomy):
    assert validate(raw_taxonomy) == []
    assert len(taxonomy.capabilities) >= 50
    technique_ids = [t.id for c in taxonomy.capabilities for t in c.techniques]
    assert len(technique_ids) == len(set(technique_ids)), "a technique belongs to exactly one capability"


def test_every_capability_explains_how_to_implement_and_test_it(taxonomy):
    for cap in taxonomy.capabilities:
        for field in ("why", "how", "port", "implement", "test", "pitfalls"):
            assert len(cap.data[field]) > 20, f"{cap.id}.{field} is too thin to act on"
        assert cap.techniques, f"{cap.id} has no techniques"


def test_facets_never_become_code_paths(raw_taxonomy):
    for facet in FACETS:
        for value in raw_taxonomy[facet]:
            assert set(value) == {"id", "name", "match"}


def test_build_order_puts_dependencies_first(taxonomy):
    order = build_order(taxonomy)
    position = {cid: i for i, cid in enumerate(order)}
    assert sorted(order) == sorted(c.id for c in taxonomy.capabilities)
    for cap in taxonomy.capabilities:
        for dep in cap.data.get("depends_on") or []:
            assert position[dep] < position[cap.id], f"{dep} must come before {cap.id}"


def _first_tech(raw):
    return raw["capabilities"][0]["techniques"][0]


@pytest.mark.parametrize(
    ("mutate", "expected"),
    [
        # `{id: x, name: A (b, c), match: [...]}` — an unquoted comma splits the name into a junk key.
        (lambda raw: _first_tech(raw).update({"c)": None}), "unexpected keys"),
        (lambda raw: raw["capabilities"][0].update(layer="nowhere"), "unknown layer"),
        (lambda raw: raw["capabilities"][1]["techniques"].append(dict(_first_tech(raw))), "duplicate technique ids"),
        (lambda raw: raw["capabilities"][0].update(depends_on=["ghost"]), "depends on unknown"),
        (lambda raw: raw["capabilities"][0].update(depends_on=[raw["capabilities"][1]["id"]])
         or raw["capabilities"][1].update(depends_on=[raw["capabilities"][0]["id"]]), "dependency cycle"),
        (lambda raw: raw["domains"][0].update(port="X"), "unexpected keys"),
        (lambda raw: _first_tech(raw).update(match=["(unclosed"]), "bad regex"),
        (lambda raw: raw["concepts"][0].update(capability="ghost"), "unknown capability"),
        (lambda raw: raw["capabilities"][0].update(port=""), "missing"),
        (lambda raw: raw.update(extra_section=[]), "unknown top-level keys"),
    ],
)
def test_validate_rejects_broken_taxonomies(raw_taxonomy, mutate, expected):
    mutate(raw_taxonomy)
    problems = validate(raw_taxonomy)
    assert any(expected in p for p in problems), problems
