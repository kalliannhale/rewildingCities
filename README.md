# 🌱 🌱 🌱 rewildingCities 🌱 🌱 🌱

*Help us facilitate collective science for climate-resilient futures!*

rewildingCities is the flagship project of [Rewilding Intelligence](https://rift-napkin-2ec.notion.site), a community-led data science collaborative working to create accessible, rigorous analytical tools where social epidemiology meets abolitionist world-building. Climate futures depend on whose knowledge is believed, whose harm is counted, and whose account becomes the record, so the platform is built to be read, questioned and changed by the communities it serves. We ask ourselves: What flourishes when we make room for the wild? What are we willing to transform to get there? And what would it take for our infrastructure and institutions to become as collaborative, adaptive, and regenerative as the ecosystems they depend on?

So far, we've explored two kinds of work, on one shared garden of data, methods, and envelopes:

- **Analyses and maps** of places: heat, land cover, civic infrastructure, access to information. Run them locally and draw them as maps, or publish them straight to ArcGIS as web maps that carry their own provenance.
- **The discourse lab:** measuring how online discussion treats people who report harm, with a language model held to blind human coding and a documented record.

---

## Who this is for

- **Researchers and analysts** who treat data science like science fiction: a way to interpret the present and imagine what comes next
- **Advocates and planners** mapping their communities toward climate-resilient futures
- **GIS practitioners** who want reproducible analyses that publish to ArcGIS with their sources attached
- **Survivors, organizers, journalists and moderators** who need to see how a discussion treats the people in it
- **Designers and systems thinkers** practicing biomimicry with civic literacy
- **Learners** building technical literacy through work that matters

---

## The codebase is organized as a garden.

| Folder | What lives there |
| --- | --- |
| `plots/` | One folder per community or case: its manifest, its runs, its results and its publishing targets |
| `garden/` | Questions (curiosities), methods and experiments |
| `soil/` | Preparation primitives: steps that clean, place and reshape data |
| `roots/` | Analytical primitives: statistics, spatial analysis and measurement models |
| `seeds/` | What every plot shares: vocabulary, indicators, crosswalks, codebooks and schemas |
| `canopy/` | The orchestrator, data providers, the release gate, the publish door and the command line |
| `field-guide/` | The contracts and decisions behind the design |

Every step emits an envelope, recording its inputs, settings, and output hashes. Anything that writes beyond your machine (a canonical object, a web map) is a dry run until you add `--write`.

## Get started

You need git and conda (or mamba).

```bash
git clone https://github.com/kalliannhale/rewildingCities.git
cd rewildingCities
conda env create -f environment.yml
conda activate rewilding
python -m pytest -q
```

Run every command from the repository root with the `rewilding` environment active. `python -m canopy.cli --help` lists the commands, and each command's `--help` describes the rest.

| Command | What it does |
| --- | --- |
| `init <plot> [name]` | Found a plot for a new community |
| `wonder <plot> ["question"]` | Ask what this ground can wonder about, given the data it holds and lacks |
| `acquire` | Fetch what the plot's manifest declares |
| `sows <run.yml>` | Run a composed experiment or preparation (`--dry-run` checks it first) |
| `profile <plot>` | Every place's profile |
| `map <plot> <result>` | Draw a result as a local map: GeoJSON, offline |
| `canonical <plot> <artifact>` | Write a result as a versioned canonical object, and draw its display copy |
| `publish <plot> <artifact> --to <target>` | Make or update an ArcGIS web map that reads that copy |

---

## Part 1: Analyses and maps

### 1. Found a plot and declare its data

```bash
python -m canopy.cli init my_town "My Town"
```

This makes `plots/my_town/` with an empty manifest. The manifest is the plot's registry: every dataset the community holds or seeks, where it comes from, and what it means. A declared but absent dataset is honest, not an error. Providers can fetch from Socrata portals, ArcGIS REST services, Planetary Computer (STAC), ESA WorldCover, Google Earth Engine, the US Census ACS and more, or you can register a local file.

```bash
python -m canopy.cli wonder my_town "where is it hottest, and who lives there?"
python -m canopy.cli acquire --help
```

`wonder` reads what the plot holds against the garden's questions and methods. It says what can be answered now, and what each missing dataset would cost.

### 2. Run an analysis

An experiment names a curiosity (the question), a method (the recipe) and the steps that answer it, each a registered primitive. Validate it, then run it:

```bash
python -m canopy.cli sows plots/nyc/experiments/nyc_park_cooling_pedestrian.yml --dry-run
python -m canopy.cli sows plots/nyc/experiments/nyc_park_cooling_pedestrian.yml
```

The worked examples include:
- **Park cooling in New York City**, after Xiao et al. (2023): buffer analysis of how far a park's cooling reaches.
- **Civic information in Maine:** county and district standings on broadband and other civic information indicators, joined to Census and state geographies.
- **Land cover and cooling** in Delton, Michigan.

### 3. Draw a map locally

```bash
python -m canopy.cli map nyc pci_results
python -m canopy.cli map maine indicator_values --indicator cii_broadband
```

A vector result draws its own geometry. A table joins to the layer it declares: by a shared id, or by its places' authority and code, never by name. Local maps reach no network.

### 4. Publish to ArcGIS

Publishing has two steps, and each is a dry run until `--write`.

**Write the result as a canonical object, then draw its display copy.** The canonical write makes a versioned copy in the plot's canonical store, after the gate has read its sources, licenses and notes. A table has no geometry of its own, so its display copy is drawn on an outline that has been written the same way:

```bash
python -m canopy.cli canonical maine broadband_standardize_standings            # the gate's answer, a dry run
python -m canopy.cli canonical maine broadband_standardize_standings --write \
  --by "Your Name" --reason "why, in plain words"
python -m canopy.cli canonical maine broadband_standardize_standings --display \
  --join outline_counties_outline --write
```

**Publish a web map that reads that copy by URL:**

```bash
python -m canopy.cli publish maine broadband_standardize_standings --to test \
  --join outline_counties_outline --indicator cii_broadband
python -m canopy.cli publish maine broadband_standardize_standings --to test \
  --join outline_counties_outline --indicator cii_broadband --write --by "Your Name" --reason "first map"
```

How publishing works:
- **Targets** are declared per plot in `plots/<plot>/publish/targets.yml`: the portal, the owner, the folder, the sharing level.
- **ArcGIS Online and Enterprise** are both reached over REST. Nothing from Esri needs to be installed. The door asks for the owner's password once per portal and never stores it.
- **The web map holds the map; the data stays canonical.** Each layer reads its display copy by URL, and the item's description carries the result's notes, license terms and lineage.
- **Your styling is kept.** Restyle the map in Map Viewer and the door keeps your changes when the data moves on.
- **Other maps:** `--places` publishes every place's profile as one map; `--lens <lane>` publishes one set of measures as one map; `--check` compares every published item with the record without writing.

Publishing needs a canonical store (an S3 bucket behind CloudFront, set up with `canopy/terraform/`) and an ArcGIS account. Local analysis and local maps need neither. The contracts behind the gate, the canonical store and the door are in `field-guide/docs/contracts/`.

---

## Part 2: The discourse lab

The discourse domain studies one way belief is taken from people who report harm: **role inversion**. When a person reports violence, the response psychologists call DARVO (deny, attack, and reverse victim and offender) recasts the person harmed as the aggressor and the person reported as the victim. Repeated across a comment section, the move becomes collective.

The lab reads comment sections with a language model guided by a theory-built codebook, and estimates the share of each section's comments that invert roles, with an interval. Three commitments shape it:

- **It measures sections, never people.** No result is about a commenter, and nothing that links a row to a commenter leaves your machine.
- **It reads logic, not guilt.** It measures how responses to a report of harm treat the people in it, against a documented record and base rates. It cannot say what happened.
- **The reader is an instrument under test.** A model's reading is believed only as far as four references that don't share a failure can confirm it: known answers, blind human coding, the record, and a toxicity classifier it should *not* reduce to.

The worked example, `plots/internet/megan_2022/`, reads YouTube comment sections about the 2020 shooting of Megan Thee Stallion, a case whose conviction was affirmed on appeal. The full path has so far been run for this one case. If a step breaks for yours, please open an issue with the step and the error.

**What you need:** a YouTube Data API v3 key (`YOUTUBE_API_KEY`); an OpenRouter key for the reader model (`OPENROUTER_API_KEY`); and someone close to the discourse who can code a reference set blind.

### 1. Choose a case and a control

Pick a case with a documented record: a verdict, an appeal, a finding. The record lets you check each reading against established facts, and it fixes who harmed whom, which is what lets a comment that cites no fact still be read as inversion.

### 2. Write the case seeds

The codebook is a set of seeds in `seeds/crosswalks/discourse/`: the shared ones in `general/`, and each case's in its own folder (`megan_2022/` in the worked example). A new case copies that folder and its masking file in `seeds/crosswalks/names/`, renames them, and fills in:

| Seed | What you write |
| --- | --- |
| `<case>_case.yml` | What was reported and by whom, and the record, with people replaced by neutral tokens (PERSON_A, PERSON_B) |
| `<case>_power_map.yml` | Each person's position on every structure (gender, race, fame, incarceration and so on), with the relation of the harm first |
| `<case>_lexicon.yml` | The case's own terms, dog whistles, and replacement claims (the counter-record) |
| `<case>_events.yml` | The case's dated events, each with its source |
| `<case>_criterion.yml` | The facts each reading is checked against |
| `names/<case>_masking.yml` | Every name to mask, and the token it becomes |

`canopy/tools/discourse_conditions.py` writes a case's run files from its seeds.

### 3. Search and frame before reading any counts

The search, the frame rule and the screen are seeds too (`<case>_search.yml`, `<case>_frame_rule.yml`, `<case>_screen.yml`), written before any comment count is seen. Stance is never a screen: a section built on the counter-record belongs to the discourse being measured. Every decision lands in one append-only table with one row per video. The comments are fetched by the YouTube provider from what the plot's manifest declares.

### 4. Prepare and mask

One preparation run (`plots/<area>/<case>/preparations/<case>_corpus.yml`) does four things:
- normalizes the comments;
- places each against the case's events and time windows;
- draws the same number at random from every section, with weights that restore section size in any pooled share;
- masks names and handles.

`select_read_set` is the only path from the masked draw to a reading. It leaves out every held reference comment, by id and by identical text.

### 5. Build the references before the model reads anything

- **Unit tests:** comments written in minimal pairs, two comments that differ in one feature, so a change in the reading has one cause.
- **Blind coding:** a reference set drawn from the whole corpus and coded in the coding desk, which is built from the same seeds as the reader's prompt. The coder also records each comment's register (overt, coded, logical) and dialect, which the reader never sees. The sheet is held before any model reads its comments, and sealed by its exact hash when coded:

  ```bash
  python -m canopy.tools.discourse_holds hold <sheet.xlsx>
  python -m canopy.tools.discourse_holds seal <sheet.xlsx>             # every comment coded
  python -m canopy.tools.discourse_holds seal --tranche <copy.xlsx>    # release a finished part
  python -m canopy.tools.discourse_holds status
  ```

  A tranche fixes the answers it released: once a model has read a comment, its coding can't change.

- **Criterion:** the record's facts, from `<case>_criterion.yml`.

### 6. Read, derive and evaluate

`build_prompts`, `annotate_comments`, `derive_judgments` and `evaluate_llm_reader` are registered primitives:
- The reader returns a structured judgment for each comment, and written rules turn judgments into indicators. The model never writes an indicator itself.
- A reading of held comments is refused.
- Every threshold is declared in the run file before any data are read.

### 7. Correct the share

`fit_corrected_share` estimates each section's share of comments that invert roles, carrying the reader's measured sensitivity and specificity into the interval. It must recover a planted answer from simulated sections before it reads real ones. Use error rates measured on real, blind-coded comments: rates from constructed tests can misjudge even the direction of a reader's error.

### 8. Read results honestly

A section profile is a share with an interval, set beside the record and the base rates. Before trusting one, check:
- **Stability:** do identical runs agree?
- **Convergence:** does the reader agree with the blind coder, overall and by register and dialect?
- **Criterion:** are flagged comments tied to facts in the record?
- **Discriminance:** does flagged inversion stay apart from toxicity?
- **Recovery:** did the model find a planted answer at your sample size?

---

## How you can help

### Grow the maps

- **Bring a place.** Found a plot for your town, county or neighborhood, declare what data it holds, and see what it can wonder about. Every new plot tests the methods somewhere new.
- **Add a source or a crosswalk.** A provider for a portal we don't reach yet, or a crosswalk between two classification systems (land cover, place names, geographies), lets every plot use it.
- **Write an indicator or a method.** An indicator is declared in `seeds/indicators/`. A method is a recipe in `garden/methods/<domain>/`. Both say what they measure and what they don't.
- **Check a published map.** A wrong join, a missing note or a misleading legend is worth an issue.

### Improve the discourse model

- **Code a reference set.** Blind human coding is how the reader's real error rates are measured, and those rates decide every estimate the lab makes. The coding desk lets you label comments in your browser with the same options the reader sees: the judgments, the structures they lean on, the moves, register and dialect. A second coder on the same comments measures how much careful humans agree, which is the ceiling any reader should be held to. **[Start with the tutorial](https://rift-napkin-2ec.notion.site/rewildingCities-help-us-create-new-meaningful-labels-for-online-content-moderation-436f56a52dab807299e7febbe0f18d73?source=copy_link).**
- **Correct the codebook.** The structures, moves, stereotypes and lexicon describe how domination works in discourse, and they are meant to be written *with* the communities they describe. Corrections from survivors, Black feminist scholars, and disability justice and survivor organizations are the most valuable contribution the codebook can receive. Coded language (dog whistles, in-group references, irony) is where the reader is weakest, and where community knowledge matters most. Each change is logged with its reason, the unit tests are rerun, and `tests/test_discourse_seeds.py` holds the seeds to each other.
- **Write unit tests:** minimal pairs in the voice of real comments, each pair changing one feature.
- **Run an open experiment.** These are designed but not yet answered:
  - Does the reading hold across model families?
  - Does the reader respond to the codebook's meaning or its wording?
  - How much does a reply's parent comment change the reading?
  - Which parts of the codebook help?
  - How many comments per section does a ranking need?

  The full list is in `garden/experiments/discourse/experiment_ids.yml`.
- **Read a new case:** one with a documented record and enough public discussion.

### Build the platform

- **A question.** A curiosity is one question a community wants answered, written in `garden/curiosity-space/<domain>/`, with its sub-questions and the indicators that could answer them. A curiosity with no method yet is welcome: it tells us what to build next.
- **A primitive.** One small step that does one thing: preparation in `soil/`, analysis in `roots/`. Each is an R or Python script with the same contract, `<inputs_json> <output_path> <params_json>`:
  - it writes its output and prints one JSON object describing what it did, leaving the receipt to the orchestrator;
  - Python primitives use `canopy/pr_io.py`, and R primitives use the `rewildr` package;
  - each is registered in its folder's `_registry.yml` with the semantic types it reads and writes, and comes with tests in `tests/`.
- **A method.** A recipe in `garden/methods/<domain>/`, listed in `garden/methods/index.yml`: the data it needs and why, the primitives it uses, the choices a plot can make, and how to read its results, including what they don't say.

**To propose something:**
1. Open an issue that says what you want to add and the question it helps answer.
2. Read the contracts in `field-guide/docs/contracts/` that touch it.
3. Send a pull request with the change and its tests.

Small, focused pull requests are easiest to review. Questions are welcome at any stage, including before you write anything. A wrong reading, a confusing result or a step that broke is useful too: open an issue with what you ran and what you expected.

## Join a co-design session

rewildingCities is designed with the people who use it. In co-design sessions, community members, researchers, organizers and developers work through what the platform should measure, how it should explain itself, and what to build next. No technical background is needed. [Sign up here](https://app.notion.com/p/292f56a52dab8018bb7aef44865dacae), or email KalliAnn.Hale@gmail.com.

## License

The code is licensed under the GNU Affero General Public License, version 3 (AGPL-3.0). You may use it, study it, change it, and run it for any purpose: a class, a campaign, a city office, a research project, or something we have not imagined.

The license asks one thing in return. If you share a changed version, or run one as a service other people use over a network, you share your changed source under the same license. That keeps the tools open for the next community.

You never need permission to use the code. A Contributor License Agreement (`iCLA.md`) applies only when you send changes back to this repository.
