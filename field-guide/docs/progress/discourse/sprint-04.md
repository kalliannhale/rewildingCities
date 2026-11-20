# Sprint 04 ~ the experiments: plan

**Opens:** 2026-12-03. **Domain:** discourse. **Depends on:** Sprint 03.

## The goal

Run E1 to E8, and let the pre-registered rule decide which items are reliable enough to enter θ.

**Done when:** every experiment has a results table with 95% intervals, and every item has a pass or fail recorded with its metrics.

## First, the scope decision

On Dec 3, before any run, we decide how large Sprint 05's θ can be: the full corpus, a smaller set of sections, or the general factor alone. The decision is written down before results are seen.

## Steps

| # | Step | Output |
| --- | --- | --- |
| 1 | E1: v1.0 against v1.1, two runs each, on the development set | did v1.1 fix the flips? |
| 2 | E2 and E3: compounding and individual ablations, with thread context as one more condition, repeated runs, on the unit tests | which components help, and which matter |
| 3 | E4: the paraphrased codebook | agreement against the 0.80 rule |
| 4 | E5: names masked and unmasked | memory against codebook |
| 5 | E6: axes coded directly against the cascade | agreement per axis |
| 6 | E7: errors by dialect, on the reference set | the dialect audit |
| 7 | E8: every result above, for both model families | transfer across models |
| 8 | The decision rule: BP-κ of at least 0.60 against the reference set, paraphrase agreement of at least 0.80, and a minimum number of positives | items in and out, none silently dropped |

## Metrics

Per item and per axis: precision, recall, F1, Brennan-Prediger κ, Cohen's κ, positives, all with bootstrap intervals. Parse failures and refusals counted, never coded 0.

## Not in this sprint

Fitting θ.

## Risks

- Too few positives for rare items. They are reported as untestable, not as failures.
- A result looks surprising. It is read as its reader would read it before it is written up.

## Progress report

### Found
### Built
### Carried forward
### Lessons
