"""Step 8 — Accessibility polish.

Step 7 closed the visual loop: the submit button now gates itself
behind whole-form validity using ``:has()`` selectors alone. The
form looks correct. Step 8 makes it BEHAVE correctly for users who
do not interact with it the same way a mouse-driven sighted user
does.

Three accessibility features get layered on top of the existing
markup + stylesheet:

1. ``:focus-visible`` — a dedicated keyboard focus ring that appears
   only when the user reaches an input or the submit button via the
   keyboard. The existing ``:focus`` rules continue to colour the
   row, but the explicit outline lives behind ``:focus-visible`` so
   sighted mouse users do not see a redundant ring after every click.

2. ``@media (prefers-reduced-motion: reduce)`` — a media query that
   collapses the submit button's transition (and any other animated
   property) for users who request reduced motion at the OS level.

3. ARIA cues — purely-HTML additions that do not require any CSS:
   - Every required input declares ``aria-required="true"`` even
     though the ``required`` attribute already implies it; some
     older assistive tech keys off the explicit ARIA attribute.
   - Every input's ``aria-describedby`` references not only the
     ``-help`` and ``-error`` ids but the matching ``-success`` id
     as well, so the success message is announced once the field
     flips valid.
   - The submit button declares ``aria-describedby="submit-hint"``
     so screen-reader users hear the locked-state prompt before
     they reach the button itself.

The contracts pinned here:

1. Every required input carries ``aria-required="true"``.
2. Every input's ``aria-describedby`` covers its ``-success`` id so
   the success hint is announced, not just the help and error hints.
3. The submit button's ``aria-describedby`` references ``submit-hint``.
4. ``styles.css`` declares at least one ``:focus-visible`` rule that
   sets an ``outline`` — distinct from the existing ``:focus`` rules.
5. The ``:focus-visible`` rule also declares an ``outline-offset``
   so the focus ring sits clear of the input border.
6. ``styles.css`` declares an ``@media (prefers-reduced-motion: reduce)``
   block.
7. That media query neutralises transitions (``transition: none`` or a
   near-zero duration) so the lock/unlock flip stops animating for
   users who asked for less motion.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parent.parent
HTML_FILE = ROOT / "index.html"
CSS_FILE = ROOT / "styles.css"


class AriaAudit(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.inputs: list[dict[str, str]] = []
        self.submit_button: dict[str, str] | None = None

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        attr_map = {k: (v or "") for k, v in attrs}
        if tag == "input":
            self.inputs.append(attr_map)
            return
        if tag == "button" and attr_map.get("type") == "submit":
            self.submit_button = attr_map


@pytest.fixture(scope="module")
def parsed() -> AriaAudit:
    parser = AriaAudit()
    parser.feed(HTML_FILE.read_text(encoding="utf-8"))
    return parser


@pytest.fixture(scope="module")
def css_text() -> str:
    return CSS_FILE.read_text(encoding="utf-8")


def test_required_inputs_declare_aria_required(parsed: AriaAudit) -> None:
    required_inputs = [inp for inp in parsed.inputs if "required" in inp]
    assert required_inputs, (
        "expected at least one input carrying the 'required' "
        "attribute; the form has none"
    )
    for inp in required_inputs:
        aria_required = inp.get("aria-required")
        assert aria_required == "true", (
            f"expected aria-required='true' on required input "
            f"id='{inp.get('id')}'; saw aria-required={aria_required!r}"
        )


def test_inputs_describe_success_hint(parsed: AriaAudit) -> None:
    assert parsed.inputs, "expected at least one input in the form"
    for inp in parsed.inputs:
        described = (inp.get("aria-describedby") or "").split()
        input_id = inp.get("id") or ""
        success_id = f"{input_id}-success"
        assert success_id in described, (
            f"expected aria-describedby on input id='{input_id}' to "
            f"include '{success_id}' so the success message is "
            f"announced once the field flips valid; saw {described}"
        )


def test_submit_button_describes_submit_hint(parsed: AriaAudit) -> None:
    assert parsed.submit_button is not None, (
        "expected a <button type='submit'> element in the form"
    )
    described = (
        parsed.submit_button.get("aria-describedby") or ""
    ).split()
    assert "submit-hint" in described, (
        f"expected aria-describedby on the submit button to include "
        f"'submit-hint' so screen-reader users hear the locked-state "
        f"prompt; saw {described}"
    )


def test_css_defines_focus_visible_rule(css_text: str) -> None:
    pattern = re.compile(
        r":focus-visible[^{]*\{[^}]*outline\s*:",
        re.DOTALL,
    )
    assert pattern.search(css_text), (
        "expected at least one ':focus-visible { ... outline: ... }' "
        "rule so keyboard users see a dedicated focus ring that mouse "
        "users do not"
    )


def test_focus_visible_sets_outline_offset(css_text: str) -> None:
    pattern = re.compile(
        r":focus-visible[^{]*\{[^}]*outline-offset\s*:",
        re.DOTALL,
    )
    assert pattern.search(css_text), (
        "expected the ':focus-visible' rule to declare an "
        "'outline-offset' so the focus ring sits clear of the input "
        "border rather than colliding with it"
    )


def test_css_respects_prefers_reduced_motion(css_text: str) -> None:
    pattern = re.compile(
        r"@media\s*\(\s*prefers-reduced-motion\s*:\s*reduce\s*\)\s*\{",
        re.DOTALL,
    )
    assert pattern.search(css_text), (
        "expected an '@media (prefers-reduced-motion: reduce) { ... }' "
        "block so users who request reduced motion at the OS level "
        "get a calmer experience"
    )


def test_reduced_motion_neutralises_transitions(css_text: str) -> None:
    pattern = re.compile(
        r"@media\s*\(\s*prefers-reduced-motion\s*:\s*reduce\s*\)\s*\{"
        r"[^@]*?transition[^}]*?(?:none|0\.?\d*m?s)",
        re.DOTALL,
    )
    assert pattern.search(css_text), (
        "expected the 'prefers-reduced-motion: reduce' block to "
        "neutralise transitions — either 'transition: none' or a "
        "near-zero duration like '0.01ms' — so the submit lock/unlock "
        "flip stops animating for users who asked for less motion"
    )
