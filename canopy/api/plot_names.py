from fastapi import HTTPException

from ..indicators.preview import PLOT_NAME


def validate_plot_name(plot: str) -> None:
    if not PLOT_NAME.fullmatch(plot):
        raise HTTPException(
            status_code=422,
            detail=(
                f"'{plot}' is not a plot name. plot names are lowercase letters, "
                "digits, hyphens and underscores, and never a path."
            ),
        )
