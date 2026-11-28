# Sprint 02 ~ codebook v1.1: rulings and freeze

**Goal.** The v1.1 draft becomes a frozen seed: every proposed item ruled on, every open question that shapes the codebook closed, and the file checked by a schema so no later edit can quietly break it. Beside it, the comment sections are chosen and acquired, so Sprint 03 has new comments to draw its reference set from.

**Opens:** 2026-11-21. **Depends on.** Sprint 01 (closed, cc46fac). **Shared with.** Kalli rules and chooses the videos; Claude drafts.

## Read first

- `seeds/codebooks/power_inversion_v1_1.yml` and `codebook_v1_1_decisions.md`
- `seeds/codebooks/power_inversion_v1_0.yml`
- `seeds/schemas/readme.md` and two existing schemas (`method.schema.yml`, `standard.schema.yml`), for how schemas are written and enforced here
- The 83 development comments, masked
- `seeds/crosswalks/names/megan_2022_masking.yml` (the kept names, O11)
- `canopy/providers/youtube.py` and `tests/pilot_pull.py`, for the acquisition
- The plot manifest, `plots/internet/megan_2022/manifest.yml`

## Build

1. **Rulings.** Kalli rules on the seven proposed items and the hard cases r0023 and r0081 (O8), and on the names kept unmasked (O11).
2. **One anchor per item where the development set has one**, so no single comment teaches the model to fire many items together (O9).
3. **The open codebook questions closed:** O2, O3, O5, O6.
4. **A codebook schema** in `seeds/schemas/`: required fields per section and per item, allowed audiences, allowed ablation numbers.
5. **The paraphrased twin** of every model-facing section, for E4, read by Kalli against its original.
6. **The record card refreshed and re-dated** before freeze.
7. **The base-rate card completed:** every to-source row filled with a source Kalli chooses, or left visibly empty with its reason (O10).
8. **Freeze:** version, date, and the file's hash in the decisions log.
9. **The video frame, beside the rulings.** Kalli chooses 40 to 60 videos across channel types and before and after the verdict, each inclusion and exclusion logged with its reason; videos with comments disabled are recorded, not dropped.
10. **The acquisition.** Each section pulled whole through the YouTube provider (no per-video cap), declared in the plot manifest, then normalized, windowed and sampled by the registered steps, so every artifact has a receipt (CORPUS-1).

## Forks

- **O2:** `punishment_opposed` loads on θᴳ and θᶜ, so the data decides, or on θᶜ alone.
- **O3:** a `grounds` field on punishment items (innocence, her wrongdoing, against prison, unstated), or `on_behalf_of` alone.
- **O6:** what replaces the `uncertain` flag: token probabilities (open weights only), a three-level confidence, or nothing.
- **Runs as records:** each annotation run writes a receipt now (model, weights hash, prompt hash, codebook hash), or the whole label table becomes a canonical object with an envelope after the semester.

## Tests

- The codebook validates against its schema; v1.0 is not required to.
- Every item has `id`, `axis`, `person`, `scope`, `status`, `stage`, `definition`, and at least one anchor and one near-miss.
- Every anchor with a row exists in the development set, and its text matches the masked comment.
- Every cascade effect names an item that exists, and every item has an effect entry.
- No two output fields share a name.
- Every top-level section declares an audience; ablation numbers 1 to 7 each appear.
- No item is `status: proposed` at freeze.
- Every chosen video appears in the selection log with a reason, and every pulled section's comment count matches its receipt.
- Every base-rate figure has a source, a measure, and a population or year; no two stages multiply unless they share a source.

## Done when

- v1.1 is frozen, validates, and its hash is in the decisions log.
- The chosen sections are pulled and sampled, each with a receipt.

## Close

Ledger entries for each ruling and fork; commit; progress report.

## Progress report

### Found
### Built
### Carried forward
### Lessons
