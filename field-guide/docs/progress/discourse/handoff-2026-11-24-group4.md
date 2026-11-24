# Discourse hand-off after group 4, 2026-11-24

For the next chat, and for Kalli. Read this, then the first hand-off of the day (`handoff-2026-11-24.md`) for the frames and the project paragraph, which have not changed. Then ask for the files named under "Read first" for the group being opened. Everything here is committed.

## What group 4 built

The audits: every way the reader is checked against something outside itself (D-419 to D-424). The report is `group-4-audits.md`; the module map's section 16 lists it.

| Checks the reader against | Primitive | Writes |
| --- | --- | --- |
| Kalli's coding | `roots/metrics/list_disagreements.py` | disagreement_list (aggregate-only) |
| where its errors fall | `roots/statistics/error_correlates.py` | audit_scores |
| its own raw words | `soil/validate/parse_audit.py`, then `roots/metrics/score_parse_audit.py` | parse_audit_sheet, then audit_scores |
| what it remembers | `soil/classify/knowledge_read.py`, then `roots/metrics/score_knowledge_read.py` | knowledge_sheet, then audit_scores |
| another instrument | `soil/classify/score_toxicity.py`, then `roots/metrics/compare_toxicity.py` | toxicity_scores, then audit_scores |
| the record | `roots/metrics/check_criterion.py` | audit_scores |

Shared code: `roots/_shared/audits.py` (the cell rule, the headline indicators, clustered ratios, Spearman and AUC, the blind rule) and `soil/_shared/audit_sheet.py` (audit sheets, never coding sheets). New seeds beside the case: `megan_2022_criterion.yml` and `megan_2022_knowledge_questions.yml`, both `drafted`. Tests: `tests/test_discourse_audits.py` (18). The full suite passed.

**The remark that shaped it.** The masked case basics describe her closely enough to name her, so E5's masked condition is memory with the names removed, not memory removed. The knowledge read measures how far.

## Open, for Kalli

- **CB-D44, the toxicity threshold.** `compare_toxicity` refuses to run without `max_abs_spearman`. Claude's proposal: 0.3, with the whole interval inside it.
- **Which classifiers Report 1 names.** Detoxify `unbiased` is a placeholder. Once chosen, pin it in `environment.yml` (`pip install detoxify`, weights downloaded once, so on a machine with network).
- **Review the two new seeds.** The criterion's `defamation_verdict` entry waits on the defamation-count call; the three event dates are still `to_verify`.
- Still open from the first hand-off: the unit tests' review in Google Sheets, the tutorials move (its own commit), and holding the blind sheet before any model reads it.

## Carried forward

- **AUD-1.** `evaluate_llm_reader` checks a blind reference with its own lines; `audits.blind_problem` holds the same rule. Point the former at the latter when it is next opened.
- **E12's format comparison** (JSON against a simpler format) is not built; `parse_audit` covers the parser only.
- **The audits have no experiment files yet.** Every condition file names a method the garden routes, so they come with group 6.
- **`tests/discourse_runner.py`** names a step's output json or csv by its type; the two audit sheets are xlsx, so group 6 extends it.

## The three groups left

**Group 5, the model.** `simulate_responses`, `fit_measurement_model` (higher-order and bifactor ESEM), `compare_models` (LOO-CV), `profile_sections`, `profile_time`. Simulation recovery runs before any real fit; the pre-committed fallback is descriptive section profiles. The full plan names PyMC, NUTS, 4 chains; whether the environment can install it is the first thing to read. se_c and sp_c come from the experiments, coded and overt apart.

**Group 6, the garden.** The curiosities (power and reader families) and methods of the module map as files, one experiment-id registry (ids never move: E6 is the cascade check; E11 the knowledge read; E12 format and parsing; E13 failure modes; E14 construct validity), and then the audits' experiment files through `canopy/tools/discourse_conditions.py`. The fork seen so far: whether the audits' experiments live as new condition kinds in the tool, or as hand-written experiments beside it.

**Group 7, the case seeds move into the plot.** `megan_2022_case`, `_power_map`, `_lexicon`, `_events`, the masking file, and now `_criterion` and `_knowledge_questions`, move under `plots/internet/megan_2022/case/`, read through a new `$plot` reference. Module hashes are over content, so moving them changes no prompt hash.

## Read first, by group

Each command runs from the repo root and writes to `~/Downloads`.

Group 5:

```
zip ~/Downloads/model_read.zip field-guide/docs/progress/discourse/full_plan.md field-guide/docs/progress/discourse/master_plan.md field-guide/docs/progress/discourse/module_map.md roots/_shared/agreement.py roots/_shared/audits.py soil/transform/derive_judgments.py seeds/crosswalks/discourse/general/kyriarchy_structures.yml seeds/crosswalks/discourse/general/discourse_judgment_axes.yml seeds/schemas/domains/discourse.yml roots/_registry.yml canopy/pr_io.py environment.yml pyproject.toml
```

Group 6:

```
zip ~/Downloads/garden_read.zip seeds/schemas/curiosity.schema.yml seeds/schemas/method.schema.yml seeds/schemas/experiment.schema.yml garden/curiosity-space/index.yml garden/methods/index.yml garden/experiments/index.yml garden/curiosity-space/discourse/power_inversion_in_discourse.yml garden/methods/discourse/power_inversion_reading.yml garden/curiosity-space/information/broadband_access.yml tests/test_method_schema.py tests/test_discourse_chain.py tests/discourse_runner.py canopy/tools/discourse_conditions.py field-guide/docs/progress/discourse/module_map.md canopy/pr_io.py
```

Group 7:

```
zip ~/Downloads/plot_refs_read.zip canopy/orchestrator/references.py canopy/orchestrator/resolution.py canopy/orchestrator/registry.py tests/discourse_runner.py tests/test_crosswalk_reference.py tests/test_discourse_seeds.py tests/test_discourse_audits.py plots/internet/megan_2022/manifest.yml canopy/tools/discourse_conditions.py
```

## How Kalli works (the parts that matter here)

Unchanged from the first hand-off: design first, about four forks as a tree with intuitions; revise each against error and drift when she says go; Claude writes the code until delivery and delivers zips to `~/Documents`; read zips go to `~/Downloads`; read every schema, registry, test and caller first; a baseline checker before every full unzip; numbered commands with the full unzip its own step; guarded commits; ledger entries with `cat >>`; grep before minting. Next: **D-425, CB-D44.** No em dashes, no inline shell comments, quote every glob, and a data check is a read.

## What not to redo (lessons from group 4)

- **Read `canopy/pr_io.py` before testing against it.** A failure's text is under `error` and `message`, not `detail`. Group 4's tests were first written against a stand-in for the contract and failed against the real one. A stand-in tests the stand-in.
- **Check that a zip has arrived before its checker runs.** `unzip -p` on a missing zip prints an error and nothing else, so a checker can be skipped without anyone seeing it. Run `ls -l` on the zip first.
- **A baseline after the fact compares against the commit before the change, by its hash, never `HEAD`.** After a commit, `HEAD` is the new files. Group 4's after-the-fact check used `HEAD` and matched the delivered files, not the read ones.
- **A threshold with a default is chosen by whoever wrote the default.** When a result is hoped for, the run declares it.
