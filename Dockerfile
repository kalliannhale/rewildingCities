# rewildingCities Dockerfile
# Built from environment.yml, the project's one declared environment, so the
# image matches every laptop that runs `mamba env create -f environment.yml`.
# AMD64 because the AWS Batch and Fargate job definitions target it.
FROM --platform=linux/amd64 docker.io/condaforge/miniforge3:26.9.4-2

LABEL maintainer="rewildingCities"
LABEL description="Polyglot container for climate resilience research"

# ============================================
# Python + R environment (conda-forge, one GDAL/GEOS/PROJ for both)
# ============================================
COPY environment.yml /tmp/environment.yml
RUN mamba env create --yes --name rewilding --file /tmp/environment.yml \
    && mamba clean --all --yes \
    && rm /tmp/environment.yml

# Primitives call `Rscript` and `python` from PATH, so the env must come first.
# A container never runs `conda activate`, so the variables its scripts set are
# set here; without PROJ_DATA, R's sf cannot read or transform any CRS.
ENV CONDA_PREFIX=/opt/conda/envs/rewilding
ENV PATH=$CONDA_PREFIX/bin:$PATH \
    GDAL_DATA=$CONDA_PREFIX/share/gdal \
    GDAL_DRIVER_PATH=$CONDA_PREFIX/lib/gdalplugins \
    CPL_ZIP_ENCODING=UTF-8 \
    PROJ_DATA=$CONDA_PREFIX/share/proj \
    PROJ_NETWORK=OFF \
    UDUNITS2_XML_PATH=$CONDA_PREFIX/share/udunits/udunits2.xml \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    REWILDING_ROOT=/app

# ============================================
# Install {rewildr} R package from local source
# ============================================
COPY seeds/packages/rewildr /tmp/rewildr
RUN R CMD INSTALL /tmp/rewildr && rm -rf /tmp/rewildr

# ============================================
# Copy the codebase (.dockerignore keeps data, state and secrets out)
# ============================================
# The Ubuntu base already holds UID 1000 (user ubuntu), so the next free UID is taken.
RUN useradd --create-home rewilding
WORKDIR /app
COPY --chown=rewilding:rewilding . /app
USER rewilding

# ============================================
# Default: drop into bash (override with command)
# ============================================
CMD ["/bin/bash"]
