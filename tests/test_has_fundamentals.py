"""Step 2 — Introducing :has() — parent-aware styling fundamentals.

Step 2 adds an external stylesheet that demonstrates the relational
:has() pseudo-class. We're only covering parent-aware styling driven
by the PRESENCE of specific child elements here — validation state
(:invalid / :valid) is reserved for later steps.

The tests below pin three contracts:

1. index.html links the new stylesheet.
2. styles.css exists and uses :has() in multiple distinct ways.
3. styles.css references :valid — that landed in step 4, and the
   fundamentals snapshot now expects to see it. Both the ":invalid"
   and ":valid" guards have been relaxed as the validation-state
   chapters have come online.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parent.parent
HTML_FILE = ROOT / "index.html"
CSS_FILE = ROOT / "styles.css"


class StylesheetLinks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stylesheet_hrefs: list[str] = []

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        if tag != "link":
            return
        attr_map = dict(attrs)
        rel = (attr_map.get("rel") or "").lower()
        href = attr_map.get("href") or ""
        if "stylesheet" in rel:
            self.stylesheet_hrefs.append(href)


@pytest.fixture(scope="module")
def stylesheet_links() -> StylesheetLinks:
    parser = StylesheetLinks()
    parser.feed(HTML_FILE.read_text(encoding="utf-8"))
    return parser


@pytest.fixture(scope="module")
def css_text() -> str:
    return CSS_FILE.read_text(encoding="utf-8")


def test_stylesheet_file_exists() -> None:
    assert CSS_FILE.exists(), f"missing stylesheet at {CSS_FILE}"


def test_html_links_the_stylesheet(stylesheet_links: StylesheetLinks) -> None:
    assert "styles.css" in stylesheet_links.stylesheet_hrefs, (
        f"index.html must link styles.css; saw {stylesheet_links.stylesheet_hrefs}"
    )


def test_stylesheet_uses_has_selector(css_text: str) -> None:
    occurrences = len(re.findall(r":has\(", css_text))
    assert occurrences >= 3, (
        f"step 2 should demonstrate :has() at least three times; found {occurrences}"
    )


def test_form_reacts_to_fieldset_presence(css_text: str) -> None:
    assert re.search(r"form:has\(\s*fieldset\s*\)", css_text), (
        "expected a 'form:has(fieldset)' rule that styles the form "
        "when it contains a <fieldset>"
    )


def test_fieldset_reacts_to_required_input_presence(css_text: str) -> None:
    pattern = r"fieldset:has\(\s*input\[required\]\s*\)"
    assert re.search(pattern, css_text), (
        "expected a 'fieldset:has(input[required])' rule that marks "
        "fieldsets containing required inputs"
    )


def test_paragraph_reacts_to_label_child(css_text: str) -> None:
    pattern = r"p:has\(\s*>\s*label\s*\)"
    assert re.search(pattern, css_text), (
        "expected a 'p:has(> label)' rule showing the child combinator "
        "form of :has()"
    )


def test_paragraph_reacts_to_input_type(css_text: str) -> None:
    pattern = r'p:has\(\s*>\s*input\[type="email"\]\s*\)'
    assert re.search(pattern, css_text), (
        "expected a 'p:has(> input[type=\"email\"])' rule showing "
        "attribute-based child matching"
    )


def test_valid_pseudo_class_present(css_text: str) -> None:
    # Step 4 landed :valid styling. Word boundary at the end keeps the
    # scan from matching ":valid-foo"; the substring ":valid" itself
    # cannot appear inside ":invalid" or ":user-valid".
    assert re.search(r":valid\b", css_text), (
        "step 4 introduces :valid styling — expected at least one bare "
        "':valid' reference in the stylesheet"
    )


def test_stylesheet_defines_design_tokens(css_text: str) -> None:
    assert ":root" in css_text and "--color-" in css_text, (
        "stylesheet should expose a small palette of CSS custom properties "
        "so later steps can reuse them"
    )
