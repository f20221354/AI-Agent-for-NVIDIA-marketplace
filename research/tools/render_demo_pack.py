"""Render DEMO_PACK.md to DEMO_PACK.pdf with Chrome headless (no extra packages).

Run:  python research/tools/render_demo_pack.py
Handles the markdown the pack uses: headings, tables, bullet/numbered lists, bold, italics, code, rules.
"""
import html
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC, HTML, PDF = ROOT / "DEMO_PACK.md", ROOT / "research" / "tools" / "demo_pack.html", ROOT / "DEMO_PACK.pdf"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", t)
    t = re.sub(r"(?<![\w/])_([^_<>]+)_(?!\w)", r"<em>\1</em>", t)   # _italic_ (not snake_case or paths)
    # links: [text](https://...) and bare https:// addresses become clickable in the PDF
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', t)
    t = re.sub(r'(?<!href=")(?<![">])(https?://[^\s<)]+[^\s<).,;:])', r'<a href="\1">\1</a>', t)
    return t


def convert(md):
    out, lines, i = [], md.splitlines(), 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            head, body = rows[0], [r for r in rows[1:] if not all(re.fullmatch(r":?-+:?", c) for c in r)]
            out.append("<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body)
                       + "</tbody></table>")
            continue
        if line.startswith(">"):
            quoted = []         # a "> " block: render its inside as markdown, inside a quote box
            while i < len(lines) and lines[i].startswith(">"):
                quoted.append(re.sub(r"^> ?", "", lines[i]))
                i += 1
            out.append("<blockquote>" + convert("\n".join(quoted)) + "</blockquote>")
            continue
        if m := re.match(r"(#{1,4}) (.*)", line):
            n = len(m.group(1))
            out.append(f"<h{n}>{inline(m.group(2))}</h{n}>")
        elif line.strip() == "---":
            out.append("<hr>")
        elif re.match(r"\s*(- |\d+\. )", line):
            tag = "ol" if re.match(r"\s*\d+\. ", line) else "ul"
            items = []          # top-level items; indented "- " lines become a nested list
            while i < len(lines) and re.match(r"\s*(- |\d+\. )", lines[i]):
                text = inline(re.sub(r"^\s*(- |\d+\. )", "", lines[i]))
                if lines[i].startswith((" ", "\t")) and items:
                    items[-1] += f"<li>{text}</li>" if items[-1].endswith("</li>") else f"<ul><li>{text}</li>"
                else:
                    if items and "<ul><li>" in items[-1] and not items[-1].endswith("</ul>"):
                        items[-1] += "</ul>"
                    items.append(text)
                i += 1
            if items and "<ul><li>" in items[-1] and not items[-1].endswith("</ul>"):
                items[-1] += "</ul>"
            start = re.match(r"\s*(\d+)\.", line)
            attr = f' start="{start.group(1)}"' if tag == "ol" and start else ""
            out.append(f"<{tag}{attr}>" + "".join(f"<li>{x}</li>" for x in items) + f"</{tag}>")
            continue
        elif line.strip():
            para = [line]
            while i + 1 < len(lines) and lines[i + 1].strip() and not re.match(r"(#|\||- |\d+\. |---|>)", lines[i + 1]):
                i += 1
                para.append(lines[i])
            out.append("<p>" + "<br>".join(inline(p) for p in para) + "</p>")
        i += 1
    return "\n".join(out)


CSS = """
@page { size: A4; margin: 14mm 13mm; }
body { font: 10pt/1.42 -apple-system, "Helvetica Neue", Arial, sans-serif; color: #1d1d1f; }
h1 { font-size: 19pt; margin: 0 0 6pt; color: #0b3d2e; }
h2 { page-break-after: avoid; break-after: avoid; font-size: 13.5pt; margin: 16pt 0 6pt; color: #0b3d2e; border-bottom: 1.5px solid #76b900; padding-bottom: 2pt; }
h3 { font-size: 11pt; margin: 12pt 0 4pt; page-break-after: avoid; }
table { border-collapse: collapse; width: 100%; margin: 5pt 0 8pt; font-size: 8.8pt; page-break-inside: avoid; }
th { background: #eef5e4; text-align: left; }
th, td { border: 1px solid #c9d3c0; padding: 3pt 5pt; vertical-align: top; }
blockquote { margin: 4pt 0 6pt; padding: 3pt 8pt; border-left: 3pt solid #76b900; background: #f6f8f2; }
blockquote p, blockquote ul { margin: 2pt 0; }
blockquote ul { padding-left: 14pt; }
code { font: 8.6pt Menlo, monospace; background: #f3f3f3; padding: 0 2pt; border-radius: 2pt; }
hr { border: 0; border-top: 1px solid #ddd; margin: 10pt 0; }
p { margin: 4pt 0; } ul, ol { margin: 3pt 0 6pt 16pt; padding: 0; } li { margin: 1.5pt 0; }
"""

if __name__ == "__main__":
    body = convert(SRC.read_text())
    HTML.write_text(f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Demo Pack</title><style>{CSS}</style></head>"
                    f"<body>{body}</body></html>")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={PDF}",
                    HTML.as_uri()], capture_output=True, timeout=120)
    print(f"wrote {PDF} ({PDF.stat().st_size // 1024} KB)")
