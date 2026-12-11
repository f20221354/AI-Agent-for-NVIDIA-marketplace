"""Persona views of one answer: the same cited facts, arranged for the person asking.

- engineer (default): the answer unchanged.
- sales: a quote-ready line with its datasheet sources on top, then the evidence.
- director: the answer, then the risks a reviewer should notice (EOL, unstated values, datasheet conditions).
- beginner: the answer, then plain-language definitions of the spec terms it uses (from glossary.py).

A view only adds or reorders text around the answer; it never changes a value, so every persona sees the
same numbers with the same citations.
"""
import re

from agent import glossary

PERSONAS = ("engineer", "sales", "director", "beginner")
LABEL = {"engineer": "Applications engineer", "sales": "Sales", "director": "Director", "beginner": "New to Jetson"}

# answers that are already prose about the assistant, or that ask the user something, are left alone
SKIP_TOOLS = ("glossary", "clarify", "scope")
# glossary entries too general to explain in every answer that mentions them
GENERIC = {"Power modes / TDP", "Memory (RAM) / LPDDR5", "Module vs developer kit vs partner system", "Weight and size",
           "Jetson", "Edge AI / inference", "Certifications (CE, FCC, UL)", "Operating temperature", "Input voltage",
           "Ethernet, SFP/QSFP"}
SOURCE = re.compile(r"([A-Z][\w .()+\-]*? datasheet, p\.\d+(?:[–-]\d+)?)")


def _plain(md):
    return re.sub(r"\*\*|(?<!\w)_(?=\S)|(?<=\S)_(?!\w)", "", md).strip()


def _lead(shown):
    return _plain(shown.split("\n\n", 1)[0])


def _sources(shown):
    """The datasheet citations from the evidence lines ('... · Vecow EAC-2100 datasheet, p.1'), paged ones first."""
    found = []
    for line in _plain(shown).splitlines():
        if " · " not in line:
            continue
        for part in line.rsplit(" · ", 1)[1].split(";"):
            part = part.strip().rstrip(".")
            if part.endswith("datasheet") or SOURCE.fullmatch(part):
                found.append(part)
    keep = []
    for f in found:
        paged = [g for g in found if g.startswith(f + ",")]
        if f not in keep and not (not SOURCE.fullmatch(f) and paged):
            keep.append(f)
    return keep[:3]


def _sales(a, shown):
    if a.status == "not_in_data":
        return ("> **For the customer:** this isn't in the datasheets, so don't quote a figure. "
                "Ask an applications engineer to confirm.\n\n" + shown)
    src = _sources(shown)
    block = f"> **Quote-ready:** {_lead(shown)}"
    if src:
        block += "\n>\n> Source: " + "; ".join(src)
    return block + "\n\n" + shown


def _director(a, shown):
    t = (a.text + "\n" + shown).lower()
    notes = []
    if "end-of-life" in t or re.search(r"\beol\b", t):
        notes.append("An end-of-life product appears here: fine to support, but not to quote for a new design.")
    if "not stated" in t or "unknown" in t:
        notes.append("Some values aren't in the datasheets, so those products can't be confirmed. "
                     "An engineer should check before a customer relies on them.")
    if "depends on power mode" in t or "requires airflow" in t:
        notes.append("A rating comes with a datasheet condition (power mode or airflow), and the customer needs that caveat.")
    if re.search(r"\bttp\b", t):
        notes.append("A TTP figure is the module plate limit, not a room-temperature rating. "
                     "Make sure nobody quotes them as ambient.")
    if "data_quality" in t or "claims '" in t:
        notes.append("This touches a datasheet inconsistency listed in the catalog's Data_Quality sheet.")
    if a.status == "not_in_data":
        notes.append("The assistant declined to guess, which is the behaviour you want under your brand.")
    notes.append("Every number above cites its datasheet page; nothing is estimated.")
    return shown + "\n\n**What to watch (Director view):**\n" + "\n".join(f"- {n}" for n in notes)


def _beginner(q, shown):
    text = (q + "\n" + _plain(shown)).lower()
    hits = []
    for term, pat, what, _why, _cols in glossary.TERMS:
        if term in GENERIC:
            continue
        m = re.search(pat, text)
        if m:
            hits.append((m.start(), term, what))
    hits.sort()
    if not hits:
        return shown
    lines = [f"- **{term}**: {what.split('. ')[0].rstrip('.')}." for _, term, what in hits[:3]]
    return shown + "\n\n**In plain words** (general definitions, not datasheet values):\n" + "\n".join(lines)


def adapt(persona, q, a, shown):
    """Return the persona view of an already rendered answer."""
    if persona not in PERSONAS or persona == "engineer":
        return shown
    tool = a.tools[0] if a.tools else ""
    if tool.startswith("about:") or tool in SKIP_TOOLS or a.status in ("clarify", "out_of_scope", "unrouted"):
        return shown
    if persona == "sales":
        return _sales(a, shown)
    if persona == "director":
        return _director(a, shown)
    return _beginner(q, shown)
