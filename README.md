# kiwi

CLI tools that delegate I/O-heavy tasks from Claude Code to Kimi K2.5 (Moonshot AI), saving your weekly token quota for work that actually needs Claude's reasoning.

**Rule: Claude = thinking. Kimi = I/O.**

Inspired by [this article](https://medium.com/@kunalbhardwaj598/i-was-burning-through-claude-codes-weekly-limit-in-3-days-heres-how-i-fixed-it-0344c555abda).

---

## How it works

Claude Code can run any command on your PATH via its Bash tool. These scripts expose a cheap 128K-context model as three CLI commands. A `CLAUDE.md` file tells Claude exactly when to hand work off to them instead of burning its own tokens.

| Task | Without kiwi | With kiwi |
| --- | --- | --- |
| Read 5 × 400-line files to answer one question | ~8 000 tokens | ~400 tokens |
| Generate a 200-line test file | ~3 000 output tokens | ~200 tokens (review only) |
| Update docs after a feature session | ~5 000 tokens | ~200 tokens |

---

## Requirements

- Python 3.13+
- [uv](https://docs.astral.sh/uv/)
- A [Moonshot AI](https://platform.moonshot.ai/) API key (`MOONSHOT_API_KEY`)

---

## Installation

### Windows

Requires `C:\bin` on your `PATH` (shims are written there).

```powershell
# Install uv if needed
winget install --id=astral-sh.uv

cd C:\bin\kiwi
.\setup.ps1

# Set API key (add to $PROFILE for persistence)
$env:MOONSHOT_API_KEY = "sk-..."
```

### Linux / macOS

Shims are written to `~/.local/bin` (add to `PATH` if not already there).

```bash
# Clone or copy the repo, then:
chmod +x setup.sh && ./setup.sh

# Set API key (add to ~/.bashrc or ~/.zshrc for persistence)
export MOONSHOT_API_KEY="sk-..."
```

`setup.sh` installs `uv` automatically if it isn't found.

---

### What the setup scripts do

1. Create a `.venv` via `uv venv`
2. Install dependencies with `uv sync` (reads `pyproject.toml`)
3. Write three shims (`ask-kiwi`, `kiwi-write`, `extract-chat`) to the platform shim directory

---

## Tools

### `ask-kiwi` — bulk reader

Reads one or more files and answers a question. Use instead of letting Claude read large files into its own context window.

**When to use:** files totalling >400 lines, or reading 3+ files at once.

```bash
ask-kiwi --paths <file1> [<file2> ...] --question "<question>"
```

**Example:**

```bash
ask-kiwi --paths src/main.py src/network.py src/config.py \
         --question "What IP addresses and ports are used for outbound connections?"
```

Kimi reads all three files and returns a structured summary. Claude reads the summary (~400 tokens) instead of the raw files (~8 000 tokens).

Corpus ordering is fixed — files first, question last — so repeated questions about the same files hit Moonshot's prefix cache at 25% of normal cost.

---

### `kiwi-write` — boilerplate generator

Generates a complete file from a spec and optional reference files, writing directly to disk. Claude then reviews and makes surgical edits.

**When to use:** test files, config scaffolding, docstrings, migration stubs — anything that is 80%+ predictable pattern.

```bash
kiwi-write --spec "<description>" [--context <ref1> ...] --target <output>
```

**Example:**

```bash
kiwi-write --spec "pytest test file for the MAVLink heartbeat parser, covering parse errors and timeout cases" \
           --context src/mavlink_parser.py \
           --target tests/test_mavlink_parser.py
```

---

### `extract-chat` — session transcript extractor

Strips a Claude Code JSONL session file down to clean human/assistant dialogue — no tool calls, no system prompts, no binary data. Feed the output to `ask-kiwi` for documentation updates.

```bash
extract-chat <session.jsonl> [-o <output.txt>]
```

**Example:**

```bash
# Linux / macOS
extract-chat ~/.claude/projects/my-project/session.jsonl -o /tmp/chat.txt

# Windows
extract-chat "$env:APPDATA\..\Roaming\Claude\projects\my-project\session.jsonl" -o $env:TEMP\chat.txt
```

---

## Documentation workflow

Copy this into your `CLAUDE.md` or use the one in this repo:

```markdown
### Documentation workflow (MANDATORY)
**NEVER write documentation directly. Always delegate to kiwi.**
```

The three-step pipeline:

```bash
# Linux / macOS
# 1. Extract clean conversation
extract-chat ~/.claude/projects/<project>/<session>.jsonl -o /tmp/chat.txt

# 2. Kimi reads chat + existing docs, produces exact edit suggestions
ask-kiwi --paths /tmp/chat.txt docs/architecture.md \
         --question "Read the chat. What doc updates are needed? Give exact edits."

# 3. Claude applies the suggestions (tiny token cost)
```

```powershell
# Windows
extract-chat "$env:APPDATA\..\Roaming\Claude\projects\<project>\<session>.jsonl" -o $env:TEMP\chat.txt
ask-kiwi --paths $env:TEMP\chat.txt docs/architecture.md `
         --question "Read the chat. What doc updates are needed? Give exact edits."
```

Token cost per doc update: ~5 000 → ~200.

---

## CLAUDE.md routing rules

Copy `CLAUDE.md` from this repo into your project root. It tells Claude:

- **Use `ask-kiwi`** when it would otherwise read files totalling >400 lines, or 3+ files at once
- **Use `kiwi-write`** for tests, scaffolding, docstrings, or any repetitive output
- **Never delegate:** debugging, race conditions, architectural decisions, safety-critical code, tasks under ~2 000 tokens, anything needing exact line numbers for immediate edits

---

## Project structure

```bash
kiwi/
├── ask-kiwi.py       # Bulk reader
├── kiwi-write.py     # Boilerplate generator
├── extract-chat.py   # JSONL transcript extractor
├── CLAUDE.md         # Routing rules (copy to your project root)
├── pyproject.toml    # Dependencies (openai>=1.0)
├── setup.ps1         # One-time setup — Windows
└── setup.sh          # One-time setup — Linux / macOS
```

---

## Notes

- **Thinking model budget:** Kimi K2.5 uses internal chain-of-thought tokens that count against `max_tokens`. `ask-kiwi` uses `max_tokens=8192`; `kiwi-write` uses `16384`. If responses come back empty, this is why — the model spent its budget on reasoning.
- **Nuitka / compilation:** Not useful here. Every call waits on a network round-trip (2–30 s). Python startup is ~100 ms. Compiling saves nothing measurable.
- **Other cheap models:** The pattern works with any OpenAI-compatible API. Swap `base_url` and `model` in the scripts to use DeepSeek, Qwen, Gemini Flash, or Llama via Groq/Together.
