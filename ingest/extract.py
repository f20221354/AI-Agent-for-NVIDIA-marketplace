"""Step 1: read one datasheet PDF into raw text pieces with page numbers.

Layout this relies on (true for all 20 datasheets):
  - title: the largest font on page 1
  - description: the paragraph between the title and the "Specifications" heading
  - spec table: 3 columns, "Spec type | Attribute | Value", header row repeated on every page
  - a table row starts with a word in the "Spec type" column; a line without one
    is a wrapped continuation of the row above
  - footer: "Page N" in a small font
No LLM or AI model is used: only word positions and font sizes from pdfplumber.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pdfplumber

HEADER_WORDS = ("Spec", "Attribute", "Value")
FOOTER_RE = re.compile(r"^Page \d+$")
LINE_TOLERANCE = 2.0  # points: words whose tops differ by less than this are on one line


@dataclass
class SpecRow:
    spec_type: str
    attribute: str
    value: str
    page: int


@dataclass
class RawDatasheet:
    file: str
    page_count: int
    title: str = ""
    description: str = ""
    description_page: int = 1
    rows: list[SpecRow] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _group_lines(words: list[dict]) -> list[list[dict]]:
    lines: list[list[dict]] = []
    for w in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if lines and abs(lines[-1][0]["top"] - w["top"]) <= LINE_TOLERANCE:
            lines[-1].append(w)
        else:
            lines.append([w])
    return [sorted(line, key=lambda w: w["x0"]) for line in lines]


def _text(words: list[dict]) -> str:
    return " ".join(w["text"] for w in words).strip()


def _is_bold(words: list[dict]) -> bool:
    return all("Bold" in w["fontname"] for w in words)


def extract_datasheet(path: Path) -> RawDatasheet:
    with pdfplumber.open(path) as pdf:
        sheet = RawDatasheet(file=path.name, page_count=len(pdf.pages))
        columns: tuple[float, float] | None = None  # x where "Attribute" and "Value" start
        in_table = False
        title_size = None
        desc_parts: list[str] = []

        for page_no, page in enumerate(pdf.pages, start=1):
            words = page.extract_words(extra_attrs=["size", "fontname"])
            if page_no == 1 and words:
                title_size = max(w["size"] for w in words)

            for line in _group_lines(words):
                text = _text(line)
                size = max(w["size"] for w in line)

                if FOOTER_RE.match(text):
                    continue

                # header row: "Spec type | Attribute | Value" (bold) -> column positions
                first_words = [w["text"] for w in line]
                if _is_bold(line) and all(h in first_words for h in HEADER_WORDS):
                    attr_x = next(w["x0"] for w in line if w["text"] == "Attribute")
                    value_x = next(w["x0"] for w in line if w["text"] == "Value")
                    columns = (attr_x, value_x)
                    in_table = True
                    continue

                if not in_table:
                    if page_no == 1 and title_size and size >= title_size - 0.5:
                        sheet.title = f"{sheet.title} {text}".strip()
                    elif _is_bold(line) and text.lower() == "specifications":
                        continue
                    elif sheet.title:
                        desc_parts.append(text)
                        sheet.description_page = page_no
                    continue

                # table body
                attr_x, value_x = columns
                spec = [w for w in line if w["x0"] < attr_x - 2]
                attr = [w for w in line if attr_x - 2 <= w["x0"] < value_x - 2]
                val = [w for w in line if w["x0"] >= value_x - 2]
                if spec:
                    sheet.rows.append(SpecRow(_text(spec), _text(attr), _text(val), page_no))
                elif sheet.rows:  # wrapped continuation of the previous row
                    prev = sheet.rows[-1]
                    if attr:
                        prev.attribute = f"{prev.attribute} {_text(attr)}".strip()
                    if val:
                        prev.value = f"{prev.value} {_text(val)}".strip()
                else:
                    sheet.warnings.append(f"p{page_no}: text before first table row ignored: {text!r}")

        sheet.description = " ".join(desc_parts)
        if not sheet.title:
            sheet.warnings.append("no title found")
        if not sheet.rows:
            sheet.warnings.append("no spec table found (layout not recognised)")
        return sheet
