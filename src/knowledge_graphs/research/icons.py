"""The icons the atlas and the Markdown pages share, so that a thing has the same icon wherever it appears.

The Markdown pages ``make research`` writes take them from here, and ``atlas/data/atlas.json``
carries the same table (under ``icons``) to ``atlas/app.js``. Each icon means one thing: a
view, a layer of the taxonomy, a kind of source, a status, or a figure.
"""

from __future__ import annotations

# The five views of the atlas, and the home page, as the header names them.
VIEW = {
    "Home": "🏠",
    "Findings": "💡",
    "Concepts & techniques": "🧩",
    "Sources": "📚",
    "Plan": "🗺️",
    "Guide": "📖",
}

# The nine layers of catalog/taxonomy.yaml; a capability takes its layer's icon.
LAYER = {
    "model": "📐",
    "construct": "🏗️",
    "curate": "🔗",
    "store": "🗄️",
    "learn": "🧠",
    "genai": "✨",
    "apply": "🧰",
    "evaluate": "📊",
    "govern": "🏛️",
}

# The kinds of source in the research catalog.
KIND = {
    "paper": "📄",
    "repository": "💻",
    "post": "📝",
    "article": "📰",
    "discussion": "💬",
    "video": "🎥",
    "report": "📑",
    "reference": "🔖",
    "model": "🤖",
    "dataset": "🗃️",
    "demo": "🖥️",
    "patent": "📜",
}

# A capability's status, a technique that is done, and a capability that is ready to build.
STATUS = {"implemented": "✅", "partial": "🚧", "planned": "⏳", "done": "✅", "ready": "🟢"}

# The figures and the headings both the atlas and its Markdown copies show.
FIGURE = {
    "sources": "📚",
    "papers": "📄",
    "repositories": "💻",
    "practice": "💬",
    "artefacts": "🗃️",
    "patents": "📜",
    "mapped": "🎯",
    "momentum": "📈",
    "practice_index": "⚖️",
    "newest": "🆕",
    "surveys": "🧭",
    "tutorials": "🎓",
    "stars": "⭐",
}
HEADING = {
    "findings": "🔎",
    "finding": "📌",
    "measured": "📏",
    "decision": "🛠️",
    "caution": "⚠️",
    "core_ideas": "🌱",
    "layers": "🗂️",
    "why": "🎯",
    "how": "⚙️",
    "techniques": "🔬",
    "over_time": "📈",
    "implements": "🛠️",
    "key_sources": "📚",
    "search": "🔍",
    "by_type": "🏷️",
    "first": "🏆",
    "build_order": "🔢",
    "progress": "🚀",
    "intake": "📥",
    "table": "📋",
}


def with_icon(icon: str, text: str) -> str:
    """*text* with *icon* in front, or *text* alone when there is no icon."""
    return f"{icon} {text}" if icon else text


def kind_label(kind: str, label: str) -> str:
    return with_icon(KIND.get(kind, ""), label)


def status_label(status: str) -> str:
    return with_icon(STATUS.get(status, ""), status)


def for_atlas() -> dict[str, dict[str, str]]:
    """The table ``atlas.json`` carries, so ``app.js`` shows the same icons as the Markdown."""
    return {"view": VIEW, "layer": LAYER, "kind": KIND, "status": STATUS, "figure": FIGURE, "heading": HEADING}
