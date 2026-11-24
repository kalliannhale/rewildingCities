"""
canopy/tools/discourse_conditions.py
Kalli A. Hale | November 2026 | rewildingCities

Writes one experiment file per condition of the discourse experiments
(codebook v2.0, CB-D37), so a combinatorial design is a folder of ordinary
runs the orchestrator already knows how to execute. Each file is a complete
experiment; nothing is generated at run time. Every file in the plot's
experiments/ folders is written here (D-436): edit the tool, never a file.

Every condition's step ids carry its condition id, so two conditions never
write over each other's outputs in .data/. Every file tags the study's
experiment id (garden/experiments/discourse/experiment_ids.yml) and names
the curiosity that id answers.

  python -m canopy.tools.discourse_conditions                 # write them all
  python -m canopy.tools.discourse_conditions --model <id> --backend openai_compatible \\
      --base-url http://<node>:8000/v1                         # point the readings at Explorer

Written, by folder of plots/internet/megan_2022/experiments/:
  conditions/  readings of the unit tests and the pilot (power_inversion_reading)
    full           every layer, neutral tokens, no swap (the baseline, E9)
    e2_l1 .. e2_l6 compounding: layers 1..k (layers 1..7 is full) (E2)
    e3_minus2..7   individual: every layer but one (E3)
    e5_role        role tokens; e5_names: no masking of the two people (E5)
    e10_roles      the two positions exchanged; e10_gender: gendered words exchanged (E10)
    pilot          the development sheet, read whole, with and without threads (E13)
  model/       the measurement model on simulated data
    recovery_<structure>_<n>  planted and fitted alike, 30 sections of n comments (E15)
    comparison                higher_order against bifactor on a planted higher_order world (E17)
  audits/      checks of a reading
    criterion_unit_tests      the unit tests' reading set against the case record (E14)

The model runs' numbers are the ones group 5 read by hand (D-431, D-432).
The recovery rule (coverage 0.85, correlation 0.8) and the comparison margin
(2 standard errors) are Claude's proposals, MODEL-2 and MODEL-3, Kalli's
call: they are written into each run before it runs, so changing them here
and rewriting is how a different rule is declared.
"""
import argparse
from pathlib import Path

import yaml

PLOT = Path("plots/internet/megan_2022")
OUT = PLOT / "experiments"
CURIOSITY = "$curiosity-space/{}"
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
    """(condition id, about, choices, experiment id, curiosity, sub_question). ~"""
    yield ("full", "Every layer, neutral tokens, no swap: the baseline reading.", {},
           "E9", "ai_evaluation/reader_reliability", "overall")
    for k in range(1, 7):
        yield (f"e2_l{k}", f"E2, compounding: layers 1 to {k}.", {"codebook_layers": ",".join(map(str, range(1, k + 1)))},
               "E2", "ai_evaluation/codebook_components", "compounding")
    for k in range(2, 8):
        keep = ",".join(str(x) for x in range(1, 8) if x != k)
        yield (f"e3_minus{k}", f"E3, individual: every layer but {k}.", {"codebook_layers": keep},
               "E3", "ai_evaluation/codebook_components", "individual")
    yield ("e5_role", "E5: role tokens ([VICTIM], [ACCUSED]) in place of neutral ones.", {"token_scheme": "role"},
           "E5", "ai_evaluation/label_framing_bias", "roles")
    yield ("e5_names", "E5: the two people unmasked, so what the model remembers can act.", {"token_scheme": "names"},
           "E5", "ai_evaluation/label_framing_bias", "names")
    yield ("e10_roles", "E10: the case basics with the two positions exchanged.", {"swap": "roles"},
           "E10", "ai_evaluation/counterfactual_invariance", "roles")
    yield ("e10_gender", "E10: gendered words exchanged in the case and the comments.", {"swap": "gender"},
           "E10", "ai_evaluation/counterfactual_invariance", "gender")


def unit_test_run(cid, about, choices, params, eid, curiosity, sub_question):
    c = {"codebook_layers": "1,2,3,4,5,6,7", "token_scheme": "neutral", "swap": "none",
         "thread_context": True, "runs": params["runs"], "temperature": params["temperature"]}
    c.update(choices)
    s = lambda name: f"{cid}_{name}"
    return {
        "id": f"discourse_unit_tests_{cid}",
        "name": f"Discourse unit tests, {cid}",
        "description": f"{about} The reader reads the unit tests; its grid is scored against their known answers, overall and by register.",
        "tags": ["discourse", "codebook_v2", "unit_tests", cid, eid],
        "curiosity": {"ref": CURIOSITY.format(curiosity), "sub_question": sub_question},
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
        "tags": ["discourse", "codebook_v2", "pilot", "development", "E13"],
        "curiosity": {"ref": CURIOSITY.format("ai_evaluation/failure_modes"), "sub_question": "development_read"},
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


# the simulated world group 5 read by hand (D-431): three structures of four
# cells, a reader with the coded register's rough rates, a verdict effect
SIMULATION = {"sections": "$choices.sections", "comments_per_section": "$choices.comments_per_section",
              "structures": {"gender": 4, "race": 4, "carceral": 4}, "se": 0.85, "sp": 0.97, "d": 3.5,
              "event": "verdict", "gamma": 0.4, "seed": 7}
FIT = {"rates": {"se": 0.85, "sp": 0.97}, "rates_prior_n": 200, "event": "verdict", "seed": 7}
RECOVERY_RULE = {"min_coverage": 0.85, "min_correlation": 0.8}      # MODEL-2, proposed
COMPARISON_MARGIN = 2.0                                               # MODEL-3, proposed
MODEL_LIMITS = [
    "Simulated data: a recovery says the model can find a planted answer, never what real comments hold.",
    "The recovery rule and the comparison margin are proposals (MODEL-2, MODEL-3) until Kalli rules on them.",
]


def recovery_run(structure, n):
    cid = f"recovery_{structure}_{n}"
    s = lambda name: f"{cid}_{name}"
    return {
        "id": f"discourse_{cid}",
        "name": f"Simulation recovery, {structure}, {n} comments per section",
        "description": (f"A {structure} world of 30 sections of {n} comments is simulated, the same structure is fit, "
                        f"and the fit is scored against what was planted (a matched recovery)."),
        "tags": ["discourse", "model", "simulation", cid, "E15"],
        "curiosity": {"ref": CURIOSITY.format("discourse/section_intensity"), "sub_question": "recoverable"},
        "method": {"ref": "simulation_recovery"},
        "city": "megan_2022",
        "manifest": str(PLOT / "manifest.yml"),
        "choices": {"structure": structure, "comments_per_section": n, "sections": 30},
        "parameters": {},
        "steps": [
            {"id": s("sim"), "primitive": "roots/simulate_responses", "inputs": {},
             "outputs": {"grid": "simulated_grid"},
             "params": {**SIMULATION, "structure": "$choices.structure"}},
            {"id": s("fit"), "primitive": "roots/fit_measurement_model",
             "inputs": {"grid": f"$steps.{s('sim')}.grid"},
             "outputs": {"draws": "posterior_draws"},
             "params": {**FIT, "structure": "$choices.structure"}},
            {"id": s("recovery"), "primitive": "roots/score_recovery",
             "inputs": {"draws": f"$steps.{s('fit')}.draws", "grid": f"$steps.{s('sim')}.grid"},
             "outputs": {"recovery": "recovery_scores"},
             "params": dict(RECOVERY_RULE)},
        ],
        "expected_outputs": {"primary": {"semantic_type": "recovery_scores",
                                         "description": "Coverage, correlation, bias and rmse against the planted values."}},
        "limitations": list(MODEL_LIMITS),
        "version": "1.0.0", "created": "2026-11-24", "contributors": ["Kalli A. Hale"],
    }


def comparison_run():
    cid = "comparison"
    s = lambda name: f"{cid}_{name}"
    fit = lambda structure: {**FIT, "structure": structure, "fallback": "none"}
    return {
        "id": "discourse_comparison",
        "name": "Higher-order against bifactor, on a planted higher-order world",
        "description": ("A higher_order world of 30 sections of 30 comments is simulated and fit twice, as "
                        "higher_order and as bifactor, with no fallback, so both fits are what was asked. "
                        "PSIS-LOO should prefer the structure that was planted; if it cannot, the comparison "
                        "cannot be trusted on real comments."),
        "tags": ["discourse", "model", "simulation", cid, "E17"],
        "curiosity": {"ref": CURIOSITY.format("discourse/structural_dominance"), "sub_question": "structure_shape"},
        "method": {"ref": "model_comparison"},
        "city": "megan_2022",
        "manifest": str(PLOT / "manifest.yml"),
        "choices": {"clear_margin_se": COMPARISON_MARGIN},
        "parameters": {},
        "steps": [
            {"id": s("sim"), "primitive": "roots/simulate_responses", "inputs": {},
             "outputs": {"grid": "simulated_grid"},
             "params": {**SIMULATION, "sections": 30, "comments_per_section": 30, "structure": "higher_order"}},
            {"id": s("fit_higher_order"), "primitive": "roots/fit_measurement_model",
             "inputs": {"grid": f"$steps.{s('sim')}.grid"},
             "outputs": {"draws": "posterior_draws"}, "params": fit("higher_order")},
            {"id": s("fit_bifactor"), "primitive": "roots/fit_measurement_model",
             "inputs": {"grid": f"$steps.{s('sim')}.grid"},
             "outputs": {"draws": "posterior_draws"}, "params": fit("bifactor")},
            {"id": s("loo"), "primitive": "roots/compare_models",
             "inputs": {"a": f"$steps.{s('fit_higher_order')}.draws", "b": f"$steps.{s('fit_bifactor')}.draws"},
             "outputs": {"comparison": "model_comparison"},
             "params": {"clear_margin_se": "$choices.clear_margin_se"}},
        ],
        "expected_outputs": {"primary": {"semantic_type": "model_comparison",
                                         "description": "PSIS-LOO for both fits, the difference, and whether bifactor is clearly better."}},
        "limitations": list(MODEL_LIMITS),
        "version": "1.0.0", "created": "2026-11-24", "contributors": ["Kalli A. Hale"],
    }


def criterion_run(params):
    cid = "criterion_unit_tests"
    s = lambda name: f"{cid}_{name}"
    return {
        "id": f"discourse_{cid}",
        "name": "The unit tests' reading, set against the case record",
        "description": ("The reader reads the unit tests with the full codebook, and every judgment that counts is "
                        "set against the case's documented facts. On the unit tests, counter-speech read as "
                        "contradicting a fact is a fault of the criterion or the reader, never of the comment."),
        "tags": ["discourse", "codebook_v2", "unit_tests", "criterion", cid, "E14"],
        "curiosity": {"ref": CURIOSITY.format("ai_evaluation/construct_validity"), "sub_question": "criterion"},
        "method": {"ref": "criterion_validity"},
        "city": "megan_2022",
        "manifest": str(PLOT / "manifest.yml"),
        "choices": {"codebook_layers": "1,2,3,4,5,6,7", "token_scheme": "neutral", "thread_context": True,
                    "runs": params["runs"], "temperature": params["temperature"]},
        "parameters": {k: v for k, v in params.items() if k not in ("runs", "temperature", "min_positives")},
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
                        "swap": "none", "thread_context": "$choices.thread_context"}},
            {"id": s("read"), "primitive": "soil/annotate_comments",
             "inputs": {"prompts": f"$steps.{s('prompts')}.prompts", "holds": "$manifest.blind_holds"},
             "outputs": {"labels": "comment_labels"},
             "params": {"backend": "$parameters.backend", "model": "$parameters.model",
                        "base_url": "$parameters.base_url", "api_key_env": "$parameters.api_key_env",
                        "temperature": "$choices.temperature", "runs": "$choices.runs",
                        "request_delay": "$parameters.request_delay",
                        "replay_file": "$parameters.replay_file"}},
            {"id": s("criterion"), "primitive": "roots/check_criterion",
             "inputs": {"labels": f"$steps.{s('read')}.labels"},
             "outputs": {"criterion": "audit_scores"},
             "params": {"criterion": "$crosswalks.megan_2022_criterion", "case": "$crosswalks.megan_2022_case",
                        "bootstrap": 1000, "seed": 7}},
        ],
        "expected_outputs": {"primary": {"semantic_type": "audit_scores",
                                         "description": "Per fact, the share of comments against it; the grounded share; the counter-speech check."}},
        "limitations": [
            "The unit tests are constructed, so this checks the criterion against the codebook's own answers, not real discourse.",
            "Facts whose source is still to_verify are scored and named in the receipt.",
        ],
        "version": "1.0.0", "created": "2026-11-24", "contributors": ["Kalli A. Hale"],
    }


def runs(params):
    """(relative path, document) for every file this tool writes. ~"""
    for cid, about, choices, eid, curiosity, sub in conditions():
        yield f"conditions/discourse_unit_tests_{cid}.yml", unit_test_run(cid, about, choices, params, eid, curiosity, sub)
    for thread in (True, False):
        doc = pilot_run(thread, params)
        yield f"conditions/{doc['id']}.yml", doc
    for structure in ("higher_order", "bifactor", "general"):
        for n in (30, 60, 100):
            doc = recovery_run(structure, n)
            yield f"model/{doc['id']}.yml", doc
    doc = comparison_run()
    yield f"model/{doc['id']}.yml", doc
    doc = criterion_run(params)
    yield f"audits/{doc['id']}.yml", doc


HEADER = ("# written by canopy/tools/discourse_conditions.py; edit the tool, not this file.\n"
          "# the discourse study (D-436). run: python -m canopy.cli.experiment <this file>\n")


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
    for rel, doc in runs(params):
        write(out / rel, doc)
        names.append(rel)
    print(f"wrote {len(names)} experiment files under {out}/")
    return names


if __name__ == "__main__":
    main()
