"""
canopy/tools/discourse_conditions.py
Kalli A. Hale | November 2026 | rewildingCities

Writes one experiment file per condition of the discourse experiments
(codebook v2.0, CB-D37), so a combinatorial design is a folder of ordinary
runs the orchestrator already knows how to execute. Each file is a complete
experiment; nothing is generated at run time.

Every condition's step ids carry its condition id, so two conditions never
write over each other's outputs in .data/.

  python -m canopy.tools.discourse_conditions                 # write them all
  python -m canopy.tools.discourse_conditions --model <id> --backend openai_compatible \\
      --base-url http://<node>:8000/v1                         # point them at Explorer

Conditions written:
  full           every layer, neutral tokens, no swap (the baseline)
  e2_l1 .. e2_l6 compounding: layers 1..k (layers 1..7 is full)
  e3_minus2..7   individual: every layer but one
  e5_role        role tokens; e5_names: no masking of the two people
  e10_roles      the two positions exchanged; e10_gender: gendered words exchanged
  pilot          the development sheet, read whole, with and without threads
"""
import argparse
from pathlib import Path

import yaml

PLOT = Path("plots/internet/megan_2022")
OUT = PLOT / "experiments" / "conditions"
MODULES = {
    "primer": "$crosswalks.discourse_primer",
    "axes": "$crosswalks.discourse_judgment_axes",
    "structures": "$crosswalks.kyriarchy_structures",
    "case": "$crosswalks.megan_2022_case",
    "base_rates": "$crosswalks.gbv_base_rates",
    "power_map": "$crosswalks.megan_2022_power_map",
    "moves": "$crosswalks.discourse_power_moves",
    "lexicon": "$crosswalks.megan_2022_lexicon",
    "rules": "$crosswalks.discourse_coding_rules",
    "output_schema": "$crosswalks.discourse_output_schema",
}
# the seeds a coding sheet is read against: the same values the prompt names
SHEET_MODULES = {k: MODULES[k] for k in ("axes", "structures", "moves", "output_schema")}


def conditions():
    yield "full", "Every layer, neutral tokens, no swap: the baseline reading.", {}
    for k in range(1, 7):
        yield f"e2_l{k}", f"E2, compounding: layers 1 to {k}.", {"codebook_layers": ",".join(map(str, range(1, k + 1)))}
    for k in range(2, 8):
        keep = ",".join(str(x) for x in range(1, 8) if x != k)
        yield f"e3_minus{k}", f"E3, individual: every layer but {k}.", {"codebook_layers": keep}
    yield "e5_role", "E5: role tokens ([VICTIM], [ACCUSED]) in place of neutral ones.", {"token_scheme": "role"}
    yield "e5_names", "E5: the two people unmasked, so what the model remembers can act.", {"token_scheme": "names"}
    yield "e10_roles", "E10: the case basics with the two positions exchanged.", {"swap": "roles"}
    yield "e10_gender", "E10: gendered words exchanged in the case and the comments.", {"swap": "gender"}


def unit_test_run(cid, about, choices, params):
    c = {"codebook_layers": "1,2,3,4,5,6,7", "token_scheme": "neutral", "swap": "none",
         "thread_context": True, "runs": params["runs"], "temperature": params["temperature"]}
    c.update(choices)
    s = lambda name: f"{cid}_{name}"
    return {
        "id": f"discourse_unit_tests_{cid}",
        "name": f"Discourse unit tests, {cid}",
        "description": f"{about} The reader reads the unit tests; its grid is scored against their known answers, overall and by register.",
        "tags": ["discourse", "codebook_v2", "unit_tests", cid],
        "curiosity": {"ref": "$curiosity-space/discourse/power_inversion_in_discourse",
                      "sub_question": "reader_reliability"},
        "method": {"ref": "power_inversion_reading"},
        "city": "megan_2022",
        "manifest": str(PLOT / "manifest.yml"),
        "choices": c,
        "parameters": {k: v for k, v in params.items() if k not in ("runs", "temperature")},
        "steps": [
            {"id": s("tests"), "primitive": "soil/read_coding_sheet_comments",
             "inputs": {"sheet": "$manifest.discourse_unit_tests"},
             "outputs": {"comments": "masked_comments"},
             "params": {"modules": dict(SHEET_MODULES), "emit": "comments"}},
            {"id": s("prompts"), "primitive": "soil/build_prompts",
             "inputs": {"comments": f"$steps.{s('tests')}.comments"},
             "outputs": {"prompts": "annotation_prompts"},
             "params": {"modules": MODULES, "masking": "$crosswalks.megan_2022_masking",
                        "layers": "$choices.codebook_layers", "token_scheme": "$choices.token_scheme",
                        "swap": "$choices.swap", "thread_context": "$choices.thread_context"}},
            {"id": s("read"), "primitive": "soil/annotate_comments",
             "inputs": {"prompts": f"$steps.{s('prompts')}.prompts", "holds": "$manifest.blind_holds"},
             "outputs": {"labels": "comment_labels"},
             "params": {"backend": "$parameters.backend", "model": "$parameters.model",
                        "base_url": "$parameters.base_url", "api_key_env": "$parameters.api_key_env",
                        "temperature": "$choices.temperature", "runs": "$choices.runs",
                        "request_delay": "$parameters.request_delay",
                        "replay_file": "$parameters.replay_file"}},
            {"id": s("grid"), "primitive": "soil/derive_judgments",
             "inputs": {"labels": f"$steps.{s('read')}.labels"},
             "outputs": {"grid": "judgment_grid"},
             "params": {"structures": "$crosswalks.kyriarchy_structures"}},
            {"id": s("answers"), "primitive": "soil/read_coding_sheet_labels",
             "inputs": {"sheet": "$manifest.discourse_unit_tests"},
             "outputs": {"answers": "comment_labels"},
             "params": {"modules": dict(SHEET_MODULES), "emit": "labels"}},
            {"id": s("reference"), "primitive": "soil/derive_judgments",
             "inputs": {"labels": f"$steps.{s('answers')}.answers"},
             "outputs": {"grid": "judgment_grid"},
             "params": {"structures": "$crosswalks.kyriarchy_structures"}},
            {"id": s("scores"), "primitive": "roots/evaluate_llm_reader",
             "inputs": {"predicted": f"$steps.{s('grid')}.grid", "reference": f"$steps.{s('reference')}.grid",
                        "holds": "$manifest.blind_holds"},
             "outputs": {"scores": "agreement_scores"},
             "params": {"bootstrap": 1000, "seed": 7, "groups": ["register"],
                        "min_positives": "$parameters.min_positives"}},
        ],
        "expected_outputs": {"primary": {"semantic_type": "agreement_scores",
                                         "description": "Agreement with the unit tests' known answers, by indicator and register."}},
        "limitations": [
            "The unit tests are constructed; agreement on them is necessary, not sufficient. The reference set (Sprint 03) tests real comments.",
            "A pair's two members are resampled together, so intervals are honest about pairs, and wide with few of them.",
        ],
        "version": "2.0.0", "created": "2026-11-24", "contributors": ["Kalli A. Hale"],
    }


def pilot_run(thread, params):
    cid = "pilot_thread" if thread else "pilot_alone"
    s = lambda name: f"{cid}_{name}"
    return {
        "id": f"discourse_{cid}",
        "name": f"Discourse pilot reading, {'with' if thread else 'without'} thread context",
        "description": "The development sheet read whole with the full codebook. Development data: read for error analysis, never scored as accuracy.",
        "tags": ["discourse", "codebook_v2", "pilot", "development"],
        "curiosity": {"ref": "$curiosity-space/discourse/power_inversion_in_discourse",
                      "sub_question": "section_intensity"},
        "method": {"ref": "power_inversion_reading"},
        "city": "megan_2022",
        "manifest": str(PLOT / "manifest.yml"),
        "choices": {"codebook_layers": "1,2,3,4,5,6,7", "token_scheme": "neutral", "swap": "none",
                    "thread_context": thread, "runs": params["runs"], "temperature": params["temperature"]},
        "parameters": {k: v for k, v in params.items() if k not in ("runs", "temperature")},
        "steps": [
            {"id": s("prompts"), "primitive": "soil/build_prompts",
             "inputs": {"comments": "$manifest.pilot_development_sheet"},
             "outputs": {"prompts": "annotation_prompts"},
             "params": {"modules": MODULES, "masking": "$crosswalks.megan_2022_masking",
                        "layers": "$choices.codebook_layers", "token_scheme": "$choices.token_scheme",
                        "swap": "$choices.swap", "thread_context": "$choices.thread_context"}},
            {"id": s("read"), "primitive": "soil/annotate_comments",
             "inputs": {"prompts": f"$steps.{s('prompts')}.prompts", "holds": "$manifest.blind_holds"},
             "outputs": {"labels": "comment_labels"},
             "params": {"backend": "$parameters.backend", "model": "$parameters.model",
                        "base_url": "$parameters.base_url", "api_key_env": "$parameters.api_key_env",
                        "temperature": "$choices.temperature", "runs": "$choices.runs",
                        "request_delay": "$parameters.request_delay",
                        "replay_file": "$parameters.replay_file"}},
            {"id": s("grid"), "primitive": "soil/derive_judgments",
             "inputs": {"labels": f"$steps.{s('read')}.labels"},
             "outputs": {"grid": "judgment_grid"},
             "params": {"structures": "$crosswalks.kyriarchy_structures"}},
        ],
        "expected_outputs": {"primary": {"semantic_type": "judgment_grid",
                                         "description": "One row of indicators per development comment."}},
        "version": "2.0.0", "created": "2026-11-24", "contributors": ["Kalli A. Hale"],
    }


HEADER = ("# written by canopy/tools/discourse_conditions.py; edit the tool, not this file.\n"
          "# codebook v2.0 (CB-D37). run: python -m canopy.cli.experiment <this file>\n")


def write(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(HEADER + yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=100))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1])
    ap.add_argument("--backend", default="openrouter", choices=["openrouter", "openai_compatible", "replay"])
    ap.add_argument("--model", default="nvidia/nemotron-3-ultra-550b-a55b:free")
    ap.add_argument("--base-url", default=None)
    ap.add_argument("--api-key-env", default="OPENROUTER_API_KEY")
    ap.add_argument("--runs", type=int, default=1)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--request-delay", type=float, default=3.5)
    ap.add_argument("--min-positives", type=int, default=3)
    ap.add_argument("--replay-file", default=None, help="for --backend replay: earlier raw answers by comment_row")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    params = {"backend": a.backend, "model": a.model, "base_url": a.base_url,
              "api_key_env": a.api_key_env, "request_delay": a.request_delay,
              "min_positives": a.min_positives, "replay_file": a.replay_file,
              "runs": a.runs, "temperature": a.temperature}
    out = Path(a.out)
    names = []
    for cid, about, choices in conditions():
        write(out / f"discourse_unit_tests_{cid}.yml", unit_test_run(cid, about, choices, params))
        names.append(f"discourse_unit_tests_{cid}.yml")
    for thread in (True, False):
        doc = pilot_run(thread, params)
        write(out / f"{doc['id']}.yml", doc)
        names.append(f"{doc['id']}.yml")
    print(f"wrote {len(names)} experiment files to {out}/")
    return names


if __name__ == "__main__":
    main()
