"""Build the final project report: one Markdown file and its PDF from the section files.

    python scripts/build_final_report.py            # Markdown and PDF
    python scripts/build_final_report.py --no-pdf   # Markdown only

Joins `docs/milestones/final_report/NN_*.md` in order into
`docs/milestones/Final_Project_Report.md`, renders it to HTML (markdown-it, with tables) with a
print style sheet, and prints the HTML to `docs/milestones/Final_Project_Report.pdf` with headless
Chrome or Chromium (`CHROME` overrides the path). Images are referenced relative to
`docs/milestones/`. Fails when a `[FILL` marker is left in the text, unless `--allow-fill`.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
SECTIONS = ROOT / "docs" / "milestones" / "final_report"
MD_OUT = ROOT / "docs" / "milestones" / "Final_Project_Report.md"
PDF_OUT = ROOT / "docs" / "milestones" / "Final_Project_Report.pdf"
CHROMES = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "google-chrome",
    "chromium",
    "chromium-browser",
)
CSS = """
@page { size: A4; margin: 18mm 16mm 18mm 16mm; }
body { font-family: "Helvetica Neue", Arial, sans-serif; font-size: 10.5pt; line-height: 1.45;
       color: #111; }
h1 { font-size: 20pt; margin: 0 0 6pt; }
h2 { font-size: 14pt; margin: 18pt 0 6pt; border-bottom: 1px solid #bbb; padding-bottom: 2pt;
     page-break-after: avoid; }
h3 { font-size: 11.5pt; margin: 12pt 0 4pt; page-break-after: avoid; }
p, li { text-align: left; }
table { border-collapse: collapse; margin: 6pt 0 10pt; font-size: 9pt; width: 100%;
        page-break-inside: avoid; }
th, td { border: 1px solid #999; padding: 3pt 5pt; vertical-align: top; }
th { background: #eee; }
code { font-family: Menlo, Consolas, monospace; font-size: 8.8pt; }
pre { background: #f4f4f4; padding: 6pt; font-size: 8.3pt; white-space: pre-wrap;
      page-break-inside: avoid; }
img { max-width: 100%; page-break-inside: avoid; }
hr { border: 0; border-top: 1px solid #ccc; }
.section-break { page-break-before: always; }
"""


def build_markdown() -> str:
    """The section files joined in order, each starting on a new page in the PDF."""
    files = sorted(p for p in SECTIONS.glob("[0-9][0-9]_*.md"))
    if not files:
        sys.exit(f"no section files in {SECTIONS}")
    parts = [p.read_text(encoding="utf-8").strip() + "\n" for p in files]
    return "\n\n".join(parts)


def render_html(markdown: str) -> str:
    """HTML with the print style; images resolved against docs/milestones/."""
    body = MarkdownIt("commonmark", {"html": False}).enable("table").render(markdown)
    base = (ROOT / "docs" / "milestones").as_uri() + "/"
    title = re.search(r"^# (.+)$", markdown, flags=re.MULTILINE)
    name = title.group(1) if title else "Final Project Report"
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        f"<base href='{base}'><title>{name}</title><style>{CSS}</style></head>"
        f"<body>{body}</body></html>"
    )


def chrome() -> str:
    """Path of a Chrome or Chromium executable."""
    for candidate in (os.environ.get("CHROME"), *CHROMES):
        if candidate and (Path(candidate).exists() or shutil.which(candidate)):
            return candidate
    sys.exit("Chrome or Chromium not found; set CHROME")


def main() -> int:
    """Write the Markdown, then the PDF."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--no-pdf", action="store_true")
    parser.add_argument("--allow-fill", action="store_true")
    args = parser.parse_args()
    markdown = build_markdown()
    left = re.findall(r"\[FILL[^\]]*\]", markdown)
    if left and not args.allow_fill:
        print(f"{len(left)} [FILL] markers left, for example: {left[0][:80]}")
        return 1
    MD_OUT.write_text(markdown, encoding="utf-8")
    print(f"wrote {MD_OUT.relative_to(ROOT)} ({len(markdown.split())} words)")
    if args.no_pdf:
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        html = Path(tmp) / "report.html"
        html.write_text(render_html(markdown), encoding="utf-8")
        subprocess.run(  # noqa: S603 - fixed arguments, local file
            [
                chrome(),
                "--headless=new",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--user-data-dir={Path(tmp) / 'profile'}",
                f"--print-to-pdf={PDF_OUT}",
                html.as_uri(),
            ],
            check=True,
            capture_output=True,
        )
    print(f"wrote {PDF_OUT.relative_to(ROOT)} ({PDF_OUT.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
