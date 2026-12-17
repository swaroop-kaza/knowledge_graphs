"""One logging setup for the library, the CLIs, notebooks, examples and benchmarks.

Library modules log through ``logging.getLogger(__name__)``, which puts every record
under the ``knowledge_graphs`` logger, and never add handlers. An application calls
:func:`configure_logging` once (the CLIs do it for you):

``KG_LOG_LEVEL``
    ``INFO`` (default): every pipeline step as it starts and finishes, with counts and
    duration. ``DEBUG``: also each model call, provider result and training epoch.
``KG_LOG_FORMAT``
    ``text`` (default): one readable line per event. ``json``: one JSON object per line.

A failing step is logged once, at the step that raised, with a ``fix:`` line naming the
command that resolves it (see :func:`fix_hint`); enclosing steps only note that they
stopped.
"""

from __future__ import annotations

import json
import logging
import os
import sys
import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager, suppress
from datetime import UTC, datetime
from typing import Any, Literal, TextIO

ROOT_LOGGER = "knowledge_graphs"
LogFormat = Literal["text", "json"]

logging.getLogger(ROOT_LOGGER).addHandler(logging.NullHandler())

_RESERVED = set(logging.LogRecord("x", logging.INFO, __file__, 1, "", (), None).__dict__) | {"message", "asctime"}
_HANDLER_TAG = "_knowledge_graphs_handler"
_SHOWN_IN_MESSAGE = {"step", "seconds", "error_type"}


class _Redactor:
    """Applies a PII policy (anything with ``redact_mapping``) to a record's fields."""

    def __init__(self, pii_policy: Any | None) -> None:
        enabled = pii_policy is not None and getattr(pii_policy, "enabled", True)
        self.policy = pii_policy if enabled else None

    def __call__(self, payload: dict[str, Any]) -> dict[str, Any]:
        if self.policy is None:
            return payload
        kept = {key: value for key, value in payload.items() if _is_identifier(key, value)}
        redacted = dict(self.policy.redact_mapping({k: v for k, v in payload.items() if k not in kept}))
        return {key: kept[key] if key in kept else redacted[key] for key in payload}


_IDENTIFIER_KEYS = {"event", "step", "level", "logger", "timestamp", "model", "device", "backend", "suite"}


def _is_identifier(key: str, value: Any) -> bool:
    """Run ids, hashes, counts and model names are not personal data; leave them readable."""

    return key in _IDENTIFIER_KEYS or key.endswith("_id") or not isinstance(value, str)


def _fields(record: logging.LogRecord) -> dict[str, Any]:
    return {key: value for key, value in record.__dict__.items() if key not in _RESERVED and key != "event"}


class TextLogFormatter(logging.Formatter):
    """``12:03:01 INFO  extraction.gliner  message  key=value ...``"""

    def __init__(self, *, pii_policy: Any | None = None) -> None:
        super().__init__()
        self._redact = _Redactor(pii_policy)

    def format(self, record: logging.LogRecord) -> str:
        name = record.name.removeprefix(f"{ROOT_LOGGER}.").removeprefix("capabilities.")
        fields = {k: v for k, v in self._redact(_fields(record)).items() if k not in _SHOWN_IN_MESSAGE}
        tail = "  " + " ".join(f"{key}={_short(value)}" for key, value in fields.items()) if fields else ""
        line = (
            f"{datetime.fromtimestamp(record.created).strftime('%H:%M:%S')} "
            f"{record.levelname:<7} {name:<34} {record.getMessage()}{tail}"
        )
        if record.exc_info and logging.getLogger(ROOT_LOGGER).isEnabledFor(logging.DEBUG):
            line += "\n" + self.formatException(record.exc_info)
        return line


class JsonLogFormatter(logging.Formatter):
    """One JSON object per record; extra fields become keys."""

    def __init__(self, *, pii_policy: Any | None = None) -> None:
        super().__init__()
        self._redact = _Redactor(pii_policy)

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        event = getattr(record, "event", None)
        if event:
            payload["event"] = event
        payload.update(_fields(record))
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(self._redact(payload), sort_keys=True, default=str)


def configure_logging(
    level: str | int | None = None,
    *,
    fmt: LogFormat | None = None,
    stream: TextIO | None = None,
    pii_policy: Any | None = None,
) -> logging.Logger:
    """Send ``knowledge_graphs`` records to ``stream`` (stderr); idempotent.

    ``level`` and ``fmt`` default to ``KG_LOG_LEVEL`` / ``KG_LOG_FORMAT``, then INFO / text.
    Third-party loggers stay at WARNING so model libraries do not drown the steps.
    """
    resolved_level = level if level is not None else os.environ.get("KG_LOG_LEVEL") or "INFO"
    numeric = resolved_level if isinstance(resolved_level, int) else logging.getLevelName(str(resolved_level).upper())
    if not isinstance(numeric, int):
        raise ValueError(f"unknown log level {resolved_level!r}; use DEBUG, INFO, WARNING or ERROR")
    resolved_fmt = fmt or os.environ.get("KG_LOG_FORMAT") or "text"
    if resolved_fmt not in ("text", "json"):
        raise ValueError(f"unknown log format {resolved_fmt!r}; use text or json")

    logger = logging.getLogger(ROOT_LOGGER)
    for handler in [h for h in logger.handlers if getattr(h, _HANDLER_TAG, False)]:
        logger.removeHandler(handler)
    handler = logging.StreamHandler(stream or sys.stderr)
    setattr(handler, _HANDLER_TAG, True)
    formatter_class = JsonLogFormatter if resolved_fmt == "json" else TextLogFormatter
    handler.setFormatter(formatter_class(pii_policy=pii_policy))
    logger.addHandler(handler)
    logger.setLevel(numeric)
    logger.propagate = False
    # Python warnings (library deprecations, version notices) use the same handler and format.
    logging.captureWarnings(True)
    warnings_logger = logging.getLogger("py.warnings")
    for existing in [h for h in warnings_logger.handlers if getattr(h, _HANDLER_TAG, False)]:
        warnings_logger.removeHandler(existing)
    warnings_logger.addHandler(handler)
    warnings_logger.propagate = False
    if numeric > logging.DEBUG:
        _quiet_model_libraries()
    return logger


def _quiet_model_libraries() -> None:
    """Hide download/weight-loading progress bars; the load steps already report timing."""

    os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
    try:
        from huggingface_hub.utils import disable_progress_bars

        disable_progress_bars()
    except ImportError:  # pragma: no cover - huggingface_hub is a dependency
        pass
    transformers_logging = sys.modules.get("transformers.utils.logging")
    if transformers_logging is not None:
        transformers_logging.disable_progress_bar()
        transformers_logging.set_verbosity_error()


def add_logging_arguments(parser: Any) -> None:
    """``--log-level`` / ``--log-format`` for an argparse CLI (defaults: the environment)."""

    group = parser.add_argument_group("logging")
    group.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        type=str.upper,
        help="INFO shows every step with counts and timing; DEBUG adds each model call (env: KG_LOG_LEVEL)",
    )
    group.add_argument("--log-format", choices=["text", "json"], help="log line format (env: KG_LOG_FORMAT)")


def configure_logging_from_args(args: Any, **kwargs: Any) -> logging.Logger:
    """Apply :func:`add_logging_arguments` flags; unset flags fall back to the environment."""

    return configure_logging(getattr(args, "log_level", None), fmt=getattr(args, "log_format", None), **kwargs)


class StructuredLogger:
    """Event-style logging: ``log.info("stage_completed", component=..., seconds=...)``."""

    def __init__(self, logger: logging.Logger | str, context: Mapping[str, Any] | None = None) -> None:
        self.logger = logging.getLogger(logger) if isinstance(logger, str) else logger
        self.context = dict(context or {})

    def bind(self, **context: Any) -> StructuredLogger:
        return StructuredLogger(self.logger, {**self.context, **context})

    def debug(self, event: str, **fields: Any) -> None:
        self._log(logging.DEBUG, event, fields)

    def info(self, event: str, **fields: Any) -> None:
        self._log(logging.INFO, event, fields)

    def warning(self, event: str, **fields: Any) -> None:
        self._log(logging.WARNING, event, fields)

    def error(self, event: str, **fields: Any) -> None:
        self._log(logging.ERROR, event, fields)

    def exception(self, event: str, **fields: Any) -> None:
        self.logger.exception(event.replace("_", " "), extra={"event": event, **self.context, **fields})

    def _log(self, level: int, event: str, fields: dict[str, Any]) -> None:
        if self.logger.isEnabledFor(level):
            self.logger.log(level, event.replace("_", " "), extra={"event": event, **self.context, **fields})


@contextmanager
def step(logger: logging.Logger, name: str, **fields: Any) -> Iterator[dict[str, Any]]:
    """Log ``name`` starting, then finishing with the counts the body records and the duration.

    ::

        with step(log, "extract mentions", provider="gliner") as result:
            mentions = detect(text)
            result["mentions"] = len(mentions)

    On an exception it logs the error with a fix hint (once, at the innermost step) and re-raises.
    """
    result: dict[str, Any] = {}
    logger.info("%s ...", name, extra={"event": "step_started", "step": name, **fields})
    started = time.perf_counter()
    try:
        yield result
    except BaseException as exc:
        seconds = round(time.perf_counter() - started, 3)
        log_failure(logger, name, exc, seconds=seconds, **fields)
        raise
    seconds = round(time.perf_counter() - started, 3)
    logger.info(
        "%s done in %s",
        name,
        _duration(seconds),
        extra={"event": "step_completed", "step": name, "seconds": seconds, **fields, **result},
    )


def log_failure(logger: logging.Logger, name: str, exc: BaseException, **fields: Any) -> None:
    """Log a failed step once; enclosing steps that see the same exception log one short line."""

    if _already_logged(exc):
        logger.error("%s stopped (cause logged above)", name, extra={"event": "step_stopped", "step": name, **fields})
        with suppress(AttributeError):
            exc._kg_logged = True  # type: ignore[attr-defined]
        return
    hint = fix_hint(exc)
    message = f"{name} failed: {type(exc).__name__}: {_first_line(exc)}"
    if hint:
        message += f"\n    fix: {hint}"
    logger.error(
        message,
        exc_info=exc if logger.isEnabledFor(logging.DEBUG) else None,
        extra={"event": "step_failed", "step": name, "error_type": type(exc).__name__, **fields},
    )
    with suppress(AttributeError):  # exceptions with __slots__ cannot carry the mark
        exc._kg_logged = True  # type: ignore[attr-defined]


def _already_logged(exc: BaseException) -> bool:
    """True when this exception, its cause chain, or every failure it wraps was logged."""

    seen: set[int] = set()
    current: BaseException | None = exc
    while current is not None and id(current) not in seen:
        if getattr(current, "_kg_logged", False):
            return True
        seen.add(id(current))
        current = current.__cause__
    wrapped = getattr(exc, "failures", None)  # MandatoryProviderError and similar aggregates
    if isinstance(wrapped, dict) and wrapped:
        return all(getattr(error, "_kg_logged", False) for error in wrapped.values())
    return False


def fix_hint(exc: BaseException) -> str | None:
    """The command or setting that resolves a known failure, else ``None``."""

    text = str(exc)
    if "Fix:" in text:
        return text.split("Fix:", 1)[1].strip()
    kinds = {cls.__name__ for cls in type(exc).__mro__}
    module = type(exc).__module__
    if "ProviderUnavailable" in kinds:
        return "start the model server (Ollama: `ollama serve`) and pull the model (`ollama pull <model>`)"
    if "AuthError" in kinds and module.startswith("neo4j"):
        return "NEO4J_USER / NEO4J_PASSWORD must match compose.yaml (default neo4j / knowledge-graphs)"
    if "ServiceUnavailable" in kinds and module.startswith("neo4j"):
        return "start Neo4j with `docker compose up -d neo4j` (bolt://localhost:7687), or set NEO4J_URI"
    if kinds & {"ModuleNotFoundError", "ImportError"}:
        missing = getattr(exc, "name", None) or "the package"
        return f"install {missing}: `pip install -e .` from the repository root"
    if kinds & {"ConnectionRefusedError", "URLError", "ConnectError", "ConnectionError"}:
        return "a service is not reachable: check that it is running and that its URL is right"
    if "TimeoutError" in kinds or "ReadTimeout" in kinds:
        return "the service is slow or stuck: check its load, or raise the timeout in the config"
    return None


def _first_line(exc: BaseException) -> str:
    text = str(exc).split("Fix:", 1)[0].strip()
    return text.splitlines()[0] if text else ""


def _duration(seconds: float) -> str:
    return f"{seconds * 1000:.0f}ms" if seconds < 1 else f"{seconds:.1f}s"


def _short(value: Any) -> str:
    text = value if isinstance(value, str) else json.dumps(value, default=str)
    return text if len(text) <= 80 else text[:77] + "..."


__all__ = [
    "JsonLogFormatter",
    "add_logging_arguments",
    "configure_logging_from_args",
    "ROOT_LOGGER",
    "StructuredLogger",
    "TextLogFormatter",
    "configure_logging",
    "fix_hint",
    "log_failure",
    "step",
]
