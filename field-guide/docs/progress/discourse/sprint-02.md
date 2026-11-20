# Sprint 02 ~ codebook v1.1: plan

**Opens:** 2026-11-22. **Domain:** discourse. **Depends on:** Sprint 01 (masking, parent IDs).
**Decisions in play:** CB-D01 to CB-D16.

## The goal

Write the full v1.1 codebook as a seed, built so that every experiment can assemble its prompt from chosen sections.

**Done when:** every section is written; the cascade turns a toy comment's items into axis values; the file is frozen with its hash recorded.

## Steps

| # | Step | Output |
| --- | --- | --- |
| 1 | General substitution types, written first: minimizing the injury, swapping the perpetrator, agentless harm, captured institutions, invented motive, imperfect victim, generalizing to women | the general layer |
| 2 | Items for credibility, concern and power, to the CB-D06 template, including `credibility_victim_withheld` ("we still don't know") | the items |
| 3 | Carried-over items renamed under CB-D05, and the merges and folds in CB-D11 | O4 closed |
| 4 | The case module: record card, power map, lexicon (`304`, `Roc Nation`), counter-record card, masking | the case layer |
| 5 | The identity module (controlling images), the primer with the Gregoratto layer, global rules, gates and facets | carried forward from v1.0 and revised |
| 6 | The cascade, as rules read by code, never by the model | CB-D01 |
| 7 | The output schema, with unique field names | CB-D15 |
| 8 | A paraphrased twin of every model-facing section, for E4 | E4 ready |
| 9 | Freeze: version, date, hash | v1.1 |

## Reads before building

The v1.0 codebook in full; the 83 development comments; the decisions log; how `llm_pilot.py` reads the codebook today.

## Rules

- Anchors and near-misses come only from the development set, or are marked `constructed`.
- Lexicon entries give meaning, never labels, and list no ordinary features of Black English.
- Every new item carries `scope: general` or `scope: case`.

## Not in this sprint

The unit tests (Sprint 03). Any annotation run.

## Risks

- The codebook grows long enough to cause context pollution. E2 and E3 measure this; the freeze does not wait on it.
- A paraphrase that changes meaning makes E4 meaningless. Kalli reads each paraphrase against its original.

## Progress report

### Found
### Built
### Carried forward
### Lessons
