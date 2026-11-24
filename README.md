# rewildingCities 🌱

*Help us facilitate collective science for climate-resilient futures!*

Authors of science fiction interpret our realities to imagine and project our shared histories, futures, global maps, and economies. Together, we want to explore speculative realities of climate resilience on Earth.

rewildingCities is an open-source platform for collective imagination through *actual* science—where research on urban ecosystems meets world-building, and data becomes a lens for innovating our climate-resilient futures. We create accessible, rigorous analytical tools for communities who are ready to ask: *What flourishes when we make room for the wild? What transformations must take place for us to enjoy a safe, healthy future? Are we ready to redesign ourselves, through infrastructure and institution, to embrace the flow of our natural environment: to be collaborative, adaptive, and regenerative?*

**Our first investigation: surviving rising temperatures.** We're going to need to understand how heat travels throughout our cities. Nature did it best with green infrastructure, and we want to look at how we can design a *literal* rewilding of the city to combat our deadliest, most frequent natural disasters: heat waves. We've built an accessible pipeline for citizens to conduct their own geospatial analyses with community-specific datasets.

Currently, our platform supports thermal analysis of urban green infrastructure — measuring how parks cool their surroundings using satellite imagery and spatial statistics. We invite researchers, organizers, and learners to build with us—creating pipelines using this infrastructure to investigate the questions that matter to your community, and contribute to the development of economies of resilience.

---

## Who is this for?

- **Researchers and analysts** imploring data science like science fiction;
- **Advocates and planners** exploring methods for making climate-resilient futures;
- **Designers and systems thinkers** practicing biomimicry with civic literacy;
- **Leaders** developing technical literacy through meaningful work.

---

The code is licensed under the GNU Affero General Public License, version 3 (AGPL-3.0). You may use it, study it, change it, and run it for any purpose: a class, a campaign, a city office, a research project, or something we have not imagined. Start your own plot for your own place and take it wherever your community needs it to go.

The license asks one thing in return. If you share a changed version, or run a changed version as a service other people use over a network, you share your changed source code under the same license. That keeps the tools open for the next community too.

You never need our permission to use the code. A Contributor License Agreement applies only when you send changes back to this repository.

## How it is shaped

The codebase is organized as a garden:

| Folder | What lives there |
| --- | --- |
| `plots/` | One folder per community: its manifest, its runs, and its results |
| `garden/` | Questions (curiosities), methods, and experiments |
| `soil/` | Preparation primitives: steps that clean, place, and reshape data |
| `roots/` | Analytical primitives: statistics and spatial analysis |
| `seeds/` | What every plot shares: the vocabulary, indicators, crosswalks, and notes |
| `canopy/` | The orchestrator, data providers, the release gate, and the command line |
| `field-guide/` | The contracts and decisions behind the design |

A result moves through it like this:

```
plot manifest  -->  run          -->  release gate  -->  your storage   -->  your map
(declare data)      (receipts)        (sources and       (versioned,         (ArcGIS
                                      licenses read)     public by URL)      web map)
```

Every step leaves a receipt, called an envelope, that records its inputs, settings, and output hashes. Nothing leaves your machine until the gate has read each result’s sources and licenses. Every command that writes anything is a dry run until you add `--write`.

## Part 1: Make a map

**An honest note first:** the full path from a new plot to a published map has so far been run for one state, Maine. If a step breaks for your place, please open an issue with the step and the error.

### What you need

- git, and conda or mamba
- R, with the packages listed in the README
- An AWS account and Terraform, for storage
- An ArcGIS Online or ArcGIS Enterprise account that can create items

Follow “Get started” in the README to clone the repository and set up Python and R. Run every command below from the repository root, with the `rewilding` environment active.

### 1. Start a plot

A plot is one community’s workspace. Plot names use lowercase letters, digits, and underscores.

```bash
python -m canopy.cli init ohio "Ohio"
```

This creates `plots/ohio/` with a blank `manifest.yml`.

### 2. Declare and fetch your data

Declare each dataset in `plots/<plot>/manifest.yml`: who published it, which release, its license, and how its places are coded. `plots/maine/manifest.yml` is a full working example. Then see what your plot can answer, and fetch what it needs:

```bash
python -m canopy.cli wonder ohio
python -m canopy.cli acquire ohio --type <semantic_type>
python -m canopy.cli acquire ohio --type <semantic_type> --fetch
```

`wonder` also names the datasets a method needs that you do not have yet, and what their absence costs.

### 3. Build your geography

Values attach to places through the geography graph: your counties, towns, and districts, and the edges between them (Contract 3 in `field-guide/docs/contracts/`). Start from Maine’s run file:

```bash
mkdir -p plots/ohio/preparations
cp plots/maine/preparations/maine_geography_graph.yml plots/ohio/preparations/ohio_geography_graph.yml
```

It needs 2020 Census block counts, the 2024 block equivalency files, and 2020 block points. Maine’s own civil divisions are an optional input, so remove that one for other states.

### 4. Run a method

A run file names a method, its data, and its choices. `sows` runs it, and `--dry-run` checks it without running:

```bash
python -m canopy.cli sows plots/ohio/preparations/ohio_geography_graph.yml --dry-run
python -m canopy.cli sows plots/ohio/preparations/ohio_geography_graph.yml
```

`sows` prints nothing until the run ends. Methods live in `garden/methods/<domain>/`. A good first map is public library outlets per 1,000 residents (`garden/methods/information/library_carriers.yml`), because its source, the IMLS Public Libraries Survey, covers every state. Schools (NCES) and community health centers (HRSA) are national sources too.

### 5. Stand up your storage

Published maps read their data from a versioned S3 bucket behind CloudFront. A version can never be overwritten or deleted. Build the stack in your own AWS account by following `canopy/terraform/README.md`, then tell the code where it is:

```bash
export REWILDING_CANONICAL_BUCKET=<your bucket name>
export REWILDING_CANONICAL_DOMAIN=<your CloudFront domain>
export REWILDING_CANONICAL_PROFILE=<your AWS profile for the writer role>
```

If you skip the last line, the code uses a profile named `rewilding-writer`.

### 6. Write your results

Read what the gate decides first, then write one result at a time:

```bash
python -m canopy.cli canonical ohio --all
python -m canopy.cli canonical ohio <artifact> --write --by "Your Name" --reason "first library counts for Ohio"
```

Write the outline your map draws on the same way. Then draw the display copy the map reads, joined to its outline. `--markers` draws one point per place, for counts:

```bash
python -m canopy.cli canonical ohio <artifact> --display --join <outline> --markers
python -m canopy.cli canonical ohio <artifact> --display --join <outline> --markers --write
```

### 7. Say where maps go, and who made them

Create `plots/<plot>/publish/targets.yml`:

```yaml
targets:
test:
kind: arcgis
portal: https://<your org>.maps.arcgis.com
owner: <your ArcGIS username>
owner_kind: personal
folder: rewildingCities test
sharing: private
groups:[]
```

`owner_kind` is `personal` or `institutional`, and `sharing` is `private`, `organization`, or `public`. A password never goes in this file; the publish step asks for it and keeps it for that run only. Sharing decides who can find a map, not who can read its data: anything in your bucket can be read by anyone with its URL.

Create `plots/<plot>/publish/credit.yml` with your own names:

```yaml
credit: Prepared by <your name>, <your organization>, with rewildingCities.

citation:"<Your Name> (2026). {title}. rewildingCities. Canonical version {version}. {url}"

data_guide: This description says how the layer was made, and the receipt linked above records every step.
```

`{title}`, `{version}`, and `{url}` are filled in for each map. Do not copy another plot’s credit file, or your maps will carry someone else’s name.

### 8. Publish

A dry run signs in nowhere and shows what would be sent:

```bash
python -m canopy.cli publish ohio <artifact> --to test --join <outline> --indicator <indicator> --markers
python -m canopy.cli publish ohio <artifact> --to test --join <outline> --indicator <indicator> --markers --write --by "Your Name" --reason "first Ohio map"
```

Publishing again after your data changes updates the same map in place, so apps built on it keep working. Never delete a published map by hand once something is built on it. To read every published map against the record kept in `plots/<plot>/publish/published.yml`:

```bash
python -m canopy.cli publish ohio --check
```

## Part 2: Grow the garden

You can add to any layer of the platform. Here is where each kind of contribution lives and what it has to say about itself.

### A question

A curiosity is one question a community wants answered, written in `garden/curiosity-space/<domain>/`. It names its sub-questions and the indicators that could answer them. A curiosity with no method yet is welcome: it tells us what to build next.

### An indicator

An indicator is declared once, in its own family’s file in `seeds/indicators/`: what it measures, its numerator and denominator, what it counts (persons, households), which direction is better, and how its publisher combines it. The code only does the arithmetic a declaration names.

### A data source

A new kind of data gets a semantic type in the controlled vocabulary, `seeds/schemas/semantic_types.yml` or a domain file in `seeds/schemas/domains/`. A new way to fetch data, such as an API, is a provider class in `canopy/providers/`.

### A primitive

A primitive is one small step that does one thing: buffer a layer, place a point, count a table. Preparation primitives go in `soil/`; analytical primitives go in `roots/`. Each is an R or Python script that speaks the same contract:

```
<inputs_json> <output_path> <params_json>
```

It writes its output file, prints one JSON object describing what it did, and never builds its own receipt; the orchestrator does that. R primitives use the helpers in the `rewildr` package, and Python primitives use `canopy/pr_io.py`. Each one is registered in its folder’s `_registry.yml` with the semantic types it reads and writes, and comes with tests in `tests/`.

A step that only changes a file’s container, such as converting HEIC to PNG, is a utility, not a primitive: it carries no meaning, so it gets no receipt.

### A method

A method is a recipe, written as YAML in `garden/methods/<domain>/` and listed in `garden/methods/index.yml`. It says which data it requires and why, which primitives it uses, which choices a plot can make, and how to read its results, including what they do not say. Look at `garden/methods/information/clerk_office_carriers.yml` for a complete example.

### A plot

Starting a plot for your own community is a contribution in itself. Every plot that runs a shared method tests it somewhere new.

### How to propose something

1. Open an issue that says what you want to add and the question it helps answer.
2. Read the contracts in `field-guide/docs/contracts/` that touch it.
3. Send a pull request with the change and its tests.

Small, focused pull requests are easiest to review. Questions are welcome at any stage, including before you write anything.

## Join a co-design session

rewildingCities is designed with the people who use it. In our co-design sessions, community members, researchers, organizers, and developers work through what the platform should measure, how it should explain itself, and what to build next. No technical background is needed.

- Email: KalliAnn.Hale@gmail.com to sign up, or fill out the survey:
    - Sign Up Here! https://app.notion.com/p/292f56a52dab8018bb7aef44865dacae