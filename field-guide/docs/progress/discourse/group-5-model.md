# Discourse group 5: the model

**2026-11-24. D-426 to D-431, CB-D45.** The measurement model, its simulation and recovery, its comparison, and the descriptive profiles that ship whatever the model does.

## Goal

Build everything between a judgment grid and a section's θ, so that the model is proven on simulated data before it meets the corpus, and so that the report has section profiles even if no fit converges.

## The ladder

```
  full model        higher_order (the plan of record), bifactor its comparison
      |  does not converge (any R-hat above 1.01, or any divergence)
      v
  general factor    the pre-committed fallback, fit in its place, and said
      |  does not converge either
      v
  profiles          weighted shares, structures, balances: no fit needed
```

## What runs, in order

```
simulate_responses  ->  fit_measurement_model  ->  score_recovery         (before any real fit)
judgment_grid + masked_comments + evaluation receipt
                    ->  fit_measurement_model  ->  compare_models         (higher_order against bifactor)
                                               ->  profile_sections       (theta and pi, when converged)
judgment_grid + masked_comments (+ labels)     ->  profile_sections, profile_time   (always)
```

## Progress report

### Found

- **The fallback was misnamed downstream.** The plan of record (`full_plan.md`, `master_plan.md`, `sprint-05.md`) names the general factor alone as the pre-committed fallback. The group 4 hand-off said descriptive profiles. Both are kept, as two rungs (D-426).
- **The balances could not be computed from the grid.** The grid keeps reversal cells and pools every counter-direction into `counter_reporter` and `counter_reported`, so concern for her cannot be told apart from belief in her. The balances are read from the labels instead, through `derive_judgments.directions_of`, and the grid is unchanged (D-430). CB-D10 named the balances without defining them; CB-D45 drafts the definitions.
- **The coded register's error rates raise π.** The plan's risk table says carrying the coded rates makes θ widen instead of bias. A lower sensitivity assumes more missed positives, which raises π: for an instrument whose claim is that a discourse inverts power, that is the less cautious direction. Every real fit runs at both registers (D-429).
- **About 50 reference comments cannot give per-cell error rates.** Almost no axis-by-structure cell will reach five reference positives. The fit takes `rates_scope: "axis"` to pool an axis's cells, and the unit tests can be written to cover cells. Every cell left out of a fit is listed with its reason.
- **PyMC 6 and ArviZ 1 changed what a default means.** ArviZ's default interval is now a 0.89 equal-tailed one, a fit returns an `xarray.DataTree`, and an installed nutpie becomes the default sampler. No number here uses a library default: the sampler is named, and every interval is the central 95%, said in its row (D-428). `h5netcdf` 1.8 needs `h5py`, installed separately; installing it moved `opencv` to its headless build and `hdf5` to 2.2. The full suite passed after both installs (1,836).
- **`compare_toxicity` already judges by the whole interval** and names an inconclusive result in its note (D-425's open question). Its value column holds 0 for both "beyond" and "inconclusive", so only the note tells them apart (TOX-1).
- **Report 1, section 5.4 is not in the repo.** Sprint 05 points to it for the priors and the fallback; the full plan points to the October plan for identification, the gates, the filter's miss rate and DIF. The priors here are stated defaults, recorded in every receipt, and not yet reconciled (MODEL-1).

### Built

- `roots/_shared/measurement.py`: the items (`<axis>__<structure>`), the three-cell rule, error rates read back from an evaluation receipt, one numpy predictor for the three structures, π, rank-normalized split R-hat and PSIS-LOO written out, and the draws file.
- `roots/statistics/simulate_responses.py`: a declared model to a `simulated_grid` and its `simulation_truth`. se and sp have no default.
- `roots/statistics/fit_measurement_model.py`: PyMC 6, NUTS, 4 chains; z marginalized; target loadings positive and cross-loadings with small-variance priors (the Bayesian form of ESEM, named as such); θ per section, power reversal above the structure factors, γ for a declared event with its own day as its own coefficient; the fallback to the general factor; π and each comment's log likelihood saved with the draws.
- `roots/statistics/compare_models.py`: PSIS-LOO by comment, refused unless both fits hold the same comments and cells, judged by a margin the run must declare.
- `roots/metrics/score_recovery.py`: coverage, correlation, bias and rmse; θ and the section shares judged by numbers the run must declare.
- `roots/metrics/profile_sections.py` and `roots/metrics/profile_time.py`: weighted shares with intervals, the structures and their joint rates, the balances, θ and π share from a converged fit, before-and-after contrasts with the event's own day left out; anything under `min_comments` (floor 5) is a count only.
- `soil/transform/derive_judgments.py`: `direction_names`, `directions_of` and `derive_directions`, beside the grid, never in it.
- Six types in `seeds/schemas/domains/discourse.yml`; six primitives in `roots/_registry.yml`; `pymc`, `h5netcdf`, `h5py` in `environment.yml`.
- `tests/test_discourse_model.py` (17): PSIS-LOO against exact leave-one-out on a conjugate model; R-hat on chains that agree and disagree; cells only in the likelihood; the three-cell rule; π through the error rates; rates read back from a receipt; typed-in rates refused for a reading; the join refused; a simulation's declared reader and its truth; recovery and comparison judged by declared numbers; weighted shares, small sections, balances, the event day; and two that run only where PyMC is installed: the numpy likelihood equal to PyMC's own, and a small simulation fit through the contract.

### Carried forward

- **MODEL-1.** Report 1, section 5.4 (priors, identification, the fallback) and the October plan's gates, filter miss rate and DIF, read against this build. The section covariates X_j (β) are not built: no covariate is declared yet.
- **MODEL-2, Kalli's call.** The recovery rule: `min_coverage` and `min_correlation`. Claude's proposal: 0.85 coverage of the 95% intervals and r of at least 0.8, for both θ and the section shares.
- **MODEL-3, Kalli's call.** The comparison margin `clear_margin_se`. Claude's proposal: 2.
- **The first PyMC runs are on Kalli's machine.** Claude's environment has no PyMC, so the two PyMC tests and every sampling path run there first. Expect one fix round.
- **LOO by comment.** Each comment has its own latent factors, so its Pareto k can run high. The count is reported; K-fold by section is the remedy if it is large.
- **The general factor and a structured fit use different cells** (the general factor keeps cells whose structure has no factor), so `compare_models` refuses that pair. The planned comparison, higher order against bifactor, is unaffected.
- **Experiment files** for simulation recovery, the comparison and both registers come with group 6.
- **TOX-1.** `compare_toxicity` could write "inconclusive" in its value column, not only its note.
- **A fit's full DataTree is not saved.** The draws file holds every parameter but the per-comment latents, plus π and the log likelihood; `h5netcdf` and `h5py` are installed for saving a whole tree by hand.

### Lessons

- **Read the plan of record before a hand-off's summary of it.** One sentence in a hand-off had renamed the fallback.
- **Check a cautious-sounding choice against the direction of the claim.** "Carry the worse error rates" sounds careful and, here, overstates the finding.
- **A new major version can move a default without an error.** Name every setting a number depends on: the sampler, the interval, the chains.
- **Write the textbook statistic out, then check it against a case with a known answer.** PSIS-LOO matched exact leave-one-out on a conjugate model to within 0.1 before anything was built on it.
