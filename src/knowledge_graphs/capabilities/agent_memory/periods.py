"""Read from a sentence when what it says was true."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta

_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
_MONTH = (r"(?:January|February|March|April|May|June|July|August|September|October|November|December"
          r"|(?:Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sept?|Oct|Nov|Dec)\.?)")
_DAY = r"\d{1,2}(?:st|nd|rd|th)?"
_COUNTS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
_AGO = rf"(?:\d{{1,3}}|{'|'.join(_COUNTS)}) (?:day|week|month|year)s? ago"
_DATE = (rf"(?:\d{{4}}-\d{{2}}(?:-\d{{2}})?|{_DAY} (?:of )?{_MONTH},? \d{{4}}|{_MONTH} {_DAY},? \d{{4}}|{_MONTH},? \d{{4}}|(?:19|20)\d{{2}}"
         rf"|{_MONTH}(?! \d)|[Yy]esterday|[Tt]oday|[Tt]omorrow|(?:[Ll]ast|[Nn]ext|[Tt]his) (?:week|month|year)|(?:{_AGO}))")

_BOTH = re.compile(rf"\b(?:from|From) ({_DATE}) (?:to|until|till|through) ({_DATE})\b|\b(?:between|Between) ({_DATE}) and ({_DATE})\b")
_SINCE = re.compile(rf"\b(?:since|Since|from|From|as of|As of|starting|Starting)(?: in| on)? ({_DATE})(?!\w)")
_UNTIL = re.compile(rf"\b(?:until|Until|till|Till|through|Through)(?: in| on)? ({_DATE})(?!\w)")
_ON = re.compile(rf"\b(?:(?:in|In|on|On|by|By|during|During) )({_DATE})(?!\w)|\b({_DATE})(?!\w)")
_BARE_MONTH = re.compile(_MONTH)

PAST = re.compile(r"\b(was|were|had|did|used|until|left|quit|sold|gave|went|no longer|not|never|any ?more|former|formerly|previously|ex|\w{2,}ed)\b|n['’]t\b",
                  re.IGNORECASE)
"""Words that may tell of an end; most of them may also tell of a beginning ("moved", "joined")."""

ENDING = re.compile(r"\b(no longer|any ?more|used to|left|quit|sold|stopped|resigned|retired|divorced|former|formerly|previously)\b", re.IGNORECASE)
"""Words that tell of an end."""

FORMER = re.compile(rf"{ENDING.pattern}|\b(was|were|worked|lived|liked|loved|hated|owned|belonged|knew)\b", re.IGNORECASE)
"""Words that tell that something is over: an end, or a state in the past."""

PLAINLY_OVER = re.compile(r"^(?!.*\b(?:and|but|now|while)\b)[^,;:]*\b(?:no longer|used to)\b[^,;:]*$", re.IGNORECASE)
"""A sentence that says one thing, and that it is over. There is nothing to ask a model."""


@dataclass(frozen=True, slots=True)
class Period:
    """The times a sentence states. ``on`` is a time that is neither a start nor an end: when it was said to happen."""

    start: datetime | None = None
    end: datetime | None = None
    on: tuple[datetime, datetime] | None = None


def stated_period(sentence: str, said: datetime) -> Period:
    """The period a sentence states, with "last year" and "in March" counted from when it was ``said``."""

    if both := _BOTH.search(sentence):
        first, last = (span for span in both.groups() if span)
        start, end = _span(first, said)[0], _span(last, said)[0]
        return Period(start, end) if start < end else Period(start)
    since, until = _SINCE.search(sentence), _UNTIL.search(sentence)
    if since or until:
        return Period(_span(since[1], said)[0] if since else None, _span(until[1], said)[0] if until else None)
    for found in _ON.finditer(sentence):
        if found[1] or not _BARE_MONTH.fullmatch(found[2]):  # "May" alone may be a name
            return Period(on=_span(found[1] or found[2], said))
    return Period()


def is_date(text: str) -> bool:
    """Whether ``text`` is a date and nothing else, which a model may take for the name of something."""

    return re.fullmatch(_DATE, text.strip()) is not None and not re.fullmatch("May|April|June|August", text.strip())


def _span(text: str, said: datetime) -> tuple[datetime, datetime]:
    """The first moment of the day, week, month or year ``text`` names, and the first after it."""

    today = said.replace(hour=0, minute=0, second=0, microsecond=0)
    words = text.lower().split()
    if words[0] in {"yesterday", "today", "tomorrow"}:
        day = today + timedelta(days={"yesterday": -1, "today": 0, "tomorrow": 1}[words[0]])
        return day, day + timedelta(days=1)
    if words[0] in {"last", "next", "this"}:
        return _unit(today, words[1], {"last": -1, "this": 0, "next": 1}[words[0]])
    if words[-1] == "ago":
        count = int(words[0]) if words[0].isdigit() else _COUNTS[words[0]]
        unit = words[1].rstrip("s")
        if unit in {"day", "week"}:
            day = today - timedelta(days=count * (7 if unit == "week" else 1))
            return day, day + timedelta(days=1)
        return _unit(today, unit, -count)
    if iso := re.fullmatch(r"(\d{4})-(\d{2})(?:-(\d{2}))?", text):
        year, month, day_number = int(iso[1]), int(iso[2]), int(iso[3] or 0)
    else:
        named = _BARE_MONTH.search(text)
        year_found = re.search(r"\d{4}", text)
        day_found = re.search(r"\b\d{1,2}(?!\d)", text)
        month = _MONTHS.index(named[0][:3]) + 1 if named else 0
        year = int(year_found[0]) if year_found else said.year - (month > said.month)
        day_number = int(day_found[0]) if day_found and named else 0
    if day_number:
        day = today.replace(year=year, month=month, day=day_number)
        return day, day + timedelta(days=1)
    if month:
        return _unit(today.replace(year=year, month=month, day=1), "month", 0)
    return _unit(today.replace(year=year, month=1, day=1), "year", 0)


def _unit(day: datetime, unit: str, steps: int) -> tuple[datetime, datetime]:
    """The week, month or year that is ``steps`` from the one ``day`` is in."""

    if unit == "week":
        monday = day - timedelta(days=day.weekday()) + timedelta(weeks=steps)
        return monday, monday + timedelta(weeks=1)
    months = 12 if unit == "year" else 1
    first = day.year * 12 + (0 if unit == "year" else day.month - 1) + steps * months
    start, end = ((day.replace(year=month // 12, month=month % 12 + 1, day=1)) for month in (first, first + months))
    return start, end


__all__ = ["ENDING", "FORMER", "PAST", "PLAINLY_OVER", "Period", "is_date", "stated_period"]
