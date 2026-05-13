# Kiwi Delegation Tools — Token Saving

These tools delegate I/O-heavy tasks to Kimi K2.5 (cheap, 128K context) so Claude
spends tokens only on reasoning.

**Rule: Claude = thinking. Kimi = I/O.**

---

## ask-kiwi — bulk reading

Use when you would otherwise read files totaling >400 lines, or when you need to read 3+ files at once.

```bash
ask-kiwi --paths <file1> [<file2> ...] --question "<question>"
```

Returns a structured answer. Use that instead of reading the files yourself.

**Example:**

```bash
ask-kiwi --paths src/main.py src/network.py src/config.py \
         --question "What IP addresses and ports are used for outbound connections?"
```

---

## kiwi-write — boilerplate generation

Use for test files, config scaffolding, docstrings, migration stubs, or any file
where 80%+ of the content is predictable pattern.

```bash
kiwi-write --spec "<what to generate>" --context <ref_file1> [<ref_file2>] --target <output_file>
```

Kimi writes the file to disk. Then review the output and make surgical edits — spend
tokens only on the 5% that needs real reasoning.

**Example:**

```bash
kiwi-write --spec "pytest test file for the MAVLink heartbeat parser, covering parse errors and timeout cases" \
           --context src/mavlink_parser.py \
           --target tests/test_mavlink_parser.py
```

---

## Documentation workflow (MANDATORY)

**NEVER write documentation directly. Always delegate to kiwi.**

```bash
# 1. Extract clean conversation text from the session transcript
extract-chat %APPDATA%\..\Roaming\Claude\projects\<project>\<session>.jsonl -o %TEMP%\chat.txt

# 2. Kimi reads the chat + existing docs and produces exact update suggestions
ask-kiwi --paths %TEMP%\chat.txt docs/architecture.md \
         --question "Read the chat. What doc updates are needed? Give exact edits."

# 3. Apply Kimi's suggestions (tiny token cost)
```

---

## When NOT to delegate

- Tasks under ~2000 tokens total (delegation overhead not worth it)
- Debugging, race conditions, subtle correctness or thread-safety issues
- Architectural decisions
- Safety-critical or security-sensitive code
- Anything requiring multi-step reasoning across context
- When exact line numbers are needed for immediate edits (read the file yourself)
