# Sprint 02 ~ codebook v1.1: rulings and freeze

**Goal.** The v1.1 draft becomes a frozen seed: every proposed item ruled on, every open question that shapes the codebook closed, and the file checked by a schema so no later edit can quietly break it.

**Depends on.** Sprint 01 (masking reads the seed; anchors read as masked text). **Shared with.** Kalli rules; Claude drafts.

## Read first

- `seeds/codebooks/power_inversion_v1_1.yml` and `codebook_v1_1_decisions.md`
- `seeds/codebooks/power_inversion_v1_0.yml`
- `seeds/schemas/readme.md` and two existing schemas (`method.schema.yml`, `standard.schema.yml`), for how schemas are written and enforced here
- The 83 development comments, masked

## Build

1. **Rulings.** Kalli rules on the seven proposed items and the hard cases r0023 and r0081 (O8).
2. **One anchor per item where the development set has one**, so no single comment teaches the model to fire many items together (O9).
3. **The open codebook questions closed:** O2, O3, O5, O6.
4. **A codebook schema** in `seeds/schemas/`: required fields per section and per item, allowed audiences, allowed ablation numbers.
5. **The paraphrased twin** of every model-facing section, for E4, read by Kalli against its original.
6. **The record card refreshed and re-dated** before freeze.
7. **The base-rate card completed:** every to-source row filled with a source Kalli chooses, or left visibly empty with its reason (O10).
8. **The reference stances set** by Kalli: the probability each credibility item implies (CB-D29).
9. **Freeze:** version, date, and the file's hash in the decisions log.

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
- Every base-rate figure has a source, a measure, and a population or year; no two stages multiply unless they share a source.
- Every stance names an item that exists.

## Done when

- v1.1 is frozen, validates, and its hash is in the decisions log.

## Close

Ledger entries for each ruling and fork; commit; progress report.

## Progress report

### Found
### Built
### Carried forward
### Lessons
