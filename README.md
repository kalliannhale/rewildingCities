# 🌱 🌱 🌱 rewildingCities 🌱 🌱 🌱

*Help us facilitate collective science for climate-resilient futures!*

rewildingCities is the flagship project of [Rewilding Intelligence](https://rift-napkin-2ec.notion.site), a community-led data science collaborative working to create accessible, rigorous analytical tools where social epidemiology meets abolitionist world-building. Climate futures depend on whose knowledge is believed, whose harm is counted, and whose account becomes the record, so the platform is built to be read, questioned and changed by the communities it serves. We ask ourselves: What flourishes when we make room for the wild? What are we willing to transform to get there? And what would it take for our infrastructure and institutions to become as collaborative, adaptive, and regenerative as the ecosystems they depend on?

- **Help us label:** [create new, meaningful labels for online content moderation](https://rift-napkin-2ec.notion.site/rewildingCities-help-us-create-new-meaningful-labels-for-online-content-moderation-436f56a52dab807299e7febbe0f18d73?source=copy_link), a tutorial with the coding desk, where you can label a reference set in your browser
- **Co-design sessions:** [sign up](https://app.notion.com/p/292f56a52dab8018bb7aef44865dacae) or email KalliAnn.Hale@gmail.com

---

## Who this is for

- **Researchers and analysts** who treat data science like science fiction: a way to interpret the present and imagine what comes next
- **Advocates and planners** working toward climate-resilient futures
- **Survivors, organizers, journalists and moderators** who need to see how a discussion treats the people in it
- **Designers and systems thinkers** practicing biomimicry with civic literacy
- **Learners** building technical literacy through work that matters

## Principles

1. **Honest outputs.** Every result says what it cannot tell you.
2. **Instruments under test.** A model is evaluated before it is believed, against references declared in advance.
3. **Transparent provenance.** Every step leaves a receipt.
4. **Local first.** Raw data stays on your machine. Only counts and statistics leave, and only after the gate has checked them.
5. **Built with, not about.** The people a measure describes help write it.

---

## How the codebase is shaped

The codebase is organized as a garden.

| Folder | What lives there |
| --- | --- |
| `plots/` | One folder per community or case: its manifest, its runs and its results |
| `garden/` | Questions (curiosities), methods and experiments |
| `soil/` | Preparation primitives: steps that clean, place and reshape data |
| `roots/` | Analytical primitives: statistics, measurement models and spatial analysis |
| `seeds/` | What every plot shares: vocabulary, indicators, crosswalks, codebooks and schemas |
| `canopy/` | The orchestrator, data providers, the release gate and the command line |
| `field-guide/` | The contracts and decisions behind the design |

Every step leaves a receipt, called an envelope, recording its inputs, settings, and output hashes. Nothing leaves your machine until the gate has read each result's sources and licenses. Every command that writes anything outside your machine is a dry run until you add `--write`.

## Get started

You need git and conda (or mamba).

```bash
git clone https://github.com/kalliannhale/rewildingCities.git
cd rewildingCities
conda env create -f environment.yml
conda activate rewilding
python -m pytest -q
```

Run every command from the repository root with the `rewilding` environment active. The command line lists its commands with `python -m canopy.cli --help`, and each command's `--help` describes the rest. A composed run is started with:

```bash
python -m canopy.cli sows <path to a run file>.yml
```

Add `--dry-run` to check a run's inputs and settings without executing it.

---

## The discourse lab

The discourse domain studies one way belief is taken from people who report harm: **role inversion**. When a person reports violence, the response psychologists call DARVO (deny, attack, and reverse victim and offender) recasts the person harmed as the aggressor and the person reported as the victim. Repeated across a comment section, the move becomes collective.

The lab reads comment sections with a language model guided by a theory-built codebook, and turns what it reads into a share of each section's comments that invert roles, with an interval. Three commitments shape everything in it:

- **It measures sections, never people.** No result is about a commenter, and nothing that links a row to a commenter leaves your machine.
- **It reads logic, not guilt.** It measures how responses to a report of harm treat the people in it, against a documented record and base rates of how such violence happens. It cannot say what happened.
- **The reader is an instrument under test.** A model's reading is believed only as far as four references that don't share a failure can confirm it: known answers, blind human coding, the court record, and a toxicity classifier it should *not* reduce to.

The worked example, `plots/internet/megan_2022/`, reads YouTube comment sections about the 2020 shooting of Megan Thee Stallion. It is a case with a conviction affirmed on appeal, so every reading can be checked against what was established. The full path has so far been run for this one case. If a step breaks for yours, please open an issue with the step and the error.

### What you need

- A YouTube Data API v3 key (`YOUTUBE_API_KEY`)
- An OpenRouter key for the reader model (`OPENROUTER_API_KEY`)
- Someone close to the discourse who can code a reference set blind

### The path, step by step

**1. Choose a case and a control.** Pick a case with a documented record: a verdict, an appeal, a finding. The record lets you check each reading against established facts, and it fixes who harmed whom, which is what lets a comment that cites no fact still be read as inversion.

**2. Write the case seeds.** The codebook is a set of seeds in `seeds/crosswalks/discourse/`: the shared ones in `general/`, and each case's in its own folder (`megan_2022/` in the worked example). A new case copies that folder and its masking file in `seeds/crosswalks/names/`, renames them, and fills in:

| Seed | What you write |
| --- | --- |
| `<case>_case.yml` | What was reported and by whom, and the record, with people replaced by neutral tokens (PERSON_A, PERSON_B) |
| `<case>_power_map.yml` | Each person's position on every structure (gender, race, fame, incarceration and so on), with the relation of the harm first |
| `<case>_lexicon.yml` | The case's own terms, dog whistles, and replacement claims (the counter-record) |
| `<case>_events.yml` | The case's dated events, each with its source |
| `<case>_criterion.yml` | The facts each reading is checked against |
| `names/<case>_masking.yml` | Every name to mask, and the token it becomes |

`canopy/tools/discourse_conditions.py` writes a case's run files from its seeds.

**3. Search and frame, before reading any counts.** The search, the frame rule and the screen are seeds too (`<case>_search.yml`, `<case>_frame_rule.yml`, `<case>_screen.yml`), written before any comment count is seen. Stance is never a screen: a section built on the counter-record belongs to the discourse being measured. Every decision lands in one append-only table with one row per video. The comments themselves are fetched by the YouTube provider from what the plot's manifest declares (`python -m canopy.cli acquire --help`).

**4. Prepare and mask.** One preparation run (`plots/<area>/<case>/preparations/<case>_corpus.yml`) normalizes the comments, places each against the case's events and time windows, draws the same number at random from every section (with weights that restore section size in any pooled share), and masks names and handles. `select_read_set` is the only path from the masked draw to a reading. It leaves out every held reference comment, by id and by identical text.

**5. Build the references before the model reads anything.**

- **Unit tests.** Comments written in minimal pairs, two comments that differ in one feature, so a change in the reading has one cause.
- **Blind coding.** A reference set drawn from the whole corpus, coded in the coding desk, which is built from the same seeds as the reader's prompt. The coder also records each comment's register (overt, coded, logical) and dialect, which the reader never sees. The sheet is held before any model reads its comments, and sealed by its exact hash when coded:

  ```bash
  python -m canopy.tools.discourse_holds hold <sheet.xlsx>
  python -m canopy.tools.discourse_holds seal <sheet.xlsx>             # every comment coded
  python -m canopy.tools.discourse_holds seal --tranche <copy.xlsx>    # release a finished part
  python -m canopy.tools.discourse_holds status
  ```

  A tranche fixes the answers it released: once a model has read a comment, its coding can't change.

- **Criterion.** The record's facts, from `<case>_criterion.yml`.

**6. Read, derive and evaluate.** `build_prompts`, `annotate_comments`, `derive_judgments` and `evaluate_llm_reader` are registered primitives. The reader returns a structured judgment for each comment, and written rules turn judgments into indicators: the model never writes an indicator itself. A reading of held comments is refused, and every threshold is declared in the run file before any data are read.

**7. Correct the share.** `fit_corrected_share` estimates each section's share of comments that invert roles, carrying the reader's measured sensitivity and specificity into the interval. It recovers a planted answer from simulated sections before it reads real ones. Use error rates measured on real, blind-coded comments: rates from constructed tests can misjudge even the direction of a reader's error.

**8. Read your results honestly.** A section profile is a share with an interval, set beside the record and the base rates. Before trusting one, check:

- **Stability:** do identical runs agree?
- **Convergence:** does the reader agree with the blind coder, overall and by register and dialect?
- **Criterion:** are flagged comments tied to facts in the record?
- **Discriminance:** does flagged inversion stay apart from toxicity?
- **Recovery:** did the model find a planted answer at your sample size?

---

## How you can help improve the model

The lab is only as good as its references and its codebook, and both get better with more readers. These are the contributions we need most, roughly in order.

### 1. Code a reference set

Blind human coding is how the reader's real error rates are measured, and those rates decide every estimate the lab makes. The coding desk lets you label comments in your browser with the same options the reader sees: the judgments, the structures they lean on, the moves, register and dialect. A second coder on the same comments measures how much careful humans agree, which is the ceiling any reader should be held to. **[Start with the tutorial](https://rift-napkin-2ec.notion.site/rewildingCities-help-us-create-new-meaningful-labels-for-online-content-moderation-436f56a52dab807299e7febbe0f18d73?source=copy_link)**, which walks through the coding desk.

### 2. Correct the codebook

The structures, moves, stereotypes and lexicon describe how domination works in discourse. They are meant to be written *with* the communities they describe. Corrections from survivors, Black feminist scholars, and disability justice and survivor organizations are the most valuable contribution the codebook can receive. Coded language (dog whistles, in-group references, irony) is where the reader is weakest, and it's where community knowledge matters most.

A change to a seed changes every run that reads it, so each change is logged with its reason, and the unit tests are rerun. `tests/test_discourse_seeds.py` holds the seeds to each other: any structure, move, stereotype or party used anywhere must be declared by the seed that owns it.

### 3. Write unit tests

Minimal pairs in the voice of real comments, each pair changing one feature: the register, the target, a stereotype, a thread's context. Good pairs are hard to write and easy to review.

### 4. Run an open experiment

These questions are designed but not yet answered. Each one is a well-scoped contribution:

- **Other models.** Does the reading hold across model families?
- **Paraphrase.** Does the reader respond to the codebook's meaning or its wording?
- **Thread context.** How much does a reply's parent change the reading?
- **Which parts help.** The codebook's layers added one at a time.
- **Ranking sections.** How many comments per section does a ranking need?

The full list, with each experiment's id and question, is in `garden/experiments/discourse/experiment_ids.yml`.

### 5. Read a new case

Every case that runs the shared codebook tests it somewhere new. A case with a documented record and enough public discussion is a contribution in itself.

### 6. Report a failure

A wrong reading, a confusing result or a step that broke is useful information. Open an issue with what you ran and what you expected.

---

## Contributing to the platform

You can add to any layer.

- **A question.** A curiosity is one question a community wants answered, written in `garden/curiosity-space/<domain>/`, with its sub-questions and the indicators that could answer them. A curiosity with no method yet is welcome: it tells us what to build next.
- **A primitive.** One small step that does one thing: preparation in `soil/`, analysis in `roots/`. Each is an R or Python script with the same contract, `<inputs_json> <output_path> <params_json>`. It writes its output, prints one JSON object describing what it did, and leaves the receipt to the orchestrator. Python primitives use `canopy/pr_io.py`, and R primitives use the `rewildr` package. Each is registered in its folder's `_registry.yml` with the semantic types it reads and writes, and comes with tests in `tests/`.
- **A method.** A recipe in `garden/methods/<domain>/`, listed in `garden/methods/index.yml`: the data it needs and why, the primitives it uses, the choices a plot can make, and how to read its results, including what they don't say.

**To propose something:**
1. Open an issue that says what you want to add and the question it helps answer.
2. Read the contracts in `field-guide/docs/contracts/` that touch it.
3. Send a pull request with the change and its tests.

Small, focused pull requests are easiest to review. Questions are welcome at any stage, including before you write anything.

## Join a co-design session

rewildingCities is designed with the people who use it. In co-design sessions, community members, researchers, organizers and developers work through what the platform should measure, how it should explain itself, and what to build next. No technical background is needed. [Sign up here](https://app.notion.com/p/292f56a52dab8018bb7aef44865dacae), or email KalliAnn.Hale@gmail.com.

## License

The code is licensed under the GNU Affero General Public License, version 3 (AGPL-3.0). You may use it, study it, change it, and run it for any purpose: a class, a campaign, a city office, a research project, or something we have not imagined.

The license asks one thing in return. If you share a changed version, or run one as a service other people use over a network, you share your changed source under the same license. That keeps the tools open for the next community.

You never need permission to use the code. A Contributor License Agreement (`iCLA.md`) applies only when you send changes back to this repository.
