"""Step 5 — Handling required and empty fields with :placeholder-shown.

Step 5 layers an "empty + required" indicator onto the form WITHOUT
relying on :invalid / :user-invalid. The trick is the
``:placeholder-shown`` pseudo-class — it is truthy as long as the
input is empty (because the browser is currently rendering the
``placeholder`` text). Pair that with ``:required`` and you can
detect untouched, required fields and add a gentle nudge BEFORE the
user has caused the constraint to fail.

The contracts pinned here:

1. Every input still carries a ``placeholder`` attribute so
   ``:placeholder-shown`` has something to bite.
2. styles.css references ``:placeholder-shown`` at least once.
3. styles.css contains at least one
   ``.field:has(... :required ... :placeholder-shown ...)`` rule
   that combines required + empty state.
4. The required+empty rule visually marks the field — either via
   a label colour shift or via an input border accent.
5. The ``--color-required`` token is still exported from ``:root``.
6. The required+empty rule references ``--color-required`` instead
   of hard-coding a colour, so the palette stays centralised.
7. The required+empty rule appears BEFORE the ``:user-invalid``
   rules in source order so the more specific user-state styling
   wins once the visitor interacts with the form.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parent.parent
HTML_FILE = ROOT / "index.html"
CSS_FILE = ROOT / "styles.css"


REQUIRED_EMPTY_RULE = re.compile(
    r"\.field:has\(\s*(?:input)?:required:placeholder-shown\s*\)"
    r"|"
    r"\.field:has\(\s*(?:input)?:placeholder-shown:required\s*\)"
)


REQUIRED_EMPTY_BLOCK = re.compile(
    r"\.field:has\(\s*(?:input)?:(?:required:placeholder-shown"
    r"|placeholder-shown:required)\s*\)[^{]*\{([^}]*)\}",
    re.DOTALL,
)


class PlaceholderAudit(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.inputs: list[dict[str, str | None]] = []

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        if tag != "input":
            return
        self.inputs.append(dict(attrs))


@pytest.fixture(scope="module")
def parsed() -> PlaceholderAudit:
    parser = PlaceholderAudit()
    parser.feed(HTML_FILE.read_text(encoding="utf-8"))
    return parser


@pytest.fixture(scope="module")
def css_text() -> str:
    return CSS_FILE.read_text(encoding="utf-8")


def test_every_input_has_placeholder(parsed: PlaceholderAudit) -> None:
    assert parsed.inputs, "expected at least one <input> in the markup"
    for el in parsed.inputs:
        placeholder = el.get("placeholder")
        assert placeholder, (
            f"every input needs a 'placeholder' attribute so the "
            f":placeholder-shown pseudo-class can fire; missing on {el}"
        )


def test_css_uses_placeholder_shown(css_text: str) -> None:
    assert ":placeholder-shown" in css_text, (
        "expected at least one ':placeholder-shown' reference — that is "
        "the headline pseudo-class of step 5"
    )


def test_css_pairs_required_with_placeholder_shown(css_text: str) -> None:
    assert REQUIRED_EMPTY_RULE.search(css_text), (
        "expected a '.field:has(input:required:placeholder-shown)' "
        "(or equivalently-ordered) selector — that is the combination "
        "that detects a required field still showing its placeholder"
    )


def test_required_empty_block_styles_something(css_text: str) -> None:
    matches = REQUIRED_EMPTY_BLOCK.findall(css_text)
    assert matches, (
        "no '.field:has(:required:placeholder-shown) { ... }' rule was "
        "found at all — step 5 needs at least one declaration block"
    )
    bodies = "\n".join(matches)
    # The rule must actually paint SOMETHING — either a label colour, a
    # border accent, or a background tint. We check for any common
    # property names rather than pinning a specific one.
    interesting = ("color", "border", "background", "outline")
    assert any(prop in bodies for prop in interesting), (
        "the required+empty rule should set at least one visible "
        "property (color / border / background / outline)"
    )


def test_required_empty_rule_uses_required_token(css_text: str) -> None:
    matches = REQUIRED_EMPTY_BLOCK.findall(css_text)
    bodies = "\n".join(matches)
    assert "--color-required" in bodies, (
        "the required+empty rule should style with the existing "
        "'--color-required' custom property, not a hard-coded colour"
    )


def test_required_color_token_still_defined(css_text: str) -> None:
    assert "--color-required" in css_text, (
        "expected '--color-required' to still be exported from :root"
    )


def test_required_empty_rule_precedes_user_invalid(css_text: str) -> None:
    required_match = REQUIRED_EMPTY_RULE.search(css_text)
    user_invalid_match = re.search(
        r"\.field:has\(\s*:user-invalid\s*\)", css_text
    )
    assert required_match is not None, "missing required+empty selector"
    assert user_invalid_match is not None, "missing :user-invalid selector"
    assert required_match.start() < user_invalid_match.start(), (
        "place the '.field:has(:required:placeholder-shown)' rule BEFORE "
        "the '.field:has(:user-invalid)' rules so user-state styling "
        "wins once the visitor actually interacts with the form"
    )
