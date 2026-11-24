# Discourse group 6, the garden

**2026-11-24. D-433 to D-438.** The study as garden files: the record and its criterion, the curiosities, the methods that exist, the study's experiment ids, and every run in the plot written by one tool.

## Goal

Turn the module map's curiosities, methods and experiments into files the orchestrator and wonder can read, and check the reader against the control case's documented record in place of a conspiracy burden (Kalli, 2026-11-24: the burden stays where it is for now).

## Found

- **The orchestrator runs one output per step.** `simulate_responses` writes its truth beside its grid, so no experiment could pass the truth to `score_recovery`. A simulation recovery could not be written as a run (D-437).
- **Freshness could not see a discourse run.** `_declared_params` looked for runs only at the top of `experiments/`; every condition file lives in `experiments/conditions/` (D-438).
- **A source written in the case seed would reach the reader.** `build_prompts` renders every key of the record. Tiers and sources live in the criterion, which is never prompt text (D-433).
- **The criterion already judged conclusions, not cited facts.** `no_other_shooter` is contradicted by the move `swapping_the_perpetrator`, never by a mention of residue. What was missing was the record itself: v2.0 had dropped the exhibits and the contested testimony that v1.1 carried.
- **Outlets disagree on who the jail call was made to** (ABC: to her; XXL and Complex: to the friend). It stays out of the record.
- **The curiosity index is not authoritative.** `possibility.py` sweeps the folder; `sweep_indices.py` reads the index, and the umbrella was never in it. The index is left alone (carried forward).

## Built

| Does | Where |
| --- | --- |
| the exhibits and the contested testimony in the record | `megan_2022_case.yml` |
| a tier, a source and a source status for every record line; an `exhibits` entry; the contested line under `not_checked` | `megan_2022_criterion.yml` |
| the tier in each row's note; a warning naming facts whose source is to_verify | `roots/metrics/check_criterion.py` |
| the sentence date sourced (the DA's release); the review date's primary source named | `megan_2022_events.yml` |
| the `ai_evaluation` domain | `seeds/schemas/curiosity.schema.yml` (v1.2) |
| 9 power and 12 reader curiosities; the umbrella retired | `garden/curiosity-space/discourse/`, `ai_evaluation/` |
| four methods, routed | `garden/methods/discourse/`, `index.yml` |
| the study's ids, E1 to E17 | `garden/experiments/discourse/experiment_ids.yml` |
| every run in the plot: 23 readings, 9 recoveries, the comparison, the criterion check | `canopy/tools/discourse_conditions.py` |
| the truth found beside a simulated grid, refused unless it is that grid's | `roots/metrics/score_recovery.py`, `roots/_registry.yml` |
| outputs named from the vocabulary; a multi-output step refused | `tests/discourse_runner.py` |
| runs found at any depth | `canopy/orchestrator/orchestrator.py` |
| every plot run checked; the criterion run with the known answers | `tests/test_discourse_chain.py` |
| the record, the curiosities, the ids and the truth held to each other | `tests/test_discourse_garden.py` |

**The runs.** Recovery is matched (the structure planted is the structure fit), at 30 sections of 30, 60 and 100 comments, for higher_order, bifactor and general, with group 5's world (three structures of four cells, se 0.85, sp 0.97, d 3.5, a verdict effect of 0.4). The comparison plants higher_order and fits both structures with no fallback, so PSIS-LOO should prefer what was planted; if it cannot, it cannot be trusted on real comments. The criterion check reads the unit tests with the full codebook; counter-speech read as contradicting a fact is a fault of the criterion's patterns.

## Forks, as decided

1. **The record.** Facts stay `facts` and `not_established`, so the prompt's keys do not change; the tier is a field of the criterion. A true line no conclusion follows from alone goes under `not_checked`, with why.
2. **Curiosities.** One file per curiosity, as the map has them. The reader family's questions apply to any language-model reader of any text, so they get their own domain.
3. **Experiments.** Every run in the plot is written by the tool, so one test holds them all to it. The ids are study design, not one plot's data, so the registry is in `garden/`.
4. **The runner** does what the orchestrator does, read from the orchestrator, not guessed.

## Tests

`tests/test_discourse_garden.py` (new), `tests/test_discourse_chain.py` (every run, the criterion run). Unchanged and expected to pass: `test_discourse_audits.py` (the criterion's values), `test_build_prompts.py`, `test_discourse_seeds.py`, `test_method_schema.py`, `test_discourse_model.py`.

## Carried forward

- **Kalli's calls:** MODEL-2 (coverage 0.85, r 0.8) and MODEL-3 (2 standard errors), written into the runs as proposals; E6's curiosity; whether any v2.0 reading of real comments exists (the record change moves every prompt hash, so its grids are stale); the sources still to_verify (the first account, the identification, the review date, checked against the appellate docket).
- **Methods still rows on the map:** `ablation`, `paired_comparison`, `dialect_audit`, `knowledge_read`, `parse_audit`, `error_analysis`, `discriminant_validity`, `power_analysis`, `human_reading`, `counter_record_analysis`, `section_profiles`, `temporal_profile`. Each waits on a read of its primitive's params.
- **E16** waits on a reading of real comment sections and its evaluation receipt.
- **The curiosity index** and `sweep_indices.py`: whether the index should list the discourse and ai_evaluation curiosities.
- **Multi-output steps** in the orchestrator, which would make the truth's sibling rule unnecessary.
- **A case template** for someone filling in their own case, with the case seeds' move into the plot (group 7).
- From before: TOX-1, LOO by comment, X_j and DIF, AUD-1, E12's format comparison.

## Lessons

- **Read the core's contract before writing a run against it.** The single-output rule decided how the simulation's truth travels.
- **A file in a subfolder is invisible to a top-level glob.** Check every lookup's depth when files move into folders.
- **Prompt text is everything a renderer renders.** A field added for bookkeeping reaches the reader unless it lives outside the prompt's seed.
- **A record line without a decision is a silent gap.** Requiring one decision per line makes a new fact fail until it is placed.
