# Sprint 01 ~ the disagreement read and the pipeline fixes: plan

**Open:** 2026-11-20. **Domain:** discourse. **Plot:** `plots/internet/megan_2022`.
**Depends on:** nothing. **Decisions in play:** CB-D13, CB-D15.

## The goal

Make the pilot's main finding reproducible, and fix the two defects it exposed before any new run depends on them.

**Done when:** the disagreement table rebuilds from one command, and a read of the masked sheet finds no name variant.

## Steps

| # | Step | Output |
| --- | --- | --- |
| 1 | `disagree` subcommand in `tests/llm_pilot.py`, beside `compare` | the table of run-to-run flips on the advocacy items, with masked text |
| 2 | Fix the duplicated `uncertain` column: stage 1 and stage 2 get distinct names, and a check refuses repeated column names | CB-D15 |
| 3 | Masking variants for every person: principals and third parties, with spellings (MTS, Meaghan, toreys, Kelsey Nicole, Kelsey, Kelcy, Kylie) | CB-D13 |
| 4 | Carry each reply's parent ID into the masked coding sheet | thread context becomes possible |
| 5 | Move v1.0 to `seeds/codebooks/power_inversion_v1_0.yml`, content byte-for-byte unchanged, and confirm its hash still matches the pilot's prompt hash | v1.0 kept as a condition |
| 6 | Request access to the gated model weights, and confirm the Explorer account works | O1 can be decided in Sprint 03 |

## Reads before building

`tests/llm_pilot.py`, `tests/pilot_pull.py`, `soil/validate/normalize_yt_comments.py`, and the code that writes the masked sheet and the keymap. Every caller of the `uncertain` column.

## Not in this sprint

Any change to the codebook's content. Any new annotation run.

## Risks

- Changing the masking changes the text the model reads, so the pilot's labels are not rerun under the new masking. The pilot stays as it was produced.
- A variant list can over-mask: "Meg" appears inside other words. Variants match whole words only.

## Progress report

### Found
### Built
### Carried forward
### Lessons
