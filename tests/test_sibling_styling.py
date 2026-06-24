"""Step 6 — Styling sibling labels and helper text via :has().

Step 6 layers sibling-aware rules on top of the row-level validation
styling from steps 3-5. Two patterns get introduced together:

- A ``<small class="help-hint">`` per field, styled by a baseline
  rule and auto-hidden once the row flips into either ``:user-invalid``
  or ``:user-valid`` so the error / success hint replaces it.
- A sibling combinator (``+`` or ``~``) used INSIDE ``:has()`` to let
  the label react to its adjacent input's state. ``:has()`` can reach
  across sibling boundaries — not just descendants — which is the
  headline showcase of this step.

The contracts pinned here:

1. Each ``.field`` row exposes a ``<small class="help-hint">`` element
   with a stable id (``email-help``, ``password-help``, ``confirm-help``).
2. ``styles.css`` declares a baseline ``.help-hint { ... }`` rule.
3. ``styles.css`` contains at least one rule using a sibling
   combinator (``+`` or ``~``) inside ``:has()`` — the headline
   pattern of step 6.
4. The help hint is hidden once ``:user-invalid`` or ``:user-valid``
   fires, so the row never shows duplicate guidance.
5. The label reacts to its adjacent input's ``:focus`` state through
   a sibling combinator inside ``:has()``.
6. The whole ``.field`` row reacts to a focused input via ``:has()``.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parent.parent
HTML_FILE = ROOT / "index.html"
CSS_FILE = ROOT / "styles.css"


SIBLING_INSIDE_HAS = re.compile(
    r":has\(\s*[^)]*[+~][^)]*\)"
)


class HelpHintAudit(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.help_hint_ids: list[str] = []
        self.help_hint_count = 0

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        attr_map = dict(attrs)
        classes = (attr_map.get("class") or "").split()
        if "help-hint" not in classes:
            return
        self.help_hint_count += 1
        hint_id = attr_map.get("id")
        if hint_id:
            self.help_hint_ids.append(hint_id)


@pytest.fixture(scope="module")
def parsed() -> HelpHintAudit:
    parser = HelpHintAudit()
    parser.feed(HTML_FILE.read_text(encoding="utf-8"))
    return parser


@pytest.fixture(scope="module")
def css_text() -> str:
    return CSS_FILE.read_text(encoding="utf-8")


def test_help_hint_elements_present(parsed: HelpHintAudit) -> None:
    assert parsed.help_hint_count >= 3, (
        f"expected one .help-hint per field; "
        f"found {parsed.help_hint_count}"
    )


def test_help_hint_ids_are_stable(parsed: HelpHintAudit) -> None:
    expected = {"email-help", "password-help", "confirm-help"}
    assert expected.issubset(set(parsed.help_hint_ids)), (
        f"expected stable help ids {sorted(expected)}; "
        f"saw {sorted(parsed.help_hint_ids)}"
    )


def test_css_defines_help_hint_baseline(css_text: str) -> None:
    pattern = r"\.help-hint\s*\{[^}]+\}"
    assert re.search(pattern, css_text), (
        "expected a baseline '.help-hint { ... }' rule that styles "
        "the help text on its own — independent of any :has() guard"
    )


def test_css_uses_sibling_combinator_inside_has(css_text: str) -> None:
    assert SIBLING_INSIDE_HAS.search(css_text), (
        "expected at least one ':has(... + ...)' or ':has(... ~ ...)' "
        "rule — that is the headline sibling-aware pattern of step 6"
    )


def test_label_reacts_to_sibling_input_focus(css_text: str) -> None:
    pattern = (
        r"label:has\(\s*\+\s*input:focus\s*\)\s*\{"
        r"[^}]*color"
    )
    assert re.search(pattern, css_text), (
        "expected 'label:has(+ input:focus) { color: ... }' so a "
        "label tracks the focus state of its adjacent input through "
        "a sibling combinator inside :has()"
    )


def test_field_reacts_to_input_focus(css_text: str) -> None:
    pattern = r"\.field:has\(\s*input:focus\s*\)\s*\{"
    assert re.search(pattern, css_text), (
        "expected a '.field:has(input:focus) { ... }' rule so the row "
        "gets a visible accent while its input is focused"
    )


def test_help_hint_hidden_on_user_invalid(css_text: str) -> None:
    pattern = (
        r"\.field:has\(\s*:user-invalid\s*\)\s*>\s*\.help-hint"
    )
    assert re.search(pattern, css_text), (
        "expected '.field:has(:user-invalid) > .help-hint' so the "
        "help text steps aside once the error hint takes over"
    )


def test_help_hint_hidden_on_user_valid(css_text: str) -> None:
    pattern = (
        r"\.field:has\(\s*:user-valid\s*\)\s*>\s*\.help-hint"
    )
    assert re.search(pattern, css_text), (
        "expected '.field:has(:user-valid) > .help-hint' so the "
        "help text steps aside once the success hint takes over"
    )


def test_help_hint_actually_hidden(css_text: str) -> None:
    # The combined selector (user-invalid OR user-valid) should set
    # display: none on the help hint. Allow either a grouped selector
    # or two separate rules.
    pattern = re.compile(
        r"\.field:has\(\s*:user-(?:in)?valid\s*\)\s*>\s*\.help-hint"
        r"[^{}]*\{[^}]*display:\s*none",
        re.DOTALL,
    )
    grouped = re.compile(
        r"(?:\.field:has\(\s*:user-(?:in)?valid\s*\)\s*>\s*\.help-hint\s*,\s*)+"
        r"\.field:has\(\s*:user-(?:in)?valid\s*\)\s*>\s*\.help-hint"
        r"[^{}]*\{[^}]*display:\s*none",
        re.DOTALL,
    )
    assert pattern.search(css_text) or grouped.search(css_text), (
        "expected the '.field:has(:user-invalid|:user-valid) > "
        ".help-hint' rule to set 'display: none' so the row never "
        "shows the baseline help text alongside a validation hint"
    )
