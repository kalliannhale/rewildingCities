# Discourse: the relevance screen, and one zip for acquisition (2026-12-02)

This zip carries every acquisition change in one place (D-439 to D-452), so the repo matches the design before the pull. It leaves out `video_frame.csv` (Kalli's rows and the rule's decisions) and `manifest.yml` (the acquire runs already recorded what is available), since an older copy of either would undo real work.

## What is new since the frame rule

- **The screen** (`seeds/crosswalks/discourse/megan_2022/megan_2022_screen.yml`): what "about the case" means, the two named exclusion reasons, that Shorts and music responding to the case count, and that stance is never a reason.
- **Duration in the facts**: `videos.list` now asks for `contentDetails` too (no extra cost), and the facts carry `duration_seconds`, so a Short's format is visible. No rule reads it: a length alone does not make a video a Short.

## Before the pull

1. Commit the facts as they are now. Their first read stays in git history, which is the record of when the counts existed.
2. Re-read the facts for the duration column (6 units): delete `plots/internet/megan_2022/video_facts.csv`, then run the facts acquire again. Decided rows are never touched by `decide`, so re-reading changes no decision.
3. Screen the 208 candidates by the seed, row by row.
4. `status`, then pull.

## For Kalli to state in the ledger

The facts were read before the frame rule was committed. Add one true sentence to D-451's entry: either that the counts were not examined before the floor was chosen, or that they were.

## Not verified here

34 acquisition, 14 search and 6 rule tests passed against a reconstruction of the package with the other providers stubbed. The full suite runs on Kalli's machine.

## Ledger block (append the way state.md's How files move says)

If the blocks in `acquisition-build.md`, `search-build.md` and `frame-rule-build.md` are not in the ledger yet, append them first, in that order.

```
## The relevance screen (D-452, 2026-12-02)

D-452. The relevance screen is a case seed, megan_2022_screen, declared before screening: include a video whose subject is the shooting, investigation, trial, verdict, sentence, appeal, defamation case, or a party's public statements about them, by title, description or first minute; music responding to the case counts; Shorts count. Two named exclusion reasons: not about the case, not in English (relevanceLanguage ranks results but does not filter them; three candidates were Portuguese or French). Never a reason: a video's stance, its claims, or their accuracy, since counter-record sections are the discourse measured and screening by side would decide theta before the model reads a comment. An assistant may draft candidate exclusions; every decision is the author's, row by row. The facts now carry duration_seconds (contentDetails, no extra cost) so a Short's format is visible; no rule reads it, since a length alone does not make a Short.

Carried: whether the stratified draw allocates by section, settled before the draw. Next: D-453.
```
