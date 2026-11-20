# Sprint 01.6 ~ E1, the first experiment: do the examples steady the reader?

**Goal.** One experiment, designed like the DS 5500 LLM Experiments lecture and checked against Bean et al. (2025), run today on the development set: does removing the codebook's examples change how stable the annotator is from run to run? Its pre-registration is committed before any run.

**Opens:** 2026-11-21. **Depends on.** Sprint 01 (closed, cc46fac; head 629d6b8). **Shared with.** Kalli alone.

## Read first

- `tests/llm_pilot.py`: `call_model`, `parse_array`, `validate`, `label_fields`, `INSTRUCTIONS`, which E1 reuses unchanged
- `seeds/codebooks/power_inversion_v1_1.yml`: the audience of every section, and the ablation numbers 2 and 3 (near-misses, anchors)
- Bean et al. (2025), sections 5.2, 5.5 and 5.6

## Build

1. **`tests/llm_experiment.py build`.** The prompt builder: every section written for the model, in file order; `case_module` keeps only its model subsections, so masking never reaches the prompt; items lose `status` and `replaces_v1`. An ablation removes keys at any depth instead of editing text. C0 reproduces the pilot's prompt hash, 46dac0fa8227.
2. **The contamination test.** A development comment counts as quoted when six of its words in a row appear in a prompt, or, for a shorter comment, when it matches a quoted string. C1's prompt quotes 31 of the 83 comments. Those rows are scored apart; every conclusion rests on the 52 held-out rows.
3. **Per-batch ids.** Comments reach the model as c01, c02, and so on. The codebook names development rows by key (the counter-record lists `rows: [r0001, ...]`), so a shared key would point the model at its own answer.
4. **`run`.** Every condition and run, in interleaved rounds, six at a time, at least 3.2 seconds between request starts. Every comment goes through both stages. A run is written only when whole, so a stopped run leaves complete rounds and resumes where it stopped.
5. **`score`.** Fleiss' kappa across runs, per item and pooled; positive unanimity; a bootstrap that resamples comments; the paired difference C1 minus C2; every failure counted and never scored as 0.

## Pre-registration (written before any E1 run)

| | |
| --- | --- |
| Question | Do the examples (anchors, near-misses, hard cases) make the annotator more stable from run to run? |
| Conditions | C1, codebook v1.1 for the model (hash 75e1bdf3d6fe). C2, C1 without its examples (7bc882bd25fe). C0, codebook v1.0 as in the pilot (46dac0fa8227), for context only |
| Held fixed | The model (`nvidia/nemotron-3-ultra-550b-a55b:free`), temperature 0, batches of 10 drawn once with seed 5500, both stages for every comment, per-batch ids |
| Runs | 5 per condition |
| Unit | A comment. The bootstrap resamples comments (2,000 times, seed 5500), so all of a comment's items move together, and the same resample is used for C1 and C2, because both read the same comments |
| Rows | The 52 comments no prompt quotes. The 31 quoted rows are reported apart, as a contamination check |
| Primary endpoint | Fleiss' kappa across the 5 runs, pooled over every v1.1 binary item except the uncertainty flags |
| Decision rule | The 95% interval of kappa(C1) minus kappa(C2) excludes 0. Above 0: the examples steady the reader. Below 0: they unsettle it. Including 0: no difference detected, which is not evidence of no difference |
| Secondary | The advocacy family (`credibility_accused_affirmed`, `punishment_accused_opposed`, `power_accused_victim`), the items that flipped in the pilot |
| Stated in advance | The held-out rows contain about 4 comments with any advocacy code, so the secondary endpoint is expected to be too weak to decide. Its interval is reported, not a verdict |
| C0 | Reported beside the others, never tested against them: v1.0 and v1.1 items are different constructs |
| Failures | Parse failures, refusals, and items coded 1 without an evidence span are counted per condition. A row that failed in any run is left out of that item |
| Not claimed | Stability is not validity. A reader can be reliably wrong. Agreement with a human reference waits for Sprint 03's blind reference set |

## Forks

- **The factor.** Examples (components 2 and 3), because the lecture found that examples helped the most and the near-misses are where v1.1 answers the advocacy boundary. *Decided.*
- **The primary endpoint.** Pooled over every item, with the advocacy family secondary, because the held-out rows hold too few advocacy comments to decide alone. *Decided, and recorded here before the run.*
- **C0's new runs** use the new protocol (both stages for every row, fixed batches, per-batch ids), so its five runs are comparable with each other. The pilot's two runs stay as they were produced. *Decided.*

## Tests

- C0's prompt hash is the pilot's.
- The prompt holds no section written for code or humans, and items keep their definitions.
- C2 equals C1 with the example keys removed, and nothing else.
- The contamination test finds a quoted comment and not a common word.
- Batches are the same whatever order the rows arrive in, and cover every row once.
- Fleiss' kappa matches a hand-computed table, and is undefined, not perfect, when no run says 1.
- The bootstrap repeats with the same seed.
- A row that failed in any run is left out, never scored 0.
- An item coded 1 without a span is recorded.

## Bean et al. (2025), applied to this project

| Recommendation | Where this project stands |
| --- | --- |
| 5.1 Define the phenomenon | θ is defined, and it is a composite: four axes for two people, each item measured separately. The near-misses are the negative definitions the paper recommends for a contested phenomenon |
| 5.2 Measure only the phenomenon | Known confounds: the 30-field JSON format, batching, routing (removed from E1), thread context (21 of 83 development comments cannot be read without their parent), and the model's own memory of a famous case |
| 5.3 A representative dataset | The development set is one video's comments, a convenience sample. The θ corpus is drawn by stratified sampling (Sprint 02). The minimal pairs test known sensitivities, and E4 tests paraphrase |
| 5.4 Reusing datasets | v1.0 is kept byte-for-byte and crosswalked to v1.1. C0 is reported as context, not as a baseline to beat |
| 5.5 Contamination | Two kinds. In the prompt: 31 of 83 development comments are quoted as examples, so they are scored apart, and per-batch ids keep row keys from leaking labels. In training data: the case is famous and the comments are public, so E5 (masked against unmasked) tests whether the model reads from memory, and the reference set comes from sections never shown to the model |
| 5.6 Statistics | Five runs per condition, Fleiss' kappa, a comment-level paired bootstrap, one pre-registered primary endpoint. The pilot showed why the metric matters: Brennan-Prediger kappa passed items whose positive agreement was 0.50. One human coder, with positionality disclosed |
| 5.7 Error analysis | The 9 pilot flips were all on denial comments and all on the advocacy boundary, and none were routing artifacts. Drafting v1.1 labels found five gaps in the codebook |
| 5.8 Justify construct validity, and downstream use | θ is built from these item codes, so run-to-run instability is measurement error θ must carry. The Bayesian model takes each item's error rate from this evaluation. Sections are flagged only after the dialect audit (E7) |

## Done when

- The pre-registration is committed before the first run, E1's runs are complete or stopped at a whole round, and `score` has written `e1_summary.csv` and `e1_items.csv`.

## Close

Commit the tools and this plan before the run (the commit dates the pre-registration). After the run, a progress report here. Ledger entries for the three forks.

## Progress report

### Found
### Built
### Carried forward

- SCHEMA-4: E1 is declared in this document, not yet in `seeds/schemas/experiment.schema.yml`. Sprint 03 moves it there.
- The development sheet drafted in v1.1 (`megan_2022_dev_v1_1_DRAFT.csv`, outside the repo): Kalli checks it; it enters only as a labeled development diagnostic.

### Lessons
