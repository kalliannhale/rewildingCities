# Sprint 01 ~ the disagreement read and the pipeline fixes

**Goal.** The pilot's main finding rebuilds from one command, and the two defects it exposed are fixed before any new run depends on them: no duplicated columns, and no name the masking misses.

**Depends on.** Nothing. **Shared with.** Kalli alone. Explorer access comes through DS 5500.

## Read first

- `tests/llm_pilot.py` (every subcommand, and every reader of the `uncertain` column)
- `tests/pilot_pull.py` and `canopy/providers/youtube.py` (where `parent_id` arrives)
- `soil/validate/normalize_yt_comments.py`, `soil/validate/stratify_comments.py`, `soil/validate/window_comments.py`
- The masking step that writes `coding_sheet_masked.csv` and the keymap
- `seeds/codebooks/power_inversion_v1_1.yml`, the `masking` section
- `plots/internet/megan_2022/.data/pilot_small/` (the two runs and the masked sheet)

## Build

1. **The disagreement read.** A `disagree` subcommand beside `compare`: every comment where two runs differ on a chosen set of items, with its masked text.
2. **Unique columns.** Stage 1 and stage 2 fields get distinct names (`s1_uncertain`, `s2_uncertain`), and writing a table with a repeated column name is refused (CB-D15).
3. **Masking from the seed.** The masking step reads its tokens and variants from the codebook's `masking` section, so there is one list: whole words, any case, possessives included, `Megan's Law` protected, numbered `[OTHER_n]` tokens (CB-D13, CB-D23).
4. **The leftover-name read.** After masking, list every remaining capitalized word in the development set, to catch variants not yet in the seed.
5. **Parent IDs.** Every reply in the masked sheet carries its parent's row, so thread context can be shown later.
6. **v1.0 moves to `seeds/codebooks/power_inversion_v1_0.yml`** byte-for-byte, and its hash still matches the pilot's prompt hash.
7. **Model access.** Request the gated open-weight models, and confirm the Explorer account works.

## Forks

- **Where masking lives:** inside `llm_pilot.py` as it is now, or as its own step in `soil/validate/`, read by the pipeline like the other comment steps.
- **Where the parent link lives:** a `parent_row` column in the masked sheet, or a separate thread table keyed by row.
- **The pilot under the new masking:** leave the pilot as it was produced, or re-mask it as a second development copy for Sprint 04's E1.

## Tests

- `disagree` on the two pilot runs returns the 9 advocacy flip rows, and only them.
- A table with a repeated column name is refused.
- Every listed variant is masked as a whole word; `Megan's Law` is not; "Meg" inside another word is not.
- The masked development set contains no listed variant.
- Every reply has a parent row that exists.
- The v1.0 file's hash is unchanged by the move.

## Done when

- `disagree` rebuilds the flip table from one command, and the leftover-name read finds no person's name.

## Close

Ledger entries for each fork; commit; progress report.

## Progress report

### Found
### Built
### Carried forward
### Lessons
