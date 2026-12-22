"""The semantic-layer port: business terms with one meaning each, and answers that show how they were reached."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field, model_validator

from knowledge_graphs.capabilities.semantic_layer_governance.policies import Decision
from knowledge_graphs.domain.policy import Policy, Principal, Rule

Comparison = Literal["=", "!=", "<", "<=", ">", ">="]
_KEYWORDS = frozenset({"by", "where", "and", "top", "bottom"})
_TOKEN = re.compile(r"""\s*(?:(?P<quoted>'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")|(?P<sign><=|>=|!=|=|<|>|,)|(?P<word>[^\s,<>=!'"]+))""")


class TermError(ValueError):
    """A definition does not fit the graph, or a request does not fit the definitions; the message says how to mend it."""


class BusinessTerm(BaseModel):
    """One word of the business, and what it is in the graph.

    A ``measure`` is a total over the entities of type ``of``: how many there are, or a
    ``total`` of ``value``, a property or a calculation such as ``UnitPrice * Quantity``.
    A ``dimension`` is what a measure is split or filtered by: a property ``value`` (or its
    year, month or day) of an entity of type ``of``, or without a ``value`` the entity itself.
    ``via`` names relationships the way there has to follow, for when there are several ways.
    ``where`` narrows a measure for good, in the words of a request: ``country = 'USA'``.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(min_length=1)
    kind: Literal["measure", "dimension"]
    meaning: str = Field(min_length=1)
    of: str = Field(min_length=1)
    value: str = ""
    total: Literal["count", "sum", "average", "lowest", "highest"] | None = None
    part: Literal["year", "month", "day"] | None = None
    via: tuple[str, ...] = ()
    where: str = ""
    unit: str = ""
    synonyms: tuple[str, ...] = ()
    owner: str = ""

    @model_validator(mode="after")
    def _consistent(self) -> BusinessTerm:
        for name in (self.name, *self.synonyms):
            if _KEYWORDS & set(name.casefold().split()) or not re.fullmatch(r"[^\s,<>=!'\"]+( [^\s,<>=!'\"]+)*", name):
                raise ValueError(f"{name!r} cannot be a term: no {', '.join(sorted(_KEYWORDS))}, quotes, commas or comparisons")
        if self.kind == "measure" and (self.part or self.via or (self.total in (None, "count")) != (not self.value)):
            raise ValueError(f"{self.name}: a measure counts, or has a value and one of sum, average, lowest, highest; "
                             "part and via belong to dimensions")
        if self.kind == "dimension" and (self.total or self.where or self.unit or self.part and not self.value):
            raise ValueError(f"{self.name}: total, where and unit belong to measures, and part needs a value")
        return self


@dataclass(frozen=True, slots=True)
class Condition:
    """``term`` compared with ``value``."""

    term: str
    sign: Comparison
    value: str

    def __str__(self) -> str:
        value = self.value.replace("\\", "\\\\").replace("'", "\\'")
        return f"{self.term} {self.sign} '{value}'"


@dataclass(frozen=True, slots=True)
class Request:
    """What is asked of the layer, in its own terms. As text: ``revenue by genre where country = 'USA' top 5``."""

    measure: str
    by: tuple[str, ...] = ()
    where: tuple[Condition, ...] = ()
    limit: int | None = None
    order: Literal["top", "bottom"] | None = None

    @classmethod
    def parse(cls, text: str) -> Request:
        reader = _Reader(text)
        measure = reader.words("the name of a measure")
        by: list[str] = []
        where: tuple[Condition, ...] = ()
        limit, order = None, None
        while reader.tokens:  # people and models put these in any order; ``str`` gives the usual one
            if not by and reader.take("by"):
                by.append(reader.words("a dimension after 'by'"))
                while reader.take(","):
                    by.append(reader.words("a dimension after ','"))
            elif not where and reader.take("where"):
                where = tuple(reader.conditions())
            elif limit is None and (word := next(filter(reader.take, ("top", "bottom")), None)):
                number = reader.next()
                if not number.isdecimal() or int(number) < 1:
                    raise TermError(f"{word!r} needs a number of 1 or more, not {number!r}")
                limit, order = int(number), word
            else:
                reader.end()
        return cls(measure, tuple(by), where, limit, order)  # type: ignore[arg-type]

    def __str__(self) -> str:
        return "".join([self.measure, f" by {', '.join(self.by)}" if self.by else "",
                        f" where {' and '.join(map(str, self.where))}" if self.where else "",
                        f" {self.order} {self.limit}" if self.limit else ""])


def conditions(text: str) -> tuple[Condition, ...]:
    """``genre = 'Rock' and year >= 2022`` as conditions."""

    reader = _Reader(text)
    found = tuple(reader.conditions())
    reader.end()
    return found


class _Reader:
    def __init__(self, text: str) -> None:
        self.tokens: list[tuple[str, str]] = []
        place = 0
        text = text.strip()
        while place < len(text):
            if (found := _TOKEN.match(text, place)) is None:
                raise TermError(f"cannot read {text[place:place + 20]!r}; a request looks like: "
                                "revenue by genre where country = 'USA' top 5")
            kind = str(found.lastgroup)
            token = found[kind]
            self.tokens.append((kind, re.sub(r"\\(.)", r"\1", token[1:-1]) if kind == "quoted" else token))
            place = found.end()

    def take(self, wanted: str) -> bool:
        if self.tokens and self.tokens[0][0] != "quoted" and self.tokens[0][1].casefold() == wanted:
            self.tokens.pop(0)
            return True
        return False

    def next(self) -> str:
        return self.tokens.pop(0)[1] if self.tokens else ""

    def words(self, expected: str) -> str:
        """The words up to the next sign or keyword, or one quoted text."""

        if self.tokens and self.tokens[0][0] == "quoted":
            return self.next()
        found = []
        while self.tokens and self.tokens[0][0] == "word" and self.tokens[0][1].casefold() not in _KEYWORDS:
            found.append(self.next())
        if not found:
            raise TermError(f"expected {expected}" + (f", not {self.tokens[0][1]!r}" if self.tokens else ""))
        return " ".join(found)

    def conditions(self) -> Iterable[Condition]:
        while True:
            term = self.words("a dimension to filter by")
            if not self.tokens or self.tokens[0][0] != "sign" or self.tokens[0][1] == ",":
                raise TermError(f"{term!r} needs a comparison, such as {term} = 'value'")
            sign = self.next()
            yield Condition(term, sign, self.words(f"a value after {term} {sign}"))  # type: ignore[arg-type]
            if not self.take("and"):
                return

    def end(self) -> None:
        if self.tokens:
            raise TermError(f"did not expect {self.tokens[0][1]!r}; a request is: measure by dimensions where conditions top number")


@dataclass(frozen=True, slots=True)
class ResolvedTerm:
    """A term as the graph has it.

    ``reads`` lists every type, property and relationship behind it, as a policy names them,
    and ``sources`` the data those were read from. ``query`` answers the term alone.
    """

    term: BusinessTerm
    query: str
    reads: tuple[str, ...]
    sources: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class TermAnswer:
    """Rows, one column per dimension and then the measure, with what they rest on.

    ``decision`` is the record of the policy check, when the layer has a guard.
    """

    request: Request
    columns: tuple[str, ...]
    rows: tuple[tuple[Any, ...], ...]
    unit: str
    query: str
    parameters: dict[str, Any] = field(default_factory=dict)
    sources: tuple[str, ...] = ()
    decision: Decision | None = None
    truncated: bool = False


@runtime_checkable
class SemanticLayer(Protocol):
    """Answers in business terms, each defined once."""

    name: str

    def register(self, terms: Iterable[BusinessTerm]) -> None:
        """Add definitions; :class:`TermError` when one does not fit the graph or a name is taken."""

    def resolve(self, term: str) -> ResolvedTerm:
        """What a term, or a synonym of it, is in the graph, and which sources it rests on."""

    def ask(self, request: Request | str, principal: Principal | None = None) -> TermAnswer:
        """The answer to a request, once the policies allow it."""

    def policies(self, term: str) -> tuple[tuple[Policy, Rule], ...]:
        """The rules that bear on a term or on anything it reads."""


__all__ = [
    "BusinessTerm",
    "Comparison",
    "Condition",
    "Request",
    "ResolvedTerm",
    "SemanticLayer",
    "TermAnswer",
    "TermError",
    "conditions",
]
