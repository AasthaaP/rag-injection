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
@page { size: Letter; margin: 0.75in 0.8in 0.75in 0.8in; }
body { font-family: Georgia, 'Times New Roman', serif; font-size: 10.5pt; line-height: 1.36; color: #111; }
h1 { font-size: 18pt; margin: 0 0 4pt; } h2 { font-size: 13pt; margin: 14pt 0 4pt; border-bottom: 1px solid #bbb; }
h3 { font-size: 11pt; margin: 10pt 0 3pt; } p { margin: 4pt 0 6pt; text-align: justify; }
h2, h3 { page-break-after: avoid; }
table { border-collapse: collapse; margin: 6pt 0 10pt; font-size: 9pt; width: 100%; }
tr { page-break-inside: avoid; } thead { display: table-header-group; }
th, td { border: 1px solid #aaa; padding: 2.5pt 5pt; text-align: left; vertical-align: top; } th { background: #eee; }
code { font-family: Menlo, monospace; font-size: 8.8pt; } pre { background: #f6f6f6; padding: 6pt; font-size: 8.5pt; white-space: pre-wrap; }
li { margin: 1.5pt 0; } ul, ol { margin: 3pt 0 6pt; padding-left: 18pt; }
figure { margin: 10pt 0 10pt; page-break-inside: avoid; text-align: center; }
figure img { display: block; margin: 0 auto 4pt; }
figcaption { font-size: 9.3pt; line-height: 1.3; text-align: left; color: #222; font-style: italic; }
figcaption b { font-style: normal; }
.key { border: 1.2px solid #333; border-left: 5px solid #333; background: #f2f2f2; padding: 6pt 9pt; margin: 8pt 0 12pt;
       page-break-inside: avoid; }
.title-page { page-break-after: always; text-align: center; padding-top: 1.6in; }
.tp-kind { font-size: 12pt; letter-spacing: 2pt; text-transform: uppercase; color: #444; text-align: center; }
.tp-title { font-size: 24pt; line-height: 1.2; margin: 6pt 0 26pt; }
.tp-author { font-size: 13pt; text-align: center; margin: 2pt; } .tp-course { font-size: 11.5pt; text-align: center; margin: 2pt; }
.tp-repo { font-size: 10.5pt; text-align: center; margin: 14pt 0 34pt; }
.abstract { text-align: left; border-top: 1px solid #999; border-bottom: 1px solid #999; padding: 8pt 0; }
.pagebreak { page-break-before: always; }
a { color: #111; }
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
