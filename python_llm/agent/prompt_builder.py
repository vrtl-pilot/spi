"""Builds prompts sent to the LLM."""

from __future__ import annotations


class PromptBuilder:
    """Constructs the user prompt for the coding agent."""

    def build_user_prompt(
        self,
        requirement: str,
        files_context: dict[str, str],
        target_folder: str,
    ) -> str:
        files_section = "\n\n".join(
            f"### {path}\n```\n{content}\n```"
            for path, content in files_context.items()
        )
        return (
            f"Target folder: {target_folder}\n\n"
            f"Requirement:\n{requirement}\n\n"
            f"Existing source files:\n{files_section}\n\n"
            "Propose modifications as JSON. Include complete file contents. "
            "Only include files inside the target folder."
        )
