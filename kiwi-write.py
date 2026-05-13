#!/usr/bin/env python3
"""Generate boilerplate files using Kimi K2.5 to save Claude output tokens."""
import argparse
import os
import pathlib
import sys

import openai


def main():
    parser = argparse.ArgumentParser(
        description="Generate a file via Kimi K2.5 and write it to disk.",
    )
    parser.add_argument(
        "--spec",
        required=True,
        help="What to generate (description)",
    )
    parser.add_argument(
        "--context",
        nargs="*",
        default=[],
        help="Reference files for context",
    )
    parser.add_argument(
        "--target",
        required=True,
        help="Output file path to write",
    )
    args = parser.parse_args()

    api_key = os.environ.get("MOONSHOT_API_KEY")
    if not api_key:
        print(
            "Error: MOONSHOT_API_KEY environment variable not set.",
            file=sys.stderr
        )
        sys.exit(1)

    client = openai.OpenAI(
        api_key=api_key,
        base_url="https://api.moonshot.ai/v1",
    )

    docs = []
    for path in args.context:
        try:
            content = pathlib.Path(path).read_text(
                encoding="utf-8",
                errors="replace",
            )
            docs.append(f"<file path='{path}'>\n{content}\n</file>")
        except FileNotFoundError:
            print(
                f"Warning: context file {path} not found, skipping.",
                file=sys.stderr,
            )

    # Context first, spec last — enables prefix caching when same context files are reused
    corpus_section = ""

    if docs:
        corpus = "\n\n".join(docs)
        corpus_section = f"<context>\n{corpus}\n</context>\n\n"

    target = pathlib.Path(args.target)
    prompt = (
        f"{corpus_section}"
        f"Generate the following file: {args.target}\n\n"
        f"Specification: {args.spec}\n\n"
        "Output ONLY the raw file content. "
        "No markdown fences, no explanation, no preamble."
    )

    # Higher token budget — thinking model needs room for reasoning + full output
    resp = client.chat.completions.create(
        model="kimi-k2.5",
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a precise code generator. When asked to generate a file, output only "
                    "the raw file content with no markdown fences, no explanation, and no preamble. "
                    "Match the style and conventions of any provided context files exactly."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        max_tokens=16384,
    )

    generated = resp.choices[0].message.content
    target.parent.mkdir(parents=True, exist_ok=True)

    if generated is not None:
        target.write_text(generated, encoding="utf-8")
        print(f"Written {len(generated)} chars to {target}", file=sys.stderr)
    else:
        print("No content generated.", file=sys.stderr)


if __name__ == "__main__":
    main()
