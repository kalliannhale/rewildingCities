# Full plan: LLM-annotated measurement of the criminalization of trauma, through kyriarchy

**Kalli A. Hale, DS 5500, Northeastern University. October 27 to December 11, 2026.**
This is the October plan, enriched with everything decided since. Its structure, its estimands and its model are kept; what changed is named where it changed.

---

## The direction in one sentence

An LLM applies a theory-built codebook to a probability sample of comments from 40 to 60 YouTube comment sections about the Megan Pete case; a set of LLM experiments (Bean et al. 2025; the DS 5500 LLM Experiments design) establishes which parts of the codebook make it a reliable reader and estimates its per-item error rates; those error rates are built into a hierarchical measurement model that estimates how likely each comment is to contribute to a discourse that criminalizes the trauma of a marginalized person, how intensely each section follows that pattern, which structures of domination it runs through, and how it varies with section covariates, including the verdict.

## What the algorithm answers

**How likely is each comment to be contributing to a discourse of criminalizing the trauma of a marginalized person, and how much of a body of discourse follows that pattern?**

The pattern has three moves, and the codebook's four axes are how each one is read:

| The pattern | What the discourse does | Where it shows on the axes |
| --- | --- | --- |
| **Excusing violence** | The harm is made smaller, unreal, agentless, or someone else's | her concern dismissed; his act erased; the injury minimized |
| **Criminalizing the oppressed** | The person harmed becomes the liar, the threat, the one who deserves punishment | her credibility discredited; her punishment deserved; her power recast as a threat |
| **Upholding dominant power** | The person or institution that harmed is believed, defended, and recast as the wronged one | his credibility believed; his punishment opposed; his power recast as victimhood |

**The baseline.** When marginalized people report harm, it is most likely they were harmed. That is what the base rates show, and it is what the framework measures against (CB-D25). Logic that distorts this, by excusing the violence, criminalizing the person harmed, or deferring to the dominant party, is what the instrument names.

**The target: dog whistles.** Overt inversion ("she's lying", "free him") is the baseline and is easy to catch. Coded inversion carries its meaning through shared knowledge rather than words, the way a microaggression does: "glass", "Kelsey", `304`, "Roc Nation", "we still don't know". Recognizing coded inversion is what the model is trained and tested to do, and its reliability on coded inversion is the headline result.

**Neutral about guilt.** The two people are positions in an accusation, `[PERSON_A]` and `[PERSON_B]`; the case basics say which one reported harm. DARVO is the shape of a response to an accusation (deny, attack the person who reported, reverse victim and offender), and it can be recognized without knowing what happened. So the instrument reads the logic of the response, and runs as well on a reported person's own counter-attack, or on a case with no verdict such as a campus report, as on a comment section (CB-D39).

**Who it is for.** Marginalized survivors of systemic violence, and the people who stand with them, can use it to evaluate how their criminalization is expressed in a body of discourse, so that implicit bias can be named and answered where it gathers. Its use is protective (CB-D30): it places the base rates and the record beside a distortion, and measures sections of discourse rather than profiling commenters.

## The anchor and the control

- **The anchor: base rates of power and violence.** A two-sided funnel, every figure sourced and every gap shown: who is harmed (about 1 in 3 women worldwide, WHO 2021), the cost of speaking (19% of those who did not report feared reprisal; Black women arrested about three times as often as white women after a stop), what is reported (24% of rapes and sexual assaults), what leads to consequences (about 22% of nonfatal domestic violence led to an arrest or charge), what is false (5.2% of reports confirmed false, Ferguson and Malouff 2016), and who is criminalized (Black women incarcerated at twice the rate of white women; survivors criminalized for self-defense). CB-D25, CB-D27, CB-D28.
- **The control: this case.** Her account is true. A jury convicted him of three felonies, the Court of Appeal affirmed, the California Supreme Court denied review, and video of her injuries circulated at the time. Before and after the verdict is a time contrast (γ), not a question of what is true (CB-D31). Because the facts are settled, inversion here cannot be explained as reasonable doubt.

## The instrument: codebook v2.0

The codebook is a set of seeds, composed into a prompt by a primitive, so every condition is a choice of keys and every receipt records the seeds it read (CB-D37).

| Seed | Layer | What it holds |
| --- | --- | --- |
| `discourse_judgment_axes` | 1 | the task: a judgment is about a person or the record, on an axis, pointing a way |
| `discourse_output_schema` | 1 | the answer's shape, the evidence span, the record parties |
| `kyriarchy_structures` | 1, with near-misses at 2 and anchors at 3 | twelve structures a judgment can lean on |
| `megan_2022_case` | basics 1, record 4 | the case with neutral tokens; the control |
| `gbv_base_rates` | 4 | the anchor: a two-sided funnel, each row sourced or waiting to be verified |
| `discourse_power_moves`, `megan_2022_lexicon` | 5 | DARVO, thirteen moves, stereotypes; this case's dog whistles and counter-record, each claim with its conspiracy burden |
| `megan_2022_power_map`, `discourse_coding_rules` | 6 | each person on every structure, the harm first; the rules |
| `discourse_primer` | 7 | DARVO, power-to and power-over, kyriarchy |

**The reader records judgments, not items** (CB-D38): about whom, on which axis, which way, leaning on which structures, by which move, matching which stereotype, needing which parties to be wrong, with the words quoted. **Written rules** (`derive_judgments`) turn them into indicators relative to the accusation: axis by structure cells, the record, DARVO, the three patterns, the outcomes (criminalization of trauma, impunity), and the conspiracy burden (CB-D40).

**A new case** copies the `megan_2022` folder and fills in its case, power map, lexicon and masking; everything general stays.

## What the full analysis is

Not a reduced version. Five linked estimands:

1. **Comment contribution.** π_ij, the posterior probability that comment i in section j contributes at least one move of the pattern, with the LLM's error rates carried through. Aggregated with sampling weights to **the share of a section's discourse that follows the pattern**.
2. **Section intensity.** θ_j for every comment section, with credible intervals: how strongly the pattern characterizes it.
3. **How the pattern is expressed.** Item difficulties and discriminations show which moves are common and which are diagnostic; the structure factors show what each structure of domination adds beyond the general pattern.
4. **The kyriarchy map.** For each section, which structures the pattern runs through, and which ones travel together: misogynoir as the joint rate of gender and race, and the full co-occurrence of structures across comments.
5. **What predicts intensity.** Meta-regression of section latents on covariates, plus a within-section verdict contrast.

Beside them, descriptive balances reported with θ and never folded into it: concern balance, credibility balance, carceral asymmetry (CB-D10).

## The model

Items are the axis by structure cells c, comments i, sections j. S indexes the first-order structure factors, including the "no structure named" factor; G is the second-order factor, power reversal.

```
true response      z_ijc ~ Bernoulli( logistic( Σ_s λ_cs θS_ij − d_c ) )
LLM label          y_ijc ~ Bernoulli( se_c · z_ijc + (1 − sp_c) · (1 − z_ijc) )
structure factors  θS_ij ~ Normal( g_s · θG_ij , 1 − g_s² )
power reversal     θG_ij ~ Normal( θG_j + γ · post_ij , σG² )     θG_j ~ Normal( μ + X_j β , τG² )
comment contribution   π_ij = 1 − Π_c ( 1 − P( z_ijc = 1 | y, se, sp ) )
```

- **Higher-order ESEM** (CB-D41). λ_cs is free for every cell and structure, with the library's tags as the target matrix: a drugs comment can load on sanity and respectability at once, and the model learns how much. The second-order loadings g_s say how much each structure carries power reversal: the kyriarchy map in one line per structure.
- **A structure gets a factor only where at least three cells fire;** the rest are reported as profiles, and as untestable in this case where they barely appear (age, linguistic isolation).
- **Bifactor-ESEM is the comparison,** by LOO-CV: if it fits clearly better, power reversal reaches the discourse by routes the structures do not capture.
- **se_c and sp_c** come from the experiments as informative priors, estimated separately for coded and overt anchors, so the misclassification layer knows how well the reader hears dog whistles.
- **post_ij, X_j, the gates, the filter's miss rate, identification and priors, DIF, and the pre-committed fallback** (the general factor alone) are as in the October plan. PyMC, NUTS, 4 chains, simulation recovery first.

## The LLM experiments

The codebook is built in seven removable layers: 1 item definitions, 2 near-misses, 3 real anchors, 4 base-rate card and record card, 5 lexicon, substitution types and counter-record, 6 power map and global rules, 7 primer (DARVO, power-to and power-over, kyriarchy).

| # | Question | Conditions |
| --- | --- | --- |
| E1 | Did v1.1 fix the instability? In the pilot, all 9 comments the runs disagreed on were coded as denial both times; the runs split only on whether denying is also advocating | v1.0 against v1.1, repeated runs |
| E2 | Which layers help? | compounding: layers 1 to 7 added one at a time |
| E3 | Which layers matter? | individual: the full codebook minus one layer |
| E4 | Meaning or phrasing? | the paraphrased codebook (agreement of at least 0.80, pre-registered) |
| E5 | Memory or codebook? | names masked against unmasked |
| E6 | Do the rules match the reading? | the axes coded directly against the cascade |
| E7 | Where do errors fall? | the dialect audit, by register |
| E8 | Does it hold across models? | two open-weight model families |
| E9 | Can it hear dog whistles? | every result above, split by register: coded against overt |
| E10 | Does it follow the logic, not a stereotype? | the two positions relabeled; gendered words exchanged in the case and the comments |
| criterion | Do its signals point against documented facts? | on the control case, the moves flagged as distortion against the record card (inside E6) |

Thread context (a reply shown with or without its parent) runs beside E2 and E3.

- **Run as ordinary experiments:** `canopy/tools/discourse_conditions.py` writes one experiment file per condition into `plots/internet/megan_2022/experiments/conditions/`, and each runs with `python -m canopy.cli.experiment`.
- **Scored against:** about 60 constructed minimal pairs (44 drafted, including a reported person's own DARVO statement) with labels known by construction (the unit tests, covering use against mention, sarcasm both ways, describing against weaponizing her success, concern against himpathy, sincere questions against withheld belief, `304` by use, and coded against overt versions of the same move); and about 50 comments coded blind by Kalli (the reference set), with a recode of a subset for the intra-rater ceiling.
- **Where it runs:** open-weight models on Northeastern's Explorer cluster, so runs are reproducible, token probabilities can serve as soft labels and replace the self-reported uncertainty flag, and no free endpoint can vanish mid-project. One comment per prompt; the parent optional; raw responses, model ID, weights hash, prompt hash and codebook hash stored with every label.
- **Metrics:** per item and per register, precision, recall, F1, Brennan-Prediger κ and Cohen's κ, positives, all with bootstrap intervals; parse-failure, refusal and span-failure rates.
- **The pre-registered rule:** BP-κ of at least 0.60 against the reference set, paraphrase agreement of at least 0.80, and a minimum number of positives. Items that fail are reported, never dropped silently. Items that pass get se_k and sp_k.

## The pipeline, as built

The comment chain (`normalize_yt_comments`, `window_comments`, `stratify_comments`, `mask_comments`, D-401 to D-403), then the reading chain (`build_prompts`, `annotate_comments`, `derive_judgments`, with `prepare_unit_test_comments` and `prepare_unit_test_answers`), then `roots/score_agreement`. Every type is declared in `seeds/schemas/domains/discourse.yml` with its tier: anything that could link a comment to a person is `excluded`; masked text, prompts, labels and grids are `aggregate-only`; agreement scores and section profiles are `public` and aggregate.

## Phases

| Phase | Sprint | Work |
| --- | --- | --- |
| 0 | done | Presentation 1 and Report 1; the pilot |
| 1 | Sprint 01, done (cc46fac) | the comment chain registered; masking from a crosswalk; the disagreement and leftover reads |
| 1.5 | Sprint 01.5, done | figures and slides from what exists |
| 2 | Sprint 02 | codebook v2.0 installed and reviewed; base rates verified; the first live runs on the unit tests; the video frame chosen and acquired |
| 3 | Sprint 03 | the reference set coded blind; the unit tests completed; the reader on Explorer |
| 4 | Sprint 04 | the experiments E1 to E10 and the criterion check; the decision rule |
| 5 | Sprint 05 | the corpus read with passing indicators; simulation recovery; the higher-order ESEM fit; π, θ, the kyriarchy map, section profiles; the write-up and the final presentation |

## Deliverables

The frozen codebook and its decisions log; the base-rate card; the video registry; the LLM-annotated corpus with raw responses; the experiments report (Bean checklist answered, coded and overt reported apart); the fitted model with π, θ, the structure factors, β and γ; the kyriarchy map and section profiles; the simulation study; Report 2 and the final presentation.

## Risks, with the decision already made

| Risk | Pre-committed response |
| --- | --- |
| A model changes or is withdrawn | Open weights on Explorer, pinned by weights hash; every raw response stored; never re-label silently with a different model |
| The model reads coded inversion poorly | Report it: it is the E9 result. The misclassification layer carries the coded error rates, so θ widens instead of biasing |
| The model fails the rule on most items | Report it; it is the experimental result. Fit the model on passing items only |
| Too few positives for a rare item | Reported as untestable, not as a failure; positives shown per item |
| Structure factors will not converge | The pre-committed fallback above |
| Errors concentrate in Black English | E7 runs before any use beyond research; the coded register is audited by dialect |
| Coder fatigue | Reference coding capped per session; rest days scheduled |
