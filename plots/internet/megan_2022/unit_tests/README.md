# The discourse unit tests

`discourse_unit_tests.csv` holds constructed comments whose judgments are known by construction, in pairs that differ in one feature (`feature` names it). Each row carries its register, `overt` or `coded`, so every experiment reports the two apart (E9).

- Drafted by Claude on 2026-11-24 from the codebook v2.0 seeds; **Kalli reviews every expected answer before E2 runs**, and adds pairs toward about 60.
- The annotators are open-weight models from other developers, so a pair drafted here is not graded on its own instructions.
- No text here may be copied from a codebook anchor, or the reader would be graded on its own examples. `tests/test_discourse_seeds.py` holds that.
- Constructed text names no real person, so the file lives in git, `public` (D-401).
