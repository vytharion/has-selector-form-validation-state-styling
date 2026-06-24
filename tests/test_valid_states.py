"""Step 4 — Highlighting valid inputs with :has(:valid).

Step 4 mirrors step 3's invalid story on the positive side of the
ledger. Once a control passes its native constraints, the parent
``.field`` should light up green, surface a small "looks good"
confirmation, and the form's submit button should swap to a calmer
green palette once every input is valid.

The contracts pinned here:

1. index.html exposes a ``<small class="success-hint">`` element per
   field, with a stable id so the markup is symmetric with the
   ``.error-hint`` rows from step 3.
2. styles.css references both ``:has(:valid)`` and ``:has(:user-valid)``.
3. ``.success-hint`` is hidden by default and revealed by the
   ``.field:has(:user-valid) > .success-hint`` rule.
4. Both the input border and the label colour shift on
   ``:user-valid``.
5. A dedicated ``--color-valid`` token is exported from ``:root`` so
   later steps can reuse the same hue.
6. The submit button reacts to the form-level "everything is valid"
   condition via ``form:has(input:valid):not(:has(input:invalid))``.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parent.parent
HTML_FILE = ROOT / "index.html"
CSS_FILE = ROOT / "styles.css"


class FieldStructure(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.success_hint_count = 0
        self.success_hint_ids: list[str] = []

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        attr_map = dict(attrs)
        classes = (attr_map.get("class") or "").split()
        if "success-hint" not in classes:
            return
        self.success_hint_count += 1
        hint_id = attr_map.get("id")
        if hint_id:
            self.success_hint_ids.append(hint_id)


@pytest.fixture(scope="module")
def parsed() -> FieldStructure:
    parser = FieldStructure()
    parser.feed(HTML_FILE.read_text(encoding="utf-8"))
    return parser


@pytest.fixture(scope="module")
def css_text() -> str:
    return CSS_FILE.read_text(encoding="utf-8")


def test_success_hint_elements_present(parsed: FieldStructure) -> None:
    assert parsed.success_hint_count >= 3, (
        f"expected one .success-hint per field; "
        f"found {parsed.success_hint_count}"
    )


def test_success_hint_ids_are_stable(parsed: FieldStructure) -> None:
    expected = {"email-success", "password-success", "confirm-success"}
    assert expected.issubset(set(parsed.success_hint_ids)), (
        f"expected stable success ids {sorted(expected)}; "
        f"saw {sorted(parsed.success_hint_ids)}"
    )


def test_css_uses_has_valid(css_text: str) -> None:
    # Bare :valid (not :user-valid). Word boundary keeps the scan from
    # matching ":invalid" or ":user-valid".
    pattern = r":has\(\s*(?:input)?:valid\s*\)"
    assert re.search(pattern, css_text), (
        "expected a ':has(:valid)' selector — the headline pattern of step 4"
    )


def test_css_uses_has_user_valid(css_text: str) -> None:
    pattern = r"\.field:has\(\s*:user-valid\s*\)"
    assert re.search(pattern, css_text), (
        "expected at least one '.field:has(:user-valid)' rule — the calm "
        "refinement that only fires once the user has actually typed"
    )


def test_success_hint_hidden_by_default(css_text: str) -> None:
    pattern = r"\.success-hint\s*\{[^}]*display:\s*none"
    assert re.search(pattern, css_text), (
        "expected '.success-hint { display: none; ... }' as the baseline rule"
    )


def test_success_hint_revealed_on_user_valid(css_text: str) -> None:
    pattern = (
        r"\.field:has\(\s*:user-valid\s*\)\s*>\s*\.success-hint\s*\{"
        r"[^}]*display:\s*block"
    )
    assert re.search(pattern, css_text), (
        "expected '.field:has(:user-valid) > .success-hint "
        "{ display: block; }' so the confirmation surfaces once the user "
        "fills the control correctly"
    )


def test_input_border_shifts_on_user_valid(css_text: str) -> None:
    pattern = (
        r"\.field:has\(\s*:user-valid\s*\)\s*>\s*input\s*\{"
        r"[^}]*border-color"
    )
    assert re.search(pattern, css_text), (
        "expected '.field:has(:user-valid) > input' to change border-color"
    )


def test_label_colour_shifts_on_user_valid(css_text: str) -> None:
    pattern = (
        r"\.field:has\(\s*:user-valid\s*\)\s*>\s*label\s*\{"
        r"[^}]*color"
    )
    assert re.search(pattern, css_text), (
        "expected '.field:has(:user-valid) > label' to set a colour"
    )


def test_valid_color_token_defined(css_text: str) -> None:
    assert "--color-valid" in css_text, (
        "expected a '--color-valid' custom property in :root so later "
        "rules + steps can reuse the same hue"
    )


def test_submit_button_reacts_to_all_valid(css_text: str) -> None:
    pattern = (
        r"form:has\(\s*input:valid\s*\)\s*:not\(\s*:has\(\s*input:invalid\s*\)\s*\)"
    )
    assert re.search(pattern, css_text), (
        "expected a form-level rule combining ':has(input:valid)' with "
        "':not(:has(input:invalid))' so the submit button only celebrates "
        "when every field passes"
    )
