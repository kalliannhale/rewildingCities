# Discourse: the frame rule (2026-12-02)

The video frame's mechanical rule is declared in a seed before the facts are read, and a person's command applies it. The rule only ever excludes; whether a passing video is about the case stays a person's screen.

## What was built

- **The rule seed** (`seeds/crosswalks/discourse/megan_2022/megan_2022_frame_rule.yml`): at least 100 comments, and exclude videos not found or with no comment count shown. Its reasons are written in it.
- **`frame_candidates decide`**: applies the rule to every candidate using `video_facts.csv`. An exclusion's reason names the rule, the count and the facts' date. Decided rows are never touched; every other column survives; a candidate without facts, or a frame with any problem, stops the run before anything is written.

## Order, tonight

1. Commit the rule seed **before** reading the facts. The commit time is the evidence that the floor was chosen blind to the counts.
2. Read the facts, then `python -m canopy.tools.frame_candidates decide`.
3. Screen the remaining candidates for relevance by hand: `include` with a channel type and a reason, or `exclude` with a reason.
4. Check the counts per window and coarse type with `status`, then pull.

## Not verified here

6 new tests passed, with the 14 search and 25 acquisition tests, against a reconstruction of the package with the other providers stubbed. The full suite runs on Kalli's machine.

## Ledger block (append the way state.md's How files move says)

```
## The frame rule (D-451, 2026-12-02)

D-451. The video frame's mechanical rule is a case seed, megan_2022_frame_rule, declared and committed before the facts were read: at least 100 comments, and exclude a video not found or with no comment count shown (a hint that comments are off). The model reads about 60 comments per section (the middle recovery size); the floor sits above that because commentCount includes replies and comments the API will not return, the draw splits each section across windows and eras, and the 100-comment recovery run has not been read. No formula gives 100; it is a judgment with its reasons in the seed. frame_candidates decide applies it to candidates only, writes each exclusion's reason (rule, count, facts' date), never touches a decided row, and stops whole on a candidate without facts or a refused frame. The rule only excludes; relevance is a person's screen.

Carried: whether the stratified draw allocates by section (a stratum including the video id) so every included section gets its per-section read, to be settled before the draw. Next: D-452.
```
