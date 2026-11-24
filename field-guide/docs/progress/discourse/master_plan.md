# Power inversion in discourse: master plan

**Domain:** discourse. **Plot:** `plots/internet/megan_2022`. **Due:** 2026-12-11 (DS 5500 final report and presentation).
**Written:** 2026-11-20. **Sprints:** 01 to 05. This is its own project, so its sprints count from 01; the Maine sprints in the build ledger are a separate series.
**Decisions:** codebook decisions use the prefix CB- (CB-D01 to CB-D16, in `codebook_v1_1_decisions.md`) so they never collide with the ledger's D-numbers.

The full plan of record, with the estimands, the model, and the experiments, is `full_plan.md` (CB-D36). This file carries the schedule.

## The question

How does discourse about a survivor distort the documented record into a parallel story that preserves a pattern of relational dominance?

| | Research question | What answers it |
| --- | --- | --- |
| RQ1 | What is the shape of the parallel story? | The counter-record card: recurring claims, each typed by the general substitution it performs |
| RQ2 | How does it happen? | The cascade: rules from what a comment says to how it moves the four axes |
| RQ3 | How is it connected? | The model: whether denial of the record and the dominance axes rise together under θ, with misogynoir and carcerality as co-occurring factors |
| RQ4 | What can an LLM learn to measure, and how reliably? | The experiments, E1 to E8 |

θ is the intensity with which a comment section turns the victim into the perpetrator and the perpetrator into the victim, along four axes: credibility, concern, punishment, and power.

Distortion is judged against base rates of power and violence, gathered on a base-rate card. This case is the control: its facts are documented, so an inversion cannot be explained as uncertainty. Her account is the documented account; before and after the verdict is a time contrast (γ), not a question of what is true (CB-D25 to CB-D31).

## What exists after discourse Sprint 01 (2026-11-20, commit cc46fac)

- Codebook v1.0, unchanged since the pilot, at `seeds/codebooks/power_inversion_v1_0.yml` (a 100% rename; a test holds its prompt hash).
- Codebook v1.1, a full draft at `seeds/codebooks/power_inversion_v1_1.yml`: base-rate card as anchor, the case as control, four axes, 30 items, the cascade. Seven items wait for Kalli's rulings. Decisions CB-D01 to CB-D32 in `codebook_v1_1_decisions.md`.
- The comment chain, registered and typed: `normalize_yt_comments`, `window_comments`, `stratify_comments`, `mask_comments`, over the tiers in `seeds/schemas/domains/discourse.yml`. Masking reads `seeds/crosswalks/names/megan_2022_masking.yml`.
- The plot manifest, `plots/internet/megan_2022/manifest.yml`, with a nominal city and crs (PLOT-1).
- The pilot: 83 comments, two Nemotron runs, Kalli's labels under v1.0. `tests/llm_pilot.py disagree` rebuilds its 9 advocacy flips, all on denial comments.

## What gets built

1. The codebook v1.1 seed, with every section marked by audience (model, code, human) and every removable piece numbered as an ablation component.
2. Pipeline fixes: unique columns, masking variants for every person, parent IDs carried to the annotator. Done in Sprint 01.
3. The unit tests: about 60 minimal pairs, with labels known by construction.
4. A prompt builder that assembles the prompt from chosen codebook sections, so an ablation drops a key instead of editing text.
5. The cascade: rules from items to axes, run in code after the model answers.
6. The experiments, E1 to E8.
7. θ for the comment sections: the bifactor model, or its pre-committed fallback to the general factor alone.
8. The base-rate card, a two-sided funnel, given to the annotator as context and tested as ablation 4.

## Four kinds of data, kept apart

| Set | What it is | Used for | Never used for |
| --- | --- | --- | --- |
| Development | the 83 pilot comments | anchors and near-misses in the codebook; E1 | any score reported as accuracy |
| Unit tests | about 60 constructed minimal pairs | E2 to E6, E8 | anchors (the model would be graded on its own instructions) |
| Reference | about 50 new comments, coded blind by Kalli under v1.1 before any LLM output is seen | E5, E7, the decision rule | anchors |
| Corpus | comment sections for θ | the model | evaluation |

## The experiments

| # | Question | Conditions | Scored against |
| --- | --- | --- | --- |
| E1 | Did v1.1 fix the instability? | v1.0 and v1.1, two runs each | run-to-run κ on the development set, the 9 flip rows reported apart |
| E2 | Which pieces help? (compounding) | components 1 to 7, added one at a time | unit tests |
| E3 | Which pieces matter? (individual) | the full codebook minus one component | unit tests |
| E4 | Meaning or phrasing? | original and paraphrased codebook | agreement of at least 0.80 (pre-registered) |
| E5 | Memory or codebook? | names masked and unmasked | unit tests and reference set |
| E6 | Do the rules match the reading? | axes coded directly and derived by the cascade (CB-D16) | agreement per axis |
| E7 | Where do errors fall? | the dialect audit | reference set |
| E8 | Does it hold across models? | two model families | every experiment above |
| E9 | Can it hear dog whistles? | every result above, split by register | coded against overt (CB-D34) |
| E10 | Does it follow the logic? | roles relabeled; gender exchanged | the indicators should not move (CB-D42) |

Thread context (a reply shown with or without its parent) runs as one more condition beside E2 and E3.

Ablation components, in compounding order: 1 item definitions; 2 near-misses; 3 real anchors; 4 base-rate card and record card; 5 lexicon and counter-record; 6 power map and global rules; 7 primer, including the Gregoratto power layer.

## The budget, and what it decides

E2 to E6 with thread context are about 17 conditions over about 120 unit-test comments: about 2,040 labelings per run per model. Five runs and two models make about 20,400, and two stages roughly double the calls.

| Where the annotator runs | Requests per day | Fits by 2026-12-07? |
| --- | --- | --- |
| OpenRouter free tier | 50 | no |
| OpenRouter with credits, 10 comments a request | 1,000 | only with fewer runs, and batching stays a confound |
| Explorer, an open-weight model on one H200 | limited by queue time, not requests | yes |

So O1 (where the annotator runs) is decided mostly by arithmetic. Gated model weights take about a day to approve, so access is requested in Sprint 01.

## Sprints

| Sprint | Dates | Title | Done when |
| --- | --- | --- | --- |
| 01 | Nov 20 | the disagreement read and the pipeline fixes | **closed, cc46fac** |
| 01.5 | Nov 21 | three slides of real progress | **closed**: figures and slides delivered |
| 02 | Nov 24 to 25 | codebook v2.0 lands; the first runs | v2.0 installed and reviewed, the full condition read live through the orchestrator with its agreement scores, v2.0 frozen with its hash; the video frame chosen |
| rest | Nov 26 to 29 | Thanksgiving | nothing is scheduled |
| 03 | Nov 30 to Dec 3 | the unit tests, the reference set, and the annotator | 60 minimal pairs written, 50 reference comments coded blind, one comment answered by each model |
| 04 | Dec 3 to 7 | the experiments | E1 to E8 each have a results table with intervals, and the decision rule has been applied |
| 05 | Dec 8 to 11 | θ and the report | the report and presentation are submitted |

On Dec 3, at the start of Sprint 04, we decide together how large Sprint 05's θ can be: the full corpus, a smaller set of sections, or the general factor alone.

## Rules for every sprint

- No code before the design is confirmed and Kalli says go.
- Before building, read every schema, registry, test and caller the code touches.
- Every sprint opens with its plan and closes with a commit and a progress report.
- The decisions log is append-only.
- Development, unit tests and reference never mix.

## Open items

- **O1.** Where the annotator runs (see the budget).
- **O2.** Does `punishment_opposed` load on θᴳ, or only on θᶜ?
- **O3.** Does each punishment item need a `grounds` field?
- **O4.** New names for items carried over from v1.0.
- **O5.** Is the power value set right (agent, threat, victim)?
- **O6.** What replaces the `uncertain` flag?
- **O8 to O11.** Kalli's rulings on the proposed items, the anchors, the base-rate card's sources, and the names kept unmasked; see the decisions log.
- **PLOT-1.** Make `crs` optional for case plots, and rename `city` to `plot` across the repo.
- **MASK-1.** The pilot's masked sheet stays as produced; new sheets come from `prepare` and the crosswalk.
- **O7.** Closed by CB-D17: sprint docs in `field-guide/docs/progress/discourse/`, the codebook and its decisions log in `seeds/codebooks/`.
- **ID-1.** Closed: codebook decisions keep the CB- prefix. Any other decision in this project takes the ledger's next D-number, found by a grep before minting (the last minted on 2026-11-20 was D-405).
- **SCHEMA-4.** How experiments are declared: read `seeds/schemas/experiment.schema.yml` before Sprint 03 writes any.
- **CORPUS-1.** The 40 to 60 comment sections for θ are not yet acquired. Scheduled in Sprint 02, beside the rulings, so the reference set in Sprint 03 can be drawn from them.

## Risks

| Risk | Guard |
| --- | --- |
| Three weeks, with a holiday inside them | the Dec 3 decision on θ's size; the general-factor fallback |
| GPU queues at the end of the semester | a smaller model also runs on Explorer's older GPUs |
| A reference set of 50 has few positives for rare items | positives reported per item; the minimum-positives rule |
| Kalli codes alone, close to the case | blind coding before any LLM output, a recode of a subset, positionality disclosed |
| Dialect bias | E7 before any claim about flagging |
| Scratch storage is wiped on Tuesday, Dec 1 | nothing that must survive is kept in scratch |
