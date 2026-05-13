#!/usr/bin/env python3
"""Extract clean human-readable conversation from Claude Code JSONL session transcripts.

Strips tool calls, system prompts, and binary data — leaving only the human/assistant
dialogue suitable for feeding into ask-kiwi for documentation updates.
"""
import argparse
import json
import pathlib
import sys


def extract(jsonl_path: pathlib.Path) -> str:
    lines = []

    for raw in jsonl_path.read_text(
        encoding="utf-8",
        errors="replace",
    ).splitlines():
        raw = raw.strip()
        if not raw:
            continue
        try:
            entry = json.loads(raw)
        except json.JSONDecodeError:
            continue

        entry_type = entry.get("type", "")

        if entry_type == "user":
            text = _extract_text(entry.get("message", {}))
            if text:
                lines.append(f"[Human]\n{text}")

        elif entry_type == "assistant":
            text = _extract_text(entry.get("message", {}))
            if text:
                lines.append(f"[Assistant]\n{text}")

    return "\n\n---\n\n".join(lines)


def _extract_text(message: dict[str, str | None] | str) -> str:
    """Pull plain text from a message object, ignoring tool calls and binary blocks."""
    if isinstance(message, str):
        return message.strip()

    content = message.get("content", "")

    if isinstance(content, str):
        return content.strip()

    if isinstance(content, list):
        texts = []
        for part in content:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "text":
                t = part.get("text", "").strip()
                if t:
                    texts.append(t)

        return "\n".join(texts)

    return ""


def main():
    parser = argparse.ArgumentParser(
        description="Extract clean conversation text "
        "from a Claude Code JSONL session transcript.",
    )
    parser.add_argument(
        "jsonl",
        help="Path to the .jsonl session file",
    )
    parser.add_argument(
        "-o",
        "--output",
        help="Output file path (default: stdout)",
    )
    args = parser.parse_args()

    jsonl_path = pathlib.Path(args.jsonl)
    if not jsonl_path.exists():
        print(f"Error: {jsonl_path} not found.", file=sys.stderr)
        sys.exit(1)

    text = extract(jsonl_path)

    if args.output:
        out = pathlib.Path(args.output)
        out.write_text(text, encoding="utf-8")
        print(f"Written to {out}", file=sys.stderr)
    else:
        print(text)


if __name__ == "__main__":
    main()
