# Sprint 04 ~ the experiments

**Goal.** E1 to E8 are run, and the pre-registered rule decides which items are reliable enough to enter θ, with every result reported, including the failures.

**Depends on.** Sprint 03. **Shared with.** Kalli alone.

## Read first

- The declared experiment files from Sprint 03
- The master plan's experiment table and data splits
- `roots/statistics/` and `roots/metrics/`, for where agreement metrics belong among the existing primitives

## Build

1. **The scope decision, on Dec 3, before any run:** how large Sprint 05's θ will be. Written down before results are seen.
2. **E1:** v1.0 against v1.1, two runs each, on the development set, with the 9 flip rows reported apart.
3. **E2 and E3:** the compounding and individual ablations, with thread context as one more condition, on the unit tests.
4. **E4:** the paraphrased codebook, against the 0.80 rule.
5. **E5:** names masked against unmasked.
6. **E6:** axes coded directly against the cascade, per axis.
7. **E7:** errors by dialect, on the reference set.
8. **E8:** every result above, for both models.
9. **The decision rule:** BP-κ of at least 0.60 against the reference set, paraphrase agreement of at least 0.80, and the minimum number of positives. Items that fail are reported with their metrics, never dropped silently.

## Forks

- **Runs per condition:** five, or as many as the budget allows past five.
- **The bootstrap unit:** comments, or unit-test pairs, so the two texts of a pair are resampled together.
- **Items with too few positives:** reported as untestable, or pooled with their axis for a coarser test.

## Tests

- Each agreement metric matches hand-computed values on a small known table.
- The bootstrap gives the same interval with the same seed.
- A parse failure, refusal, or span failure is counted and never becomes a 0.
- Every result row names its condition, model, run, and the four hashes.

## Done when

- Every experiment has a results table with 95% intervals, and every item has a pass, fail, or untestable recorded with its metrics.

## Close

Ledger entries for the scope decision and each fork; commit; progress report.

## Progress report

### Found
### Built
### Carried forward
### Lessons
