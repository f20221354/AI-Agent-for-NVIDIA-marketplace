"""Web API for the Vercel deployment: the same pipeline and agent as the command line and the Streamlit app.

Stateless by design (serverless instances come and go):
- Chat: the browser sends the conversation so far; the agent replays it (sub-millisecond per turn) to rebuild
  its memory, then answers the new question.
- Uploaded catalogs: the browser keeps the Excel file it got from /api/ingest and sends it back with each
  question. Nothing a visitor uploads is stored or shown to anyone else.
"""
import base64
import hashlib
import html
import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fastapi import APIRouter, FastAPI, File, HTTPException, UploadFile  # noqa: E402
from fastapi.responses import FileResponse, JSONResponse, Response  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

import agent.ask as agent  # noqa: E402
from agent.examples import EXAMPLES  # noqa: E402
from agent import persona  # noqa: E402
from agent.voice import render  # noqa: E402
from ingest.__main__ import run as run_pipeline  # noqa: E402

SAMPLES = ROOT / "datasheets"
SAMPLE_CATALOG = ROOT / "excel_output" / "nvidia_marketplace_catalog.xlsx"
METRICS = ROOT / "research" / "metrics.json"
QA_WORKBOOK = ROOT / "excel_output" / "question_answers.xlsx"            # python -m evaluation.export_answers
QUESTION_MAP = ROOT / "excel_output" / "NVIDIA_Marketplace_Question_Map.pdf"
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
TMP = Path(tempfile.gettempdir())
MAX_UPLOAD = 4 * 1024 * 1024          # Vercel caps a request body at 4.5 MB
KEY_COLUMNS = ["display_name", "category", "ai_tops", "ai_tops_super", "memory_gb", "power_min_w", "power_max_w",
               "operating_temp_min_c", "operating_temp_max_c", "camera_inputs_total", "cellular", "weight_g",
               "lifecycle_status", "source_file"]
STATUS_LABEL = {"answered": "✅ Answered from the catalog", "partial": "🟡 Partly answered: some values not stated",
                "not_in_data": "⛔ Not stated in the datasheets", "clarify": "❓ Needs a clarification",
                "out_of_scope": "🚫 Outside the catalog", "unrouted": "❔ Not understood"}
BUILD = hashlib.sha1(b"".join(p.read_bytes() for p in sorted([*ROOT.glob("agent/*.py"), *ROOT.glob("ingest/*.py"),
                                                               Path(__file__)]))).hexdigest()[:7]

app = FastAPI(title="NVIDIA Marketplace catalog API", docs_url=None, redoc_url=None)
api = APIRouter()


def md_to_html(text):
    """The small markdown subset the agent writes: paragraphs, - bullets, 1. lists, > quote blocks, **bold**, _italic_."""
    def inline(s):
        s = html.escape(s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        return re.sub(r"(?<![\w])_(.+?)_(?![\w])", r"<em>\1</em>", s)
    out, mode = [], None
    for line in text.splitlines():
        kind = ("blockquote" if line.startswith(">") else "ul" if line.lstrip().startswith("- ")
                else "ol" if re.match(r"\s*\d+\. ", line) else None)
        if kind != mode:
            if mode:
                out.append(f"</{mode}>")
            if kind:
                out.append(f"<{kind}>")
            mode = kind
        if kind == "blockquote":
            if line.lstrip("> ").strip():
                out.append(f"<p>{inline(line.lstrip('> '))}</p>")
        elif kind:
            item = re.sub(r"^\s*(- |\d+\. )", "", line)
            out.append(f"<li>{inline(item)}</li>")
        elif line.strip():
            out.append(f"<p>{inline(line)}</p>")
    if mode:
        out.append(f"</{mode}>")
    return "\n".join(out)


def clean(v):
    if v is None or v != v:
        return None
    if isinstance(v, float) and v.is_integer():
        return int(v)
    return v


@api.get("/health")
def health():
    return {"ok": True, "build": BUILD}


@api.get("/examples")
def examples():
    return {"examples": EXAMPLES, "build": BUILD, "samples": len(list(SAMPLES.glob("*.pdf")))}


@api.get("/metrics")
def metrics():
    if not METRICS.exists():
        raise HTTPException(404, "No metrics computed yet")
    return JSONResponse(json.loads(METRICS.read_text()))


@api.get("/question-answers")
def question_answers():
    """The 104 Question Map questions and every synthetic test set, with the assistant's actual answers."""
    return FileResponse(QA_WORKBOOK, filename="question_answers.xlsx", media_type=XLSX)


@api.get("/question-map")
def question_map():
    return FileResponse(QUESTION_MAP, filename="NVIDIA_Marketplace_Question_Map.pdf", media_type="application/pdf")


class Turn(BaseModel):
    question: str = Field(max_length=1000)
    status: str = Field(default="", max_length=100)
    answer: str = Field(default="", max_length=20000)
    raw: str = Field(default="", max_length=20000)


class Transcript(BaseModel):
    turns: list[Turn] = Field(max_length=200)
    catalog: str = Field(default="", max_length=200)


@api.post("/export-chat")
def export_chat(body: Transcript):
    """This visitor's own conversation as an Excel file. Built from what the page sends; nothing is stored."""
    from io import BytesIO
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font
    wb = Workbook()
    ws = wb.active
    ws.title = "Conversation"
    ws.append(["#", "Question", "Status", "Answer (as shown in the app)", "Raw cited output (column = value [file p.N])"])
    for c in ws[1]:
        c.font = Font(bold=True)
    for i, t in enumerate(body.turns, 1):
        ws.append([i, t.question, t.status, t.answer, t.raw])
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for col, w in zip("ABCDE", (5, 50, 30, 90, 70)):
        ws.column_dimensions[col].width = w
    info = wb.create_sheet("About")
    for line in (["NVIDIA Marketplace catalog assistant: exported conversation"],
                 [f"Catalog: {body.catalog or '20 sample datasheets (pre-built)'}"],
                 [f"App build: {BUILD}. Rule-based assistant, no language model; every value cites its datasheet page."]):
        info.append(line)
    info.column_dimensions["A"].width = 110
    buf = BytesIO()
    wb.save(buf)
    return Response(buf.getvalue(), media_type=XLSX,
                    headers={"Content-Disposition": 'attachment; filename="catalog_conversation.xlsx"'})


@api.get("/sample-catalog")
def sample_catalog():
    return FileResponse(SAMPLE_CATALOG, filename="nvidia_marketplace_catalog.xlsx",
                        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


def build(in_dir, label):
    out = Path(tempfile.mkdtemp(dir=TMP)) / "nvidia_marketplace_catalog.xlsx"
    log = []
    try:
        res = run_pipeline(in_dir, out, log=log.append)
    except FileNotFoundError as e:
        raise HTTPException(400, str(e))
    s, raws = res["summary"], res["raws"]
    sev = s["issues"]
    return {
        "label": label, "log": log,
        "summary": {"pdfs": len(raws), "products": s["products"], "spec_rows": sum(len(r.rows) for r in raws),
                    "columns": s["columns"],
                    "findings": f"{sev.get('error', 0)} / {sev.get('warning', 0)} / {sev.get('info', 0)}"},
        "files": [{"file": r.file, "pages": r.page_count, "title": r.title, "spec rows": len(r.rows),
                   "status": "⚠ " + "; ".join(r.warnings) if r.warnings else "✓ read"} for r in raws],
        "catalog": [{k: clean(p.values.get(k)) for k in KEY_COLUMNS} for p in res["products"]],
        "issues": [i.__dict__ for i in res["issues"]],
        "excel_b64": base64.b64encode(out.read_bytes()).decode(),
        "run_log": Path(res["log_file"]).read_text(encoding="utf-8"),
    }


@api.post("/ingest/samples")
def ingest_samples():
    return build(SAMPLES, f"{len(list(SAMPLES.glob('*.pdf')))} sample datasheets")


@api.post("/ingest")
async def ingest(files: list[UploadFile] = File(...)):
    in_dir = Path(tempfile.mkdtemp(dir=TMP)) / "pdfs"
    in_dir.mkdir()
    total = 0
    for f in files:
        data = await f.read()
        total += len(data)
        if total > MAX_UPLOAD:
            raise HTTPException(413, "Uploads are limited to 4 MB per run on this host. Upload fewer PDFs at a time.")
        if not data.startswith(b"%PDF"):
            raise HTTPException(400, f"{f.filename} is not a PDF")
        (in_dir / Path(f.filename or "upload.pdf").name).write_bytes(data)
    return build(in_dir, "uploaded PDFs")


class Ask(BaseModel):
    question: str = Field(max_length=1000)
    history: list[str] = Field(default_factory=list, max_length=30)
    catalog_b64: str | None = None
    persona: str = Field(default="engineer", max_length=20)     # engineer | sales | director | beginner


@api.post("/ask")
def ask(body: Ask):
    path = None
    if body.catalog_b64:                                  # this visitor's own catalog
        data = base64.b64decode(body.catalog_b64)
        path = TMP / f"catalog_{hashlib.sha1(data).hexdigest()[:16]}.xlsx"
        if not path.exists():
            path.write_bytes(data)
    history = [h[:1000] for h in body.history][-30:]
    with agent.LOCK:                                      # switch catalog + replay memory + answer, atomically
        if agent.CURRENT != (str(path) if path else None):
            agent.use_catalog(path)
        conv, session = agent.chat(history + [body.question])
    a = conv[-1][1]
    shown = persona.adapt(body.persona, body.question, a, render(body.question, a))
    return {"status": a.status, "label": STATUS_LABEL.get(a.status, a.status), "tools": a.tools,
            "html": md_to_html(shown), "raw": a.text if shown != a.text else None, "memory": session.summary(),
            "text": re.sub(r"\*\*|(?<!\w)_(?=\S)|(?<=\S)_(?!\w)", "", shown).strip()}


@app.get("/", include_in_schema=False)
def page():
    """The web page. On Vercel the CDN serves public/ directly; this route covers local runs and framework routing."""
    return FileResponse(ROOT / "public" / "index.html", media_type="text/html")


app.include_router(api, prefix="/api")
app.include_router(api)                                   # also without the prefix, whichever path the platform passes
