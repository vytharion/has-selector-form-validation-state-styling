"""Step 7 — Gating the submit button on whole-form validity.

Step 4 introduced the form-level "all valid" selector that turned the
submit button green once every input passed its native constraints:

    form:has(input:valid):not(:has(input:invalid))

Step 7 promotes that selector from a celebratory colour swap into a
proper UX gate. Until every required field passes, the submit button
is visually LOCKED — muted palette, reduced opacity, and a
``cursor: not-allowed`` mouse hint. The very same form-level selector
flips the button into its active state (full opacity, pointer cursor,
green palette) and, in lockstep, hides a neutral "fill every field"
helper line that sits next to the button.

The contracts pinned here:

1. The form exposes a ``<small class="submit-hint" id="submit-hint">``
   element so the markup itself tells the reader what to do.
2. ``styles.css`` declares a baseline ``.submit-hint { ... }`` rule.
3. The submit button baseline declares ``cursor: not-allowed`` so the
   mouse pointer reflects that the action is disabled.
4. The submit button baseline declares an ``opacity`` below 1 so the
   locked button reads as muted at a glance.
5. The all-valid form-level rule restores ``cursor: pointer`` on the
   button — the unlock half of the gate.
6. The all-valid form-level rule restores ``opacity: 1`` so the button
   pops back to full strength once unlocked.
7. The all-valid form-level rule hides ``.submit-hint`` — the prompt
   disappears the moment its prompt-of-action is satisfied.
8. The submit button declares a ``transition`` so the lock/unlock flip
   animates rather than snapping.
"""

from __future__ import annotations

import re
from html.parser import HTMLParser
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parent.parent
HTML_FILE = ROOT / "index.html"
CSS_FILE = ROOT / "styles.css"


ALL_VALID_PREFIX = (
    r"form:has\(\s*input:valid\s*\)"
    r"\s*:not\(\s*:has\(\s*input:invalid\s*\)\s*\)"
)


class SubmitHintAudit(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.submit_hint_ids: list[str] = []
        self.submit_hint_count = 0

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        attr_map = dict(attrs)
        classes = (attr_map.get("class") or "").split()
        if "submit-hint" not in classes:
            return
        self.submit_hint_count += 1
        hint_id = attr_map.get("id")
        if hint_id:
            self.submit_hint_ids.append(hint_id)


@pytest.fixture(scope="module")
def parsed() -> SubmitHintAudit:
    parser = SubmitHintAudit()
    parser.feed(HTML_FILE.read_text(encoding="utf-8"))
    return parser


@pytest.fixture(scope="module")
def css_text() -> str:
    return CSS_FILE.read_text(encoding="utf-8")


def test_submit_hint_element_present(parsed: SubmitHintAudit) -> None:
    assert parsed.submit_hint_count >= 1, (
        f"expected at least one .submit-hint element next to the "
        f"submit button; found {parsed.submit_hint_count}"
    )


def test_submit_hint_has_stable_id(parsed: SubmitHintAudit) -> None:
    assert "submit-hint" in parsed.submit_hint_ids, (
        f"expected an id='submit-hint' on the .submit-hint element so "
        f"aria-describedby and future steps can reference it; "
        f"saw {sorted(parsed.submit_hint_ids)}"
    )


def test_css_defines_submit_hint_baseline(css_text: str) -> None:
    pattern = r"\.submit-hint\s*\{[^}]+\}"
    assert re.search(pattern, css_text), (
        "expected a baseline '.submit-hint { ... }' rule that styles "
        "the prompt on its own — independent of any :has() guard"
    )


def test_submit_button_baseline_is_locked_cursor(css_text: str) -> None:
    pattern = (
        r'button\[type="submit"\]\s*\{[^}]*cursor:\s*not-allowed'
    )
    assert re.search(pattern, css_text, re.DOTALL), (
        "expected the baseline 'button[type=\"submit\"]' rule to set "
        "'cursor: not-allowed' so the locked button signals that it "
        "cannot yet be activated"
    )


def test_submit_button_baseline_is_dimmed(css_text: str) -> None:
    pattern = re.compile(
        r'button\[type="submit"\]\s*\{[^}]*opacity:\s*(0?\.\d+|0)',
        re.DOTALL,
    )
    assert pattern.search(css_text), (
        "expected the baseline 'button[type=\"submit\"]' rule to set "
        "an 'opacity' below 1 so the locked button reads as muted at "
        "a glance"
    )


def test_submit_button_baseline_animates(css_text: str) -> None:
    pattern = re.compile(
        r'button\[type="submit"\]\s*\{[^}]*transition\s*:',
        re.DOTALL,
    )
    assert pattern.search(css_text), (
        "expected the baseline 'button[type=\"submit\"]' rule to "
        "declare a 'transition' so the lock/unlock flip animates "
        "rather than snapping"
    )


def test_all_valid_rule_unlocks_cursor(css_text: str) -> None:
    pattern = re.compile(
        ALL_VALID_PREFIX + r"\s*button\[type=\"submit\"\]\s*\{"
        r"[^}]*cursor:\s*pointer",
        re.DOTALL,
    )
    assert pattern.search(css_text), (
        "expected the 'form:has(input:valid):not(:has(input:invalid)) "
        "button[type=\"submit\"]' rule to set 'cursor: pointer' so "
        "the gate flips into an interactive state once every field "
        "passes"
    )


def test_all_valid_rule_restores_opacity(css_text: str) -> None:
    pattern = re.compile(
        ALL_VALID_PREFIX + r"\s*button\[type=\"submit\"\]\s*\{"
        r"[^}]*opacity:\s*1\b",
        re.DOTALL,
    )
    assert pattern.search(css_text), (
        "expected the 'form:has(input:valid):not(:has(input:invalid)) "
        "button[type=\"submit\"]' rule to set 'opacity: 1' so the "
        "button pops back to full strength once unlocked"
    )


def test_all_valid_rule_hides_submit_hint(css_text: str) -> None:
    pattern = re.compile(
        ALL_VALID_PREFIX + r"\s*\.submit-hint\s*\{"
        r"[^}]*display:\s*none",
        re.DOTALL,
    )
    assert pattern.search(css_text), (
        "expected the 'form:has(input:valid):not(:has(input:invalid)) "
        ".submit-hint' rule to set 'display: none' so the prompt "
        "disappears the moment the form is ready to submit"
    )
