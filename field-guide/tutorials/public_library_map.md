# Quickstart: build and publish a map of public libraries in your state

This guide walks you from a fresh clone to a published ArcGIS web map. The example is public library outlets, counted per 1,000 residents in every county, town, and state legislative district of one US state. We use libraries because their source, the IMLS Public Libraries Survey, covers every state.

**Before you start:** this full path has so far been run end to end for one state, Maine. If a step breaks for your state, please open an issue on GitHub with the step and the error. That is how the second state gets built.

## What you need

- git, and conda or mamba
- R, with the packages listed in the README
- An AWS account you can create resources in, and Terraform
- An ArcGIS Online or ArcGIS Enterprise account that can create items

## How it fits together

```
your plot        the run              your bucket           your ArcGIS org
manifest   -->   receipts       -->   canonical copy  -->   web map
(declare)        (sows)               (canonical)           (publish)
```

Every step leaves a receipt, called an envelope, that records its inputs, settings, and output hashes. Nothing leaves your machine until the gate has read each result's sources and licenses. Every command that writes anything is a dry run until you add `--write`.

## 1. Set up

Follow "Get started" in the README to clone the repository, create the `rewilding` environment, and install the R package. Then run every command below from the repository root with the environment active.

## 2. Start a plot

A plot is one community's workspace. Plot names use lowercase letters, digits, and underscores.

```bash
python -m canopy.cli init ohio "Ohio"
```

This creates `plots/ohio/` with a blank `manifest.yml`, where you declare each dataset the plot uses.

## 3. Declare and fetch your data

Declare each dataset in `plots/<plot>/manifest.yml`. The Maine manifest, `plots/maine/manifest.yml`, is the working example. To see which datasets a method needs and whether you have them, run:

```bash
python -m canopy.cli wonder ohio
```

To check what is available for one data type, then fetch it:

```bash
python -m canopy.cli acquire ohio --type <semantic_type>
python -m canopy.cli acquire ohio --type <semantic_type> --fetch
```

## 4. Build the geography graph

Every count in this map is attached to places through the geography graph: your state's counties, towns, and districts, and the edges between them (see `field-guide/docs/contracts/03-geography-graph.md`). Copy Maine's run file and change it for your state:

```bash
mkdir -p plots/ohio/preparations
cp plots/maine/preparations/maine_geography_graph.yml plots/ohio/preparations/ohio_geography_graph.yml
```

The graph needs 2020 Census block counts, the 2024 block equivalency files, and 2020 block points. Maine's civil divisions (MEGIS) are optional, so remove that input for other states. Check the run before running it:

```bash
python -m canopy.cli sows plots/ohio/preparations/ohio_geography_graph.yml --dry-run
python -m canopy.cli sows plots/ohio/preparations/ohio_geography_graph.yml
```

`sows` prints nothing until the run ends.

## 5. Place the libraries and count them

Two runs do this. The first places each library building in every area it falls in, using `garden/methods/information/library_carriers.yml`. Bookmobiles are listed by name, never placed. The second counts those placements per 1,000 residents for every place, using the indicator `library_outlets_per_1000` in `seeds/indicators/carriers.yml`. A place with no libraries gets a real zero.

<!-- CHECK: the Maine run file names for the library placement and the carrier count -->

```bash
python -m canopy.cli sows plots/ohio/preparations/ohio_libraries.yml
python -m canopy.cli sows plots/ohio/preparations/ohio_library_counts.yml
```

Copy each from Maine's run of the same name, and change the state.

## 6. Stand up your storage

Published maps read their data from a versioned S3 bucket behind CloudFront. A version can never be overwritten or deleted. Build the stack in your own AWS account by following `canopy/terraform/README.md`, then tell the code where it is:

```bash
export REWILDING_CANONICAL_BUCKET=<your bucket name>
export REWILDING_CANONICAL_DOMAIN=<your CloudFront domain>
export REWILDING_CANONICAL_PROFILE=<your AWS profile for the writer role>
```

If you skip the last line, the code uses a profile named `rewilding-writer`.

## 7. Write the canonical copies

Each result is written once, under its own sha256. Run without `--write` first to see what the gate decides.

<!-- CHECK: the artifact names a newcomer will see for the counts table and the outline -->

```bash
python -m canopy.cli canonical ohio --all
python -m canopy.cli canonical ohio <artifact>
python -m canopy.cli canonical ohio <artifact> --write --by "Your Name" --reason "first library counts for Ohio"
```

`--all` reads every receipt and changes nothing. `--write` takes one artifact at a time. Write the outline the map draws on the same way.

Then draw the display copy the map will read, joined to its outline, with one marker per place:

```bash
python -m canopy.cli canonical ohio <artifact> --display --join <outline> --markers
python -m canopy.cli canonical ohio <artifact> --display --join <outline> --markers --write
```

## 8. Name where your maps go, and who made them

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
    groups: []
```

`owner_kind` is `personal` or `institutional`. `sharing` is `private`, `organization`, or `public`. A password never goes in this file; the publish step asks for it and keeps it for that run only.

Sharing decides who can find the map, not who can read the data. Anything in your bucket can be read by anyone with its URL.

Create `plots/<plot>/publish/credit.yml` with your own credit line. Do not copy Maine's, or your maps will carry someone else's name.

```yaml
credit: Prepared by <your name>, <your organization>, with rewildingCities.

citation: "<Your Name> (2026). {title}. rewildingCities. Canonical version {version}. {url}"

data_guide: This description says how the layer was made, and the receipt linked above records every step.
```

`{title}`, `{version}`, and `{url}` are filled in for each map.

## 9. Publish

A dry run signs in nowhere and shows what would be sent:

```bash
python -m canopy.cli publish ohio <artifact> --to test --join <outline> --indicator library_outlets_per_1000 --markers
```

When it looks right, write it:

```bash
python -m canopy.cli publish ohio <artifact> --to test --join <outline> --indicator library_outlets_per_1000 --markers --write --by "Your Name" --reason "first Ohio library map"
```

The publish step records what it made in `plots/<plot>/publish/published.yml`. When your data changes, publishing again updates the same map in place, so apps built on it keep working. Never delete a published map by hand once something is built on it.

To check every published map against that record later:

```bash
python -m canopy.cli publish ohio --check
```

## Going further

- **Other carriers.** Schools (NCES) and community health centers (HRSA) are national sources and follow the same steps. Their methods are in `garden/methods/information/`.
- **How it is designed.** The contracts in `field-guide/docs/contracts/` describe the geography graph, the release gate, and canonical storage.
- **Questions and fixes.** Open an issue or a pull request on GitHub. Contributors sign the Contributor License Agreement in the repository.