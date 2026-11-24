"""
soil/_shared/audit_sheet.py
Kalli A. Hale | November 2026 | rewildingCities

The layout of an audit sheet: a sheet where Kalli gives a verdict on
something a model wrote, row by row (D-420). The parse audit (did the parser
read the raw answer right?) and the knowledge read (does what the model
remembers match the record?) are both audit sheets.

AN AUDIT SHEET IS NEVER A CODING SHEET. A coding sheet refuses to show a
model's answers (D-411), because there the coder answers the codebook
herself. An audit sheet exists to show them: the verdict is about the
model's words, not about the comment. So the two never share a kind, a tab
or a reader, and read_coding_sheet refuses an audit sheet by its kind.

A sheet is an .xlsx with three tabs:

  audit       one row per thing judged: grey columns written by the
              primitive (never edited), then verdict and notes
  values      every verdict a row may take
  sheet_info  how the sheet was written, and its kind

Each row's check names which verdicts it may take, so one dropdown offers
the union and the reader refuses a verdict its check does not allow, with
the cell named. A blank verdict is a row not yet judged: left out of every
rate, and counted.
"""
from datetime import datetime, timezone

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

AUDIT, VALUES, INFO = "audit", "values", "sheet_info"
CODER_COLUMNS = ("verdict", "notes")
LOCKED = PatternFill("solid", fgColor="EEEEEE")
BOLD = Font(bold=True)


class AuditSheetRefused(ValueError):
    def __init__(self, problems):
        self.problems = problems
        super().__init__(f"{len(problems)} problem(s) in the audit sheet:\n  " + "\n  ".join(problems[:200]))


def _text(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


def build(kind, version, columns, rows, verdicts, facts, widths=None, wrap=()):
    """an audit sheet. columns are the grey columns, in order, and must hold
    check; verdicts maps each check to the verdicts it allows. ~"""
    if "check" not in columns:
        raise ValueError("an audit sheet needs a check column")
    every = []
    for vs in verdicts.values():
        every += [v for v in vs if v not in every]
    wb = Workbook()
    ws = wb.active
    ws.title = AUDIT
    head = list(columns) + list(CODER_COLUMNS)
    ws.append(head)
    for c in range(1, len(head) + 1):
        ws.cell(row=1, column=c).font = BOLD
    for r in rows:
        ws.append([_text(r.get(k, "")) for k in columns] + [_text(r.get(k, "")) for k in CODER_COLUMNS])
    n = len(rows) + 1
    for row in ws.iter_rows(min_row=2, max_row=n):
        for cell in row:
            cell.number_format = "@"
            if cell.column <= len(columns):
                cell.fill = LOCKED
            if head[cell.column - 1] in wrap:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
    for k, wdt in (widths or {}).items():
        if k in head:
            ws.column_dimensions[get_column_letter(head.index(k) + 1)].width = wdt
    ws.freeze_panes = "B2"

    vs = wb.create_sheet(VALUES)
    vs.cell(row=1, column=1, value="verdict").font = BOLD
    for i, v in enumerate(every, 2):
        vs.cell(row=i, column=1, value=v).number_format = "@"
    vs.cell(row=1, column=2, value="check").font = BOLD
    vs.cell(row=1, column=3, value="allows").font = BOLD
    for i, (check, allowed) in enumerate(verdicts.items(), 2):
        vs.cell(row=i, column=2, value=check)
        vs.cell(row=i, column=3, value=", ".join(allowed))
    vs.column_dimensions["A"].width = 28
    vs.column_dimensions["C"].width = 70
    col = get_column_letter(head.index("verdict") + 1)
    dv = DataValidation(type="list", formula1=f"{VALUES}!$A$2:$A${max(len(every), 1) + 1}", allow_blank=True,
                        showErrorMessage=True, error="Choose a verdict from the list", errorTitle="Not a verdict")
    ws.add_data_validation(dv)
    dv.add(f"{col}2:{col}{max(n, 2)}")

    info = wb.create_sheet(INFO)
    for k, v in [("sheet_kind", kind), ("sheet_version", version),
                 ("written_at", datetime.now(timezone.utc).isoformat(timespec="seconds"))] + list(facts):
        info.append([k, _text(v)])
        info.cell(row=info.max_row, column=2).number_format = "@"
    info.column_dimensions["A"].width = 18
    info.column_dimensions["B"].width = 110
    return wb


def read(path, kind, verdicts, key="audit_row"):
    """an audit sheet -> (rows, info), or AuditSheetRefused naming every bad
    cell. rows keep every column; a blank verdict stays blank. ~"""
    wb = load_workbook(path, data_only=True)
    missing = [t for t in (AUDIT, INFO) if t not in wb.sheetnames]
    if missing:
        raise AuditSheetRefused([f"the sheet has no {t} tab" for t in missing])
    info = {_text(r[0]): _text(r[1]) for r in wb[INFO].iter_rows(values_only=True) if r and r[0]}
    if info.get("sheet_kind") != kind:
        raise AuditSheetRefused([f"{INFO}: this is a {info.get('sheet_kind') or 'unknown'} sheet, not a {kind}"])
    table = list(wb[AUDIT].iter_rows(values_only=True))
    head = [_text(h) for h in table[0]] if table else []
    need = [key, "check", "verdict"]
    gone = [c for c in need if c not in head]
    if gone:
        raise AuditSheetRefused([f"{AUDIT}: the column {c} is missing" for c in gone])
    vcol = get_column_letter(head.index("verdict") + 1)
    problems, rows, seen = [], [], set()
    for n, vals in enumerate(table[1:], 2):
        r = dict(zip(head, [_text(v) for v in vals] + [""] * (len(head) - len(vals))))
        if not r[key]:
            continue
        if r[key] in seen:
            problems.append(f"{AUDIT}!A{n}: {r[key]} is written twice")
            continue
        seen.add(r[key])
        allowed = verdicts.get(r["check"])
        if allowed is None:
            problems.append(f"{AUDIT}!A{n}: the check {r['check']!r} is not one this sheet knows")
        elif r["verdict"] and r["verdict"] not in allowed:
            problems.append(f"{AUDIT}!{vcol}{n}: {r['verdict']!r} is not a verdict for {r['check']} "
                            f"({', '.join(allowed)})")
        rows.append(r)
    if problems:
        raise AuditSheetRefused(problems)
    return rows, info
