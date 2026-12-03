# Discourse: searching the video frame (2026-12-02)

The video frame is built by a declared search instead of by memory. The search proposes; a person's command adds its results to the frame as candidates; the decision column stays Kalli's. Every candidate keeps the window, query and rank that found it, so the frame is reproducible and every reason is the same kind of reason.

## What was built

- **The search seed** (`seeds/crosswalks/discourse/megan_2022/megan_2022_search.yml`): six queries, two windows cut at the verdict (read from `megan_2022_events`), order `viewCount`, region `US`, language `en`, one page of 50 per query and window, two videos per channel at most.
- **The search provider** (`canopy/providers/youtube_search.py`): one `search.list` call per query, window and page (100 units each; the seed as written costs 12 calls, about 1,200 units). The log (`video_search.csv`, public) only grows. One declaration is searched once; a changed declaration adds a new dated snapshot. A refusal adds nothing.
- **The append tool** (`canopy/tools/frame_candidates.py`): `add` puts the latest snapshot's new videos into the frame as `candidate`, with `window`, `query`, `rank` and the title as a label to edit, and leaves every existing row untouched. `status` counts the frame by window, type and decision.

## How to run it

1. With `YOUTUBE_API_KEY` set in the terminal:
   `python -m canopy.cli acquire internet/megan_2022 --type youtube_search_results --fetch`
2. `python -m canopy.tools.frame_candidates add`
3. Add the pilot's section and HISS by hand as candidates if the search did not find them, with `query` left blank and a reason saying how they entered.
4. Read the facts, decide, pull (see `acquisition-build.md`).

## Not verified here

The 14 new tests and the 25 acquisition tests passed against a reconstruction of the package with the other providers stubbed. The full suite runs on Kalli's machine. The search's real results depend on YouTube on the day it runs; that is the snapshot, and its date is in the log.

## Ledger block (append the way state.md's How files move says)

```
## Searching the video frame (D-447 to D-450, 2026-12-02)

D-447. The frame is searched by a declared seed, megan_2022_search: queries, windows, order, region, language, page size, pages and a per-channel cap, declared before any search runs. Windows are cut at event days read from megan_2022_events, from the start of from_event's local day (inclusive) to the start of until_event's (exclusive), so the verdict's day falls in since_verdict and the frame and gamma are cut at the same instant; the resolved instants are in the declaration's hash, so correcting an event's date is a new search. Order is viewCount (a stated criterion, the sections the public met, big enough for a theta; its bias toward reach goes in the limitations). region US and language en, since the codebook reads English and the case is a US case.
D-448. YouTubeSearchProvider writes video_search.csv (public), which only grows: one dated snapshot per declaration, each row with its window, query, rank and the declaration's hash. The same declaration is searched once and spends nothing again; staleness compares the seed's hash with the last search's, never the passage of time. A refused call adds nothing, since half a snapshot under a whole declaration's hash would read as searched. search.list costs 100 units per call.
D-449. canopy.tools.frame_candidates add (a person's command, never a run) adds the latest snapshot's new videos to the frame as candidate, with window, query, rank and the title as a label. A video found twice keeps its first finding (windows in declared order, then queries, then rank). At most per_channel_cap videos per channel, counting the frame's own rows. The frame only widens: columns it lacks are added blank, and no row it holds is touched. A frame with any problem gets nothing.
D-450. Corrects D-445's reason. The corpus is not estimation only: D-425 already runs the toxicity check on the corpus reading, and the reference set is drawn from it. Error rates carried into the model as priors mean most when measured on comments like the ones the model reads, so drawing evaluation from the corpus is a strength. The rule is per comment: reference comments come from the corpus, are held blind until sealed, and score the reader; the pilot's 83 are practice and never score accuracy; any corpus comment may be read for theta, the reference comments included after their seal (a small double use, named in the limitations). The pilot's section is a candidate judged like any other; if it is included, the reference draw must skip the 83 by text hash (not yet built). HISS is re-pulled through the frame so every section shares one snapshot window, and no model reads the earlier HISS pull while HISS might join the corpus (D-417's limit).

Carried: the acquire command prints a provider's refusal message twice (cosmetic). The paper's section 2.2 adopts D-450's rule. Next: D-451.
```
