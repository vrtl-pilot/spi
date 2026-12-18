"""Git repository management using sparse checkout."""

from __future__ import annotations

import logging
import subprocess
from pathlib import Path

from config import GitConfig

logger = logging.getLogger(__name__)


class GitError(RuntimeError):
    """Raised when a Git operation fails."""


class RepositoryManager:
    """Handles clone, sparse checkout, branching, commit and push."""

    def __init__(self, config: GitConfig) -> None:
        self.config = config
        # Isolated temporary working folder where the repo is cloned.
        # The target folder (e.g. spi_poc2/) lives inside this folder.
        self.repo_root = config.work_dir.resolve()
        self.target_dir = self.repo_root / config.target_folder
        self._env = self._build_env()

    def _build_env(self) -> dict[str, str]:
        env = dict(__import__("os").environ)
        if self.config.ssh_key_path:
            env["GIT_SSH_COMMAND"] = (
                f'ssh -i {self.config.ssh_key_path} -o StrictHostKeyChecking=no'
            )
        return env

    def _run(self, args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
        cwd = cwd or self.repo_root
        logger.debug("Running git: %s", " ".join(args))
        result = subprocess.run(
            ["git", *args],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            env=self._env,
        )
        if result.returncode != 0:
            logger.error("Git command failed: %s", result.stderr.strip())
            raise GitError(result.stderr.strip() or f"git {' '.join(args)} failed")
        return result

    def clone_sparse(self) -> None:
        """Configure sparse checkout limited to target_folder.

        If the workspace root is already a cloned repository, reuse it
        (checkout the branch and pull). Otherwise perform a fresh sparse clone.
        """
        git_dir = self.repo_root / ".git"
        if git_dir.exists():
            logger.info("Using existing repository at %s", self.repo_root)
            self._run(["checkout", self.config.branch], cwd=self.repo_root)
            self._run(["pull", "origin", self.config.branch], cwd=self.repo_root)
            return

        self.repo_root.mkdir(parents=True, exist_ok=True)
        self._run(
            [
                "clone",
                "--filter=blob:none",
                "--no-checkout",
                self.config.repository_url,
                str(self.repo_root),
            ]
        )
        self._run(["sparse-checkout", "init", "--cone"], cwd=self.repo_root)
        self._run(
            ["sparse-checkout", "set", self.config.target_folder],
            cwd=self.repo_root,
        )
        self._run(["checkout", self.config.branch], cwd=self.repo_root)

    def create_feature_branch(self, branch_name: str) -> None:
        """Create and checkout a new feature branch.

        If the branch already exists (e.g. from a previous run), checkout
        that branch instead of failing.
        """
        try:
            self._run(["checkout", "-b", branch_name], cwd=self.repo_root)
        except GitError:
            logger.info("Branch %s already exists, checking it out", branch_name)
            self._run(["checkout", branch_name], cwd=self.repo_root)

    def status(self) -> str:
        """Return git status output."""
        return self._run(["status", "--porcelain"], cwd=self.repo_root).stdout

    def diff(self) -> str:
        """Return staged, unstaged, and untracked changes against HEAD."""
        tracked_diff = self._run(["diff", "HEAD"], cwd=self.repo_root).stdout
        untracked = self._run(
            ["ls-files", "--others", "--exclude-standard", "-z"],
            cwd=self.repo_root,
        ).stdout

        untracked_diffs: list[str] = []
        for rel_path in untracked.split("\0"):
            if not rel_path:
                continue
            # Git's no-index diff uses exit code 1 to indicate differences.
            result = subprocess.run(
                ["git", "diff", "--no-index", "--", "NUL", f"./{rel_path}"],
                cwd=str(self.repo_root),
                capture_output=True,
                text=True,
                env=self._env,
            )
            if result.returncode not in (0, 1):
                raise GitError(result.stderr.strip() or f"git diff failed for {rel_path}")
            if result.stdout:
                untracked_diffs.append(result.stdout)

        return tracked_diff + "".join(untracked_diffs)

    def stage(self, file_path: str) -> None:
        """Stage a single file (never git add .)."""
        self._run(["add", file_path], cwd=self.repo_root)

    def commit(self, message: str) -> str:
        """Commit staged changes and return the commit hash."""
        self._run(["commit", "-m", message], cwd=self.repo_root)
        return self._run(["rev-parse", "HEAD"], cwd=self.repo_root).stdout.strip()

    def push(self, branch_name: str) -> None:
        """Push the feature branch to origin."""
        self._run(["push", "origin", branch_name], cwd=self.repo_root)

    def list_changed_files(self) -> list[str]:
        """List changed file paths from porcelain status."""
        output = self.status()
        files: list[str] = []
        for line in output.splitlines():
            if not line.strip():
                continue
            # Porcelain format: XY path or XY -> path (renames)
            parts = line.strip().split(" ")
            path = parts[-1]
            if path.startswith('"'):
                path = path.strip('"')
            files.append(path)
        return files
