"""
tests/test_discourse_vocabulary.py

Discourse Sprint 01. The comment chain's types are declared, and their tiers
hold Report 1's commitments where the gate can enforce them: anything
carrying an author or linking a row back to a comment is excluded, masked
text and labels leave only as counts, and a section profile is public and
aggregates (Contract 1, rule 5). The four comment primitives are registered,
and every type they read or write is declared.

Group 4 (D-424) adds the audits' types: their scores are public and
aggregate; the disagreement list, the two audit sheets and the toxicity
scores hold masked text, a model's claims, or a masked row's key, so they
leave only as counts.

Group 5 (D-431) adds the model's types: a fit's draws are comment-level,
so they leave only as counts; the comparison, the recovery scores and the
temporal profile are public and aggregate; a simulated grid and its truth
hold no real comment.
"""

from pathlib import Path

import pytest
import yaml

from canopy.orchestrator.registry import load_registry
from canopy.vocabulary import Vocabulary

ROOT = Path(__file__).resolve().parents[1]
COMMENT_STEPS = ["normalize_yt_comments", "window_comments", "mark_events", "stratify_comments", "mask_comments",
                 "write_coding_sheet", "read_coding_sheet_comments", "read_coding_sheet_labels", "build_prompts",
                 "annotate_comments", "derive_judgments", "parse_audit", "knowledge_read", "score_toxicity"]
TIERS = {
    "youtube_comment_threads": "excluded",
    "video_frame": "public",
    "youtube_video_facts": "public",
    "youtube_search_results": "public",
    "comment_corpus": "excluded",
    "comment_sample": "excluded",
    "comment_keymap": "excluded",
    "masked_comments": "aggregate-only",
    "comment_labels": "aggregate-only",
    "annotation_prompts": "aggregate-only",
    "judgment_grid": "aggregate-only",
    "agreement_scores": "public",
    "discourse_unit_tests": "public",
    "power_table": "public",
    "blind_holds": "public",
    "coding_sheet": "aggregate-only",
    "section_profile": "public",
    "audit_scores": "public",
    "disagreement_list": "aggregate-only",
    "parse_audit_sheet": "aggregate-only",
    "knowledge_sheet": "aggregate-only",
    "toxicity_scores": "aggregate-only",
    "simulated_grid": "public",
    "simulation_truth": "public",
    "posterior_draws": "aggregate-only",
    "model_comparison": "public",
    "recovery_scores": "public",
    "temporal_profile": "public",
}


@pytest.fixture(scope="module")
def domain():
    doc = yaml.safe_load((ROOT / "seeds/schemas/domains/discourse.yml").read_text())
    return doc["types"]


def test_the_vocabulary_loads_with_the_discourse_domain():
    vocab = Vocabulary.load(ROOT / "seeds" / "schemas")
    assert "discourse" in vocab.domains()


@pytest.mark.parametrize("name, tier", sorted(TIERS.items()))
def test_each_comment_type_holds_its_tier(domain, name, tier):
    assert domain[name]["resolution_tier"] == tier


def test_only_counts_aggregate(domain):
    aggregating = sorted(n for n, s in domain.items() if s.get("aggregates"))
    assert aggregating == ["agreement_scores", "audit_scores", "model_comparison", "recovery_scores",
                           "section_profile", "temporal_profile"]


@pytest.mark.parametrize("step", COMMENT_STEPS)
def test_each_comment_step_is_registered_over_declared_types(domain, step):
    spec = load_registry("soil", ROOT)[step]
    used = {t for i in spec.inputs for t in i["semantic_types"]} | {spec.outputs["semantic_type"]}
    assert used <= set(domain), f"{step} uses undeclared types {sorted(used - set(domain))}"


STATISTICS = ["cohen_kappa", "brennan_prediger_kappa", "classification_metrics", "count_agreement",
              "bootstrap_interval", "soft_label_agreement", "kappa_power", "evaluate_llm_reader",
              "compare_readings", "list_disagreements", "error_correlates", "score_parse_audit",
              "score_knowledge_read", "compare_toxicity", "check_criterion", "simulate_responses",
              "fit_measurement_model", "compare_models", "score_recovery", "profile_sections", "profile_time"]


@pytest.mark.parametrize("step", STATISTICS)
def test_each_statistic_is_registered_over_declared_types(domain, step):
    spec = load_registry("roots", ROOT)[step]
    used = {t for i in spec.inputs for t in i["semantic_types"]} | {spec.outputs["semantic_type"]}
    assert used <= set(domain), f"{step} uses undeclared types {sorted(used - set(domain))}"


def test_the_codebook_points_to_the_crosswalk_and_holds_no_name_list():
    cb = yaml.safe_load((ROOT / "seeds/codebooks/power_inversion_v1_1.yml").read_text())
    masking = cb["case_module"]["masking"]
    assert masking["reference"] == "$crosswalks.megan_2022_masking"
    assert "tokens" not in masking
