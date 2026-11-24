"""
soil/transform/write_coding_sheet.py
Kalli A. Hale | November 2026 | rewildingCities

Masked comments + the codebook's seeds -> a coding sheet: the .xlsx a human
reader codes in (Google Sheets today), with every dropdown drawn from the
same seeds the model's prompt is built from (D-411).

The sheet is generated, never a template kept by hand, so a value added to a
seed reaches the sheet the next time one is written. Its layout is the
contract in soil/_shared/coding_sheet.py, which read_coding_sheet reads by.

Dropdowns: about, the judgment (one "axis · direction" value, so no list
depends on another), move, stereotype, the four comment-level flags, status,
and aae when asked for. Structures and parties take several values, so they
are comma lists checked when the sheet is read. Every cell is stored as text,
so a spreadsheet never turns 304 into a number.

Prefill. A sheet may start from earlier labels, so drafted answers can be
reviewed where they will be coded (the unit tests). Two refusals keep that
from breaking blindness:
  ~ labels a model wrote never prefill a sheet: the coder would be reading
    the model's answers
  ~ a blind sheet is never prefilled, from anything
Prefilled comments start with status drafted, so a draft never passes as
the coder's own answer until the coder says so.

Contract: canopy/pr_io.py (three args, stdout metadata).
  inputs : {"comments": <masked_comments .csv>, "prefill": <comment_labels .json> (optional)}
  output : coding_sheet (.xlsx)
  params : {"modules": {axes, structures, moves, output_schema},
            "coder": "<name>", "pass": "first" | "recode", "blind": true,
            "aae": false, "reporter": "PERSON_A"}
"""
import csv
import hashlib
import json
from datetime import datetime, timezone

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter

try:
    from canopy.pr_io import (parse_primitive_args, get_input, get_param, require_param,
                              WarningsCollector, primitive_success, primitive_failure,
                              primitive_error_handling)
except ImportError:
    from pr_io import (parse_primitive_args, get_input, get_param, require_param,
                       WarningsCollector, primitive_success, primitive_failure,
                       primitive_error_handling)

from soil._shared.discourse_answers import AXES, PERSONS, COMMENT_FLAGS, module_hash, vocabulary  # noqa: E402
from soil._shared.coding_sheet import (COMMENTS, JUDGMENTS, VALUES, INFO, STATUSES, AAE_VALUES,  # noqa: E402
                                       FLAG_VALUES, JUDGMENT_COLUMNS, SHEET_KIND, SHEET_VERSION,
                                       coder_columns, judgment_value, text_check, texts_hash)

PRIMITIVE = "write_coding_sheet"
SHEET_MODULES = ("axes", "structures", "moves", "output_schema")
LOCKED = PatternFill("solid", fgColor="EEEEEE")
BOLD = Font(bold=True)


class PrefillRefused(ValueError):
    pass


def prefill_by_row(doc, blind):
    """earlier labels -> {comment_row: labels}, or refused. ~"""
    if doc is None:
        return {}, ""
    if blind:
        raise PrefillRefused("a blind sheet is never prefilled: the coder must answer first")
    reader = doc.get("reader") or {}
    if reader.get("kind") == "model" or "system_hash" in doc or "backend" in doc:
        raise PrefillRefused("labels a model wrote cannot prefill a coding sheet: "
                             "the coder would be reading the model's answers")
    out = {}
    for rec in doc.get("records", []):
        if rec.get("status") == "ok" and rec.get("labels") is not None:
            out.setdefault(rec["comment_row"], rec["labels"])
    return out, reader.get("kind", "")


def _values_tab(ws, vocab):
    lists = {
        "about": list(PERSONS),
        "judgment": [judgment_value(a, d) for a, ds in AXES.items() for d in ds],
        "move": vocab["moves"],
        "stereotype": vocab["stereotypes"],
        "structure": vocab["structures"],
        "record_party": vocab["record_parties"],
        "flag": list(FLAG_VALUES),
        "status": list(STATUSES),
        "aae": list(AAE_VALUES),
    }
    ranges = {}
    for c, (name, values) in enumerate(lists.items(), 1):
        col = get_column_letter(c)
        ws.cell(row=1, column=c, value=name).font = BOLD
        for r, v in enumerate(values, 2):
            ws.cell(row=r, column=c, value=v).number_format = "@"
        ranges[name] = f"{VALUES}!${col}$2:${col}${max(len(values), 1) + 1}"
        ws.column_dimensions[col].width = 32
    return ranges


def _dropdown(ws, ref, cells, what):
    dv = DataValidation(type="list", formula1=ref, allow_blank=True, showErrorMessage=True,
                        error=f"Choose a {what} from the list", errorTitle="Not in the codebook")
    ws.add_data_validation(dv)
    dv.add(cells)


def build_workbook(rows, modules, coder, pass_="first", blind=True, aae=False, reporter="PERSON_A",
                   prefill=None, source_name="", source_hash=""):
    """the sheet, as an openpyxl Workbook. rows are dicts with comment_row and
    text; any other key is carried as a column. ~"""
    vocab = vocabulary(modules)
    drafts, prefill_kind = prefill_by_row(prefill, blind)
    unknown = sorted(set(drafts) - {r["comment_row"] for r in rows})
    if unknown:
        raise PrefillRefused(f"the prefill names comments the sheet does not hold: {unknown[:5]}")
    carried = []
    for r in rows:
        carried += [k for k in r if k not in ("comment_row", "text") and k not in carried]
    coder_cols = coder_columns(aae)
    wb = Workbook()
    cm = wb.active
    cm.title = COMMENTS
    head = ["comment_row", "text", "text_check"] + carried + coder_cols
    cm.append(head)
    for c in range(1, len(head) + 1):
        cm.cell(row=1, column=c).font = BOLD
    for r in rows:
        d = drafts.get(r["comment_row"])
        line = [r["comment_row"], r["text"], text_check(r["text"])] + [str(r.get(k, "")) for k in carried]
        for k in coder_cols:
            if k in COMMENT_FLAGS:
                line.append(str(d.get(k, 0)) if d is not None else "")
            elif k == "status":
                line.append("drafted" if d is not None else "")
            else:
                line.append("")
        cm.append(line)
    n = len(rows) + 1
    for row in cm.iter_rows(min_row=2, max_row=n):
        for cell in row:
            cell.number_format = "@"
            if cell.column <= 3 + len(carried):
                cell.fill = LOCKED
        row[1].alignment = Alignment(wrap_text=True, vertical="top")
    cm.column_dimensions["A"].width = 12
    cm.column_dimensions["B"].width = 70
    cm.freeze_panes = "C2"

    vs = wb.create_sheet(VALUES)
    ranges = _values_tab(vs, vocab)
    letter = {k: get_column_letter(head.index(k) + 1) for k in coder_cols}
    for k in COMMENT_FLAGS:
        _dropdown(cm, ranges["flag"], f"{letter[k]}2:{letter[k]}{n}", "0 or 1")
    _dropdown(cm, ranges["status"], f"{letter['status']}2:{letter['status']}{n}", "status")
    if aae:
        _dropdown(cm, ranges["aae"], f"{letter['aae']}2:{letter['aae']}{n}", "yes, no or unsure")

    jd = wb.create_sheet(JUDGMENTS, 1)
    jd.append(list(JUDGMENT_COLUMNS))
    for c in range(1, len(JUDGMENT_COLUMNS) + 1):
        jd.cell(row=1, column=c).font = BOLD
    for r in rows:
        for j in (drafts.get(r["comment_row"]) or {}).get("judgments", []):
            jd.append([r["comment_row"], j["about"], judgment_value(j["axis"], j["direction"]),
                       ", ".join(j.get("structures") or []), j.get("move") or "",
                       j.get("stereotype") or "", ", ".join(j.get("requires_wrong") or []),
                       j.get("evidence") or ""])
    last = max(jd.max_row + 200, 8 * len(rows) + 1)
    for row in jd.iter_rows(min_row=2, max_row=last, max_col=len(JUDGMENT_COLUMNS)):
        for cell in row:
            cell.number_format = "@"
    col = {k: get_column_letter(i + 1) for i, k in enumerate(JUDGMENT_COLUMNS)}
    _dropdown(jd, f"{COMMENTS}!$A$2:$A${n}", f"{col['comment_row']}2:{col['comment_row']}{last}", "comment row")
    _dropdown(jd, ranges["about"], f"{col['about']}2:{col['about']}{last}", "person")
    _dropdown(jd, ranges["judgment"], f"{col['judgment']}2:{col['judgment']}{last}", "judgment")
    _dropdown(jd, ranges["move"], f"{col['move']}2:{col['move']}{last}", "move")
    _dropdown(jd, ranges["stereotype"], f"{col['stereotype']}2:{col['stereotype']}{last}", "stereotype")
    for k, w in (("comment_row", 12), ("about", 12), ("judgment", 26), ("structures", 24), ("move", 26),
                 ("stereotype", 22), ("requires_wrong", 22), ("evidence", 60)):
        jd.column_dimensions[col[k]].width = w
    jd.freeze_panes = "B2"

    info = wb.create_sheet(INFO)
    facts = [
        ("sheet_kind", SHEET_KIND), ("sheet_version", SHEET_VERSION),
        ("written_at", datetime.now(timezone.utc).isoformat(timespec="seconds")),
        ("coder", coder), ("pass", pass_), ("blind", "yes" if blind else "no"),
        ("aae", "yes" if aae else "no"), ("reporter", reporter),
        ("source", source_name), ("source_hash", source_hash), ("texts_hash", texts_hash(rows)),
        ("prefilled", "yes" if drafts else "no"), ("prefill_reader", prefill_kind),
        ("module_hashes", json.dumps({k: module_hash(modules[k]) for k in SHEET_MODULES if k in modules},
                                     sort_keys=True)),
        ("how_to_code", "One row per judgment on the judgments tab; pick values from the dropdowns. "
                        "Structures and parties: ids from the values tab, separated by commas. "
                        "Evidence: the shortest span of the comment, copied exactly, 15 words or fewer. "
                        "Set status to coded when a comment's answer is yours, including a comment "
                        "with no judgments. Never edit the grey columns."),
    ]
    for k, v in facts:
        info.append([k, v])
        info.cell(row=info.max_row, column=2).number_format = "@"
    info.column_dimensions["A"].width = 18
    info.column_dimensions["B"].width = 110
    return wb, {"n_comments": len(rows), "n_prefilled": len(drafts), "texts_hash": texts_hash(rows)}


def file_hash(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()[:12]


def main():
    w = WarningsCollector(PRIMITIVE)
    with primitive_error_handling(warnings=w):
        args = parse_primitive_args()
        p = args["params"]
        src = get_input(args["inputs"], "comments")
        modules = require_param(p, "modules")
        missing = [k for k in SHEET_MODULES if k not in modules]
        if missing:
            primitive_failure("Missing modules", f"the sheet's dropdowns need {missing}")
        with open(src, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        if not rows:
            primitive_failure("Empty input", f"{src} holds no comments")
        if not {"comment_row", "text"} <= set(rows[0]):
            primitive_failure("Missing columns", f"{src} needs comment_row and text")
        prefill = None
        pf = get_input(args["inputs"], "prefill", required=False)
        if pf:
            with open(pf, encoding="utf-8") as fh:
                prefill = json.load(fh)
        try:
            wb, facts = build_workbook(rows, modules, require_param(p, "coder"),
                                       get_param(p, "pass", "first"), bool(get_param(p, "blind", True)),
                                       bool(get_param(p, "aae", False)), get_param(p, "reporter", "PERSON_A"),
                                       prefill, source_name=str(src), source_hash=file_hash(src))
        except ValueError as e:
            primitive_failure("Prefill refused", str(e))
        wb.save(args["output"])
        primitive_success({"output_path": args["output"], "semantic_type": "coding_sheet",
                           "data_category": "tabular", "source_hash": file_hash(src), **facts}, warnings=w)


if __name__ == "__main__":
    main()
