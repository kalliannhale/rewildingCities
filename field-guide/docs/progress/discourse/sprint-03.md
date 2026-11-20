# Sprint 03 ~ the unit tests, the reference set, and the annotator: plan

**Opens:** 2026-11-30. **Domain:** discourse. **Depends on:** Sprint 02 (frozen v1.1).

## The goal

Build what every experiment is scored against, and get both models answering.

**Done when:** about 60 minimal pairs are written with their labels; about 50 reference comments are coded blind; each model has answered one comment through the prompt builder, with its raw response stored.

## Steps

| # | Step | Output |
| --- | --- | --- |
| 1 | Decide O1 from the budget in the master plan | where the annotator runs |
| 2 | Read `seeds/schemas/experiment.schema.yml` and the method schema, and how plots declare experiments | SCHEMA-4 closed |
| 3 | The prompt builder: assembles a prompt from chosen codebook sections, one comment per prompt, the parent comment optional | ablation-ready |
| 4 | The unit tests: about 60 minimal pairs, written by Kalli or by a model family other than the annotators, covering use versus mention, sarcasm both ways (r0002 against r0039), describing versus weaponizing her success, concern versus himpathy, sincere questions versus withheld belief, and `304` by use | the unit tests |
| 5 | The reference set: about 50 new comments, drawn from new sections plus a keyword-enriched stratum, coded blind under v1.1, with African American English marked for E7 | the reference set |
| 6 | The serving setup for the chosen backend: raw responses stored, model ID and weight hash recorded, token probabilities kept where available | the annotator |
| 7 | A smoke run: one comment, each model, the full codebook | proof it runs |
| 8 | Each experiment declared as a file under the plot, before any is run | E1 to E8 declared |

## Reads before building

The experiment and method schemas; `canopy/cli/experiment.py`; the orchestrator's registry and preconditions; the masked sheet's columns after Sprint 01.

## Not in this sprint

Running the experiments.

## Risks

- Reference coding takes longer than planned. 50 comments is the floor; the keyword stratum comes first so rare items have positives.
- The HPC job is the first step in the system that runs off the laptop. Its outputs come back raw, and a local step validates them and stamps provenance before anything reads them.

## Progress report

### Found
### Built
### Carried forward
### Lessons
