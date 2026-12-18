"""Main coding agent orchestrating the end-to-end flow."""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path

from code_manager.code_reader import CodeReader
from code_manager.code_writer import CodeWriter, PathTraversalError
from config import AgentConfig
from git_manager.repository_manager import GitError, RepositoryManager
from llm.llm_client import LLMClient
from validators.git_validator import GitValidator, ValidationError

logger = logging.getLogger(__name__)


class CodingAgent:
    """Orchestrates read -> LLM -> write -> validate -> commit -> push."""

    def __init__(self, config: AgentConfig) -> None:
        self.config = config
        target_dir = config.git.work_dir / config.git.target_folder
        self.reader = CodeReader(target_dir)
        self.writer = CodeWriter(target_dir)
        self.llm = LLMClient(config.llm)
        self.git = RepositoryManager(config.git)
        self.validator = GitValidator(target_dir)

    def _unique_branch(self) -> str:
        """Generate a unique feature-branch name to avoid remote conflicts."""
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        base = self.config.feature_branch.rstrip("/")
        return f"{base}-{stamp}"

    def run(self, requirement: str, auto_approve: bool = False) -> dict[str, object]:
        """Execute the full agent flow.

        Args:
            requirement: User-provided requirement text.
            auto_approve: Skip interactive approval (for tests/CLI flag).

        Returns:
            Summary dict with branch, commit, modified and created files.
        """
        target_folder = self.config.git.target_folder
        feature_branch = self._unique_branch()

        logger.info("Step 1: Connecting to repository (sparse checkout)")
        self.git.clone_sparse()

        logger.info("Step 2: Creating feature branch %s", feature_branch)
        self.git.create_feature_branch(feature_branch)

        logger.info("Step 3: Reading source files")
        files_context = self.reader.read_all()

        logger.info("Step 4: Sending context to LLM")
        print(
            "\nThe LLM returns proposed file contents; it does not edit files directly. "
            "The agent will apply its response to the temporary clone.\n"
        )
        llm_response = self.llm.generate_modifications(requirement, files_context)
        print("\n--- Raw LLM response ---")
        print(llm_response.raw_response or "(empty response)")
        print("-----------------------\n")

        logger.info("Step 5: Generating modifications")
        modified, created = self.writer.apply_modifications(
            llm_response.files_to_modify,
            llm_response.new_files,
        )

        logger.info("Step 6: Validating changes stay inside %s", target_folder)
        changed = self.git.list_changed_files()
        self.validator.require_only_target_folder(changed)

        logger.info("Step 7: Git diff for review")
        diff_output = self.git.diff()
        print("\n--- Git diff (tracked and untracked changes vs HEAD) ---")
        print(diff_output or "(no changes to review)")
        print("--------------------------\n")

        if not diff_output:
            raise RuntimeError(
                "The LLM produced no effective file changes, so there is nothing "
                "to approve, commit, or push. Try a more specific requirement."
            )

        if not auto_approve:
            approval = input("Review the changes above. Commit and push? [y/N]: ").strip().lower()
            if approval != "y":
                raise RuntimeError("User declined to commit and push.")

        logger.info("Step 8: Staging approved files")
        repo_dir = self.git.repo_root
        all_paths = [str(p.relative_to(repo_dir)) for p in modified + created]
        for file_path in all_paths:
            self.git.stage(file_path)

        logger.info("Step 9: Committing changes")
        commit_hash = self.git.commit(f"feat(ai-agent): {requirement[:80]}")

        logger.info("Step 10: Pushing feature branch %s", feature_branch)
        self.git.push(feature_branch)

        return {
            "branch": feature_branch,
            "commit": commit_hash,
            "modified": [str(p) for p in modified],
            "created": [str(p) for p in created],
        }
