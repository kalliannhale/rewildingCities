"""
soil/_shared/coding_sheet.py
Kalli A. Hale | November 2026 | rewildingCities

The layout of a discourse coding sheet: the one contract between
write_coding_sheet, the place Kalli codes (Google Sheets today), and
read_coding_sheet. Both primitives import it, so the sheet is written and
read by the same column names.

A sheet is an .xlsx with four tabs:

  comments    one row per comment: its row key, its text, a short hash of
              the text (so an edited comment is caught), whatever the input
              carried (is_reply, parent_row, pair, register, ...), then the
              coder's columns: the four comment-level flags, aae when asked
              for, status, and notes
  judgments   one row per judgment: the comment's row key, about, the
              judgment as "axis · direction", structures and parties as
              comma lists, move, stereotype, and the quoted evidence
  values      every value a dropdown offers, from the seeds
  sheet_info  how the sheet was written: when, for whom, from what, under
              which seeds, and whether it was prefilled

status is the coder's own word for each comment: drafted (a prefilled answer
not yet confirmed), coded (the coder's answer), or blank (not yet coded). A
comment with no judgments is a real answer only when its status says so.
"""
import hashlib

COMMENTS, JUDGMENTS, VALUES, INFO = "comments", "judgments", "values", "sheet_info"
SEP = " · "
STATUSES = ("drafted", "coded")
AAE_VALUES = ("yes", "no", "unsure")
FLAG_VALUES = ("0", "1")
JUDGMENT_COLUMNS = ("comment_row", "about", "judgment", "structures", "move", "stereotype",
                    "requires_wrong", "evidence")
FLAG_TO_COLUMN = {"unknown_structure": "structures", "unknown_move": "move",
                  "unknown_stereotype": "stereotype", "unknown_party": "requires_wrong",
                  "span_failure": "evidence", "span_not_found": "evidence",
                  "span_too_long": "evidence"}
THREAD_COLUMNS = ("is_reply", "parent_row")
SHEET_KIND = "discourse_coding_sheet"
SHEET_VERSION = "1"


def text_check(text):
    """eight characters that change when a comment's text does. ~"""
    return hashlib.sha256(str(text or "").encode("utf-8")).hexdigest()[:8]


def texts_hash(rows):
    """one hash over every comment's row key and text, in row-key order. ~"""
    h = hashlib.sha256()
    for r in sorted(rows, key=lambda r: r["comment_row"]):
        h.update(f"{r['comment_row']}\t{r['text']}\n".encode("utf-8"))
    return h.hexdigest()[:12]


def judgment_value(axis, direction):
    return f"{axis}{SEP}{direction}"


def split_judgment(value):
    """'credibility · discredited' -> ('credibility', 'discredited'), or None. ~"""
    parts = [p.strip() for p in str(value or "").split("\u00b7")]
    return (parts[0], parts[1]) if len(parts) == 2 and all(parts) else None


def split_list(value):
    """'gender, fame' -> ['gender', 'fame']. ~"""
    return [x.strip() for x in str(value or "").split(",") if x.strip()]


def cell_text(v):
    """a cell as the text a coder typed: blank for empty, 1 for 1.0. ~"""
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v).strip()


def coder_columns(aae):
    """the columns a coder fills on the comments tab, in order. ~"""
    from soil._shared.discourse_answers import COMMENT_FLAGS
    return list(COMMENT_FLAGS) + (["aae"] if aae else []) + ["status", "notes"]
