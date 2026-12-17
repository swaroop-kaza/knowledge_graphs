"""Implementation framework: the registry that maps code to taxonomy capabilities."""

from .registry import REGISTRY, DuplicateImplementation, Registry, VariantSpec, discover, variant

__all__ = ["REGISTRY", "DuplicateImplementation", "Registry", "VariantSpec", "discover", "variant"]
