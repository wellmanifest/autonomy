"""Optional protected-boundary shapes for dual-source wakeup and registry refresh."""

from __future__ import annotations

from typing import Any


def validate_optional_boundaries(validator: Any, boundaries: dict[str, Any], path: str) -> None:
    """Validate the optional section 10.5 boundary objects and value sets."""
    if "dualSourceWakeup" in boundaries:
        validator.string_set(
            boundaries["dualSourceWakeup"],
            f"{path}.dualSourceWakeup",
            minimum=2,
            allowed={"github-actions", "onedev-local-verify"},
        )
    retry = boundaries.get("publicationBusyRetry")
    if retry is not None:
        fields = ("errorCode", "preserveExactHead", "bypassLockForbidden")
        retry_path = f"{path}.publicationBusyRetry"
        if validator.closed(retry, retry_path, fields, fields):
            validator.enum(
                retry["errorCode"], f"{retry_path}.errorCode", {"PUBLICATION_REPOSITORY_BUSY"}
            )
            validator.boolean(retry["preserveExactHead"], f"{retry_path}.preserveExactHead", True)
            validator.boolean(retry["bypassLockForbidden"], f"{retry_path}.bypassLockForbidden", True)
    refresh = boundaries.get("registryDslRefresh")
    if refresh is not None:
        fields = ("enabled", "command")
        refresh_path = f"{path}.registryDslRefresh"
        if validator.closed(refresh, refresh_path, fields, fields):
            validator.boolean(refresh["enabled"], f"{refresh_path}.enabled", True)
            validator.string(refresh["command"], f"{refresh_path}.command")
