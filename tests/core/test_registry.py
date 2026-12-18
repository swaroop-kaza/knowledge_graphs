import pytest

from knowledge_graphs.core import registry as registry_module
from knowledge_graphs.core.registry import DuplicateImplementation, Registry, VariantSpec


def spec(technique, factory, name, capability="kg_embedding", role="enricher"):
    return VariantSpec(capability, technique, name, "native", factory, module="tests", role=role)


class TransE:
    """A stand-in variant class."""


class DistMult:
    """A stand-in variant class."""


class RotatE:
    """A stand-in variant class."""


def test_a_name_is_registered_once():
    reg = Registry()
    reg.register(spec("translational", TransE, "transe"))
    reg.register(spec("translational", TransE, "transe"))  # re-import of the same module is fine
    with pytest.raises(DuplicateImplementation, match="already taken"):
        reg.register(spec("translational", RotatE, "transe"))


def test_one_class_is_one_variant():
    reg = Registry()
    reg.register(spec("translational", TransE, "transe"))
    with pytest.raises(DuplicateImplementation, match="alias"):
        reg.register(spec("translational", TransE, "transe_again"))


def test_one_technique_may_have_several_methods():
    reg = Registry()
    reg.register(spec("bilinear", DistMult, "distmult"))
    reg.register(spec("bilinear", RotatE, "complex_like"))
    assert [v.name for v in reg.variants("kg_embedding", technique="bilinear")] == ["complex_like", "distmult"]


def test_unknown_role_is_refused():
    with pytest.raises(ValueError, match="unknown role"):
        Registry().register(spec("translational", TransE, "transe", role="wizard"))


def test_status_tracks_technique_coverage():
    reg = Registry()
    techniques = ["translational", "bilinear"]
    assert reg.status("kg_embedding", techniques) == "planned"
    reg.register(spec("translational", TransE, "transe"))
    assert reg.status("kg_embedding", techniques) == "partial"
    reg.register(spec("bilinear", DistMult, "distmult"))
    assert reg.status("kg_embedding", techniques) == "implemented"
    assert isinstance(reg.create("transe"), TransE)


def test_unknown_name_lists_what_is_registered():
    reg = Registry()
    reg.register(spec("translational", TransE, "transe"))
    with pytest.raises(KeyError, match="registered: transe"):
        reg.get("transh")


def test_check_against_taxonomy():
    reg = Registry()
    reg.register(spec("translational", TransE, "transe"))
    reg.register(spec("made_up", DistMult, "distmult"))
    reg.register(spec("bilinear", RotatE, "rotate", capability="nowhere"))
    problems = reg.check_against({"kg_embedding": ["translational", "bilinear"]})
    assert len(problems) == 2
    assert any("not part of 'kg_embedding'" in p for p in problems)
    assert any("unknown capability 'nowhere'" in p for p in problems)


def test_variant_decorator_registers_once(monkeypatch):
    fresh = Registry()
    monkeypatch.setattr(registry_module, "REGISTRY", fresh)

    @registry_module.variant("kg_embedding", "translational", role="enricher", kind="embedding", sources=["s123"])
    class TransEModel:
        """A stand-in variant class."""

    (registered,) = fresh.variants("kg_embedding")
    assert registered.factory is TransEModel and registered.sources == ("s123",)
    assert registered.name == "trans_e_model" and registered.kind == "embedding"
    with pytest.raises(DuplicateImplementation):
        registry_module.variant("kg_embedding", "translational", name="trans_e_model")(type("Again", (), {}))
