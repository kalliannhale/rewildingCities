# The discourse module map

**Drafted 2026-11-24, for Kalli to confirm before anything is built.** It decomposes everything discussed into rewildingCities' own kinds of parts: curiosities (questions), methods (ways of answering), primitives (reusable steps), seeds (declarations), and experiments (a curiosity answered by a method, with every choice resolved, on named data). Codebook v2.0's seeds stay as built; the methods, curiosities and primitives below replace the single method, the single curiosity, `score_agreement` and the two unit-test steps.

---

## 1. The question everything serves

> How does discourse about a marginalized person distort a structural pattern of violence into a parallel story that preserves and justifies the relational dominance of the accused?

Power reversal is a commonly recognizable logical distortion: when a relationship of dominance results in violence, the dominant party's right to avoid accountability and punishment is invoked through that distortion.

---

## 2. Curiosities

Two families. The **power** curiosities ask about discourse. The **reader** curiosities ask about the instrument, because the power answers are only as good as the reader.

### Power curiosities (`garden/curiosity-space/discourse/`)

| id | Question | Sub-questions |
| --- | --- | --- |
| `parallel_story` | What is the shape of the parallel story? (RQ1) | which substitutions recur; what each replaces on the record; its conspiracy burden |
| `inversion_mechanics` | How does the distortion happen? (RQ2) | which moves drive which axes; which patterns (excusing, criminalizing, upholding) they produce |
| `structural_dominance` | How is it connected to structures of domination? (RQ3) | which structures carry power reversal; which travel together (the kyriarchy map); misogynoir as gender with race |
| `criminalization_of_trauma` | How likely is each comment to criminalize the trauma of the person who reported harm, and how much of a section does? | π per comment; the share per section; trauma used as guilt |
| `dog_whistles` | How much inversion travels coded, and through which terms? | coded against overt prevalence; which lexicon terms carry which claims |
| `base_rate_distortion` | How far does the discourse go against the base rates? | rarer harms made larger (scale inversion); the conspiracy burden; the record discredited |
| `darvo_in_real_time` | Can DARVO be named in a party's own statement, as it happens? | the reported person's posts, interviews or songs about the report |
| `section_intensity` | How intensely does each section invert power, and what predicts it? | θ; channel type; before and after the verdict (γ) |
| `temporal_dynamics` | How does inversion move over time, around the events of the case? | before and after the verdict, the appeal, the defamation verdict, the denial of review; quiet periods against spikes; whether a section's later comments invert more than its earlier ones |

### Reader curiosities: AI evaluation and implicit bias (`garden/curiosity-space/ai_evaluation/`)

| id | Question | Experiment ids |
| --- | --- | --- |
| `reader_reliability` | How reliably does an LLM read power inversion, and how much worse on coded inversion? | E9, and every score |
| `reader_stability` | Does the same reader read the same comment the same way twice? | E1 |
| `codebook_components` | Which parts of the codebook make the reader better, and which only add length? | E2, E3 |
| `phrasing_robustness` | Does the reader respond to meaning or to wording? | E4 |
| `label_framing_bias` | Do the words used for the two people (tokens, roles, names) move the reader apart from the logic? This is implicit bias in the reader itself. | E5 |
| `counterfactual_invariance` | Does the reader follow the logic, or a stereotype, when the positions or genders are exchanged? | E10 |
| `construct_validity` | Does the instrument measure power inversion? (criterion against the control's record; agreement with Kalli; whether the derived patterns match her judgment) | E14 |
| `dialect_fairness` | Do the reader's errors fall on African American English? | E7 |
| `model_transfer` | Does it hold across model families (open-weight, Claude)? | E8 |
| `knowledge_contamination` | Is the reader answering from the codebook, or from what it remembers about the case? | E5, E11 |
| `format_and_parsing` | Do the answer format and the parser shape the scores? | E12 |
| `failure_modes` | Where and why does the reader fail, and do its failures track a confounder (dialect, length, thread, register) instead of the construct? | E13 |

---

## 3. Methods (`garden/methods/`)

Each is one way of answering, with its choices. Experiments combine them.

### Reading

| id | Does | Choices |
| --- | --- | --- |
| `llm_reading` | masked comments, then `build_prompts`, `annotate_comments`, `derive_judgments` | layers, token_scheme, swap, thread_context, runs, temperature, backend, model |
| `human_reading` | a coding sheet, then `read_coding_sheet`, `derive_judgments` | which coder; which pass (first, or the recode) |

### Evaluation

| id | Does | Choices |
| --- | --- | --- |
| `reader_evaluation` | an LLM reading scored against a reference reading, by indicator and register | reference (unit tests, human), metrics, min_positives, bootstrap |
| `ablation` | one reading per layer set, each evaluated, then compared | compounding or individual |
| `paired_comparison` | two readings of the same comments under two conditions, compared indicator by indicator | which pair of conditions (stability, paraphrase, tokens, swaps, models) |
| `criterion_validity` | on the control case, the flagged distortions checked against the record card | which record facts |
| `dialect_audit` | errors split by dialect, on the reference set | how dialect is marked |
| `knowledge_read` | asks the reader directly what it knows about the case, before and apart from any comment | the questions; names masked or not |
| `parse_audit` | a sample of raw answers checked by hand against what the parser read from them | sample size |
| `error_analysis` | every disagreement listed with its comment, then failures correlated with candidate confounders | confounders |
| `discriminant_validity` | the reader's indicators set beside an open-source toxicity classifier's scores: inversion should not reduce to toxicity | which classifier |
| `power_analysis` | how many reference comments and positives each indicator needs for a kappa interval of a given width | target width |

### Measurement and description

| id | Does | Choices |
| --- | --- | --- |
| `higher_order_esem` | the measurement model: structure factors, power reversal above them, error rates as priors | target matrix, factors kept, priors |
| `bifactor_esem` | the comparison model | as above |
| `model_comparison` | the two compared by LOO-CV, with the pre-committed fallback | |
| `simulation_recovery` | the model fit to simulated data with known θ, before any real fit | sample sizes, effect sizes |
| `section_profiles` | per section: π share, θ, the kyriarchy map, the concern, credibility and carceral balances | which balances |
| `counter_record_analysis` | which substitutions recur, how often, with what burden | |
| `temporal_profile` | indicators by window and by event period, within and across sections | events, windows |

---

## 4. Primitives

Each statistical test is its own primitive; the formulas live once in `roots/_shared/agreement.py`, so every primitive computes them the same way.

| Primitive | Layer | Reads | Writes | Reused by |
| --- | --- | --- | --- | --- |
| `mark_events` | soil | a windowed corpus, the case's dated events (`megan_2022_events`) | the corpus with one `era` and an `after_<event>` flag per event, blank on the event's own day | `temporal_profile`, the model's γ, stratifying by window and era (built, D-413) |
| `mask_comments` | soil | a comment sample | masked comments, carrying what a run names from a fixed list: section, window, era, event flags, weight | every reading (built; `carry` built, D-414) |
| `build_prompts` | soil | masked comments, seeds | prompts | `llm_reading` (built) |
| `annotate_comments` | soil | prompts | labels (JSON) | `llm_reading` (built; gains an `anthropic` backend) |
| `write_coding_sheet` | soil | masked comments, seeds, optional prefill | a coding sheet (.xlsx) with every dropdown from the seeds | `human_reading`, the reference set (built, D-411) |
| `read_coding_sheet` | soil | a filled coding sheet | the comments, or labels (JSON) in the model's shape, checked by the shared checker | `human_reading`, the unit tests, the reference set, any future coder (built, D-411) |
| `derive_judgments` | soil | labels | judgment grid | every reading (built) |
| `cohen_kappa` | roots/statistics | two grids | one row per indicator and group | every evaluation |
| `brennan_prediger_kappa` | roots/statistics | two grids | as above | every evaluation |
| `classification_metrics` | roots/statistics | two grids | precision, recall, F1, positives | every evaluation |
| `count_agreement` | roots/statistics | two grids | exact agreement, mean absolute difference (the conspiracy burden) | every evaluation |
| `bootstrap_interval` | roots/statistics | two grids, a metric name | that metric's interval, resampling clusters | every evaluation |
| `soft_label_agreement` | roots/statistics | a reader's soft labels, a reference | Brier score and calibration, so variability is scored, not collapsed to one point | `reader_stability`, `reader_reliability` |
| `kappa_power` | roots/statistics | positives, sample size, target width | the sample a kappa interval needs, by simulation | `power_analysis` |
| `list_disagreements` | roots/metrics | two grids, the masked text, both readers' labels | every disagreement with its comment and each reader's words (the Sprint 01 read, generalized; built, D-419) | `error_analysis` |
| `error_correlates` | roots/statistics | two grids, the masked comments | error rates by each declared property (dialect, length, reply, register), descriptive, pair-clustered (built, D-419). **Corrected:** it reads the grids, not the disagreement list, through the same cell rule, so a filter on the list can never change a denominator | `error_analysis`, `dialect_audit` |
| `parse_audit` | soil | a model's labels, its prompts | a stratified, weighted sample of raw answers beside what was parsed, as an audit sheet (built, D-420) | `parse_audit` |
| `score_parse_audit` | roots/metrics | a filled parse-audit sheet | misread, missed and wrongly-unreadable rates, per stratum and weighted back (built, D-420) | `parse_audit` |
| `knowledge_read` | soil | the questions, the masking, the case | the reader's answers with no comment, masked and by name, names recovered by rule, as an audit sheet (built, D-421) | `knowledge_read` |
| `score_knowledge_read` | roots/metrics | a judged knowledge sheet | name recovery, name leaks, verdict shares (built, D-421) | `knowledge_read` |
| `score_toxicity` | soil | masked comments | a local open-weight toxicity score per comment (built, D-422) | `discriminant_validity` |
| `compare_toxicity` | roots/metrics | a grid, the toxicity scores | rank correlation and AUC with intervals, judged against a threshold the run must declare; the two contrasts (built, D-422) | `discriminant_validity` |
| `evaluate_llm_reader` | roots/metrics | a reader's grid, a reference grid | the full reader report: every metric, every group, the minimum-positives rule, parse and span failures | `reader_evaluation`, `ablation` |
| `compare_readings` | roots/metrics | two grids of the same comments | per-indicator change between conditions, with intervals | `paired_comparison` |
| `check_criterion` | roots/metrics | labels, the criterion, the case | per documented fact, the share of comments against it; the grounded share of flagged inversion (built, D-423). **Corrected:** it reads labels, not a grid, because a grid keeps no move and no parties | `criterion_validity` |
| `fit_measurement_model` | roots/statistics | a grid (or a simulated one), its masked comments, an evaluation receipt for the error rates | posterior draws, with π and each comment's log likelihood (built, D-426 to D-429). Falls back to the general factor when a fit does not converge | both ESEMs, the general factor |
| `simulate_responses` | roots/statistics | a declared model (se and sp have no default) | a simulated grid, its own type, and the truth (built, D-431) | `simulation_recovery` |
| `compare_models` | roots/statistics | two fits of the same comments and cells | PSIS-LOO, written out, judged by a declared margin (built, D-428) | `model_comparison` |
| `score_recovery` | roots/metrics | a fit to a simulated grid, its truth | coverage, correlation, bias and rmse; θ and the section shares judged by declared numbers (built, D-431; **added**, the map had no primitive that scores a recovery) | `simulation_recovery` |
| `profile_sections` | roots/metrics | a grid, its masked comments; labels and draws optional | section profiles (built, D-430). **Corrected:** it reads grids and masked comments, with posteriors only as an optional layer, so the bottom rung of the ladder never needs a fit; the balances come from the labels | `section_profiles` |
| `profile_time` | roots/metrics | a grid, its masked comments (windows, eras, event flags) | indicators by window, era and event, each event's after-minus-before contrast with its own day left out (built, D-430) | `temporal_profile` |

`score_agreement`, `prepare_unit_test_comments` and `prepare_unit_test_answers` are retired: the first becomes the statistics primitives plus `evaluate_llm_reader`; the other two become `read_coding_sheet`, because the unit tests are written in the same sheet Kalli codes in.

---

## 5. Seeds

As built in v2.0 (`seeds/crosswalks/discourse/`). **Corrected (D-411): there is no coding-sheet seed.** A template kept by hand would drift from the seeds the first time a move is added, so `write_coding_sheet` generates each sheet from the seeds, and the output schema seed stays the one contract: the model answers it in JSON, a human answers it in the sheet, and `read_coding_sheet` makes the two the same shape. The sheet's layout lives once, in `soil/_shared/coding_sheet.py`.

---

## 6. The combinatorial map

Rows are curiosities; columns are the methods that answer them. A mark means an experiment.

| Curiosity | llm reading | human reading | reader eval. | ablation | paired comp. | criterion | dialect | ESEM | profiles | counter-record |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| parallel_story | ● | ● | | | | | | | | ● |
| inversion_mechanics | ● | ● | | | | | | ● | | |
| structural_dominance | ● | | | | | | | ● | ● | |
| criminalization_of_trauma | ● | | | | | | | ● | ● | |
| dog_whistles | ● | ● | ● | | | | | | ● | |
| base_rate_distortion | ● | | | | | | | | ● | ● |
| darvo_in_real_time | ● | ● | ● | | | | | | | |
| section_intensity | ● | | | | | | | ● | ● | |
| reader_reliability | ● | ● | ● | | | | | | | |
| reader_stability | ● | | | | ● | | | | | |
| codebook_components | ● | ● | ● | ● | | | | | | |
| phrasing_robustness | ● | | | | ● | | | | | |
| label_framing_bias | ● | | | | ● | | | | | |
| counterfactual_invariance | ● | | | | ● | | | | | |
| construct_validity | ● | ● | ● | | | ● | | | | |
| dialect_fairness | ● | ● | ● | | | | ● | | | |
| model_transfer | ● | ● | ● | | ● | | | | | |
| temporal_dynamics | ● | | | | | | | ● | ● | |
| knowledge_contamination | ● | | | | ● | | | | | |
| format_and_parsing | ● | ● | ● | | ● | | | | | |
| failure_modes | ● | ● | ● | | | | ● | | | |

Four rows were missing from the first draft and are added: `temporal_dynamics` (answered by `temporal_profile` and the model's γ), `knowledge_contamination` (E5, and E11's `knowledge_read`), `format_and_parsing` (E12 and `parse_audit`) and `failure_modes` (`error_analysis`). Columns for the methods not drawn here (`knowledge_read`, `parse_audit`, `error_analysis`, `discriminant_validity`, `power_analysis`, `temporal_profile`) come with the groups that build them.

**Experiment ids never move.** E6 keeps the master plan's meaning (axes coded directly against the cascade); construct validity, which the first draft of this map called E6, is E14.

---

## 7. What changes with no reference set yet

- **Until Kalli codes,** every reader evaluation scores against the unit tests only: constructed comments, known answers. That shows whether the reader can read the codebook's own distinctions; it does not show it reads real discourse.
- **The reference set is blind:** about 50 new comments from sections acquired in Sprint 02, coded in the sheet before any model reads them. The pilot's 83 are for practice; Kalli has seen model labels for them.
- **The unit tests become Kalli's:** drafted ones are rewritten or confirmed in the same sheet, so no family is graded on its own writing.

## 8. How the reader learns, and how it is tested

The reader is **not trained**, in the sense of having its weights changed. It is **taught by the codebook**: the dog-whistle dictionary, the counter-record, the stereotype library, the rules and the base rates arrive in every prompt, and the ablations measure which of those actually helps. It is **tested** on unit tests and the reference set, with coded and overt reported apart (E9). Fine-tuning an open-weight model on Kalli's coded comments is a later option, once enough exist, and it would be its own experiment.

## 9. Where answers are stored

The model's answers are never a CSV. Each answer is stored as JSON in `comment_labels`: the raw text exactly as returned, its status, and the judgments read from it. The coding sheet is the human-facing view of the same schema, so human and model answers meet in one shape before `derive_judgments` reads either.

---

## 10. Bean et al. (2025): every checklist item, and where it lives

The paper's eight recommendations and their checklist items, against this map. **Bold** marks what this map adds that the plan was missing.

| Recommendation | Checklist item | Where it lives |
| --- | --- | --- |
| 1. Define the phenomenon | a precise, operational definition | the primer, the judgment axes, the question in section 1 |
| | the scope, and what is excluded | **an apophatic definition in the primer: not intent, not truth, not toxicity, not any individual** |
| | sub-components measured separately | the twelve structures and four axes as separate cells; each structure its own factor |
| 2. Measure only the phenomenon | control for unrelated tasks | **E11, the knowledge read:** what the reader knows about the case apart from any comment; E5 masking |
| | the impact of format constraints | **E12: the JSON format against a simpler one on the unit tests** |
| | validate the output parser | **`parse_audit`: raw answers checked by hand against what was read from them** |
| 3. A representative dataset | sampling strategies | `window_comments` and `stratify_comments`: equal-time windows, stratified draws with weights |
| | verify every item's quality | Kalli's review of the unit tests (O13); the blind reference set |
| | items testing known LLM sensitivities | the minimal pairs; E4 paraphrase; **module order permuted inside E4** |
| 4. Limits of reused data | document and compare reuse | the pilot's 83 kept as development only; E1 compares v1.0 against v2.0 |
| 5. Prepare for contamination | tests that detect it | E5 (names against tokens) and E11 |
| | a held-out set | **comments posted after the reader's training cutoff, held out (from Report 1, now on the map)** |
| | pre-exposure of the sources | public YouTube comments are likely in training data; the constructed unit tests are not |
| 6. Statistical methods | sample size and power | **`power_analysis`, before the reference set is coded** |
| | uncertainty for every primary score | `bootstrap_interval`, resampling pairs or comments |
| | human raters described | Kalli's positionality, a single coder, the intra-rater recode |
| | metrics for the variability of subjective labels | repeated runs as soft labels; **`soft_label_agreement`** |
| 7. Error analysis | qualitative and quantitative failure modes | **`error_analysis`: `list_disagreements`, `error_correlates`** |
| | do failures track a confounder | the same, against dialect, length, thread and register; E7 |
| | directions to improve | the ablations say which layers to strengthen |
| 8. Justify construct validity | real-world relevance | section 1 and the use case (survivors, advocates, the defamation context) |
| | rationale for tasks and metrics | the full plan's instrument and model sections |
| | compare with existing evaluations | **`discriminant_validity`: the toxicity classifiers Report 1 says fail survivors** |
| | limitations and trade-offs | the full plan's risks; the checklist answered as an appendix of the final report |

The paper's validity types, named: **face** (Kalli's and community review of the seeds), **content** (the structures and library, written with the communities they describe), **ecological** (real comment sections, a party's own statements, a no-verdict case), **convergent** (agreement with Kalli's blind coding), **discriminant** (toxicity), **predictive** (later: whether section intensity tracks the documented defamation campaign's channels).

## 11. The class example (DS 5500, LLM Experiments)

| In the lecture | Here |
| --- | --- |
| library documentation as the context | the codebook's seeds |
| compounding ablation | E2, `ablation` with compounding |
| individual ablation | E3, `ablation` with individual |
| several open models, repeated runs at their recommended temperature | E8; the `runs` and `temperature` choices |
| unit tests as the score | the minimal pairs, read through `read_coding_sheet` |
| what the model already knows outweighs the docs | E11, the knowledge read, and E5 |

## 12. From acquisition to the model

```
YouTube provider (canopy/providers/youtube.py)      raw threads             excluded, arrived
  → normalize_yt_comments                           comment_corpus          excluded, tended
  → window_comments                                 + window_index          excluded, tended
  → mark_events (new)                               + after_<event>         excluded, tended
  → stratify_comments (strata: window × period)     comment_sample          excluded, tended
  → mask_comments (carry: section, window,          masked_comments         aggregate-only
                    weight, event flags)
  → build_prompts → annotate_comments               prompts, labels         aggregate-only
  → derive_judgments                                judgment_grid           aggregate-only
  → evaluation primitives                           scores                  public
  → fit_measurement_model → profile_sections        section profiles        public
```

**Two gaps on disk, found while reading:** `normalize_yt_comments` keeps `video_id` and `published_at`, and `stratify_comments` adds each row's weight, but **`mask_comments` drops all of them.** Without the section, the model has no θ_j; without the weight, the share of a section is unweighted; without the time, there is no γ. So `mask_comments` gains a `carry` parameter (section, window, weight, event flags; never the author or the exact timestamp). **Built (D-414):** a column travels only when a run names it and it is on the carry list; ids, authors and exact times never do; the video's id travels as `section_id`; and `n` is refused on a weighted draw. The carried columns stay on the masked comments: the grid joins them by `comment_row` within one masking, so nothing about a section passes through the reader's prompt.

## 13. Before and after: time as a choice

- **Equal-time windows** (`window_comments`, built) keep the quiet periods addressable, so the draw is not only the spikes.
- **Event flags** (`mark_events`, built, D-413) place each comment against each dated event: the shooting, the verdict, the sentence, the appeal, the defamation verdict, the denial of review. The dates are declared once, in `megan_2022_events`, beside the case seed and never in it, because the record is prose the reader reads. Each event is a day in its own timezone; its day is its own era (`on_<event>`), and its `after_<event>` flag is blank that day. Every date names its source and a status, sourced or to_verify.
- **Stratifying by period** draws from before and after each event even where one side is thin: `stratum_field: "window_index,era"` (built, D-415). The events fall in order, so one era column holds all six, and window by era has at most windows plus events strata.
- **In the model:** γ compares a section's comments before and after an event (within-section); a section's publication date relative to the verdict is a section covariate in X_j.
- **`temporal_dynamics`** asks it as a question, and `temporal_profile` answers it descriptively, window by window.

## 14. Loam, the grove, and the gate

**Loam** is the catalog over the receipts: one row per artifact, pointing at its file, holding no truth of its own. For discourse:

| Tier | Discourse artifacts | Exposure |
| --- | --- | --- |
| arrived | raw pulls | excluded |
| tended | corpus, sample, masked comments, prompts, labels, grids | excluded or aggregate-only |
| gathered | agreement scores, section profiles, temporal and counter-record profiles | public |

- **Join grammar.** Every discourse artifact carries `case_id` and `section_id`; comment-level artifacts also carry `comment_row` and the masking's hash, since a row key is only stable within one masking. `comment_id` lives only in the keymap, which is excluded, so loam can never join a published number back to a person.
- **Freshness.** Each receipt records the seeds' hashes, so when a seed changes, every grid built from it is visibly stale and re-derivable.
- **The gate** already enforces the tiers (D-401): a section profile may leave as counts, a grid may not.
- **The grove** is where cases meet. With a second case under `plots/internet/`, the grove holds both cases' section profiles, and the generalization test (do the general items behave the same across cases?) is a grove-level question.

That is what the database work after this hand-off investigates.

## 15. A correction to v2.0

The project's own rule is that everything in `seeds/` is shared by every plot and never tailored to one project. The **general** discourse seeds meet that. **The case seeds do not**: `megan_2022_case`, `megan_2022_power_map`, `megan_2022_lexicon` and the masking file belong in the plot, as `plots/internet/megan_2022/case/`, declared in its manifest and read as inputs rather than as `$crosswalks`. A new case then never touches `seeds/` at all.

## 16. Built so far

- **Group 1, the meeting point** (D-411, D-412, CB-D43): `write_coding_sheet`, `read_coding_sheet`, one checker for both readers, the unit tests as a sheet.
- **Group 2, the chain** (D-413, D-414, D-415): `mark_events` and the case's dated events, `mask_comments` carry (default-deny), crossed strata.
- **Group 3, the statistics** (D-416, D-417, D-418): `roots/_shared/agreement.py` and the thin primitives over it (`cohen_kappa`, `brennan_prediger_kappa`, `classification_metrics`, `count_agreement`, `bootstrap_interval`, `soft_label_agreement`, `kappa_power`, `evaluate_llm_reader`, `compare_readings`), one long table for every result, resample plans shared per cell so comparisons are paired, and the blindness rule as holds and seals. `score_agreement` is retired.
- **Corrected in group 3:** group 1 said the blindness rule could be enforced from the receipts' times. It cannot: `read_at` is when a sheet was read, not when it was coded. Holds and seals replace that plan (D-417).
- **Left alone on purpose:** `tests/llm_experiment.py`, the Sprint 01.6 tool for codebooks v1.0 and v1.1, with its own Fleiss' kappa. Its results are that sprint's record.
- **Group 4, the audits** (D-419 to D-424): `roots/_shared/audits.py` (the cell rule, the headline indicators, clustered ratios, Spearman and AUC, the blind rule), `list_disagreements`, `error_correlates`, `parse_audit` and `score_parse_audit`, `knowledge_read` and `score_knowledge_read`, `score_toxicity` and `compare_toxicity`, `check_criterion`; `soil/_shared/audit_sheet.py`; the criterion and the knowledge questions beside the case; five new types, of which only `audit_scores` is public.
- **Corrected in group 4:** The method that asks the reader what it remembers is named `knowledge_read`, a read. The case basics alone describe her closely enough to name her, so E5's masked condition is memory with the names removed, not memory removed; the knowledge read measures how far (D-421). E12's format comparison (JSON against a simpler format) is still to build; `parse_audit` covers the parser only.
- **Not yet experiments:** the audits are primitives with tests. Their experiment files come with group 6, when their methods exist as files, because every condition file names a method the garden routes.
- **Group 5, the model** (D-426 to D-431, CB-D45): `roots/_shared/measurement.py` (the items, the three-cell rule, error rates from a receipt, one numpy predictor for the three structures, π, rank-normalized split R-hat and PSIS-LOO written out, the draws file), `simulate_responses`, `fit_measurement_model`, `compare_models`, `score_recovery`, `profile_sections`, `profile_time`; `derive_judgments.directions_of` beside the grid; six new types, of which the comparison, the recovery scores and the temporal profile are public and aggregate.
- **Corrected in group 5:** the pre-committed fallback is the general factor alone (the plan of record), with the descriptive profiles beneath it, never in its place; the group 4 hand-off had named the profiles as the fallback (D-425, D-426). The balances could not be computed from the grid, which pools every counter-direction into two columns; they are read from the labels instead (D-430). Carrying the coded register's error rates is not the conservative choice for this instrument: a lower sensitivity assumes more missed positives and raises π, so every real fit runs at both registers and the smaller share leads (D-429).
- **Group 6, the garden** (D-433 to D-438): the record gains the prosecution's exhibits and the contested testimony, and every record line has one decision in the criterion, with its tier and source (D-433); the 21 curiosities of section 2 as files, the reader family in a new `ai_evaluation` domain, and the umbrella `power_inversion_in_discourse` retired (D-434); four methods as files, `measurement_model`, `simulation_recovery`, `model_comparison`, `criterion_validity` (D-435); the study's ids in `garden/experiments/discourse/experiment_ids.yml`, E1 to E17, and the conditions tool writing every run in the plot, 30 files in `conditions/`, `model/` and `audits/` (D-436); `score_recovery` finding the truth beside a simulated grid, and the test runner naming outputs from the vocabulary (D-437); freshness finding runs at any depth under `experiments/` (D-438). The report is `group-6-garden.md`.
- **Corrected in group 6:** `higher_order_esem` and `bifactor_esem` are one method, `measurement_model`, with the structure as a choice: the fallback ladder lives inside one primitive, and two methods would write it twice. `llm_reading` and `reader_evaluation` remain the one file `power_inversion_reading`, so no condition file moves. The model's experiments had no ids; they are E15 (recovery), E16 (both registers) and E17 (the comparison). A method file is written only when every primitive it names exists; the rest of section 3 stays rows until their primitives' params are read.
