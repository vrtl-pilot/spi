"""Writes validated code modifications to disk."""

from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class PathTraversalError(ValueError):
    """Raised when a path escapes the allowed target folder."""


class CodeWriter:
    """Applies file modifications strictly within the target folder."""

    def __init__(self, target_folder: Path) -> None:
        self.target_folder = target_folder.resolve()

    def _resolve_safe(self, rel_path: str) -> Path:
        """Resolve a relative path and ensure it stays inside target_folder."""
        if not rel_path or rel_path.startswith("/") or ".." in Path(rel_path).parts:
            raise PathTraversalError(f"Unsafe path rejected: {rel_path}")

        target = (self.target_folder / rel_path).resolve()
        try:
            target.relative_to(self.target_folder)
        except ValueError as exc:
            raise PathTraversalError(f"Path escapes target folder: {rel_path}") from exc
        return target

    def write_file(self, rel_path: str, content: str) -> Path:
        """Create or overwrite a file inside target_folder."""
        target = self._resolve_safe(rel_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        logger.info("Wrote file: %s", target)
        return target

    def apply_modifications(
        self,
        modifications: list[dict[str, str]],
        new_files: list[dict[str, str]],
    ) -> tuple[list[Path], list[Path]]:
        """Apply modifications and new files. Returns (modified, created)."""
        modified: list[Path] = []
        created: list[Path] = []

        for item in modifications:
            path = item.get("path", "")
            content = item.get("content", "")
            target = self._resolve_safe(path)
            if target.exists():
                if target.read_text(encoding="utf-8") == content:
                    logger.info("No content change for file: %s", target)
                    continue
                self.write_file(path, content)
                modified.append(target)
            else:
                self.write_file(path, content)
                created.append(target)

        for item in new_files:
            path = item.get("path", "")
            content = item.get("content", "")
            target = self._resolve_safe(path)
            if target.exists():
                logger.warning("New file already exists, skipping: %s", path)
                continue
            self.write_file(path, content)
            created.append(target)

        return modified, created
