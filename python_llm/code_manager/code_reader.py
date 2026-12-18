"""Reads source-code files from the target folder."""

from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# Extensions treated as source-code files.
SOURCE_EXTENSIONS = {
    ".py",
    ".cpp",
    ".h",
    ".hpp",
    ".c",
    ".cc",
    ".cs",
    ".js",
    ".ts",
    ".java",
    ".go",
    ".rs",
    ".txt",
    ".md",
    ".cmake",
    ".bazel",
}

# Directory names to skip entirely.
SKIP_DIRS = {
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "build",
    "out",
    "dist",
    ".idea",
    ".vscode",
}

# File-name patterns to skip.
SKIP_FILES = {".gitignore", ".env", ".env.example"}


class CodeReader:
    """Scans a target folder and reads relevant source files."""

    def __init__(self, target_folder: Path) -> None:
        self.target_folder = target_folder.resolve()

    def list_source_files(self) -> list[Path]:
        """Return sorted list of source files inside target_folder."""
        if not self.target_folder.exists():
            logger.warning("Target folder does not exist: %s", self.target_folder)
            return []

        files: list[Path] = []
        for path in self.target_folder.rglob("*"):
            if not path.is_file():
                continue
            if self._should_skip(path):
                continue
            if path.suffix.lower() not in SOURCE_EXTENSIONS and path.name not in SOURCE_EXTENSIONS:
                # Treat extensionless build files like CMakeLists.txt / Build.bazel as source too.
                if path.name not in {"CMakeLists.txt", "Build.bazel", "Makefile"}:
                    continue
            files.append(path)

        return sorted(files)

    def read_file(self, path: Path) -> str:
        """Read a single file as text."""
        try:
            return path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            logger.warning("Skipping binary file: %s", path)
            return ""

    def read_all(self) -> dict[str, str]:
        """Read all source files, keyed by path relative to target_folder."""
        context: dict[str, str] = {}
        for path in self.list_source_files():
            rel = path.relative_to(self.target_folder).as_posix()
            content = self.read_file(path)
            if content:
                context[rel] = content
        return context

    def _should_skip(self, path: Path) -> bool:
        parts = set(path.parts)
        if parts & SKIP_DIRS:
            return True
        if path.name in SKIP_FILES:
            return True
        return False
