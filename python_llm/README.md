# AI Coding Agent POC

A simple Python proof-of-concept that acts as an AI-powered coding agent. It
connects to a remote Git repository, fetches only a target folder using Git
Sparse Checkout, asks an LLM (OpenAI-compatible: OpenRouter / Ollama) to propose
code modifications, validates that changes stay inside the target folder, then
commits and pushes them to a feature branch.

## Project structure (all inside `python_llm/`)

```text
python_llm/
├── main.py                # CLI entry point
├── config.py              # Configuration loading (.env)
├── requirements.txt       # Python dependencies
├── .env.example           # Configuration template (copy to .env)
├── README.md              # This file
│
├── agent/
│   ├── __init__.py
│   ├── coding_agent.py    # End-to-end orchestration
│   └── prompt_builder.py  # LLM prompt construction
│
├── git_manager/
│   ├── __init__.py
│   └── repository_manager.py  # Git operations (sparse checkout, commit, push)
│
├── llm/
│   ├── __init__.py
│   └── llm_client.py      # OpenAI-compatible LLM client
│
├── code_manager/
│   ├── __init__.py
│   ├── code_reader.py     # Reads source files from target folder
│   └── code_writer.py     # Applies validated modifications
│
└── validators/
    ├── __init__.py
    └── git_validator.py   # Ensures changes stay inside target folder
```

## Installation

```bash
# From the SPI repository root
cd python_llm

# Create a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy the env template and fill in values
cp .env.example .env
# Edit .env with your LLM base URL, API key and model
```

## Configuration

Copy `.env.example` to `.env` and set:

| Variable | Description | Example |
|---|---|---|
| `GIT_REPOSITORY_URL` | Remote Git repository URL | `https://github.com/vrtl-pilot/spi.git` |
| `GIT_BRANCH` | Base branch | `main` |
| `GIT_TARGET_FOLDER` | Folder to operate on | `spi_poc2` |
| `GIT_AUTH_METHOD` | `ssh` or `https` | `ssh` |
| `GIT_USERNAME` | HTTPS username (optional) | |
| `GIT_PASSWORD` | HTTPS password/token (optional) | |
| `GIT_SSH_KEY_PATH` | Path to SSH private key (optional) | `~/.ssh/id_rsa` |
| `LLM_BASE_URL` | OpenAI-compatible API base URL | `https://openrouter.ai/api/v1` |
| `LLM_API_KEY` | LLM API key | |
| `LLM_MODEL` | Model name | `openrouter/auto` |
| `LLM_TEMPERATURE` | Sampling temperature | `0.1` |
| `LLM_MAX_CONTEXT_LENGTH` | Max tokens | `4096` |

## Usage

### Interactive mode

```bash
python main.py
```

Enter your requirement when prompted. The agent will:

1. Connect to the repository (sparse checkout, target folder only)
2. Create a feature branch
3. Read source files in the target folder
4. Send context to the LLM
5. Apply LLM-proposed modifications
6. Validate the Git diff
7. Prompt you to approve before committing and pushing

### Non-interactive mode

```bash
python main.py -r "Add a Python config validator utility" -y
```

## Example requirement

> Add a new Python utility to validate configuration files.

### Example LLM response structure

```json
{
  "files_to_modify": [],
  "new_files": [
    {
      "path": "config_validator.py",
      "reason": "New utility to validate JSON/YAML config files.",
      "content": "import json\n...\n"
    }
  ]
}
```

## Git Sparse Checkout workflow

The agent uses `git clone --filter=blob:none --no-checkout` followed by
`git sparse-checkout init --cone` and `git sparse-checkout set <target_folder>`.
This downloads only the files inside `spi_poc2/` rather than the entire
repository, keeping the POC lightweight and fast.

## How modifications outside `spi_poc2/` are prevented

1. **Sparse checkout** limits the working tree to the target folder only.
2. **CodeWriter** resolves every target path relative to the target folder and
   rejects absolute paths and `..` traversal (`PathTraversalError`).
3. **GitValidator** inspects `git status --porcelain` and rejects the operation
   if any changed file escapes the target folder (`ValidationError`).
4. The agent stages files explicitly by path — never `git add .` or
   `git add -A`.
5. The LLM never receives filesystem or Git access; it only proposes JSON.

## Safety principles

- Files outside `spi_poc2/` are never read, modified, or deleted.
- No automatic merge to `main`/`master` — only feature branches are pushed.
- Human approval is required before committing and pushing.
- Credentials are never hardcoded or logged.
