"""
tests/test_container_image.py ~ the image runs the code as it runs on a laptop

read as text, with no podman, network or data:

  ~ the variables `conda activate` sets are set in the image, or R's sf
    cannot read a CRS and every reprojecting primitive fails
  ~ canopy imports from any folder, as `pip install -e .` makes it on a
    laptop, or a primitive run by the orchestrator cannot find pr_io
  ~ the image runs as its own user, never root, and never pins a UID the
    base image already holds
  ~ the build context leaves out data, beds, state and secrets ~
"""

from __future__ import annotations

from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
DOCKERFILE_TEXT = (REPOSITORY_ROOT / "Dockerfile").read_text()
DOCKERIGNORE_PATTERNS = [
    line.strip()
    for line in (REPOSITORY_ROOT / ".dockerignore").read_text().splitlines()
    if line.strip() and not line.strip().startswith("#")
]

# conda-forge's activation scripts for gdal, proj and udunits2 set these.
ACTIVATION_VARIABLES = (
    "GDAL_DATA=$CONDA_PREFIX/share/gdal",
    "GDAL_DRIVER_PATH=$CONDA_PREFIX/lib/gdalplugins",
    "PROJ_DATA=$CONDA_PREFIX/share/proj",
    "PROJ_NETWORK=OFF",
    "UDUNITS2_XML_PATH=$CONDA_PREFIX/share/udunits/udunits2.xml",
)

EXCLUDED_FROM_BUILD_CONTEXT = (
    ".git",
    "CLAUDE.md",
    "**/.data",
    "**/.envelopes",
    "**/.loam",
    "plots/*/harvest",
    "**/.terraform",
    "**/*.tfstate",
    "**/*.tfvars",
    "**/.env",
    "**/.aws",
    "**/credentials",
)


def test_conda_prefix_is_the_environment_the_image_creates():
    assert "ENV CONDA_PREFIX=/opt/conda/envs/rewilding" in DOCKERFILE_TEXT
    assert "--name rewilding " in DOCKERFILE_TEXT


@pytest.mark.parametrize("assignment", ACTIVATION_VARIABLES)
def test_each_activation_variable_is_set(assignment):
    assert assignment in DOCKERFILE_TEXT


def test_canopy_imports_from_any_folder():
    assert "PYTHONPATH=/app" in DOCKERFILE_TEXT
    assert "WORKDIR /app" in DOCKERFILE_TEXT


def test_the_image_runs_as_its_own_user_with_a_free_uid():
    assert "RUN useradd --create-home rewilding" in DOCKERFILE_TEXT
    assert "--uid" not in DOCKERFILE_TEXT
    user_lines = [line for line in DOCKERFILE_TEXT.splitlines() if line.startswith("USER ")]
    assert user_lines == ["USER rewilding"]


@pytest.mark.parametrize("pattern", EXCLUDED_FROM_BUILD_CONTEXT)
def test_the_build_context_leaves_out(pattern):
    assert pattern in DOCKERIGNORE_PATTERNS


def test_no_exception_lets_a_secret_or_bed_back_in():
    reincluded_patterns = [pattern for pattern in DOCKERIGNORE_PATTERNS if pattern.startswith("!")]
    assert reincluded_patterns == ["!**/*.example.tfvars", "!**/.env.example"]
