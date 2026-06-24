"""Step 3 — Styling invalid input states with :has(:invalid).

Step 3 layers live validation feedback onto the form. A parent
container (``.field``) reacts to descendant validity state via
the :has() relational selector. The headline pattern is
``.field:has(:invalid)``; the refined pattern that avoids the
"everything is red on page load" anti-pattern is
``.field:has(:user-invalid)``.

The contracts pinned here:

1. index.html exposes the hooks the CSS depends on:
   - Each labelled row carries ``class="field"``.
   - Each row contains a ``<small class="error-hint">`` element.
2. styles.css references both ``:has(:invalid)`` and
   ``:has(:user-invalid)``.
3. The error hint is hidden by default and revealed by the
   ``.field:has(:user-invalid) > .error-hint`` rule.
4. Both the input border and the label colour shift on
   ``:user-invalid``.
5. A dedicated ``--color-invalid`` token is exported from
   ``:root`` so later steps can reuse it.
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
        self.field_count = 0
        self.error_hint_count = 0

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        attr_map = dict(attrs)
        classes = (attr_map.get("class") or "").split()
        if "field" in classes:
            self.field_count += 1
        if "error-hint" in classes:
            self.error_hint_count += 1


@pytest.fixture(scope="module")
def parsed() -> FieldStructure:
    parser = FieldStructure()
    parser.feed(HTML_FILE.read_text(encoding="utf-8"))
    return parser


@pytest.fixture(scope="module")
def css_text() -> str:
    return CSS_FILE.read_text(encoding="utf-8")


def test_field_wrappers_present(parsed: FieldStructure) -> None:
    assert parsed.field_count >= 3, (
        f"expected at least 3 .field wrappers (one per labelled input row); "
        f"found {parsed.field_count}"
    )


def test_error_hint_elements_present(parsed: FieldStructure) -> None:
    assert parsed.error_hint_count >= 3, (
        f"expected one .error-hint per field; found {parsed.error_hint_count}"
    )


def test_css_uses_has_invalid(css_text: str) -> None:
    pattern = r"\.field:has\(\s*:invalid\s*\)"
    assert re.search(pattern, css_text), (
        "expected a '.field:has(:invalid)' headline selector — the title "
        "of step 3 is literally about this pattern"
    )


def test_css_uses_has_user_invalid(css_text: str) -> None:
    pattern = r"\.field:has\(\s*:user-invalid\s*\)"
    assert re.search(pattern, css_text), (
        "expected at least one '.field:has(:user-invalid)' rule — this is "
        "the refinement that avoids the 'red on page load' anti-pattern"
    )


def test_error_hint_hidden_by_default(css_text: str) -> None:
    pattern = r"\.error-hint\s*\{[^}]*display:\s*none"
    assert re.search(pattern, css_text), (
        "expected '.error-hint { display: none; ... }' as the baseline rule"
    )


def test_error_hint_revealed_on_user_invalid(css_text: str) -> None:
    pattern = (
        r"\.field:has\(\s*:user-invalid\s*\)\s*>\s*\.error-hint\s*\{"
        r"[^}]*display:\s*block"
    )
    assert re.search(pattern, css_text), (
        "expected '.field:has(:user-invalid) > .error-hint { display: block; }' "
        "so the hint surfaces once the user has interacted"
    )


def test_input_border_shifts_on_user_invalid(css_text: str) -> None:
    pattern = (
        r"\.field:has\(\s*:user-invalid\s*\)\s*>\s*input\s*\{"
        r"[^}]*border-color"
    )
    assert re.search(pattern, css_text), (
        "expected '.field:has(:user-invalid) > input' to change border-color "
        "so the offending control is visually highlighted"
    )


def test_label_colour_shifts_on_user_invalid(css_text: str) -> None:
    pattern = (
        r"\.field:has\(\s*:user-invalid\s*\)\s*>\s*label\s*\{"
        r"[^}]*color"
    )
    assert re.search(pattern, css_text), (
        "expected '.field:has(:user-invalid) > label' to set a colour so "
        "the label tracks its input's validity state"
    )


def test_invalid_color_token_defined(css_text: str) -> None:
    assert "--color-invalid" in css_text, (
        "expected a '--color-invalid' custom property in :root so later "
        "steps can reuse the same hue"
    )


def test_email_field_exposes_error_hint_id(parsed: FieldStructure) -> None:
    # An incidental but useful invariant: the error hints carry stable
    # ids so the next step (or app code) can wire aria-describedby
    # without re-walking the DOM.
    raw = HTML_FILE.read_text(encoding="utf-8")
    assert 'id="email-error"' in raw, "expected id='email-error' on the email error hint"
    assert 'id="password-error"' in raw, "expected id='password-error' on the password error hint"
    assert 'id="confirm-error"' in raw, "expected id='confirm-error' on the confirm error hint"
