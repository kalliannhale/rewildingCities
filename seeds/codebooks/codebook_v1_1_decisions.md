# Codebook v1.1: decisions log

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

---

## Experiment hooks

Removable codebook components for the compounding and individual ablations (after the DS 5500 "LLM Experiments" design):

1. item definitions only
2. plus near-misses
3. plus real anchors
4. plus record card
5. plus lexicon
6. plus power map and global rules
7. plus theory primer, including the Gregoratto power layer

Unit tests: about 60 minimal pairs with labels known by construction.

Separate condition: names masked versus unmasked (does training-data memory of the case outweigh the codebook?).

---

## Open

- **O1.** Where the annotator runs (HPC open-weight models, OpenRouter, or both).
- **O2.** Does `punishment_opposed` load on θᴳ, or only on θᶜ?
- **O3.** Does each punishment item need a `grounds` field (innocence / her_wrongdoing / against_prison / unstated) in addition to `on_behalf_of`?
- **O4.** New names for items carried over from v1.0 under CB-D05.
- **O5.** Is `power` the right value set (agent / threat / victim)?
- **O6.** What replaces the `uncertain` flag (token probabilities if we use open weights)?
- **O7.** Closed by CB-D17.
