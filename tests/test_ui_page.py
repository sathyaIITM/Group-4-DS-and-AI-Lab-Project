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
