# File Cleaner Agent

An intelligent file system cleaner powered by [LangGraph](https://github.com/langchain-ai/langgraph) and [OpenRouter](https://openrouter.ai). It scans a directory, analyzes storage usage, detects duplicates and clutter, plans clean-up actions, and — with your confirmation — executes them.

## Features

- Multi-node LangGraph agent: scan → analyze → storage analysis → plan → confirm → execute → report
- Duplicate detection via content hashing
- Safe by default: **dry-run** mode makes no changes unless you pass `--live`
- Rich terminal output with progress bars
- Optional LangSmith tracing

## Setup

```bash
# Create and activate a virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# then edit .env and add your OPENROUTER_API_KEY
```

## Usage

```bash
python main.py <directory>                      # dry-run (safe, no changes)
python main.py <directory> --live               # execute changes for real
python main.py <directory> --ignore logs media  # skip extra directories
python main.py <directory> --max-depth 4        # limit scan depth
```

## Environment variables

See [.env.example](.env.example) for the full list. At minimum:

- `OPENROUTER_API_KEY` — required. Get one at https://openrouter.ai/keys
- `LANGSMITH_API_KEY` — optional, enables tracing at https://smith.langchain.com

## Project structure

```
agent/        LangGraph graph definition, state, and nodes
tools/        Filesystem, hashing, and filtering tools
utils/        LLM client setup
config.py     Runtime configuration
main.py       CLI entry point
```
