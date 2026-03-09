#!/usr/bin/env python3
"""
Post-process the Markdown files to:
1. Strip the opening "你好，我是张磊。..." sentence (first non-empty paragraph after the title).
2. Cut the article body just before the decorative footer image
   (https://static001.geekbang.org/resource/image/47/55/47a6f3bf6b92d58512d5a2ed0a556f55.jpg)
   or, if that image is absent, just before the copyright notice.
   Everything before the cut is the article body (kept intact).
3. After the cut:
   - Discard copyright, navigation links, write-comment link, 精选留言 heading.
   - Keep only comment blocks that contain an author reply (作者回复).
4. Combine all 54 cleaned files into all.md.
"""

import os
import re

MD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Markdown")
ALL_MD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "all.md")

# The decorative image that separates article body from footer boilerplate
FOOTER_IMG = "![](https://static001.geekbang.org/resource/image/47/55/47a6f3bf6b92d58512d5a2ed0a556f55.jpg)"

# Copyright markers (two variants seen in the files)
COPYRIGHT_MARKERS = ["©版权归极客邦", "版权归极客邦"]


def find_body_end(content: str) -> int:
    """
    Return the index in content where the article body ends and boilerplate begins.
    We cut just before the footer image (trimming trailing whitespace/blank lines before it).
    If the footer image is not found, we cut just before the copyright notice.
    Returns the index of the start of the boilerplate block (including preceding whitespace).
    """
    # Try footer image first
    img_idx = content.find(FOOTER_IMG)
    if img_idx != -1:
        # Walk backwards past blank lines / non-breaking spaces
        cut = img_idx
        while cut > 0 and content[cut - 1] in (" ", "\n", "\r", "\xa0"):
            cut -= 1
        return cut

    # Fallback: copyright notice
    for marker in COPYRIGHT_MARKERS:
        cp_idx = content.find(marker)
        if cp_idx != -1:
            # Walk backwards past blank lines / non-breaking spaces / ©
            cut = cp_idx
            while cut > 0 and content[cut - 1] in (
                " ",
                "\n",
                "\r",
                "\xa0",
                "©",
                "\uff05",
            ):
                cut -= 1
            return cut

    # No boilerplate found — return end of content (keep everything)
    return len(content)


def strip_opening_sentence(content: str) -> str:
    """
    Remove the first paragraph that starts with "你好，我是张磊" (any variant).
    This is the very first non-empty line after the `# title` heading.
    We remove that single paragraph line and the blank lines immediately after it.
    """
    lines = content.split("\n")
    result = []
    removed = False
    i = 0
    while i < len(lines):
        line = lines[i]
        if not removed and line.strip().startswith("你好，我是张磊"):
            removed = True
            i += 1
            # Skip immediately following blank lines
            while i < len(lines) and lines[i].strip() == "":
                i += 1
            continue
        result.append(line)
        i += 1
    return "\n".join(result)


def extract_author_replied_comments(comments_text: str) -> str:
    """
    Parse list-item comment blocks from the text after '## 精选留言'.
    Keep only blocks that contain '作者回复'.
    Return the kept blocks joined with newlines, or '' if none.
    """
    lines = comments_text.split("\n")

    # Group lines into comment blocks; each block starts with '- '
    blocks = []
    current_block = []
    for line in lines:
        if line.startswith("- "):
            if current_block:
                blocks.append("\n".join(current_block))
            current_block = [line]
        elif current_block:
            current_block.append(line)
        # Lines before the first '- ' are skipped (blank lines / heading remnants)

    if current_block:
        blocks.append("\n".join(current_block))

    kept = []
    for block in blocks:
        if "作者回复" in block:
            kept.append(block.rstrip())

    if not kept:
        return ""
    return "\n".join(kept) + "\n"


def process_file(filepath: str) -> str:
    """Read, clean, and return the cleaned content of a markdown file."""
    with open(filepath, encoding="utf-8") as f:
        content = f.read()

    # Step 1: Strip opening "你好，我是张磊..." sentence
    content = strip_opening_sentence(content)

    # Step 2: Find where the article body ends and boilerplate begins
    body_end = find_body_end(content)
    body = content[:body_end].rstrip()
    boilerplate = content[body_end:]

    # Step 3: Extract author-replied comments from boilerplate
    jingxuan_idx = boilerplate.find("## 精选留言")
    if jingxuan_idx != -1:
        comments_text = boilerplate[jingxuan_idx + len("## 精选留言") :]
    else:
        # No 精选留言 heading — try to find list items directly in boilerplate
        comments_text = boilerplate

    kept_comments = extract_author_replied_comments(comments_text)

    # Step 4: Assemble result
    result = body
    if kept_comments.strip():
        result += "\n\n## 精选留言\n\n" + kept_comments
    else:
        result += "\n"

    return result.rstrip() + "\n"


def main():
    files = sorted(os.listdir(MD_DIR))
    md_files = [f for f in files if f.endswith(".md")]

    print(f"Processing {len(md_files)} markdown files...")

    all_parts = []

    for fname in md_files:
        fpath = os.path.join(MD_DIR, fname)
        cleaned = process_file(fpath)

        # Write back
        with open(fpath, "w", encoding="utf-8") as f:
            f.write(cleaned)

        line_count = cleaned.count("\n")
        print(f"  Done: {fname} ({line_count} lines)")
        all_parts.append(cleaned)

    # Combine into all.md
    combined = "\n\n---\n\n".join(all_parts)
    with open(ALL_MD, "w", encoding="utf-8") as f:
        f.write(combined + "\n")

    print(f"\nCombined file written to: {ALL_MD}")
    print(f"Total size: {len(combined):,} bytes / {combined.count(chr(10)):,} lines")


if __name__ == "__main__":
    main()
