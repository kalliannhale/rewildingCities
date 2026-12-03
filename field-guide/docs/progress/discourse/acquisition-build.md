# Discourse: acquiring the corpus (2026-12-01)

The corpus is acquired through the orchestrator, from a video frame kept by hand. Before this build the YouTube provider was not registered, so the only way to pull was the pilot's side door, which left no receipt and never told the manifest. Now `acquire` reads the frame, pulls the included sections in resumable parts, records every section's status in the changelog, and sees the frame grow.

## What was built

- **The frame** (`plots/internet/megan_2022/video_frame.csv`, Kalli's): `video_id, label, channel_type, verified, decision, reason`. A decision is `candidate`, `include` or `exclude`; an include or exclude needs its reason, an include its channel type. A frame with any problem is refused whole, each problem named by row, before any call.
- **The channel types** (`seeds/crosswalks/discourse/general/youtube_channel_types.yml`): seven fine types, each mapped to one of five coarse types, declared before any theta is read. `verified` is its own column.
- **The facts** (`video_facts.csv`, generated, public): `videos.list` for every row of the frame at 1 unit per 50 videos. It plans the quota (a floor, never a forecast), gives the sections' covariates, and evidences an exclusion.
- **The comments** (`.data/comment_sections.json`, excluded): one payload rebuilt every run from per-section parts in `.data/comment_sections/`. A part is reused only when settled; a quota stop leaves the rest `not_attempted`, and the next `--fetch` pulls only those.
- **Staleness** sees a frame that grew: the comments are stale while an included video is not settled, the facts while a row was never read.

## How to run it

1. Add rows to the frame. The pilot's section goes in first, as `exclude`, reason: `reference-set section: the corpus is for estimation only, never evaluation`. Its id is in your local `.data/yt_raw_provenance.json`.
2. Read the facts, and look at the quota floor in the message:
   `python -m canopy.cli acquire internet/megan_2022 --type youtube_video_facts --fetch`
3. Decide each candidate with the facts beside it.
4. Pull:
   `python -m canopy.cli acquire internet/megan_2022 --type youtube_comment_threads --fetch`
   If the quota runs out, run the same line after it resets.

## Order after the pull (D-417)

pull, normalize, window, mark_events, stratify by `window_index,era`, then `power_analysis` sizes the reference set, the reference comments are drawn, the blind sheet is written by `write_coding_sheet`, and it is **held**. Only then may any model read the corpus.

## Not verified here

The new tests passed (25) against a reconstruction of the package with the other providers stubbed, because the full repo and pytest were not available in this session. The full suite runs on Kalli's machine. The CLI line assumes the subcommand is named `acquire` under `python -m canopy.cli`.

## Ledger block (append the way state.md's How files move says)

```
## Acquiring the corpus (D-439 to D-446, 2026-12-01)

D-439. The YouTube providers are registered in create_default_registry, so acquire reaches them and the changelog keeps their receipt; tests/pilot_pull.py stays for the record, pilot only. The manifest schema's provider enum lists every provider a registered provider answers to (census_acs, maine_legislature, planetary_computer were missing). A YouTube source declares no auth block: any auth type marks a source as needing credentials, and the engine would stop before the provider asked for YOUTUBE_API_KEY.
D-440. The video frame (video_frame.csv, public, in git) is kept by hand: video_id, label, channel_type, verified, decision (candidate, include, exclude), reason. An include or exclude needs its reason, an include its channel type, other a reason saying what it is. A frame with any problem is refused whole, by row, before any call. The comments provider pulls include rows only and names the candidates left.
D-441. Channel types are a seed, youtube_channel_types (general/): news, music_media, legal_commentary, commentary, gossip, party_own, other. The frame records the fine type; the model fits the coarse one (legal_commentary, commentary and gossip to commentary), declared before any theta is read. verified is its own column (yes, no, blank), hand-coded, since the Data API is not known to expose badges.
D-442. One dataset from parts: each section rests in .data/comment_sections/<video_id>.json, written whole or not at all, and the payload is rebuilt from the frame's included ids every run, so an excluded video's part never leaks in. A part is reused only when settled: ok and uncapped, or refused for a fact about the video (commentsDisabled, notFound, videoNotFound). After a quotaExceeded the rest are not attempted; the next --fetch pulls only what is not settled. Each section keeps its own fetched_at: what was removed before it was pulled is invisible, so when it was pulled is a variable.
D-443. Staleness reads the frame (ACQ-4): the comments are stale while an included video is not in videos_settled, the facts while a row is not in videos_requested. last_acquisition takes the provenance key to look for; Census is unchanged.
D-444. YouTubeVideoFactsProvider reads videos.list for every frame row (1 unit per 50): title, channel, publish date, comment count, and whether the count is shown. A hidden count is a hint that comments are off; the pull's commentsDisabled refusal is the record. The message gives the pull's quota floor.
D-445. The reference set follows the module map (section 7): about 50 new comments drawn from the corpus, sized by power_analysis, held before any model reads them. The pilot's 83 are for practice, since Kalli has seen model labels for them; their section is excluded from the frame, reason: the corpus is for estimation only, never evaluation. The pilot's coding CSV is the v1.1 schema with role tokens and a model-notes column, so it is never coded as a reference; v2.0 sheets come from write_coding_sheet (D-411).
D-446. .gitignore ignores plots/**/.loam/ and plots/**/harvest/. A single * does not cross a folder, so a nested plot's mart (plots/internet/megan_2022/.loam/, made by the first acquire) was not ignored.

Carried: the engine reports a nested plot by city.id (megan_2022) while loam is asked about internet/megan_2022, which only affects the "acquired but never conformed" note (beside PLOT-1). The report's reference-set story (the 83 as the reference) follows D-445 once the fresh set is coded. Next: D-447.
```
