"""LLM client using an OpenAI-compatible API (OpenRouter / Ollama)."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any

from openai import OpenAI

from config import LLMConfig

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LLMResponse:
    """Structured response from the LLM."""

    files_to_modify: list[dict[str, Any]]
    new_files: list[dict[str, Any]]
    raw_response: str


class LLMClient:
    """Wraps an OpenAI-compatible chat completion client."""

    def __init__(self, config: LLMConfig) -> None:
        self.config = config
        self.client = OpenAI(
            base_url=config.base_url,
            api_key=config.api_key or "",
        )

    def generate_modifications(
        self,
        requirement: str,
        files_context: dict[str, str],
    ) -> LLMResponse:
        """Ask the LLM to propose code modifications.

        Args:
            requirement: User-provided requirement text.
            files_context: Mapping of file path -> file content.

        Returns:
            Parsed LLMResponse describing modifications and new files.
        """
        system_prompt = (
            "You are an AI coding assistant. Analyze the existing code and "
            "propose modifications strictly inside the target folder. "
            "Return ONLY valid JSON with this schema: "
            "{"
            "\"files_to_modify\": [{\"path\": \"relative/path.py\", "
            "\"reason\": \"...\", \"content\": \"full new file content\"}], "
            "\"new_files\": [{\"path\": \"relative/new.py\", \"reason\": \"...\", "
            "\"content\": \"full new file content\"}]"
            "}. "
            "Do not include markdown code fences. Do not modify files outside "
            "the target folder. Include complete file contents. If the requirement "
            "asks to add or change code or tests, return at least one changed or "
            "new file unless the requested behavior is already present. For a "
            "test request, update the relevant existing test file or add a test "
            "file that follows the project's existing test framework."
        )

        files_section = "\n\n".join(
            f"### {path}\n```\n{content}\n```" for path, content in files_context.items()
        )

        user_prompt = (
            f"Requirement:\n{requirement}\n\n"
            f"Existing source files:\n{files_section}\n\n"
            "Propose modifications as JSON."
        )

        response = self.client.chat.completions.create(
            model=self.config.model,
            temperature=self.config.temperature,
            max_tokens=self.config.max_context_length,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )

        if not response.choices or response.choices[0].message is None:
            raise RuntimeError("LLM returned an empty response (no choices).")

        raw = response.choices[0].message.content or ""
        parsed = self._parse_response(raw)
        return LLMResponse(
            files_to_modify=parsed.files_to_modify,
            new_files=parsed.new_files,
            raw_response=raw,
        )

    def _parse_response(self, raw: str) -> LLMResponse:
        """Parse the LLM's JSON response into a structured LLMResponse."""
        cleaned = raw.strip()
        # Strip accidental markdown fences if present.
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned
            if cleaned.endswith("```"):
                cleaned = cleaned.rsplit("```", 1)[0]
            cleaned = cleaned.strip()

        # Extract the first valid JSON object (LLM may append extra text).
        decoder = json.JSONDecoder()
        data: dict[str, Any] = {}
        idx = cleaned.find("{")
        if idx != -1:
            try:
                data, _ = decoder.raw_decode(cleaned[idx:])
            except json.JSONDecodeError:
                data = json.loads(cleaned)

        files_to_modify = data.get("files_to_modify", []) or []
        new_files = data.get("new_files", []) or []

        return LLMResponse(
            files_to_modify=list(files_to_modify),
            new_files=list(new_files),
            raw_response=raw,
        )
