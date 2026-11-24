# Sprint 03 ~ the unit tests, the reference set, and the annotator

**Goal.** Everything the experiments are scored against exists: the unit tests completed toward 60 pairs and the reference set coded blind; and the reader runs on an open-weight model on Explorer. The prompt builder and the annotator were built in Sprint 02's zip (CB-D37).

**Depends on.** Sprint 02 (frozen v1.1, and the acquired sections). **Shared with.** Kalli codes the reference set and writes or reviews the unit tests; Explorer through DS 5500.

## Read first

- `seeds/schemas/experiment.schema.yml`, `seeds/templates/experiment.template.yml`, `garden/experiments/index.yml`
- `canopy/cli/experiment.py`, and `canopy/orchestrator/` (registry, preconditions, resolution)
- How an existing plot declares experiments (`plots/nyc/experiments/`)
- `tests/llm_pilot.py` after Sprint 01 (annotate speaks v1.0 only; v1.1 annotation is built here)
- `soil/validate/mask_comments.py` and its crosswalk
- The DS 5500 HPC slides (partitions, storage, scratch purge on Dec 1)

## Build

1. **O1, decided from the master plan's budget:** where the annotator runs. Request access to the gated open-weight models first (moved from Sprint 01), since approval can take a day.
2. **The prompt builder.** Assembles a prompt from chosen sections and fields; `code` sections never reach it; one comment per prompt; the parent comment optional.
3. **The unit tests.** About 60 minimal pairs, each pair differing in one labeled feature: use versus mention, sarcasm both ways (r0002 against r0039), describing versus weaponizing her success, concern versus himpathy, sincere questions versus withheld belief, and `304` by use.
4. **The reference set.** About 50 new comments from the sections acquired in Sprint 02, masked by `mask_comments`, the keyword-enriched stratum first, coded blind under v1.1 before any LLM output on them exists, with African American English marked for E7.
5. **The annotator.** Raw responses stored; model ID, weights hash, prompt hash and codebook hash on every label; token probabilities kept where available. An Explorer job's outputs come back raw, and a local step validates them and stamps provenance before anything reads them.
6. **A smoke run:** one comment, each model, the full codebook.
7. **Every experiment declared as a file** under the plot, before any is run.

## Forks

- **O1:** Explorer with open weights, OpenRouter with credits and fewer runs, or both.
- **The model pair:** a ~30B model at full precision with a ~70B model at FP8, or two ~30B models from different families.
- **Who writes the unit tests:** Kalli alone, or Kalli plus a model family that is not an annotator, with Kalli reviewing every pair.
- **Temperature:** each model's recommended temperature with repeated runs, as in the DS 5500 LLM experiments, or 0 with repeated runs.

## Tests

- Dropping a component removes exactly its sections or fields from the prompt, and nothing else.
- No `code` section text appears in any prompt.
- Every unit-test pair has labels for every item it targets, and its two texts differ.
- No unit-test text matches a codebook anchor.
- Every reference label was written before the first LLM output on that comment.
- Every stored label carries its four hashes; a label missing one is refused.

## Done when

- About 60 pairs and about 50 reference comments exist, and each model has answered one comment through the builder with its raw response stored.

## Close

Ledger entries for O1 and each fork; commit; progress report.

## Progress report

### Found
### Built
### Carried forward
### Lessons
