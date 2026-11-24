# Sprint 02 ~ codebook v2.0 lands, and the first runs

**Goal.** Codebook v2.0 runs through the system: its seeds, primitives, method and condition experiments installed and tested, its drafted unit tests and seeds reviewed by Kalli, and the full condition read live through the orchestrator, ending in a file of agreement scores. Beside it, the video frame is chosen.

**Opens:** 2026-11-24. **Depends on.** Sprint 01 (closed, cc46fac). **Shared with.** Kalli reviews and rules; Claude drafts.

## Read first

- `field-guide/docs/progress/discourse/full_plan.md` (the instrument, the model, the experiments)
- `seeds/crosswalks/discourse/` (the general seeds) and `seeds/crosswalks/discourse/megan_2022/` (this case)
- `plots/internet/megan_2022/unit_tests/discourse_unit_tests.csv` and its README
- `garden/methods/discourse/power_inversion_reading.yml`
- `canopy/tools/discourse_conditions.py`

## Build

1. **Install.** Run `install_discourse_v2.py` once: the discourse domain in the method schema, the method's route, `score_agreement` in the roots registry. Then delete it.
2. **The full suite passes,** the 25 discourse chain tests included.
3. **Review (O13).** Kalli reads every unit test's expected answer and every seed, and rules on what is wrong. A changed answer is a changed seed, logged.
4. **Verify the base rates.** Each `to_verify` row on `gbv_base_rates` is checked against its primary source, or left `to_verify` with its reason.
5. **A dry run** of the full condition through the orchestrator (`--dry-run`), to see every reference resolve.
6. **The first live run:** the full condition on the unit tests, with OpenRouter or a server on Explorer.
7. **The next conditions,** as the budget allows: E5 (role, names) and E10 (roles, gender) first, since each is one run; then E2 and E3.
8. **The paraphrased twin (O14)** of every model-facing seed, for E4.
9. **The video frame:** 40 to 60 videos chosen, each logged with its reason.
10. **Freeze v2.0:** the seeds' hashes recorded in the decisions log.

## Forks

- **Where the first runs read:** OpenRouter's free tier now, or wait for a model on Explorer.
- **Runs per comment:** one for the first pass, or five from the start for soft labels.
- **Which conditions first** after the full one.

## Tests

- Every seed loads by its name alone; no two crosswalks share a name.
- Every structure, move, stereotype and party a seed or unit test uses is declared by the seed that owns it.
- Taking a layer away removes exactly its modules; no real name reaches the reader unless names are chosen.
- An unreadable answer is named and left out, never a zero; relabeling the two people changes no indicator.
- A replay of the known answers agrees perfectly on every testable indicator, overall and by register.
- Every condition file is an ordinary experiment: its method is routed, its choices are the method's, it matches the experiment schema, and it is exactly what the tool writes.

## Done when

- The full condition has run live through the orchestrator and written its agreement scores, and v2.0 is frozen with its hashes logged.

## Close

Ledger entries for the install and each fork; commit; progress report.

## Progress report

### Found
### Built
### Carried forward
### Lessons
