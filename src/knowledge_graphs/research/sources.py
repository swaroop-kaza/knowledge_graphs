"""Turn appendix index entries into typed, de-duplicated research sources.

Every source gets a stable id derived from its normalised URL, so the same
paper listed under a year *and* a topical section is one source with two
``listed_in`` locations, and re-ingesting an updated appendix never renames
existing sources.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .docx_index import IndexEntry

# (appendix code, top-level section pattern) -> (kind, channel). Order matters:
# the first match wins. Unmatched sections fall back to ("reference", slug) and
# are reported by the intake so the table can be extended deliberately.
CHANNELS: tuple[tuple[str, str, str, str], ...] = (
    ("A1", r"OpenAlex", "paper", "openalex"),
    ("A1", r".*", "paper", "semantic-scholar"),
    ("A2", r".*", "paper", "semantic-scholar"),
    ("B", r"GitHub pages", "repository", "github-web"),
    ("B", r".*", "repository", "github"),
    ("C", r"LinkedIn", "post", "linkedin"),
    ("C", r"^X ", "post", "x"),
    ("C", r"^Facebook", "post", "facebook"),
    ("C", r"^Reddit", "discussion", "reddit"),
    ("C", r"^Substack", "article", "substack"),
    ("C", r"videos", "video", "youtube"),
    ("C", r"Instagram|Mastodon|Bluesky", "post", "other-social"),
    ("D", r"^Medium|Towards Data Science|Medium-family", "article", "medium"),
    ("D", r"^Hacker News", "discussion", "hacker-news"),
    ("D", r"^DEV Community", "article", "dev-to"),
    ("D", r"Stack Overflow", "discussion", "stack-exchange"),
    ("D", r"community threads", "discussion", "community"),
    ("D", r"vendor blogs", "article", "vendor-blog"),
    ("D", r"Big-tech|research-lab", "article", "research-lab"),
    ("D", r"Tech news", "article", "tech-news"),
    ("D", r"White papers", "report", "white-paper"),
    ("D", r"Conferences, journals", "reference", "venue-and-course"),
    ("D", r"Academic sites", "reference", "academic-site"),
    ("D", r"Slides, Zenodo|standards", "reference", "standard-or-slide"),
    ("D", r"Open-web", "article", "open-web"),
    ("D", r"Hugging Face models", "model", "huggingface"),
    ("D", r"Hugging Face datasets", "dataset", "huggingface"),
    ("D", r"Hugging Face Spaces", "demo", "huggingface"),
    ("D", r"^Patents", "patent", "patent-office"),
)

_NUM = r"([\d,]+(?:\.\d+)?)"
_PATENT = re.compile(r"^(US|EP|WO|CN|JP|KR|GB|DE|CA|AU|IN)\d[\dA-Z]*$")
_DATE = re.compile(r"^(\d{4})-\d{2}-\d{2}$")
_YEAR = re.compile(r"^(19|20)\d{2}$")
_TRAILING_YEAR = re.compile(r"\s*\(((?:19|20)\d{2})\)\s*$")
_TRACKING = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "trk", "ref"}


@dataclass
class Source:
    id: str
    url: str
    kind: str
    channel: str
    title: str
    year: int | None = None
    date: str | None = None
    venue: str | None = None
    author: str | None = None
    description: str | None = None
    language: str | None = None
    citations: int | None = None
    stars: int | None = None
    points: int | None = None
    downloads: int | None = None
    likes: int | None = None
    patent_number: str | None = None
    listed_in: list[str] = field(default_factory=list)
    search_topics: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v not in (None, [], "")}

    @property
    def text(self) -> str:
        """The text the classifier reads: what the source says about itself."""
        return " ".join(p for p in (self.title, self.description or "") if p)


def normalise_url(url: str) -> str:
    parts = urlsplit(url.strip())
    query = urlencode([(k, v) for k, v in parse_qsl(parts.query) if k.lower() not in _TRACKING])
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower().removeprefix("www."), path, query, ""))


def source_id(url: str) -> str:
    return "s" + hashlib.sha1(normalise_url(url).encode(), usedforsecurity=False).hexdigest()[:11]


def channel_for(appendix: str, top_section: str) -> tuple[str, str]:
    for code, pattern, kind, channel in CHANNELS:
        if code == appendix and re.search(pattern, top_section):
            return kind, channel
    slug = re.sub(r"[^a-z0-9]+", "-", top_section.lower()).strip("-")[:40]
    return "reference", slug or "unknown"


def _int(text: str) -> int:
    return int(float(text.replace(",", "")))


def _is_year_section(name: str) -> bool:
    return bool(_YEAR.match(name))


def parse_entry(entry: IndexEntry) -> Source:
    top = entry.section[0] if entry.section else ""
    kind, channel = channel_for(entry.appendix, top)
    parts = [p.strip() for p in entry.text.split(" · ")]
    title = parts[0]
    src = Source(id=source_id(entry.url), url=entry.url, kind=kind, channel=channel, title=title)

    rest = parts[1:]
    if kind == "repository" and rest and re.match(_NUM + r" stars?$", rest[0]):
        src.stars = _int(rest[0].split()[0])
        tail = " · ".join(rest[1:])
        lang, sep, desc = tail.partition(" — ")
        if sep:
            src.language, src.description = (lang.strip() or None), desc.strip()
        elif tail.startswith("— "):
            src.description = tail[2:].strip()
        else:
            src.description = tail or None
        rest = []
    elif kind == "repository" and title.startswith("GitHub - "):
        name, _, desc = title.removeprefix("GitHub - ").partition(": ")
        src.title, src.description = name.strip(), desc.strip() or None

    unparsed: list[str] = []
    for part in rest:
        if m := re.match(_NUM + r" citations?$", part):
            src.citations = _int(m.group(1))
        elif m := re.match(_NUM + r" points?$", part):
            src.points = _int(m.group(1))
        elif m := re.match(_NUM + r" monthly downloads?$", part):
            src.downloads = _int(m.group(1))
        elif m := re.match(_NUM + r" likes?$", part):
            src.likes = _int(m.group(1))
        elif m := _DATE.match(part):
            src.date, src.year = part, int(m.group(1))
        elif _YEAR.match(part):
            src.year = int(part)
        elif _PATENT.match(part):
            src.patent_number = part
        elif part.lower() == "discussion":
            continue
        else:
            unparsed.append(part)

    if unparsed:
        if kind == "paper":
            src.venue = unparsed[0]
        elif kind == "patent":
            src.author = unparsed[0]  # assignee
        else:
            src.author = unparsed[0]
        if len(unparsed) > 1:
            extra = " · ".join(unparsed[1:])
            src.description = f"{src.description} {extra}".strip() if src.description else extra

    if m := _TRAILING_YEAR.search(src.title):
        src.year = src.year or int(m.group(1))
        src.title = _TRAILING_YEAR.sub("", src.title)
    if src.year is None and top and _is_year_section(top):
        src.year = int(top)
    if src.patent_number and src.year is None and (m := re.match(r"^[A-Z]{2}(\d{4})", src.patent_number)):
        year = int(m.group(1))
        src.year = year if 1980 <= year <= 2030 else None

    src.listed_in.append(f"{entry.appendix} › {' › '.join(entry.section)}")
    if len(entry.section) > 1:
        src.search_topics.append(entry.section[-1])
    return src


_NUMERIC = ("year", "citations", "stars", "points", "downloads", "likes")
_TEXTUAL = ("date", "venue", "author", "description", "language", "patent_number")


def merge(into: Source, other: Source) -> Source:
    """Fold a duplicate listing into an existing source without losing data."""
    for name in _NUMERIC:
        a, b = getattr(into, name), getattr(other, name)
        if a is None or (b is not None and name != "year" and b > a):
            setattr(into, name, b)
    for name in _TEXTUAL:
        a, b = getattr(into, name), getattr(other, name)
        if not a or (b and len(b) > len(a)):
            setattr(into, name, b)
    # Keep the first listing's title (appendices are read in order, so a repo
    # keeps its own name when a later post links to it) unless it was truncated.
    if into.title.endswith("…") and len(other.title) > len(into.title):
        into.title = other.title
    for loc in other.listed_in:
        if loc not in into.listed_in:
            into.listed_in.append(loc)
    for topic in other.search_topics:
        if topic not in into.search_topics:
            into.search_topics.append(topic)
    return into


def build_sources(entries: list[IndexEntry]) -> list[Source]:
    by_id: dict[str, Source] = {}
    for entry in entries:
        if not entry.url:
            continue
        src = parse_entry(entry)
        if src.id in by_id:
            merge(by_id[src.id], src)
        else:
            by_id[src.id] = src
    return list(by_id.values())
