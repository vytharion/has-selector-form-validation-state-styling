"""Structural contract for the signup form.

This test module locks the semantic HTML shape that every later step
of the tutorial depends on:

- Real <form>, <fieldset>, <legend>, <label>, <input>, <button>.
- Every input has a matching <label for="..."> pointing at its id.
- Every text-ish input is required so :invalid will actually fire.

The "no styling" assertions from the very first commit have been
relaxed now that step 2 introduces :has() based styling — but the
structural shape below stays frozen.
"""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path

import pytest


HTML_FILE = Path(__file__).resolve().parent.parent / "index.html"


class FormStructure(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[str] = []
        self.attrs_by_tag: dict[str, list[dict[str, str | None]]] = {}
        self.link_rels: list[str] = []
        self.has_style_tag = False

    def handle_starttag(
        self, tag: str, attrs: list[tuple[str, str | None]]
    ) -> None:
        self.tags.append(tag)
        bag = self.attrs_by_tag.setdefault(tag, [])
        bag.append(dict(attrs))
        if tag == "style":
            self.has_style_tag = True
        if tag == "link":
            rel = dict(attrs).get("rel") or ""
            self.link_rels.append(rel)


@pytest.fixture(scope="module")
def parsed() -> FormStructure:
    parser = FormStructure()
    parser.feed(HTML_FILE.read_text(encoding="utf-8"))
    return parser


def test_html_file_exists() -> None:
    assert HTML_FILE.exists(), f"missing {HTML_FILE}"


def test_doctype_present() -> None:
    raw = HTML_FILE.read_text(encoding="utf-8").lstrip().lower()
    assert raw.startswith("<!doctype html>"), "baseline must declare HTML5 doctype"


def test_has_single_form(parsed: FormStructure) -> None:
    forms = parsed.attrs_by_tag.get("form", [])
    assert len(forms) == 1, "baseline should expose exactly one <form>"
    assert forms[0].get("id") == "signup"
    assert forms[0].get("method") == "post"


def test_fieldset_groups_account_details(parsed: FormStructure) -> None:
    assert "fieldset" in parsed.attrs_by_tag
    assert "legend" in parsed.attrs_by_tag


def test_inputs_present_with_expected_types(parsed: FormStructure) -> None:
    inputs = parsed.attrs_by_tag.get("input", [])
    types = [el.get("type") for el in inputs]
    assert types == ["email", "password", "password"], types


def test_every_input_is_required(parsed: FormStructure) -> None:
    inputs = parsed.attrs_by_tag.get("input", [])
    for el in inputs:
        assert "required" in el, f"input missing required: {el}"


def test_each_input_has_matching_label(parsed: FormStructure) -> None:
    input_ids = {el.get("id") for el in parsed.attrs_by_tag.get("input", [])}
    label_targets = {
        el.get("for") for el in parsed.attrs_by_tag.get("label", [])
    }
    assert None not in input_ids, "every input needs an id"
    assert input_ids.issubset(label_targets), (
        f"unlabelled inputs: {input_ids - label_targets}"
    )


def test_submit_button_exists(parsed: FormStructure) -> None:
    buttons = parsed.attrs_by_tag.get("button", [])
    submit_buttons = [b for b in buttons if b.get("type") == "submit"]
    assert len(submit_buttons) == 1, "expected exactly one submit button"


def test_no_inline_style_tag(parsed: FormStructure) -> None:
    assert not parsed.has_style_tag, (
        "styling must live in an external stylesheet, not an inline <style> tag"
    )


def test_no_style_attribute_on_any_tag(parsed: FormStructure) -> None:
    for tag, bags in parsed.attrs_by_tag.items():
        for attrs in bags:
            assert "style" not in attrs, f"<{tag}> has an inline style attribute"
