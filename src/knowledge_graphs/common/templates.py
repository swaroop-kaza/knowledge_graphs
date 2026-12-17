"""URI templates with {column} placeholders, as used by R2RML, CSVW and OBDA mappings."""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any
from urllib.parse import quote

_TEMPLATE_TOKEN_RE = re.compile(r"{([^{}]+)}")


def render_template(template: str, value_getter: Callable[[str], Any]) -> str:
    """Fill each ``{name}`` with its percent-encoded value; ``""`` if any value is missing."""
    missing_value = False

    def replace(match: re.Match[str]) -> str:
        nonlocal missing_value
        value = value_getter(match.group(1))
        if value in (None, ""):
            missing_value = True
            return ""
        return quote(str(value), safe="")

    rendered = _TEMPLATE_TOKEN_RE.sub(replace, template)
    return "" if missing_value else rendered
