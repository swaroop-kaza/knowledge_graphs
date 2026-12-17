"""Check this machine can run the library, and say how to fix what is missing.

    kg-doctor            # or: make doctor
    kg-doctor --json

Required checks fail (exit code 1): Python, the packages, the models in the Hugging Face
cache, and the Ollama model. Neo4j and Memgraph are optional — only graph-store ingestion,
the Neo4j-backed evaluation and their notebooks need them — so they warn.
Service addresses come from the environment (``knowledge_graphs.runtime.services``).
"""

from __future__ import annotations

import argparse
import importlib
import json
import sys
from collections.abc import Callable
from dataclasses import asdict, dataclass
from typing import Literal

from knowledge_graphs.runtime.services import ServiceSettings

Status = Literal["ok", "warn", "fail"]

# Imported by the library's capabilities; a missing one breaks a whole family of techniques.
REQUIRED_PACKAGES = (
    "pydantic", "yaml", "rdflib", "pyshacl", "networkx", "numpy", "scipy", "pandas", "igraph",
    "leidenalg", "torch", "transformers", "sentence_transformers", "gliner", "spacy",
    "torch_geometric", "pykeen", "neo4j", "ladybug", "huggingface_hub",
)


@dataclass(frozen=True)
class Check:
    name: str
    status: Status
    detail: str
    fix: str | None = None


def check_python() -> Check:
    # An older interpreter cannot import this module (the package requires 3.11), so this reports the version.
    return Check("python", "ok", "Python " + ".".join(map(str, sys.version_info[:3])))


def check_packages() -> Check:
    missing = []
    for name in REQUIRED_PACKAGES:
        try:
            importlib.import_module(name)
        except Exception:  # noqa: BLE001 - a package that fails to import is as missing as an absent one
            missing.append(name)
    if missing:
        return Check(
            "packages", "fail", f"cannot import: {', '.join(missing)}",
            "`pip install -e .` from the repository root",
        )
    return Check("packages", "ok", f"{len(REQUIRED_PACKAGES)} required packages import")


def check_models() -> Check:
    from knowledge_graphs.runtime import model_contracts
    from knowledge_graphs.runtime.model_factory import ModelSettings

    settings = ModelSettings()
    configured = [settings.gliner, settings.gliner_relex, settings.transformer_ner, settings.spacy,
                  settings.embedding, settings.cross_encoder]
    repo_ids = [repo_id for repo_id in configured if repo_id]
    missing = []
    for repo_id in repo_ids:
        try:
            model_contracts.local_snapshot(repo_id)
        except model_contracts.ModelNotAvailable:
            missing.append(repo_id)
    if missing:
        return Check(
            "models", "fail", f"not in the Hugging Face cache: {', '.join(missing)}",
            " && ".join(f"hf download {repo_id}" for repo_id in missing),
        )
    return Check("models", "ok", f"{len(repo_ids)} default models in the Hugging Face cache")


def check_ollama(services: ServiceSettings, timeout: float) -> Check:
    from knowledge_graphs.runtime import ollama

    try:
        installed = ollama.ollama_tags(services.ollama_base_url, timeout=timeout)
    except (OSError, ValueError) as exc:
        return Check(
            "ollama", "fail", f"not reachable at {services.ollama_base_url} ({type(exc).__name__})",
            f"`ollama serve`, then `ollama pull {services.ollama_model}` (or set OLLAMA_BASE_URL)",
        )
    if services.ollama_model not in installed:
        return Check(
            "ollama", "fail", f"{services.ollama_model} is not pulled ({len(installed)} models installed)",
            f"`ollama pull {services.ollama_model}` (or set OLLAMA_MODEL to one you have)",
        )
    return Check("ollama", "ok", f"{services.ollama_model} at {services.ollama_base_url}")


def check_neo4j(services: ServiceSettings, timeout: float) -> Check:
    return _check_bolt(
        "neo4j", services.neo4j_uri, (services.neo4j_user, services.neo4j_password), timeout,
        fix="`docker compose up -d neo4j` (credentials in compose.yaml)",
    )


def check_memgraph(services: ServiceSettings, timeout: float) -> Check:
    return _check_bolt(
        "memgraph", services.memgraph_uri, None, timeout,
        fix="`docker compose --profile memgraph up -d memgraph`",
    )


def _check_bolt(name: str, uri: str, auth: tuple[str, str] | None, timeout: float, *, fix: str) -> Check:
    from neo4j import GraphDatabase

    try:
        with GraphDatabase.driver(uri, auth=auth, connection_timeout=timeout) as driver:
            info = driver.get_server_info()
    except Exception as exc:  # noqa: BLE001 - any failure means the optional service is unusable
        detail = f"{uri} unreachable ({type(exc).__name__}); needed only for graph-store ingestion and its notebooks"
        return Check(name, "warn", detail, fix)
    return Check(name, "ok", f"{uri} ({info.agent})")


def check_ladybug() -> Check:
    import tempfile
    from pathlib import Path

    try:
        import ladybug

        with tempfile.TemporaryDirectory() as directory:
            ladybug.Connection(ladybug.Database(str(Path(directory) / "doctor"))).execute("RETURN 1")
    except Exception as exc:  # noqa: BLE001
        return Check(
            "ladybug", "fail", f"cannot open an embedded database ({type(exc).__name__}: {exc})",
            "`pip install -e .`",
        )
    return Check("ladybug", "ok", f"embedded database opens (ladybug {getattr(ladybug, '__version__', '?')})")


def run_doctor(services: ServiceSettings | None = None, *, timeout: float = 3.0) -> list[Check]:
    resolved = services or ServiceSettings.from_environment()
    checks: list[Callable[[], Check]] = [
        check_python,
        check_packages,
        check_models,
        lambda: check_ollama(resolved, timeout),
        lambda: check_neo4j(resolved, timeout),
        lambda: check_memgraph(resolved, timeout),
        check_ladybug,
    ]
    return [check() for check in checks]


def format_report(results: list[Check]) -> str:
    counts = {status: sum(1 for item in results if item.status == status) for status in ("ok", "warn", "fail")}
    lines = [f"kg-doctor: {counts['ok']} ok, {counts['warn']} warning(s), {counts['fail']} failed"]
    for item in results:
        lines.append(f"  {item.status:<5} {item.name:<9} {item.detail}")
        if item.fix and item.status != "ok":
            lines.append(f"  {'':<5} {'':<9} fix: {item.fix}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="kg-doctor", description=__doc__.splitlines()[0])
    parser.add_argument("--json", action="store_true", help="print the checks as JSON")
    parser.add_argument("--timeout", type=float, default=3.0, help="seconds to wait for each service")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    results = run_doctor(timeout=args.timeout)
    if args.json:
        print(json.dumps([asdict(item) for item in results], indent=2))
    else:
        print(format_report(results))
    return 1 if any(item.status == "fail" for item in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["Check", "format_report", "main", "run_doctor"]
