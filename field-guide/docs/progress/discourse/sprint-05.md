# Sprint 05 ~ θ and the report

**Goal.** θ is estimated for each comment section with the items that passed, beside the reference layer's distortion and the descriptive balances, and the study is written up.

**Depends on.** Sprint 04 and its Dec 3 scope decision. **Shared with.** Kalli alone.

## Read first

- Sprint 04's results and the decision rule's verdicts
- Report 1, section 5.4 (the model, the priors, the fallback)
- `roots/statistics/` for where a model primitive belongs

## Build

1. **Annotate the corpus,** or the agreed subset, with passing items only.
2. **Simulation recovery:** fit the model to simulated data with known θ, θᴹ and θᶜ, before the real fit.
3. **The fit:** the bifactor model in PyMC, or the pre-committed fallback to the general factor.
4. **The reference layer:** each comment's distance from the base rates and the record, by section and by substitution type, with the sensitivity analysis on r.
5. **The section descriptives:** concern balance, credibility balance, carceral asymmetry.
6. **The counter-record read:** which substitution types appear, and how often.
7. **The report and the presentation.**

## Forks

- **Structure:** compare the bifactor with the unidimensional and correlated alternatives by LOO-CV, or fit the bifactor alone if time is short.
- **How θ and distortion are compared:** a correlation across sections, or distortion entered as a section covariate in the model.
- **Thread context in the corpus run:** on for every reply, or only where E2 and E3 showed it helped.

## Tests

- Simulation recovery: recovered θ tracks the true θ within its intervals.
- The fallback runs when the bifactor fails to converge (R-hat above 1.01 or divergences).
- No descriptive balance enters the model's likelihood.
- The reference layer's distortion is unchanged when the model is refit, since it reads labels, not θ.
- With r fixed at 0.95, 0.99 and 0.999, every section's distortion is reported at all three.
- Every section's θ is reported with its interval and its number of comments.

## Done when

- The report and the presentation are submitted.

## Close

Ledger entries for the fit and each fork; commit; final progress report, and the build ledger updated for the next case.

## Progress report

### Found
### Built
### Carried forward
### Lessons
