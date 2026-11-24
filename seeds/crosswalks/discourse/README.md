# The discourse codebook, v2.0

This folder is the codebook. It is not one file: it is a set of seeds, each a small declaration a primitive reads through `$crosswalks.<name>`, so every run's receipt records exactly which seeds it was built from (CB-D37).

## What lives where

| Folder | Holds | Changes when |
| --- | --- | --- |
| `general/` | the task, the output schema, the twelve structures, the library of power moves and stereotypes, the base rates of gender-based violence, the rules, the primer | the theory or the evidence improves |
| `megan_2022/` | one case: its basics and record with neutral tokens, its power map, its dog-whistle lexicon and counter-record | only for this case |
| `../names/megan_2022_masking.yml` | who is masked in this case's comments, and as what | a new name turns up |

## To read a new case

Copy `megan_2022/` and the masking file, rename them for the case, and fill in four things: what was reported and by whom (`case`), each person's position on every structure with the relation of the harm first (`power_map`), the case's own terms and replacement claims (`lexicon`), and the names to mask. Everything in `general/` stays as it is. Then point a copy of `canopy/tools/discourse_conditions.py` at the new seeds.

## To improve the codebook

Every seed says what it is for in its header. A change to a seed is a change to every run that reads it, so it is logged in `seeds/codebooks/codebook_v1_1_decisions.md` with its reason, and the unit tests are rerun. The tests in `tests/test_discourse_seeds.py` hold the seeds to each other: a structure, move, stereotype or party used anywhere must be declared by the seed that owns it.

The stereotype library and the structures describe how domination works in discourse. They are meant to be written with the communities they describe, not only about them: corrections from survivors, Black feminist scholars, disability justice and survivor organizations are the most valuable contribution this folder can receive.

## What it will and will not say

It reads the logic of a response to a report of harm, and assumes nothing about guilt. It measures bias in a body of discourse, at the level of a section, against base rates of how this violence happens. It cannot say what happened, and it never scores a person.
