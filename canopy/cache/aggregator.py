"""Interface for a future organization-readable snapshot aggregator.

This module does not build, publish, or grant access to snapshots. The
destination, included datasets, schema, and target name remain to be defined.
"""

from typing import Protocol


class SnapshotAggregator(Protocol):
    def refresh(self, updated_plot: str) -> None:
        """Refresh the shared snapshot after a plot update.

        An implementation must use an organization-level exposure decision for
        the actual target and retain the required provenance and refusals. Shared
        data must come from canonical objects or recorded derivatives.

        It must coordinate all source plots, validate a complete new version
        before making it available, and preserve the previous version on
        failure. Access to the destination must be restricted independently;
        this interface does not enforce filesystem permissions.

        Errors must propagate so callers can report a failed refresh.
        """
        ...
