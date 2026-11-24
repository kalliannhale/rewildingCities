"""
tests/discourse_runner.py

A small stand-in for the orchestrator, for tests only: it resolves the
references a discourse experiment uses ($manifest, $steps, $choices,
$parameters, $crosswalks) and runs each step's primitive through the
canopy/pr_io.py contract, in order. It exists so the whole chain can be
tested offline with the replay backend; real runs go through
python -m canopy.cli.experiment.

It names each output as the orchestrator does (D-437): <step>_<output>.<format>,
the format from the vocabulary in seeds/schemas, never from a list kept here,
so a new type (posterior_draws as .npz, a sheet as .xlsx) needs no edit, and
a step with more than one output is refused, as the orchestrator refuses it. ~
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from canopy.orchestrator.references import load_crosswalk          # noqa: E402
from canopy.orchestrator.registry import load_registry             # noqa: E402
from canopy.vocabulary import Vocabulary                           # noqa: E402


def run(experiment_path, out_dir, param_overrides=None):
    exp = yaml.safe_load(Path(experiment_path).read_text())
    manifest = yaml.safe_load((ROOT / exp["manifest"]).read_text())
    plot_dir = (ROOT / exp["manifest"]).parent
    params = {**exp.get("parameters", {}), **(param_overrides or {})}
    regs = {"soil": load_registry("soil", ROOT), "roots": load_registry("roots", ROOT)}
    vocab = Vocabulary.load(ROOT / "seeds" / "schemas")
    outputs = {}

    def resolve(v):
        if isinstance(v, dict):
            return {k: resolve(x) for k, x in v.items()}
        if isinstance(v, list):
            return [resolve(x) for x in v]
        if not isinstance(v, str) or not v.startswith("$"):
            return v
        if v.startswith("$choices."):
            return exp["choices"][v[9:]]
        if v.startswith("$parameters."):
            return params[v[12:]]
        if v.startswith("$crosswalks."):
            return load_crosswalk(v[12:], ROOT / "seeds" / "crosswalks")
        if v.startswith("$manifest."):
            return str(plot_dir / manifest["datasets"][v[10:]]["cache"]["path"])
        if v.startswith("$steps."):
            _, step, name = v.split(".")
            return outputs[(step, name)]
        raise ValueError(f"unknown reference {v}")

    results = {}
    for step in exp["steps"]:
        layer, name = step["primitive"].split("/")
        spec = regs[layer][name]
        path = ROOT / layer / spec.path
        if len(step["outputs"]) != 1:
            raise ValueError(f"step {step['id']} has {len(step['outputs'])} outputs; the orchestrator runs one")
        (out_name, stype), = step["outputs"].items()
        out = Path(out_dir) / f"{step['id']}_{out_name}.{vocab.get_format(stype)}"
        inputs = {k: resolve(v) for k, v in step.get("inputs", {}).items()}
        res = subprocess.run([sys.executable, str(path), json.dumps(inputs), str(out),
                              json.dumps(resolve(step.get("params", {})))],
                             cwd=ROOT, capture_output=True, text=True,
                             env={**os.environ, "PYTHONPATH": str(ROOT)})
        meta = json.loads(res.stdout or "{}") if res.stdout.strip().startswith("{") else {"status": "crashed", "stderr": res.stderr}
        if meta.get("status") != "success":
            raise RuntimeError(f"step {step['id']} failed: {meta} {res.stderr[-800:]}")
        outputs[(step["id"], out_name)] = str(out)
        results[step["id"]] = meta
    return results, outputs
