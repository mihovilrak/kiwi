#!/usr/bin/env python3
"""Delegate bulk file reading to Kimi K2.5 to save Claude tokens."""
import argparse
import os
import pathlib
import sys

import openai


def main():
    parser = argparse.ArgumentParser(
        description="Ask Kimi a question about one or more files.",
    )
    parser.add_argument(
        "--paths",
        nargs="+",
        required=True,
        help="Files to analyze",
    )
    parser.add_argument(
        "--question",
        required=True,
        help="Question to ask about the files",
    )
    args = parser.parse_args()

    api_key = os.environ.get("MOONSHOT_API_KEY")
    if not api_key:
        print(
            "Error: MOONSHOT_API_KEY environment variable not set.",
            file=sys.stderr,
        )
        sys.exit(1)

    client = openai.OpenAI(
        api_key=api_key,
        base_url="https://api.moonshot.ai/v1",
    )

    docs = []
    for path in args.paths:
        try:
            content = pathlib.Path(path).read_text(
                encoding="utf-8",
                errors="replace",
            )
            docs.append(f"<file path='{path}'>\n{content}\n</file>")
        except FileNotFoundError:
            print(f"Warning: {path} not found, skipping.", file=sys.stderr)

    if not docs:
        print("Error: no readable files provided.", file=sys.stderr)
        sys.exit(1)

    # Files first, question last — enables prefix caching (75% cheaper on repeated queries)
    corpus = "\n\n".join(docs)
    resp = client.chat.completions.create(
        model="kimi-k2.5",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a precise code analyst. Answer questions about the provided "
                    "source files accurately and concisely. Quote specific lines when relevant."
                ),
            },
            {"role": "user", "content": f"<corpus>\n{corpus}\n</corpus>"},
            {"role": "user", "content": args.question},
        ],
        max_tokens=8192,
    )

    print(resp.choices[0].message.content)


if __name__ == "__main__":
    main()
