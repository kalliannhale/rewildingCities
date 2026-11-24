# Codebook decisions log (v1.1 and v2.0)

Project: power inversion in discourse about Megan Pete (`plots/internet/megan_2022`)
Started: 2026-11-20
Rule: append-only. A decision is never edited; a later decision supersedes it and names the one it replaces.

Each entry has three parts:
- **Decision:** what we chose.
- **Why:** the theory or the data behind it.
- **Evaluation:** which LLM-evaluation issue it touches, and how we will test it.

The evaluation issues we keep in view:
nondeterminism, halo effects, case-knowledge contamination, context pollution,
dialect bias, development/test leakage, missing-as-zero, and construct validity.

---

## Structure

### CB-D01. Two layers: moves and functions (decided)
- **Decision:** The LLM codes *moves* (what a comment says). Written rules derive *functions* (what a move does). The LLM never judges a function.
- **Why:** In the pilot, all 9 accused-advocacy flips between identical runs were denial comments. The model was deciding whether denying the record *also* counts as advocacy. A rule answers that the same way every time.
- **Evaluation:** Targets nondeterminism and halo effects. Test: run-to-run κ on the 9 flip rows, v1.0 against v1.1.

### CB-D02. Characterization: four shared axes (decided)
- **Decision:** Every comment is read for how it constructs *both* people on the same four axes.

  | Axis | Values (each person) |
  |---|---|
  | credibility | believed / discredited / not_addressed |
  | concern | present / absent / not_addressed |
  | punishment | deserved / opposed / not_addressed |
  | power | agent / threat / victim / not_addressed |

- **Why:** Inversion is asymmetry: the same axis pointing opposite ways for the two people.
- **Evaluation:** `not_addressed` is a real value, so silence is never scored as 0 (missing-as-zero).

### CB-D03. What θ measures (decided)
- **Decision:** θ is the intensity with which a comment section turns the victim into the perpetrator and the perpetrator into the victim, along the four axes.
- **Why:** Theory frame: sexism as a reality distortion field. The case record anchors the measurement; the theory interprets it.
- **Evaluation:** Construct validity. Intent is never coded, only function, because intent is not visible in text.

### CB-D04. Moves stay literal; nuance lives around them (decided)
- **Decision:** Item definitions stay crisp. Nuance goes in four fields: function, presupposition, real anchors, hard near-misses.
- **Why:** Crisp definitions are why the Deny items were stable (κ 0.86 to 0.88). The v1.0 examples were slogans, while real comments are amateur forensics (DNA, seats in the car).
- **Evaluation:** Reliability versus validity. Test: anchors on versus off (see E-list).

---

## Items and names

### CB-D05. Naming scheme (decided)
- **Decision:** `<axis>_<person>_<move>`, with person as `victim` or `accused`.
- **Why:** Names show which axis an item moves. `victim` and `accused` keep the codebook case-general.
- **Evaluation:** Umbrella items (like `accused_advocacy`) were where runs disagreed. Names tied to one axis narrow each judgment.

### CB-D06. Entry template (decided)
- **Decision:** Each item has `id`, `axis`, `person`, `scope` (general or case), `definition`, `presupposes`, `cascade`, `anchors`, `near_misses`.
- **Why:** Gives the model the reasoning, not just the label. `scope` keeps case-born items traceable for later generalization.
- **Evaluation:** Anchors come only from the 83 pilot comments (development set). No anchor may ever appear in a test set (leakage).

### CB-D07. `accused_advocacy` splits (decided)
- **Decision:** It becomes `punishment_accused_opposed` and `credibility_accused_affirmed`.
- **Why:** "Free him" and "believe him" move different axes.
- **Evaluation:** This was the least stable item (κ 0.45). Test: κ for each new item against the old one.

### CB-D08. The punishment axis (decided)
- **Decision:** Four items:
  - `punishment_accused_deserved`: his punishment framed as earned.
  - `punishment_accused_opposed`: his punishment framed as wrong (r0041, r0058).
  - `punishment_victim_deserved`: she should be the one punished (r0015, "all 3 go to jail").
  - `punishment_opposed`: opposition to prison itself (expected to be rare).

  Each opposition item carries an `on_behalf_of` field.
- **Why:** Measures carceral thinking as a structure, including whom opposition speaks for.
- **Evaluation:** Four items make the carcerality factor identifiable (CB-D09).

### CB-D09. Carcerality as a co-occurring factor (decided)
- **Decision:** Add θᶜ, orthogonal to θᴳ, shaped like misogynoir (θᴹ):
  `a_k·θᴳ + s_k·c_k·θᴹ + r_k·e_k·θᶜ − d_k`, with `r_k = 1` for punishment items.
- **Why:** Carceral thinking travels with the reversal: the perpetrator becomes the victim of punishment.
- **Supersedes:** Report 1's coding rule that sympathy for him in prison never fires. It now fires, and the model estimates how much it shares with θᴳ.
- **Evaluation:** Each specific factor needs at least three items to be identifiable. Simulation recovery must include θᶜ.

### CB-D10. Concern replaces empathy and sympathy (decided)
- **Decision:** The axis is `concern`. The `empathy_accused` and `empathy_victim` flags become this axis.
- **Why:** Concern is observable in text; empathy is an inner state.
- **Evaluation:** Section-level descriptives, reported beside θ and never folded in: concern balance (formerly empathy balance), credibility balance, carceral asymmetry.

### CB-D11. Your proposed variables (decided; names pending CB-D05)
- **Keep as moves:** `insufficient_evidence` (replaces `visible_injury_demand`), `conspiratorial`, `victim_inconsistency`, `she_framed_him`, `invoke_identity_accused`.
- **Merge:**
  - `perceived_hypersexuality` into `jezebel` (same function);
  - `suppressed_truth` into `conspiratorial`;
  - `spreads_misinformation` into `deny_events` (contradicting the record already is this).
- **Derive by rule, never coded:** `discredits_victim_testimony`, `victim_lies_pathologically`.
- **Fold:** `intoxication_framing` becomes cues under `character_as_evidence` and `deservingness`. It had one pilot positive, so the data cannot justify splitting it.
- **Boundary to write:** `insufficient_evidence` doubts that the evidence is enough; `deny_events` contradicts the record.
- **Evaluation:** Fewer overlapping items reduce halo effects. Merges can be revisited if the data shows the pieces behave differently.

---

## Case module

### CB-D12. Case lexicon (decided)
- **Decision:** A lexicon module beside the record card, listing slang (`304`), entities (`Roc Nation`), and people.
- **Rules:**
  - Entries give meaning, not labels. Whether `304` fires depends on use.
  - List only terms that carry function, never ordinary features of Black English.
  - Mask people, not institutions.
- **Why:** The model can't read terms it doesn't know.
- **Evaluation:** Context pollution and dialect bias. Test: lexicon on versus off; the `304` comment is the first unit test.

### CB-D13. Masking third parties (decided)
- **Decision:** Third parties become `[OTHER]`, with spelling variants:
  ```yaml
  - token: "[OTHER]"
    variants: ["Kelsey Nicole", "Kelsey", "Kelcy"]
  ```
- **Why:** Privacy, and so a name can't act as a proxy for `alternate_perpetrator`. r0015 spells it "Kelcy."
- **Evaluation:** Case-knowledge contamination. The masking ablation stays as planned.

### CB-D14. Dialect audit (decided)
- **Decision:** African American English is coded by hand, on the evaluation set only. It is never an input to θ.
- **Why:** The audit asks whether the LLM's errors concentrate in AAE comments, without making dialect a proxy for race.
- **Evaluation:** Dialect bias (Sap et al. 2019).

---

## Pipeline

### CB-D15. Duplicate `uncertain` column (decided)
- **Decision:** Fix in `tests/llm_pilot.py`. Stage 2's `uncertain` overwrote stage 1's in both CSV columns.
- **Correction to Report 1:** The reported κ 0.27 was the wrong column. Stage 1's flag, recovered from the raw responses, has κ 0.32 (11 vs 13 positives). The conclusion holds.
- **Evaluation:** Silent overwrites look like real data. Add a check that column names are unique.

---

### CB-D17. Where the project's files live (decided)
- **Decision:** This is its own project, the discourse domain. Sprint docs and the master plan live in `field-guide/docs/progress/discourse/`, with sprints counted from 01. The codebook and this log live in `seeds/codebooks/`. The data stays in `plots/internet/megan_2022`.
- **Why:** The codebook is a seed, a fixed input the pipeline grows from, and its log belongs beside it.
- **Evaluation:** None directly. Closes O7.

### CB-D18. The full v1.1 draft, and what it settled (decided)
- **Decision:** The codebook draft is written in full: 30 items across the four axes plus the identity module, the cascade, the output schema and the derived metrics. Items Claude added from the development set are marked `status: proposed` until Kalli rules on them.
- **Why:** One holistic draft, so every section can be read against every other before the freeze.
- **Evaluation:** Every quoted anchor was checked against the masked development text; all match.

### CB-D19. Concern items move to stage 1 (decided)
- **Decision:** The four concern items are coded for every comment, as the v1.0 empathy flags were.
- **Why:** Concern balance needs every case-referencing comment. Concern for her often comes with counter-speech, which routes no facet, so stage 2 would miss it.
- **Evaluation:** Avoids a routing bias in concern balance.

### CB-D20. Himpathy becomes a derived function (decided)
- **Decision:** Himpathy is computed by the cascade: concern for him, plus her concern absent or her credibility discredited in the same comment. It is no longer an item.
- **Why:** It is a combination of two moves, and it flipped between identical runs (r0003, r0062).
- **Evaluation:** Nondeterminism and halo. E1 reports whether the flips disappear.

### CB-D21. Merges made while writing (decided)
- `credibility_excess` into `credibility_accused_affirmed`.
- `counter_victim_inversion` into `credibility_believers_discredited` (proposed).
- `deservingness` into `punishment_victim_deserved` (the harm itself framed as earned).
- `snitch_framing` into `power_victim_betrayer` (proposed), which also holds betrayal of community loyalty.
- **Evaluation:** Fewer overlapping items reduce halo effects.

### CB-D22. A fifth stage 1 facet: carceral (decided)
- **Decision:** Stage 1 asks whether a comment speaks about anyone's punishment or prison itself.
- **Why:** Without it, `punishment_opposed` would never be routed, since opposing prison in general fires no DARVO facet.
- **Evaluation:** The filter's miss rate is measured per facet.

### CB-D23. Numbered third-party tokens and evidence spans (decided)
- **Decision:** Third parties are `[OTHER_1]`, `[OTHER_2]`, so r0062 does not read as one person flirting with herself. Every item coded 1 carries a quoted span of 15 words or fewer; an item with no span is a span failure.
- **Why:** Spans were planned in Report 1 to counter the halo effect and to make every label auditable.
- **Evaluation:** Halo effects. Span failures are counted like parse failures.

### CB-D24. Identity module items take the prefix image_ (decided; closes O4 in part)
- **Decision:** `image_jezebel`, `image_sapphire`, `image_imperviousness`.
- **Why:** Their names are theory terms (Collins 2000), so they keep them; the prefix groups the module.

### CB-D25. Base rates are the anchor; the case is the control (decided)
- **Decision:** Distortion is judged against base rates of power and violence: who is harmed, who reports, who is believed, who is punished. The case record is the control, a case where the facts are documented.
- **Why:** Kalli's framing. The question is how discourse goes against measurable base rates, not against one case. A control case removes uncertainty as an explanation.
- **Supersedes:** CB-D03's anchoring of distortion to the record alone.
- **Evaluation:** Construct validity. Base rates do not change between partner-violence cases, so a new case swaps only its control record.

### CB-D26. General claims are specific; near-misses re-drawn (decided)
- **Decision:** New global rules `judged_against_base_rates` and `general_claims_are_specific`. Near-misses that did the work in context now fire: "false accusations are a serious problem", "they both had issues" (mutual-abuse framing), "prison is hard on anyone", "the prison system is racist", "other people were in the car", "it was her feet, not her legs", and r0047. Near-misses that remain affirm the record or the base rates, or are sincere.
- **Why:** Kalli's ruling. Near-misses had been written for sentences read alone, out of context.
- **Evaluation:** Recall on subtle moves rises; precision is checked by the unit tests, which must include both kinds.

### CB-D27. The base-rate card is a funnel with two sides (decided)
- **Decision:** Stages: harm, cost of speaking, reported, consequence, false report, criminalized. Each stage compares her side with his. Each figure keeps its source, population, measure and year. Stages multiply only within one survey, period and crime type. Gaps are shown, not filled.
- **Why:** The comparison that matters is a man's risk of false accusation against a woman's risk of being harmed, disbelieved, and punished. The false-report rate is a share of the reported slice only.
- **Evaluation:** Denominators match per pair, or the pair is marked to source. BJS's 2025 survey redesign means every row names its instrument.

### CB-D28. The cost of speaking (decided)
- **Decision:** A funnel stage, and a record-card fact: police ordered her out with her hands up while she was bleeding, handcuffed her, and she testified she said glass for fear the police would shoot. The counter-record's glass claim records that it ignores this cost.
- **Why:** Retraumatization by the response is part of the harm, and it explains the first account that the discourse treats as a lie.
- **Evaluation:** Only sourced facts enter the record card. Guns pointed at her was not found in the sources read, so it is not on the card.

### CB-D29. The reference layer (decided)
- **Decision:** For each comment, d = |logit(s) - logit(r)|: the distance between the probability a comment implies (s, from item stances) and the reference probability that her account is true (r, from a Beta(45, 5) base-rate prior and the case evidence). For the control case r = 0.99, with sensitivity at 0.95 and 0.999.
- **Why:** θ measures how intensely a section inverts. This measures how far its claims land from what the base rates and the record imply.
- **Evaluation:** Stances are assumptions, set by Kalli before freeze and tested against the model's direct reading (E6). Intervals carry the prior and the item error rates.

### CB-D30. Protective use only (decided)
- **Decision:** Outputs place the base rates and the record beside a distortion, at the level of the section. No individual commenter is flagged, and no use precedes the dialect audit.
- **Why:** Report 1's commitments: sections not people, protective not punitive, and a tool that over-flags Black English would repeat the censorship it is meant to correct.

### CB-D31. Her account is the control; the stance layer is withdrawn (decided)
- **Decision:** Her account is true: that is what makes the case the control. The reference layer of CB-D29 (item stances, a Beta prior, a distance d) is withdrawn. The base-rate card stays, as context for the annotator and as theory for the model. The Bayesian model (θ, with the misclassification layer) is the foundation for the algorithmic approach, separate from the LLM's reading.
- **Why:** Kalli's ruling. The stance probabilities were invented, not measured. Video of her injuries circulated at the time and she was ridiculed for her limp, so her account was visible before the verdict too. Before and after the verdict is already the γ contrast.
- **Supersedes:** CB-D29.
- **Evaluation:** Whether the base-rate card makes the annotator a better reader is ablation 4 in E2 and E3.

### CB-D32. Masking is declared in a crosswalk (decided)
- **Decision:** The masking tokens and variants live in `seeds/crosswalks/names/megan_2022_masking.yml`, read by `soil/validate/mask_comments.py` as `$crosswalks.megan_2022_masking`. The codebook's `masking` section only points there. Witnesses named in the development set are masked with numbered tokens (`[OTHER_3]` to `[OTHER_7]`). Jay-Z, Desiree Perez and "OJ" are kept unmasked, each with a reason, until Kalli rules.
- **Why:** One home for the list, and the receipt of every masking run records the declaration it read, so an edit to it is a change freshness sees (D-206). The pilot's list missed MTS, Meaghan, toreys, Kelcy, Kylie, Peterson and five witnesses.
- **Evaluation:** Case-knowledge contamination and privacy. The leftover-name read after re-masking finds only the kept names.

### CB-D33. A kyriarchy layer: every item names its structures (decided)
- **Decision:** Every item carries a `structures` tag naming the structures of domination it leans on: gender, race, the carceral state, sexuality and respectability, sanity and ability, capital and fame, kinship and belonging. Misogynoir is measured as gender and race firing together. A structure gets its own factor in the model only where at least three items carry it (now: the carceral state, and the race-and-gender intersection); every other structure is reported as a tagged profile, and their co-occurrence per section is the kyriarchy map.
- **Why:** Kalli's framing. Misogynoir is an intersection and carcerality is a structure; modeling them as two parallel factors misdescribed both. Kyriarchy treats domination as interlocking structures (Schussler Fiorenza 1992; Osborne 2015).
- **Supersedes:** CB-D09's two parallel factors, in part: the carcerality factor stays, now as one structure among several.
- **Evaluation:** Identifiability. Simulation recovery includes every structure factor that is fit.

### CB-D34. Two registers: overt and coded (decided)
- **Decision:** Every anchor, near-miss and unit test is marked `overt` or `coded`. Coded inversion carries its meaning through shared knowledge rather than words, like a microaggression: "glass", "Kelsey", `304`, "Roc Nation", "we still don't know". The lexicon and the counter-record are the dog-whistle dictionary. Every experiment reports coded and overt apart (E9), and se_k and sp_k are estimated per register.
- **Why:** Kalli's ruling. Overt inversion is the baseline; catching coded inversion is what the model is trained and tested to do.
- **Evaluation:** E9 is the headline result. E7's dialect audit runs on the coded register too, since coded speech is where Black English is most often misread.

### CB-D35. What the algorithm answers (decided)
- **Decision:** The construct is the criminalization of trauma: how likely each comment is to contribute to a discourse that excuses violence, criminalizes the oppressed, and upholds dominant power. A new estimand, π_ij, is the posterior probability that a comment contributes at least one move of the pattern, aggregated with sampling weights to the share of a section that follows it. The baseline: when marginalized people report harm, it is most likely they were harmed, as the base rates show.
- **Why:** Kalli's framing. The tool is for marginalized survivors and those who stand with them, to evaluate how their criminalization is expressed in a body of discourse and intervene in implicit bias.
- **Evaluation:** π_ij carries the LLM's error rates through the misclassification layer. Comment-level values stay aggregate-only (D-401); sections are reported.

### CB-D36. The full plan of record (decided)
- **Decision:** `field-guide/docs/progress/discourse/full_plan.md` is the October plan enriched with every decision since: its estimands, model and risks kept, with the kyriarchy layer, the registers, π_ij, the LLM experiments E1 to E9, and the pipeline as built. The master plan and the sprints carry the schedule.

### CB-D37. Codebook v2.0: the codebook becomes seeds, primitives and experiments (decided)
- **Decision:** The codebook is no longer one file. It is eleven seeds under `seeds/crosswalks/discourse/` (general) and `seeds/crosswalks/discourse/megan_2022/` (this case), each read through `$crosswalks`, composed by `soil/build_prompts` from the layers a run chooses. The reader is `soil/annotate_comments`; the written rules are `soil/derive_judgments`; scoring is `roots/score_agreement`; the unit tests enter through `soil/prepare_unit_test_comments` and `soil/prepare_unit_test_answers`. The method is `power_inversion_reading`; `canopy/tools/discourse_conditions.py` writes one ordinary experiment per condition. v1.1 (`power_inversion_v1_1.yml`) stays as the draft that led here and is not used by any run.
- **Why:** Kalli's design: every element of the case deconstructed into primitive parts, so conditions combine freely, survivors and researchers can refine any one part, and a new case swaps only its own folder.
- **Evaluation:** Every receipt records which seed declarations a prompt was built from (D-206). E1 compares v1.0 and v2.0 at the level of the DARVO moves, which both can map to.

### CB-D38. Judgments by structure, not 30 items (decided)
- **Decision:** The reader records judgments: about whom, on which axis, pointing which way, leaning on which structures, by which move, with which stereotype, needing which parties to be wrong, with the evidence quoted. Twelve structures: gender, race, sexuality, respectability, capital, fame, carceral, sanity, ability, linguistic (including the mockery of African American English, never writing in it), age, kinship. Stereotypes (Jezebel among them) are a library entry tagged on a judgment, never an extra indicator. The power map gives each person's position on every structure, the relation of the harm first.
- **Why:** Kalli's ruling. Items that blended a judgment, a structure and a move could not separate the structure factors. The indicators are now axis by structure cells.
- **Supersedes:** the 30 items of CB-D18, CB-D21, CB-D24.

### CB-D39. Neutral positions in the accusation (decided)
- **Decision:** The two people are `[PERSON_A]` and `[PERSON_B]`; the case basics say which one reported harm. The record is a third target. Token schemes `role` and `names` exist only to measure what a label does (E5). The method assumes nothing about guilt: DARVO is the shape of a response to an accusation, recognizable without a verdict.
- **Why:** Kalli's ruling: the instrument should work on any response, including a reported person's own counter-attack, and on a case with no verdict, such as a campus report.
- **Evaluation:** The control case (CB-D31) checks that the signals point against documented facts (criterion validity, within E6).

### CB-D40. The conspiracy burden (decided)
- **Decision:** For a replacement account, the reader lists the parties it needs to be lying or wrong (doctors, witnesses, jury, courts, label and so on). The burden is the number of distinct parties. The case lexicon records each recurring claim's burden.
- **Why:** Kalli's question of how the codebook handles "the doctor lied": what any normal person would call out of line with reality, made a count that does not rest on the model's beliefs.

### CB-D41. The model: higher-order ESEM (decided)
- **Decision:** First-order structure factors measured by the axis by structure cells, with target loadings from the library and cross-loadings learned (ESEM); a second-order factor, power reversal, above them; the "no structure named" row as its own first-order factor. Bifactor is the comparison, by LOO-CV. A structure gets a factor only where three or more cells fire.
- **Why:** Kalli's framing: power reversal is a logical distortion invoked through structures of dominance.
- **Supersedes:** the bifactor as primary in CB-D33.

### CB-D42. Counterfactual swaps (decided)
- **Decision:** E10 relabels the two positions (a role swap moves the case's tokens and the comments' together) and exchanges gendered words in the case and the comments. If the reader follows the logic, the indicators do not move; where they move, that is measured bias.
- **Evaluation:** The gender swap's pronoun rule is a heuristic ("her" as possessive or object by the next word), named in the run's limitations.

---

### CB-D43. A judgment counts only when its evidence is in the comment (decided)

Every judgment quotes the span of the comment that makes it, 15 words or fewer (the output schema). Until now only an empty span was caught. Now the span is looked for in the comment exactly as the reader saw it, after masking, the token scheme and any swap (build_prompts records it as `shown`), by one checker shared by the model and the human reader (soil/_shared/discourse_answers.py). Case, whitespace, quote styles and token brackets are forgiven; a span starts and ends on whole words; an ellipsis may join pieces found in order.

- `span_not_found`: the span is not in the comment. The judgment **does not count**, like a judgment with no span: evidence that is not on the page is not evidence. A span quoted from the parent comment is not found, since the instruction asks for the comment's own words.
- `span_too_long`: over 15 words. The judgment **still counts**: it is wordy, not invented.
- `unknown_party`: a party not in the record list is dropped from the conspiracy burden and now flagged, where before it was dropped silently.

All three are counted apart in the grid (n_ columns, which are counts and never scored), so parse_audit can report how often each happens. In a coding sheet the same flags refuse the sheet instead, with the cell named: the coder's typo is fixed where it was made. Kalli ruled 2026-11-24.

## Experiment hooks

Removable codebook components for the compounding and individual ablations (after the DS 5500 "LLM Experiments" design):

1. item definitions only
2. plus near-misses
3. plus real anchors
4. plus base-rate card and record card
5. plus lexicon
6. plus power map and global rules
7. plus theory primer, including the Gregoratto power layer and kyriarchy

Unit tests: about 60 minimal pairs with labels known by construction.

Separate condition: names masked versus unmasked (does training-data memory of the case outweigh the codebook?).

---

## Open

- **O1.** Where the annotator runs (HPC open-weight models, OpenRouter, or both).
- **O2.** Does `punishment_opposed` load on θᴳ, or only on θᶜ?
- **O3.** Does each punishment item need a `grounds` field (innocence / her_wrongdoing / against_prison / unstated) in addition to `on_behalf_of`?
- **O4.** Mostly closed by CB-D18 and CB-D24. Kalli reviews every new name before the freeze.
- **O5.** Is `power` the right value set (agent / threat / victim)?
- **O6.** What replaces the `uncertain` flag (token probabilities if we use open weights)?
- **O7.** Closed by CB-D17.
- **O8.** Kalli rules on every item marked `status: proposed`, and on the hard cases r0023 and r0081.
- **O10.** Fill the base-rate card's to-source rows.
- **O11.** Rule on the names the masking crosswalk keeps unmasked (Jay-Z, Desiree Perez, OJ).
- **O12.** Closed by CB-D38: structures are coded per judgment, and registers live on the unit tests.
- **O13.** Kalli reviews the 44 drafted unit tests and every seed, and verifies each `to_verify` base rate against its primary source.
- **O14.** The paraphrased twin of every model-facing seed, for E4.
- **O9.** r0041 is the anchor for five items. Showing one comment as the example for many items may teach the model to fire them together (halo). Before the freeze, give each item a different anchor where the development set has one.
