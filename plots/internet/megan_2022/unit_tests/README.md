# The discourse unit tests

`discourse_unit_tests.xlsx` holds constructed comments whose judgments are known by construction, in pairs that differ in one feature (`feature` names it). Each row carries its register, `overt` or `coded`, so every experiment reports the two apart (E9).

It is a coding sheet (D-411): written by `write_coding_sheet`'s layout, read by `read_coding_sheet`, coded in Google Sheets. Upload it to Google Drive, open it with Google Sheets, code, then download it as Microsoft Excel (.xlsx) and put it back here under the same name. The dropdowns come from the codebook's seeds; a value that is not in the codebook refuses the whole sheet, with its cell named, so it is fixed in the sheet.

- Drafted by Claude on 2026-11-24 from the codebook v2.0 seeds, and moved here from the earlier CSV answer for answer. **Every comment starts `drafted`.** Kalli reads each answer, changes what is wrong, and sets the comment's status to `coded`; only then is it her answer. Kalli adds pairs toward about 60.
- The annotators are open-weight models from other developers, so a pair drafted here is not graded on its own instructions.
- No text here may be copied from a codebook anchor, or the reader would be graded on its own examples. `tests/test_discourse_seeds.py` holds that.
- Never edit the grey columns. Each comment's `text_check` catches an edited text.
- Constructed text names no real person, so the file lives in git, `public` (D-401).
