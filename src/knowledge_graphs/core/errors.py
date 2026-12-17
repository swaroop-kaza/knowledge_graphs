"""Errors shared by every capability."""

from __future__ import annotations


class AdapterNotConfigured(RuntimeError):
    """A configured adapter is missing a required runtime resource (library, model, service)."""
