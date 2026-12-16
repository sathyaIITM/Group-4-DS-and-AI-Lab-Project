"""The browser page: the evidence and provenance panel and the badge rules (task C5)."""

from __future__ import annotations

from pathlib import Path

PAGE = Path(__file__).resolve().parents[1] / "app" / "ui" / "static" / "index.html"


def test_the_page_streams_from_the_api_and_shows_the_provenance_report() -> None:
    html = PAGE.read_text(encoding="utf-8")
    assert "${API}/stream" in html and "${API}/status" in html
    assert "Evidence and Data Provenance Report" in html
    for item in ("P1", "P2", "P3", "P4", "P5", "P6", "P7"):
        assert f'"{item}"' in html
    assert "Download report (Markdown)" in html and "Download report (JSON)" in html


def test_the_badge_is_shown_as_a_label_with_reasons_and_never_as_a_probability() -> None:
    html = PAGE.read_text(encoding="utf-8")
    assert "badge_label" in html and "badge_reasons" in html
    assert "probability" not in html
    assert "r.badge)" not in html and "r.badge " not in html


def test_untrusted_text_is_never_written_as_html() -> None:
    assert "innerHTML" not in PAGE.read_text(encoding="utf-8")


def _number_spans(text: str, trace: list[dict]) -> list[list[int]]:
    """Run the page's own numberSpans function in Node and return [start, end, index] spans."""
    import json
    import re
    import shutil
    import subprocess

    import pytest

    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    html = PAGE.read_text(encoding="utf-8")
    source = re.search(r"function numberSpans\(text, trace\) \{.*?\n\}\n", html, re.S)
    assert source, "numberSpans not found in the page"
    script = (
        source.group(0)
        + f"console.log(JSON.stringify(numberSpans({json.dumps(text)}, {json.dumps(trace)})"
        + ".map((s) => [s.start, s.end, s.idx])));"
    )
    out = subprocess.run(  # noqa: S603  # node runs the page's own function
        [node, "-e", script], capture_output=True, text=True, check=True
    )
    return json.loads(out.stdout)


def test_a_traced_number_is_marked_as_a_whole_number_not_inside_a_year() -> None:
    """e2e-419: the traced 7 (2018) was marked inside "2017"."""
    text = "12 in calendar year 2015, 10 in 2016, 10 in 2017, 7 in 2018, and 6 in 2019."
    trace = [{"text": "12"}, {"text": "10"}, {"text": "10"}, {"text": "7"}, {"text": "6"}]
    marked = [text[s:e] + "@" + str(s) for s, e, _ in _number_spans(text, trace)]
    expected = [
        "12@0",
        f"10@{text.index('10 in 2016')}",
        f"10@{text.index('10 in 2017')}",
        f"7@{text.index('7 in 2018')}",
        f"6@{text.index('6 in 2019')}",
    ]
    assert marked == expected


def test_a_number_is_not_marked_inside_a_longer_number() -> None:
    text = "16.5 percent in 2019, against 6 percent and 6.5 percent earlier."
    marked = [text[s:e] for s, e, _ in _number_spans(text, [{"text": "6"}, {"text": "6.5"}])]
    assert marked == ["6", "6.5"]
    spans = _number_spans(text, [{"text": "6"}])
    assert spans and text[spans[0][0] - 1] == " " and text[spans[0][1]] == " "
