"""Render report/final_report.md to report/final_report.pdf (Markdown -> HTML -> headless Chrome).

    .venv/bin/python scripts/export_report.py
"""
import subprocess
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
CSS = """
@page { size: Letter; margin: 0.55in 0.65in 0.55in 0.65in; }
body { font-family: Georgia, 'Times New Roman', serif; font-size: 9.6pt; line-height: 1.28; color: #111; }
h1 { font-size: 18pt; margin: 0 0 4pt; } h2 { font-size: 12.5pt; margin: 11pt 0 3pt; border-bottom: 1px solid #ccc; }
h3 { font-size: 10.5pt; margin: 8pt 0 2pt; } p { margin: 4pt 0 6pt; text-align: justify; }
table { border-collapse: collapse; margin: 6pt 0 10pt; font-size: 8.3pt; width: 100%; page-break-inside: avoid; }
th, td { border: 1px solid #bbb; padding: 2pt 5pt; text-align: left; vertical-align: top; } th { background: #f0f0f0; }
img { display: block; max-width: 55%; margin: 4pt auto; page-break-inside: avoid; }
code { font-family: Menlo, monospace; font-size: 8.5pt; } pre { background: #f6f6f6; padding: 6pt; font-size: 8pt; white-space: pre-wrap; }
li { margin: 1pt 0; } ul, ol { margin: 3pt 0 5pt; padding-left: 18pt; }
"""


def normalise_lists(md: str) -> str:
    """Python-Markdown needs a blank line before a list and 4-space nesting (GitHub accepts 2)."""
    out, prev = [], ""
    for line in md.splitlines():
        stripped = line.lstrip(" ")
        indent = len(line) - len(stripped)
        is_item = stripped[:2] in ("- ", "* ") or (stripped[:1].isdigit() and ". " in stripped[:4])
        if is_item:
            line = " " * (indent * 2) + stripped
            if prev.strip() and not prev.lstrip(" ")[:2] in ("- ", "* ") and not (
                    prev.lstrip(" ")[:1].isdigit() and ". " in prev.lstrip(" ")[:4]) and not prev.startswith(" "):
                out.append("")
        out.append(line)
        prev = line
    return "\n".join(out)


def main():
    md = normalise_lists((ROOT / "report" / "final_report.md").read_text())
    body = markdown.markdown(md, extensions=["tables", "fenced_code", "sane_lists"])
    html = f"<!doctype html><html><head><meta charset='utf-8'><title>Final report</title><style>{CSS}</style></head><body>{body}</body></html>"
    out_html = ROOT / "report" / "final_report.html"
    out_html.write_text(html)  # image paths (../figures/...) resolve relative to report/
    pdf = ROOT / "report" / "final_report.pdf"
    r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                        "--allow-file-access-from-files", f"--print-to-pdf={pdf}", out_html.as_uri()],
                       capture_output=True, text=True, timeout=180)
    if not pdf.exists():
        sys.exit(f"PDF export failed: {r.stderr[-500:]}")
    print(f"wrote {pdf.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
