"""Command-line interface for the AI coding agent POC."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from agent.coding_agent import CodingAgent
from code_manager.code_writer import PathTraversalError
from config import load_config, load_env
from git_manager.repository_manager import GitError
from validators.git_validator import ValidationError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AI Coding Agent POC")
    parser.add_argument("--requirement", "-r", help="Requirement text (or use interactive prompt)")
    parser.add_argument("--yes", "-y", action="store_true", help="Auto-approve commit and push")
    parser.add_argument("--env", default=".env", help="Path to .env file")
    args = parser.parse_args(argv)

    script_dir = Path(__file__).resolve().parent
    workspace_root = script_dir.parent
    load_env(script_dir / args.env)

    try:
        config = load_config(workspace_root)
    except Exception as exc:  # noqa: BLE001
        logging.error("Failed to load config: %s", exc)
        return 1

    requirement = args.requirement
    if not requirement:
        print("AI Coding Agent")
        print(f"Repository: {config.git.repository_url}")
        print(f"Branch: {config.git.branch}")
        print(f"Target Folder: {config.git.target_folder}")
        print()
        requirement = input("Enter your requirement:\n> ").strip()

    if not requirement:
        logging.error("No requirement provided.")
        return 1

    agent = CodingAgent(config)
    try:
        result = agent.run(requirement, auto_approve=args.yes)
    except (GitError, ValidationError, PathTraversalError, RuntimeError) as exc:
        logging.error("Agent failed: %s", exc)
        return 1

    print("\nCompleted successfully.")
    print(f"Branch: {result['branch']}")
    print(f"Commit: {result['commit']}")
    print("Modified files:")
    for path in result["modified"]:
        print(f"  - {path}")
    print("Created files:")
    for path in result["created"]:
        print(f"  - {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
