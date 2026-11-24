# Discourse hand-off after group 5, 2026-11-24

For the next chat, and for Kalli. Read this, then the first hand-off of the day (`handoff-2026-11-24.md`) for the frames and the project paragraph, which have not changed. Then ask for the files named under "Read first" for the step being opened.

## What group 5 built

The model: everything between a judgment grid and a section's θ (D-426 to D-431, CB-D45). The report is `group-5-model.md`; the module map's section 16 lists it.

| Does | Primitive | Writes |
| --- | --- | --- |
| a declared model to simulated data | `roots/statistics/simulate_responses.py` | simulated_grid, simulation_truth |
| the measurement model in PyMC 6 | `roots/statistics/fit_measurement_model.py` | posterior_draws (.npz) |
| two fits compared by PSIS-LOO | `roots/statistics/compare_models.py` | model_comparison |
| a fit against what was planted | `roots/metrics/score_recovery.py` | recovery_scores |
| one profile per section | `roots/metrics/profile_sections.py` | section_profile |
| indicators over time | `roots/metrics/profile_time.py` | temporal_profile |

Shared code: `roots/_shared/measurement.py` (the items, the three-cell rule, error rates from a receipt, one numpy predictor for the three structures, π, R-hat and PSIS-LOO written out, the draws file). `soil/transform/derive_judgments.py` gained `directions_of`, beside the grid and never in it. Tests: `tests/test_discourse_model.py` (17, two of them only where PyMC is installed).

**The ladder (D-426).** higher_order is the plan of record, bifactor its comparison, the general factor alone the pre-committed fallback, fit in its place when any R-hat is above 1.01 or there is any divergence. Descriptive profiles sit beneath both and need no fit.

**The remark that shaped it.** Carrying the coded register's error rates sounds cautious, but a lower sensitivity assumes more missed positives and raises π. For a claim that a discourse inverts power, that is the less cautious direction, so every real fit runs at both registers and the smaller share leads (D-429).

## The first recovery reads (Kalli's machine, PyMC 6.4)

| Read | Result |
| --- | --- |
| 12 sections, higher_order planted, default chains | higher_order missed R-hat by a hair (1.0103 at g[0]); the general factor was fit in its place, as designed |
| A: 30 x 30, general planted, general fit, 2000/2000 chains | converged; θ coverage 0.967, r 0.665; share bias -0.004, coverage 0.80, r 0.755 |
| B: 30 x 30, higher_order planted and fit, 2000/2000 chains | converged (R-hat 1.005); θ coverage 0.933, r 0.783; share bias +0.052, coverage 0.60, r 0.879 |

**Found, not yet fixed: the share intervals are too narrow (D-432).** `measurement.weighted_share_draws` averages each comment's π inside a draw, so the interval holds the uncertainty in the probabilities but not the coin flip of each comment's outcome. Run A is the proof: the model fit the world it assumes, its share was unbiased (-0.004), and coverage was still 0.80. The fix draws each comment's z from its π inside every draw, seeded. Also: a correlation over planted values that do not vary must be blank (g printed 0.0 from floating-point noise); `score_recovery` must write "not comparable" for ρ, γ, d and the loadings when the planted and fitted structures differ; and 2000 tune, 2000 draws, target_accept 0.95 become the fit's defaults (run B converged cleanly with them). Add a test: a matched simulation whose share coverage is checked.

**Read, not a bug:** θ intervals are honest (coverage above 0.93) but 30 comments per section ranks sections only moderately (r 0.67 to 0.78). Simulating 60 and 100 comments per section tells the report how many a section needs. ρ came back high in B (+0.29) under the Beta(2,2) prior with 30 sections; it belongs in MODEL-1.

## Open, for Kalli

- **CB-D45, the balances** (drafted in `profile_sections.py` and the group 5 report).
- **MODEL-2, the recovery rule.** Claude's proposal: coverage 0.85, r 0.80, for θ and the section shares.
- **MODEL-3, the comparison margin.** Claude's proposal: 2 standard errors.
- **MODEL-1.** Report 1, section 5.4 (priors, identification, fallback) and the October plan's gates, filter miss rate and DIF, read against the build. Report 1 lives outside the repo.
- Still open from earlier: the classifiers Report 1 names (Detoxify `unbiased` is a placeholder), the two drafted seeds (criterion, knowledge questions), the unit tests' review, holding the blind sheet before any model reads it.

## Carried forward

- **D-432 first**, before group 6: the share fix and the three small ones above.
- **TOX-1.** `compare_toxicity` writes 0 for both "beyond" and "inconclusive"; only its note tells them apart.
- **LOO by comment** can run high Pareto k (each comment has its own latents); the count is reported, K-fold by section is the remedy.
- **The general factor and a structured fit use different cells**, so `compare_models` refuses that pair; higher_order against bifactor is unaffected.
- **Section covariates X_j (β) and DIF** are not built.
- **AUD-1, E12's format comparison, the runner's xlsx** (from group 4).

## The steps left

**D-432, the share fix.** Small; one zip. Read first:

```
zip ~/Downloads/share_fix_read.zip roots/_shared/measurement.py roots/metrics/score_recovery.py roots/metrics/profile_sections.py roots/statistics/fit_measurement_model.py tests/test_discourse_model.py field-guide/docs/progress/discourse/group-5-model.md
```

**Group 6, the garden.** The curiosities (power and reader families) and methods of the module map as files, one experiment-id registry (ids never move: E6 the cascade check, E11 the knowledge read, E12 format and parsing, E13 failure modes, E14 construct validity), then experiment files for the audits and the model: simulation recovery at 30, 60 and 100 comments per section; the fit at both registers; the higher_order against bifactor comparison. The open fork: whether these live as new condition kinds in `canopy/tools/discourse_conditions.py` or as hand-written experiments beside it. Read first:

```
zip ~/Downloads/garden_read.zip seeds/schemas/curiosity.schema.yml seeds/schemas/method.schema.yml seeds/schemas/experiment.schema.yml garden/curiosity-space/index.yml garden/methods/index.yml garden/experiments/index.yml garden/curiosity-space/discourse/power_inversion_in_discourse.yml garden/methods/discourse/power_inversion_reading.yml garden/curiosity-space/information/broadband_access.yml tests/test_method_schema.py tests/test_discourse_chain.py tests/discourse_runner.py canopy/tools/discourse_conditions.py field-guide/docs/progress/discourse/module_map.md canopy/pr_io.py
```

`tests/discourse_runner.py` names a step's output json or csv by its type; group 6 extends it for xlsx (the audit sheets), npz (posterior_draws) and the simulation's sibling truth file.

**Group 7, the case seeds move into the plot.** Unchanged from the group 4 hand-off. Read first:

```
zip ~/Downloads/plot_refs_read.zip canopy/orchestrator/references.py canopy/orchestrator/resolution.py canopy/orchestrator/registry.py tests/discourse_runner.py tests/test_crosswalk_reference.py tests/test_discourse_seeds.py tests/test_discourse_audits.py plots/internet/megan_2022/manifest.yml canopy/tools/discourse_conditions.py
```

## How Kalli works (the parts that matter here)

Unchanged: design first, about four forks as a tree with intuitions; revise each against error and drift when she says go; Claude writes the code until delivery and delivers zips to `~/Documents`; read zips go to `~/Downloads`; read every schema, registry, test and caller first; a baseline checker before every full unzip; numbered commands, each explained in plain words; guarded commits; ledger entries with `cat >>`; grep before minting. No em dashes, no inline shell comments, quote every glob, and a data check is a read. Primitives run by hand need `PYTHONPATH=.` from the repo root. To print a long table, use `python -c "import csv,sys; [print(' | '.join(r)) for r in csv.reader(open(sys.argv[1]))]" <file>`, since `column` collapses empty cells. Next: **D-432**.

## What not to redo (lessons from group 5)

- **Read the plan of record before a hand-off's summary of it.** One sentence in the group 4 hand-off had renamed the fallback.
- **Check a cautious-sounding choice against the direction of the claim.** "Carry the worse error rates" overstates the finding here.
- **A new major version can move a default without an error.** PyMC 6 and ArviZ 1 changed the interval, the sampler and the data structure; name every setting a number depends on.
- **Write the textbook statistic out and check it against a known answer.** PSIS-LOO matched exact leave-one-out before anything was built on it.
- **Test a recovery on the world the model assumes first.** A misspecified pairing (higher_order planted, general fit) cannot tell a bug from a mismatch; the matched run found the share bug.
- **A posterior mean of probabilities is not a posterior of outcomes.** An interval for a realized share must carry each unit's own chance.
