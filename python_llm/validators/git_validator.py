"""Validates that Git changes stay within the target folder."""

from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class ValidationError(RuntimeError):
    """Raised when Git validation fails."""


class GitValidator:
    """Ensures all changed files belong to the configured target folder."""

    def __init__(self, target_folder: str | Path) -> None:
        self.target_folder = Path(target_folder).resolve()

    def validate_changed_files(self, changed_files: list[str]) -> None:
        """Reject the operation if any changed file is outside target_folder."""
        for rel_path in changed_files:
            candidate = (self.target_folder / rel_path).resolve()
            try:
                candidate.relative_to(self.target_folder)
            except ValueError as exc:
                raise ValidationError(
                    f"Unexpected file outside target folder: {rel_path}"
                ) from exc

    def require_only_target_folder(self, changed_files: list[str]) -> None:
        """Alias for validate_changed_files for clarity."""
        self.validate_changed_files(changed_files)
