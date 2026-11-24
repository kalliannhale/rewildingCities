# Discourse group 4: the audits

**2026-11-24. Decisions D-419 to D-424.** Follows the hand-off of the same day (ed5fde8).

## Goal

Every way the reader is checked against something outside itself, built as primitives with tests: Kalli's coding (where the errors are, and where they fall), its own raw words (the parser), what it remembers (the knowledge read), another instrument (toxicity), and the record (the criterion).

## Depends on / Shared with

Depends on groups 1 to 3: the coding sheet and the checker (D-411, CB-D43), the masking crosswalk, holds and seals (D-417), and `roots/_shared/agreement.py` (D-416). Shared with group 6, which turns the audits' methods into garden files and gives them experiment files, and group 7, which moves the two new case seeds into the plot.

## Read first

The hand-off; the module map; the full plan; the master plan; the case, lexicon, power moves, output schema, judgment axes, masking and events seeds; `annotate_comments`, `build_prompts`, `derive_judgments`, `write_coding_sheet`, `read_coding_sheet`, `mask_comments`, `stratify_comments`; `soil/_shared/` and `roots/_shared/`; every statistics primitive; `evaluate_llm_reader` and `compare_readings`; the discourse domain types; both registries; the experiment schema; the plot manifest; the conditions tool; the discourse tests and `tests/llm_pilot.py`.

## The remark that shaped it

The case basics describe her closely enough to name her: a woman and a recording artist, July 2020, both feet, a friend named by the defense. So E5's masked condition is memory with the names removed, not memory removed. The knowledge read measures how far, by asking the reader who PERSON_A is with nothing but the masked basics in front of it.

## Forks, as revised against error and drift

| Fork | First intuition | Revised, and why |
| --- | --- | --- |
| F1 `list_disagreements` | every cell, with an outcome, feeding `error_correlates` | disagreements only, for reading; `error_correlates` reads the grids through the same cell rule (`roots/_shared/audits.py`). A filter on a list that also feeds rates is a way for a denominator to drift. |
| F2 `error_correlates` | descriptive, by declared property | as first: no model is fit; pair-clustered intervals; a value under `min_clusters` is shown and untestable; a dialect split on constructed comments warns that it says nothing about E7. Pools over the headline indicators, because the axis-by-structure cells are too sparse at about 50 comments. |
| F3 `parse_audit` | its own sheet kind, two modes | its own sheet kind, written in soil and scored in roots (`score_parse_audit`), with the layout shared by the knowledge read (`soil/_shared/audit_sheet.py`). The sample is stratified by status, never topped up, and weighted back. The no-model-prefill wall of the coding sheet is untouched. |
| F4 the knowledge read | masked and named; name recovery by string match | as first, and every masked answer is scanned for names, not only the who-is questions: a name that slips into an answer about the trial is a leak too. Renamed `knowledge_read`. |
| F5 toxicity | local and pinned; a threshold before the run | the threshold has no default: `compare_toxicity` refuses to run without `max_abs_spearman` in its params, so the receipt holds the number the result is judged by. `within_threshold` needs the whole interval inside; an interval that crosses is called inconclusive. |
| F6 the criterion | a file beside the case, quotes checked | it reads labels, not a grid, because a grid keeps no move and no parties. A fact no judgment shape can contradict is listed as not checked, and its quote is verified too. A swapped reading is refused. |

## Built

1. `roots/_shared/audits.py`: the cell rule (the comments `agreement.evaluate` counts), the headline indicators, clustered ratios over `agreement.plan`, ranks, Spearman and AUC written out, the blind rule, one line per judgment.
2. `roots/metrics/list_disagreements.py`: every disagreement with the comment, its parent, its length and each reader's words; refuses a blind reference with no seal.
3. `roots/statistics/error_correlates.py`: error, false-positive and false-negative rates by register, dialect mark, reply and length.
4. `soil/_shared/audit_sheet.py`: the audit sheet, never a coding sheet; each row's check names the verdicts it allows; a bad verdict is refused with its cell.
5. `soil/validate/parse_audit.py` and `roots/metrics/score_parse_audit.py`.
6. `soil/classify/knowledge_read.py` (annotate's own backends) and `roots/metrics/score_knowledge_read.py`; the questions in `seeds/crosswalks/discourse/megan_2022/megan_2022_knowledge_questions.yml`.
7. `soil/classify/score_toxicity.py` (Detoxify, a pinned Hugging Face model, or replay) and `roots/metrics/compare_toxicity.py`.
8. `roots/metrics/check_criterion.py` and `seeds/crosswalks/discourse/megan_2022/megan_2022_criterion.yml`.
9. Five types in the discourse domain: `audit_scores` (public, aggregates) and `disagreement_list`, `parse_audit_sheet`, `knowledge_sheet`, `toxicity_scores` (aggregate-only). Nine registry entries.
10. `tests/test_discourse_audits.py` (17 tests) and `tests/test_discourse_vocabulary.py` extended to the new types and primitives. The module map's rows and section 16 updated.

## Tests

`python -m pytest -q -rs`. The new file holds the claims in its docstring. **Honest note:** Claude's sandbox has no network and no pytest, so the 17 new tests ran there through a small stand-in for pytest and for `canopy/pr_io.py`, and one test (`test_the_new_seeds_are_found_by_their_names`) needs the real orchestrator and was not run. The full suite on Kalli's machine is the first real run.

## Done when

The full suite passes, the 21 staged names are the ones the commit step lists, and the commit is made.

## Close

Ledger D-419 to D-424; one guarded commit; this report.

### Found

- The masked basics name her (above).
- Perspective API took its last usage requests in February 2026 and closes after December 31, 2026, so a hosted toxicity baseline could not be rerun by a reader of the report.
- A grid keeps no move and no parties, so the criterion has to read labels.
- Prompts carry only `pair_id` and `register` into the labels, so a disagreement's text has to come from the masked comments, not the labels.

### Carried forward

- **CB-D44, the toxicity threshold, is Kalli's.** A proposal to react to: `max_abs_spearman: 0.3`, the conventional line for a medium correlation, so "does not reduce to toxicity" means no more than a small relation, with the whole interval inside. The two contrasts (counter-speech scored toxic, inversion scored clean) are reported whatever the number.
- **Which classifiers Report 1 names.** The default backend is Detoxify `unbiased`, chosen as a default only. Once the classifier is chosen, pin it in `environment.yml` (it needs `pip install detoxify` and a one-time weights download, so it runs on a machine with network).
- **Review the two new seeds.** Both are `drafted`. The criterion's `defamation_verdict` entry waits on the defamation-count call, and the three event dates are still `to_verify`.
- **AUD-1.** `evaluate_llm_reader` checks a blind reference with its own lines; `audits.blind_problem` holds the same rule. Point the former at the latter the next time it is opened.
- **Group 6.** The audits' methods become garden files, and then their experiment files: E11, E12, E13, the criterion and discriminant validity. `tests/discourse_runner.py` names outputs json or csv by type, and will need xlsx for the two audit sheets.
- **E12's format comparison** (JSON against a simpler format) is not built; `parse_audit` covers the parser only.

### Lessons

- Read the grid's real columns before deciding what an audit reads. The module map said "a grid" for the criterion; the grid could not carry what it needed.
- A threshold with a default is a threshold chosen by whoever wrote the default. When a result is hoped for, make the run declare it.
