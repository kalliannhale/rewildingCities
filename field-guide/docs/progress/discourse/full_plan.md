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

**Who it is for.** Marginalized survivors of systemic violence, and the people who stand with them, can use it to evaluate how their criminalization is expressed in a body of discourse, so that implicit bias can be named and answered where it gathers. Its use is protective (CB-D30): it places the base rates and the record beside a distortion, and measures sections of discourse rather than profiling commenters.

## The anchor and the control

- **The anchor: base rates of power and violence.** A two-sided funnel, every figure sourced and every gap shown: who is harmed (about 1 in 3 women worldwide, WHO 2021), the cost of speaking (19% of those who did not report feared reprisal; Black women arrested about three times as often as white women after a stop), what is reported (24% of rapes and sexual assaults), what leads to consequences (about 22% of nonfatal domestic violence led to an arrest or charge), what is false (5.2% of reports confirmed false, Ferguson and Malouff 2016), and who is criminalized (Black women incarcerated at twice the rate of white women; survivors criminalized for self-defense). CB-D25, CB-D27, CB-D28.
- **The control: this case.** Her account is true. A jury convicted him of three felonies, the Court of Appeal affirmed, the California Supreme Court denied review, and video of her injuries circulated at the time. Before and after the verdict is a time contrast (γ), not a question of what is true (CB-D31). Because the facts are settled, inversion here cannot be explained as reasonable doubt.

## The instrument: codebook v1.1

| Part | What it is | Decisions |
| --- | --- | --- |
| **Four axes, both people** | credibility, concern, punishment, power; inversion is asymmetry | CB-D02, CB-D10 |
| **Moves and functions** | the LLM codes moves; written rules (the cascade) derive functions and axis values; himpathy is derived | CB-D01, CB-D20 |
| **30 items** | named `axis_person_move`; each with a definition, what it presupposes, real anchors, and near-misses read in context | CB-D05, CB-D06, CB-D26 |
| **A kyriarchy layer** | every item names the structures it leans on: gender, race, the carceral state, sexuality and respectability, sanity and ability, capital and fame, kinship and belonging | CB-D33 |
| **Two registers** | every anchor is overt or coded; the lexicon and the counter-record are the dog-whistle dictionary | CB-D34 |
| **The parallel story** | ten general substitution types, this case's claims under each | CB-D18 |
| **Rules** | general claims are specific; questions by what they presuppose; sarcasm both ways; punishment measured; evidence spans; replies with their parent | CB-D26, CB-D23 |
| **Masking** | people's names to role tokens, from a crosswalk, before the model reads a word | CB-D32, D-403 |

**Misogynoir is an intersection; carcerality is a structure.** Kyriarchy treats domination as many interlocking structures (Schüssler Fiorenza 1992; Osborne 2015). In the October plan, misogynoir and carcerality were two parallel factors. Here, every structure is named on every item, and misogynoir is measured as gender and race firing together, rather than assumed. A comment like r0041 ("two Black women lied and an innocent Black man lost his freedom") leans on gender, race, and the carceral state at once: kyriarchy in one sentence.

## What the full analysis is

Not a reduced version. Five linked estimands:

1. **Comment contribution.** π_ij, the posterior probability that comment i in section j contributes at least one move of the pattern, with the LLM's error rates carried through. Aggregated with sampling weights to **the share of a section's discourse that follows the pattern**.
2. **Section intensity.** θ_j for every comment section, with credible intervals: how strongly the pattern characterizes it.
3. **How the pattern is expressed.** Item difficulties and discriminations show which moves are common and which are diagnostic; the structure factors show what each structure of domination adds beyond the general pattern.
4. **The kyriarchy map.** For each section, which structures the pattern runs through, and which ones travel together: misogynoir as the joint rate of gender and race, and the full co-occurrence of structures across comments.
5. **What predicts intensity.** Meta-regression of section latents on covariates, plus a within-section verdict contrast.

Beside them, descriptive balances reported with θ and never folded into it: concern balance, credibility balance, carceral asymmetry (CB-D10).

## The model

Items k, comments i, sections j. G is the general factor: the pattern of excusing violence, criminalizing the oppressed, and upholding dominant power. S indexes the structure factors.

```
true response      z_ijk ~ Bernoulli( logistic( a_k θG_ij + Σ_s λ_ks θS_ij − d_k ) )
LLM label          y_ijk ~ Bernoulli( se_k · z_ijk + (1 − sp_k) · (1 − z_ijk) )
comment latents    θG_ij ~ Normal( θG_j + γ · post_ij , σG² )     θS_ij ~ Normal( θS_j , σS² )
section latents    θG_j  ~ Normal( μ + X_j β , τG² )               θS_j  ~ Normal( 0 , τS² )
comment contribution   π_ij = 1 − Π_k ( 1 − P( z_ijk = 1 | y, se, sp ) )
```

- **λ_ks is non-zero only for items tagged with structure s,** and a structure gets its own factor only where at least three items carry it. On the current codebook that is the carceral state (four punishment items) and the race-and-gender intersection (the three controlling-image items plus items tagged with race). Every other structure is reported as a tagged profile beside θ (estimand 4). G and the structure factors are orthogonal by construction.
- **se_k and sp_k** come from the evaluation, entered as informative priors, so LLM error is propagated rather than ignored. They are estimated separately for coded and overt anchors, so the misclassification layer knows the model reads dog whistles less well than slogans, if it does.
- **post_ij** marks comments posted after the December 2022 verdict, giving a within-section verdict contrast γ.
- **X_j:** channel type (news, commentary or podcast, artist release, survivor's channel, accused-adjacent), publication relative to the verdict, log section size, share of comments that reference the case.
- **Gates** (case_reference, counter_speech) are not IRT items. case_reference defines the analytic subset; counter_speech is reported as its own section rate.
- **Comments the stage 1 filter did not route** have items set to 0, with the filter's miss rate entering the misclassification layer.
- **Identification and priors:** θ_ij scaled N(0, 1); a_k LogNormal(0, 0.5); d_k N(0, 2); λ_ks HalfNormal(1); LKJ(2) on correlations in the correlated alternatives; HalfNormal(1) on scales; β N(0, 1). PyMC, NUTS, 4 chains.
- **Structural comparisons by LOO-CV:** bifactor with structure factors against unidimensional, correlated factors, and four-facet.
- **Differential item functioning** across channel types and across the verdict, refit with group-specific d_k for candidate items, compared by LOO-CV.
- **Fallback, pre-committed:** if the structure factors will not converge, fit the general factor alone and report each structure's items' discriminations on it.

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

Thread context (a reply shown with or without its parent) runs beside E2 and E3.

- **Scored against:** about 60 constructed minimal pairs with labels known by construction (the unit tests, covering use against mention, sarcasm both ways, describing against weaponizing her success, concern against himpathy, sincere questions against withheld belief, `304` by use, and coded against overt versions of the same move); and about 50 comments coded blind by Kalli (the reference set), with a recode of a subset for the intra-rater ceiling.
- **Where it runs:** open-weight models on Northeastern's Explorer cluster, so runs are reproducible, token probabilities can serve as soft labels and replace the self-reported uncertainty flag, and no free endpoint can vanish mid-project. One comment per prompt; the parent optional; raw responses, model ID, weights hash, prompt hash and codebook hash stored with every label.
- **Metrics:** per item and per register, precision, recall, F1, Brennan-Prediger κ and Cohen's κ, positives, all with bootstrap intervals; parse-failure, refusal and span-failure rates.
- **The pre-registered rule:** BP-κ of at least 0.60 against the reference set, paraphrase agreement of at least 0.80, and a minimum number of positives. Items that fail are reported, never dropped silently. Items that pass get se_k and sp_k.

## The pipeline, as built

`normalize_yt_comments`, `window_comments`, `stratify_comments` and `mask_comments`, registered in `soil/_registry.yml` over the types in `seeds/schemas/domains/discourse.yml` (D-401, D-402). Anything that could link a comment to a person is `excluded` and never leaves; masked text and labels are `aggregate-only`; a section's profile is `public` and aggregates. Masking reads `seeds/crosswalks/names/megan_2022_masking.yml` (D-403). The annotator, the prompt builder and the model join this chain as registered steps, so every artifact has a receipt.

## Phases

| Phase | Sprint | Work |
| --- | --- | --- |
| 0 | done | Presentation 1 and Report 1; the pilot |
| 1 | Sprint 01, done (cc46fac) | the comment chain registered; masking from a crosswalk; the disagreement and leftover reads |
| 1.5 | Sprint 01.5 | figures and slides from what exists |
| 2 | Sprint 02 | codebook v1.1: Kalli's rulings, the kyriarchy layer and registers, a codebook schema, the paraphrased twin, the freeze; the video frame chosen and acquired |
| 3 | Sprint 03 | the unit tests, the reference set, the prompt builder, the annotator on Explorer |
| 4 | Sprint 04 | the experiments, E1 to E9, and the decision rule |
| 5 | Sprint 05 | the corpus annotated with passing items; simulation recovery; the fit; π, θ, the kyriarchy map, section profiles; the write-up and the final presentation |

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
