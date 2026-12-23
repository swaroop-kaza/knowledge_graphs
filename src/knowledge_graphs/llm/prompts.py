"""Prompt YAML: one task, written for one model family, asking for exactly one value.

``prompts/<task>/default.yaml`` holds the task; ``prompts/<task>/<family>.yaml``
holds the same task written the way that family is best prompted (few-shot
turns for small Qwen3 models, XML tags for Claude, ...). A family file may say
``extends: default`` and give only what differs.

Every prompt declares an ``output`` block describing the single value it asks
for. Structured output (JSON objects, lists of records) is deliberately not
supported: a caller that needs several values makes several calls.

Output kinds:

``label``    one of ``choices`` (an input holding the allowed list, or a literal list)
``span``     text copied exactly from the input named by ``within``
``text``     one short phrase (``max_words``, optional ``pattern``)
``boolean``  yes or no
``number``   one number (optional ``min``/``max``)
``query``    one query or other code, as many lines as it needs, with or without a code fence

Any kind may also be answered with the ``none`` token (default ``NONE``), which
becomes ``Answer.value is None``.

A label prompt with ``unlisted: none`` reads the name of something that is not among
the choices, still given after the last attempt, as "none of them fits": a model that says
"Person" when it may only choose between places and organisations has understood the
question. Leave it out where such a reply may be a choice in other words, as with a sentence.
"""

from __future__ import annotations

import re
import string
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from importlib.resources.abc import Traversable
from pathlib import Path
from typing import Any

from .config import check_params, deep_merge, find_file, iter_dirs, iter_files, load_yaml
from .types import ConfigError, Message, OutputError, UnlistedLabel

OUTPUT_KINDS = ("label", "span", "text", "boolean", "number", "query")
_TRUE = {"yes", "true", "y"}
_FALSE = {"no", "false", "n"}
_PREFIX_RE = re.compile(r"^(?:final answer|answer|label|type|output|result)\s*[:\-]\s*", re.IGNORECASE)
_BULLET_RE = re.compile(r"^(?:[-*•]\s+|\d+[.)]\s+)")
_QUOTES = "\"'`“”‘’"
_LONGEST_LABEL = 4
"""A reply of more words than this is a remark, not the name of a kind of thing."""


@dataclass(frozen=True)
class OutputSpec:
    """The one value a prompt asks for, and how to read it from the reply."""

    kind: str
    none: str = "NONE"
    choices: str | tuple[str, ...] | None = None
    within: str | None = None
    max_words: int | None = None
    pattern: str | None = None
    minimum: float | None = None
    maximum: float | None = None
    unlisted: str = "error"

    @classmethod
    def from_mapping(cls, payload: Mapping[str, Any], *, where: str) -> OutputSpec:
        kind = str(payload.get("kind") or "")
        if kind not in OUTPUT_KINDS:
            raise ConfigError(f"{where}: output.kind must be one of {OUTPUT_KINDS}, got {kind!r}")
        choices = payload.get("choices")
        if kind == "label" and not choices:
            raise ConfigError(f"{where}: a label output needs 'choices'")
        if kind == "span" and not payload.get("within"):
            raise ConfigError(f"{where}: a span output needs 'within' (the input it is copied from)")
        unlisted = str(payload.get("unlisted", "error"))
        if unlisted not in ("error", "none") or (unlisted == "none" and kind != "label"):
            raise ConfigError(f"{where}: output.unlisted is 'error' or 'none', and 'none' needs a label output")
        return cls(
            unlisted=unlisted,
            kind=kind,
            none=str(payload.get("none", "NONE")),
            choices=tuple(str(c) for c in choices) if isinstance(choices, list) else choices,
            within=payload.get("within"),
            max_words=payload.get("max_words"),
            pattern=payload.get("pattern"),
            minimum=payload.get("min"),
            maximum=payload.get("max"),
        )

    def allowed(self, variables: Mapping[str, Any]) -> tuple[str, ...]:
        if isinstance(self.choices, tuple):
            return self.choices
        value = variables.get(str(self.choices))
        if not isinstance(value, Sequence) or isinstance(value, str) or not value:
            raise OutputError(f"input {self.choices!r} must be a non-empty list of choices")
        return tuple(str(item) for item in value)


@dataclass(frozen=True)
class PromptSpec:
    """One task as written for one model family."""

    task: str
    family: str
    version: str
    description: str
    inputs: tuple[str, ...]
    output: OutputSpec
    messages: tuple[dict[str, str], ...]
    sampling: dict[str, Any] = field(default_factory=dict)
    providers: dict[str, dict[str, Any]] = field(default_factory=dict)
    attempts: int = 2
    retry_message: str = ""

    @property
    def ref(self) -> str:
        return f"{self.task}@{self.version}/{self.family}"

    @classmethod
    def from_mapping(cls, payload: Mapping[str, Any], *, task: str, family: str, where: str) -> PromptSpec:
        messages = payload.get("messages")
        if not isinstance(messages, list) or not messages:
            raise ConfigError(f"{where}: 'messages' must be a non-empty list")
        for message in messages:
            if not isinstance(message, Mapping) or message.get("role") not in {"system", "user", "assistant"}:
                raise ConfigError(f"{where}: each message needs role system|user|assistant and content")
            if not isinstance(message.get("content"), str):
                raise ConfigError(f"{where}: message content must be text")
        if messages[-1]["role"] != "user":
            raise ConfigError(f"{where}: the last message must be the user's question")
        providers: dict[str, dict[str, Any]] = {}
        for provider, extra in dict(payload.get("providers") or {}).items():
            extra = dict(extra or {})
            bad = sorted(set(extra) - {"sampling"})
            if bad:
                raise ConfigError(f"{where}: providers.{provider} may only set 'sampling', not {bad}")
            providers[str(provider)] = {"sampling": check_params(f"{where} providers.{provider}", extra.get("sampling"))}
        attempts = int(payload.get("attempts", 2))
        if attempts < 1:
            raise ConfigError(f"{where}: attempts must be at least 1")
        return cls(
            task=task,
            family=family,
            version=str(payload.get("version", "1")),
            description=str(payload.get("description") or ""),
            inputs=tuple(str(item) for item in payload.get("inputs") or ()),
            output=OutputSpec.from_mapping(dict(payload.get("output") or {}), where=where),
            messages=tuple({"role": str(m["role"]), "content": str(m["content"])} for m in messages),
            sampling=check_params(f"{where} sampling", payload.get("sampling")),
            providers=providers,
            attempts=attempts,
            retry_message=str(payload.get("retry_message") or ""),
        )

    # ------------------------------------------------------------------ rendering
    def render(self, variables: Mapping[str, Any]) -> tuple[Message, ...]:
        missing = [name for name in self.inputs if name not in variables]
        if missing:
            raise OutputError(f"prompt {self.ref} needs input(s) {missing}")
        context = self._context(variables)
        return tuple(
            Message(role=message["role"], content=_FORMATTER.format(message["content"], **context).strip())  # type: ignore[arg-type]
            for message in self.messages
        )

    def retry(self, variables: Mapping[str, Any]) -> str:
        template = self.retry_message or _DEFAULT_RETRY[self.output.kind]
        return _FORMATTER.format(template, **self._context(variables)).strip()

    def _context(self, variables: Mapping[str, Any]) -> dict[str, Any]:
        context = dict(variables)
        context.setdefault("none", self.output.none)
        if self.output.kind == "label":
            context.setdefault("choices", list(self.output.allowed(variables)))
        return context

    # ------------------------------------------------------------------ parsing
    def parse(self, raw: str, variables: Mapping[str, Any], *, strip: Sequence[str] = (), answer_line: str = "first") -> Any:
        """The one value in ``raw``, or ``None`` for the none token; ``OutputError`` otherwise."""
        text = raw
        for pattern in strip:
            text = re.sub(pattern, "", text, flags=re.DOTALL | re.IGNORECASE)
        lines = [line.strip() for line in text.strip().splitlines() if line.strip() and not line.strip().startswith("```")]
        if not lines:
            raise OutputError("the model returned an empty answer")
        answer = _clean(lines[-1] if answer_line == "last" else lines[0])
        out = self.output
        if _norm(answer) == _norm(out.none) or (out.none and _norm(answer).startswith(_norm(out.none) + " ")):
            return None
        if out.kind == "query":
            fenced = re.search(r"```[\w-]*\s*\n(.*?)(?:```|\Z)", text, flags=re.DOTALL)
            return (fenced[1] if fenced else text).strip().strip("`").rstrip("; \n")
        if out.kind == "label":
            allowed = out.allowed(variables)
            by_norm = {_norm(choice): choice for choice in allowed}
            if _norm(answer) in by_norm:
                return by_norm[_norm(answer)]
            problem = f"{answer!r} is not one of {list(allowed)} or {out.none}"
            if _names_something_else(_norm(answer), by_norm, variables):
                raise UnlistedLabel(answer, problem)
            raise OutputError(problem)
        if out.kind == "span":
            source = str(variables.get(str(out.within), ""))
            if answer and answer in source:
                return answer
            index = source.lower().find(answer.lower()) if answer else -1
            if index >= 0:
                return source[index : index + len(answer)]
            raise OutputError(f"{answer!r} is not copied from {out.within!r}")
        if out.kind == "boolean":
            word = _norm(answer).split(" ")[0]
            if word in _TRUE:
                return True
            if word in _FALSE:
                return False
            raise OutputError(f"{answer!r} is not yes or no")
        if out.kind == "number":
            match = re.search(r"-?\d+(?:\.\d+)?", answer)
            if not match:
                raise OutputError(f"{answer!r} is not a number")
            number = float(match.group(0))
            if (out.minimum is not None and number < out.minimum) or (out.maximum is not None and number > out.maximum):
                raise OutputError(f"{number} is outside [{out.minimum}, {out.maximum}]")
            return number
        # text
        if out.max_words is not None and len(answer.split()) > out.max_words:
            raise OutputError(f"{answer!r} is longer than {out.max_words} words")
        if out.pattern is not None and not re.fullmatch(out.pattern, answer):
            raise OutputError(f"{answer!r} does not match {out.pattern!r}")
        return answer


_DEFAULT_RETRY = {
    "label": "Reply with exactly one of: {choices:comma}, or {none}. Nothing else.",
    "span": "Reply with one phrase copied exactly from the text, or {none}. Nothing else.",
    "text": "Reply with one short answer on a single line, or {none}. Nothing else.",
    "boolean": "Reply with yes or no. Nothing else.",
    "number": "Reply with one number. Nothing else.",
    "query": "Reply with the query alone, or {none}.",
}


class _PromptFormatter(string.Formatter):
    """``str.format`` with list rendering: ``{x}`` one item per line, ``{x:comma}`` comma-separated."""

    def format_field(self, value: Any, format_spec: str) -> str:
        if isinstance(value, Sequence) and not isinstance(value, str):
            items = [str(item) for item in value]
            if not items:
                return "(nothing yet)"
            if format_spec == "comma":
                return ", ".join(items)
            return "\n".join(f"- {item}" for item in items)
        if format_spec in {"comma", "lines"}:
            return str(value)
        return super().format_field(value, format_spec)


_FORMATTER = _PromptFormatter()


def _clean(line: str) -> str:
    line = _BULLET_RE.sub("", line.strip())
    line = _PREFIX_RE.sub("", line).strip()
    line = line.strip(_QUOTES).strip()
    return line.rstrip(".").strip().strip(_QUOTES).strip()


def _names_something_else(said: str, choices: Iterable[str], variables: Mapping[str, Any]) -> bool:
    """Whether a reply is a short name, neither one of the choices with words around it nor a copy of what was asked about."""

    return (0 < len(said.split()) <= _LONGEST_LABEL
            and not any(re.search(rf"\b{re.escape(choice)}\b", said) for choice in choices)
            and said not in {_norm(value) for value in variables.values() if isinstance(value, str)})


def _norm(value: str) -> str:
    return re.sub(r"[\s_\-]+", " ", value.strip().casefold()).strip()


# ---------------------------------------------------------------------- loading
def load_prompt(task: str, families: Sequence[str], roots: Sequence[Traversable | Path]) -> PromptSpec:
    """The first of ``families`` that has a file for ``task`` (``default`` is always tried last)."""
    for family in [*families, "default"]:
        path = find_file(roots, "prompts", task, f"{family}.yaml")
        if path is not None:
            payload = _with_extends(load_yaml(path), task, path, roots, seen=(str(path),))
            return PromptSpec.from_mapping(payload, task=task, family=family, where=str(path))
    raise ConfigError(f"no prompt for task {task!r}; add prompts/{task}/default.yaml (known: {', '.join(task_names(roots))})")


def _with_extends(
    payload: dict[str, Any], task: str, path: Traversable | Path, roots: Sequence[Traversable | Path], *, seen: tuple[str, ...]
) -> dict[str, Any]:
    parent = payload.pop("extends", None)
    if parent is None:
        return payload
    candidates = [
        entry for entry in (root.joinpath("prompts", task, f"{parent}.yaml") for root in roots)
        if entry.is_file() and str(entry) not in seen
    ]
    if not candidates:
        raise ConfigError(f"{path}: extends {parent!r}, but prompts/{task}/{parent}.yaml was not found")
    base_path = candidates[0]
    base = _with_extends(load_yaml(base_path), task, base_path, roots, seen=(*seen, str(base_path)))
    return deep_merge(base, payload)


def task_names(roots: Sequence[Traversable | Path]) -> list[str]:
    return list(iter_dirs(roots, "prompts"))


def prompt_families(task: str, roots: Sequence[Traversable | Path]) -> list[str]:
    return [entry.name.removesuffix(".yaml") for entry in iter_files(roots, "prompts", task)]


__all__ = ["OUTPUT_KINDS", "OutputSpec", "PromptSpec", "load_prompt", "prompt_families", "task_names"]
