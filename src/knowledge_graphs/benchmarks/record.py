"""What a run records about where it ran (docs/benchmarks.md, "The run is recorded")."""

from __future__ import annotations

import os
import platform
import resource
import subprocess
import sys
from importlib import metadata
from typing import Any

from knowledge_graphs.capabilities.provenance_versioning.manifests import git_commit

PACKAGES = ("knowledge-graphs", "numpy", "pandas", "torch", "transformers", "spacy", "gliner", "huggingface-hub")


def machine() -> dict[str, Any]:
    """Chip, memory, operating system and Python version."""

    chip = platform.processor() or platform.machine()
    if sys.platform == "darwin":
        brand = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True)
        chip = brand.stdout.strip() or chip
    memory = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    return {
        "chip": chip,
        "memory_gb": round(memory / 2**30, 1),
        "os": platform.platform(),
        "python": platform.python_version(),
    }


def package_versions() -> dict[str, str | None]:
    """Installed versions, read from package metadata without importing the packages."""

    versions: dict[str, str | None] = {}
    for name in PACKAGES:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            versions[name] = None
    return versions


def git_state() -> dict[str, Any]:
    """The commit, and whether tracked files differ from it (a dirty run cannot be reproduced from the commit)."""

    try:
        status = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True, check=True
        ).stdout
    except (FileNotFoundError, subprocess.CalledProcessError):
        return {"commit": git_commit(), "dirty": None}
    return {"commit": git_commit(), "dirty": bool(status.strip())}


def peak_memory_mb() -> float:
    """This process's peak resident memory so far."""

    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return round(peak / 2**20 if sys.platform == "darwin" else peak / 2**10, 1)


__all__ = ["PACKAGES", "git_state", "machine", "package_versions", "peak_memory_mb"]
