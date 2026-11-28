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

**Closed:** 2026-11-20. **Commit:** cc46fac. **Tests:** 1,593 passed (37 new). **Decisions:** D-401 to D-405, CB-D32.

### Found

- Masking lived in `tests/llm_pilot.py` as two hard-coded name lists, the one interpretive step in the comment chain outside the system. Its lists missed MTS, Meaghan, Kelcy, Kylie and Peterson, and `\bTorey\b` could not match "toreys".
- Re-masking the development set exposed five trial witnesses named in a timestamp comment (r0006), now `[OTHER_3]` to `[OTHER_7]`.
- `prepare` dropped every reply's parent, though every upstream step carries `parent_id`.
- `prepare` read `codebook["stage2"]`, which v1.1 does not have.
- The three October comment steps were never registered, and the types they write (`comment_corpus`, `comment_sample`) were declared nowhere. The ledger's COM-1 had asked what they were for.
- The manifest schema was written for places: it requires `city` and `crs`, and the code reads `city.id` as a plot's identity.
- The pilot's reported uncertainty κ of 0.27 was stage 2's column; stage 1's, recovered from the raw responses, is 0.32 (CB-D15).

### Built

| Commit | What |
| --- | --- |
| cc46fac | `seeds/schemas/domains/discourse.yml`: seven comment types and their tiers (D-401) |
| cc46fac | `normalize_yt_comments`, `window_comments`, `stratify_comments` and `mask_comments` registered (D-402) |
| cc46fac | `soil/validate/mask_comments.py`, reading `seeds/crosswalks/names/megan_2022_masking.yml`; each reply carries its parent's row or `absent`; the keymap is written beside the output (D-403, CB-D32) |
| cc46fac | `plots/internet/megan_2022/manifest.yml`, with a nominal `city` and `crs` (D-404) |
| cc46fac | v1.0 moved to `seeds/codebooks/power_inversion_v1_0.yml`, a 100% rename; `llm_pilot.py` gains `disagree` and `leftover`, refuses repeated columns, and `prepare` reads v1.1 (D-405) |

Done when, answered: `disagree` rebuilds the 9 advocacy flips from one command, and the leftover read after re-masking finds only the three names kept on purpose.

### Carried forward

- **PLOT-1:** make `crs` optional for case plots, and rename `city` to `plot` across the repo.
- **O11:** Kalli rules on the names kept unmasked: Jay-Z, Desiree Perez, OJ.
- **MASK-1:** the pilot's masked sheet stays as it was produced, under the old masking. Any new development sheet is made by `prepare` and the crosswalk.
- **Annotate under v1.1** waits for the prompt builder (discourse Sprint 03).
- Model access on Explorer (step 7) was not requested this sprint; it moves to Sprint 03, step 1.

### Lessons

- An unquoted glob in a zsh command is expanded by the shell before the command sees it, so `--include=*.py` fails with "no matches found". Quote every pattern.
- A rename is only byte-for-byte if git says 100%, and a test holding the prompt hash makes that permanent.
- A leftover read is the masking test the data writes for itself: it found five people no list had imagined.
