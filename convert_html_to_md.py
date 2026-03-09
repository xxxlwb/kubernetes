#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Convert Kubernetes course HTML files to Markdown format.
Handles: headings, paragraphs, code blocks (with correct line breaks),
         bold, inline code, lists, blockquotes, images, links, etc.
"""

import os
import re
import subprocess
import html as html_module

HTML_DIR = "/Users/luwenbo/projects/test/kubernetes/HTML"
MD_DIR = "/Users/luwenbo/projects/test/kubernetes/Markdown"


def read_file(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def get_article_title(content):
    """Extract the article title from the HTML."""
    # Try h1 with article-title class (both quoted and unquoted, may have extra classes like 'pd')
    # Pattern handles: class="article-title" or class="article-title pd" or class=article-title
    m = re.search(
        r'<h1[^>]*class=["\']?[^"\']*article-title[^"\']*["\']?[^>]*>\s*(.*?)\s*</h1>',
        content,
        re.DOTALL,
    )
    if m:
        text = m.group(1)
        text = re.sub(r"<[^>]+>", "", text)
        text = html_module.unescape(text)
        return text.strip()
    # Fallback: <title> tag - but strip site name
    m = re.search(r"<title>(.*?)</title>", content, re.DOTALL)
    if m:
        text = m.group(1)
        text = re.sub(r"<[^>]+>", "", text)
        text = html_module.unescape(text)
        # Remove site prefix like "极客时间 | "
        text = re.sub(r"^极客时间\s*[|｜]\s*", "", text)
        return text.strip()
    return ""


def extract_article_content(content):
    """Extract the main article content div."""
    # Try both quoted and unquoted id forms
    for pattern in [
        'id="article-content"',
        "id='article-content'",
        "id=article-content",
    ]:
        idx = content.find(pattern)
        if idx >= 0:
            break
    else:
        return ""
    # Find the opening tag's end
    tag_end = content.find(">", idx)
    if tag_end < 0:
        return ""
    inner_start = tag_end + 1
    # Get a large chunk
    chunk = content[inner_start : inner_start + 300000]
    return chunk


def extract_code_block_lines(pre_html):
    """
    Extract lines from a <pre><code><table class="hljs-ln">...</table></code></pre> block.
    Handles both quoted/unquoted attributes and missing </td> closing tags.
    Returns the code as a plain string with proper newlines.
    """
    lines = []

    # Strategy: Find all hljs-ln-code td cells.
    # Some files have </td>, others don't (malformed HTML).
    # We look for the sequence: td[class=hljs-ln-code] ... div[class=hljs-ln-line] ... /div
    # Then extract between the inner div tags.

    # First try: with </td> closing tags
    found_with_close = re.findall(
        r'<td[^>]*class=["\']?hljs-ln-code["\']?[^>]*>(.*?)</td>', pre_html, re.DOTALL
    )

    if found_with_close:
        cells = found_with_close
    else:
        # Without </td>: split on td boundaries
        # Find all <td ...> positions for hljs-ln-code cells
        # Strategy: find all <td class=hljs-ln-code> and extract up to the next <td or </tr or </table
        cells = []
        for m in re.finditer(
            r'<td[^>]*class=["\']?hljs-ln-code["\']?[^>]*>(.*?)(?=<td|</tr|</table|</tbody|$)',
            pre_html,
            re.DOTALL,
        ):
            cells.append(m.group(1))

    for cell in cells:
        # Get the inner div content
        div_match = re.search(
            r'<div[^>]*class=["\']?hljs-ln-line["\']?[^>]*>(.*?)</div>', cell, re.DOTALL
        )
        if div_match:
            line_html = div_match.group(1)
        else:
            line_html = cell
        # Remove any remaining HTML tags (spans for syntax highlighting etc)
        line_text = re.sub(r"<[^>]+>", "", line_html)
        # Unescape HTML entities
        line_text = html_module.unescape(line_text)
        lines.append(line_text)

    return "\n".join(lines)


def normalize_unclosed_p_tags(html_content):
    """
    Normalize unclosed <p> tags by inserting </p> before each new block-level
    element or opening <p> tag. This handles the malformed HTML in files 26-53
    where <p> tags are used without closing </p> tags.
    """
    # Insert </p> before any <p that is not already preceded by </p>
    # Strategy: wherever we see <p (a new paragraph open), if there's an open <p
    # without a matching </p> before it, close it.
    # Simpler approach: replace all <p> opening tags so that each is preceded by </p>
    # (except the first one), then the existing regex will match properly.
    # We do this by normalizing: after every <p...> that is NOT already closed,
    # inject a </p> before the next <p.
    #
    # Implementation: split on <p...> boundaries, reconstruct with </p> closers.
    # We only add </p> if the segment between two <p> tags doesn't already have </p>.

    result = []
    # Find all <p ...> positions
    p_open_pattern = re.compile(r"<p(?:\s[^>]*)?>", re.IGNORECASE)
    last_end = 0
    open_p = False

    for m in p_open_pattern.finditer(html_content):
        segment = html_content[last_end : m.start()]
        # Count close p tags in segment
        close_count = len(re.findall(r"</p>", segment, re.IGNORECASE))

        if open_p and close_count == 0:
            # There's an open <p> that wasn't closed - inject </p> before this new <p>
            result.append(segment)
            result.append("</p>")
        else:
            result.append(segment)
            if close_count > 0:
                open_p = False

        result.append(m.group(0))
        open_p = True
        last_end = m.end()

    # Append remainder
    result.append(html_content[last_end:])
    return "".join(result)


def strip_base64_imgs(html_content):
    """
    Remove <img ...> tags whose src attribute contains base64 data.
    Cannot use a simple [^>]* regex because base64 data may contain '>' characters.
    Uses a character-level scan to find the full tag extent.
    """
    result = []
    i = 0
    n = len(html_content)
    while i < n:
        # Look for '<img' (case-insensitive would be nice but these are always lowercase)
        if html_content[i : i + 4].lower() == "<img":
            # Scan forward to find the end of the tag, respecting quoted attributes
            j = i + 4
            in_quote = None
            while j < n:
                ch = html_content[j]
                if in_quote:
                    if ch == in_quote:
                        in_quote = None
                elif ch in ('"', "'"):
                    in_quote = ch
                elif ch == ">":
                    j += 1  # include the closing >
                    break
                j += 1
            full_tag = html_content[i:j]
            # Check if this is a base64 data image
            src_m = re.search(r'src\s*=\s*["\']?(data:)', full_tag, re.IGNORECASE)
            if src_m:
                # Skip the whole tag (drop it)
                i = j
                continue
            else:
                result.append(full_tag)
                i = j
        else:
            result.append(html_content[i])
            i += 1
    return "".join(result)


def html_node_to_markdown(html_content):
    """
    Convert an HTML content string to Markdown.
    Handles: h1-h6, p, strong/b, em/i, code, pre, ul/ol/li,
             blockquote, img, a, br, hr, table, span.orange
    """

    # Pre-processing: normalize unclosed <p> tags (malformed HTML in files 26-53)
    html_content = normalize_unclosed_p_tags(html_content)

    # We'll do a recursive-ish conversion by processing the HTML node by node.
    # First, protect code blocks by replacing them with placeholders.
    code_blocks = []

    def save_code_block(m):
        """Extract and save a code block, return placeholder."""
        pre_html = m.group(0)
        # Check if it's a table-based code block (hljs-ln)
        if "hljs-ln" in pre_html:
            code_text = extract_code_block_lines(pre_html)
        else:
            # Regular pre/code block
            inner = re.search(r"<code[^>]*>(.*?)</code>", pre_html, re.DOTALL)
            if inner:
                code_text = inner.group(1)
            else:
                code_text = re.sub(r"<[^>]+>", "", pre_html)
            code_text = html_module.unescape(code_text)
            # Remove trailing/leading whitespace lines
            code_text = code_text.strip("\n")

        # Try to detect language from class
        lang = ""
        lang_match = re.search(r'class="[^"]*language-(\w+)', pre_html)
        if lang_match:
            lang = lang_match.group(1)

        idx = len(code_blocks)
        code_blocks.append((code_text, lang))
        return f"\x00CODE{idx}\x00"

    # Replace all pre blocks with placeholders
    html_content = re.sub(
        r"<pre[^>]*>.*?</pre>", save_code_block, html_content, flags=re.DOTALL
    )

    # Remove the "复制代码" copy button divs that may have leaked
    # Handle both quoted and unquoted class attributes
    html_content = re.sub(
        r'<div[^>]*class=["\']?richcontent-pre-copy["\']?[^>]*>.*?</div>',
        "",
        html_content,
        flags=re.DOTALL,
    )

    # Remove read-end marker
    html_content = re.sub(r"<!--\s*\[\[\[read_end\]\]\]\s*-->", "", html_content)

    # Remove script and style tags entirely
    html_content = re.sub(
        r"<script[^>]*>.*?</script>", "", html_content, flags=re.DOTALL
    )
    html_content = re.sub(r"<style[^>]*>.*?</style>", "", html_content, flags=re.DOTALL)

    # Process headings
    for level in range(6, 0, -1):
        tag = f"h{level}"
        hashes = "#" * level

        def replace_heading(m, hashes=hashes):
            inner = m.group(1)
            inner = re.sub(r"<[^>]+>", "", inner)
            inner = html_module.unescape(inner).strip()
            return f"\n\n{hashes} {inner}\n\n"

        html_content = re.sub(
            f"<{tag}[^>]*>(.*?)</{tag}>", replace_heading, html_content, flags=re.DOTALL
        )

    # Process blockquotes
    def replace_blockquote(m):
        inner = m.group(1)
        # Recursively convert inner content
        inner_md = html_node_to_markdown_simple(inner)
        lines = inner_md.strip().split("\n")
        quoted = "\n".join("> " + line if line.strip() else ">" for line in lines)
        return f"\n\n{quoted}\n\n"

    html_content = re.sub(
        r"<blockquote[^>]*>(.*?)</blockquote>",
        replace_blockquote,
        html_content,
        flags=re.DOTALL,
    )

    # Process unordered lists
    def replace_ul(m):
        inner = m.group(1)
        items = re.findall(r"<li[^>]*>(.*?)</li>", inner, re.DOTALL)
        result = "\n"
        for item in items:
            item_text = html_node_to_markdown_simple(item).strip()
            # Handle multi-line items
            lines = item_text.split("\n")
            first = True
            for line in lines:
                if line.strip():
                    if first:
                        result += f"- {line}\n"
                        first = False
                    else:
                        result += f"  {line}\n"
        return result + "\n"

    html_content = re.sub(
        r"<ul[^>]*>(.*?)</ul>", replace_ul, html_content, flags=re.DOTALL
    )

    # Process ordered lists
    def replace_ol(m):
        inner = m.group(1)
        items = re.findall(r"<li[^>]*>(.*?)</li>", inner, re.DOTALL)
        result = "\n"
        for i, item in enumerate(items, 1):
            item_text = html_node_to_markdown_simple(item).strip()
            lines = item_text.split("\n")
            first = True
            for line in lines:
                if line.strip():
                    if first:
                        result += f"{i}. {line}\n"
                        first = False
                    else:
                        result += f"   {line}\n"
        return result + "\n"

    html_content = re.sub(
        r"<ol[^>]*>(.*?)</ol>", replace_ol, html_content, flags=re.DOTALL
    )

    # Process images
    def replace_img(m):
        attrs = m.group(0)
        # Handle both quoted and unquoted src/alt
        src_m = re.search(r'src=["\']([^"\'>\s]+)["\']?', attrs)
        alt_m = re.search(r'alt=["\']([^"\']*)["\']?', attrs)
        src = src_m.group(1) if src_m else ""
        alt = alt_m.group(1) if alt_m else ""
        # Skip base64 images (too large for markdown)
        if src.startswith("data:"):
            return ""
        return f"\n\n![{alt}]({src})\n\n"

    html_content = re.sub(r"<img[^>]*/?>", replace_img, html_content)

    # Process links
    def replace_link(m):
        # Handle both quoted and unquoted href
        href_m = re.search(r'href=["\']([^"\'>\s]+)["\']?', m.group(0))
        href = href_m.group(1) if href_m else "#"
        inner = m.group(1)
        inner_text = re.sub(r"<[^>]+>", "", inner)
        inner_text = html_module.unescape(inner_text).strip()
        if href.startswith("javascript:"):
            return inner_text
        return f"[{inner_text}]({href})"

    html_content = re.sub(
        r"<a[^>]*>(.*?)</a>", replace_link, html_content, flags=re.DOTALL
    )

    # Process strong/bold
    def replace_strong(m):
        inner = re.sub(r"<[^>]+>", "", m.group(1))
        inner = html_module.unescape(inner).strip()
        if not inner:
            return ""
        return f"**{inner}**"

    html_content = re.sub(
        r"<(?:strong|b)\b[^>]*>(.*?)</(?:strong|b)>",
        replace_strong,
        html_content,
        flags=re.DOTALL,
    )

    # Process emphasis/italic
    def replace_em(m):
        inner = re.sub(r"<[^>]+>", "", m.group(1))
        inner = html_module.unescape(inner).strip()
        if not inner:
            return ""
        return f"*{inner}*"

    html_content = re.sub(
        r"<(?:em|i)\b[^>]*>(.*?)</(?:em|i)>", replace_em, html_content, flags=re.DOTALL
    )

    # Process inline code
    def replace_code(m):
        inner = re.sub(r"<[^>]+>", "", m.group(1))
        inner = html_module.unescape(inner)
        return f"`{inner}`"

    html_content = re.sub(
        r"<code[^>]*>(.*?)</code>", replace_code, html_content, flags=re.DOTALL
    )

    # Process span.orange (highlighted text) - handle both quoted and unquoted class
    # NOTE: [^"\'>\s]* is used instead of [^"\'"]* to avoid matching across tag boundaries
    def replace_span_orange(m):
        inner = re.sub(r"<[^>]+>", "", m.group(1))
        inner = html_module.unescape(inner).strip()
        return f"**{inner}**"

    html_content = re.sub(
        r'<span[^>]*class=["\']?[^"\'>\s]*orange[^"\'>\s]*["\']?[^>]*>(.*?)</span>',
        replace_span_orange,
        html_content,
        flags=re.DOTALL,
    )

    # Process br tags
    html_content = re.sub(r"<br\s*/?>", "\n", html_content)

    # Process hr tags
    html_content = re.sub(r"<hr[^>]*/?>", "\n\n---\n\n", html_content)

    # Re-normalize unclosed <p> tags after blockquote/list processing may have
    # consumed internal </p> tags, leaving outer <p> tags unclosed again.
    html_content = normalize_unclosed_p_tags(html_content)

    # Process paragraphs
    def replace_p(m):
        inner = m.group(1)
        # Remove any remaining tags
        inner = re.sub(r"<[^>]+>", "", inner)
        inner = html_module.unescape(inner).strip()
        if not inner:
            return ""
        return f"\n\n{inner}\n\n"

    html_content = re.sub(
        r"<p[^>]*>(.*?)</p>", replace_p, html_content, flags=re.DOTALL
    )

    # Process divs (just get inner content)
    html_content = re.sub(r"<div[^>]*>", "\n", html_content)
    html_content = re.sub(r"</div>", "\n", html_content)

    # Remove all remaining HTML tags
    html_content = re.sub(r"<[^>]+>", "", html_content)

    # Unescape remaining HTML entities
    html_content = html_module.unescape(html_content)

    # Restore code blocks
    def restore_code(m):
        idx = int(m.group(1))
        code_text, lang = code_blocks[idx]
        # Clean up trailing whitespace on each line
        lines = code_text.split("\n")
        cleaned_lines = [line.rstrip() for line in lines]
        # Remove leading/trailing empty lines
        while cleaned_lines and not cleaned_lines[0].strip():
            cleaned_lines.pop(0)
        while cleaned_lines and not cleaned_lines[-1].strip():
            cleaned_lines.pop()
        code_str = "\n".join(cleaned_lines)
        return f"\n\n```{lang}\n{code_str}\n```\n\n"

    html_content = re.sub(r"\x00CODE(\d+)\x00", restore_code, html_content)

    # Clean up excessive blank lines
    html_content = re.sub(r"\n{4,}", "\n\n\n", html_content)

    return html_content


def html_node_to_markdown_simple(html_content):
    """
    Simpler version for inner content (without code block extraction).
    """
    # Remove script and style
    html_content = re.sub(
        r"<script[^>]*>.*?</script>", "", html_content, flags=re.DOTALL
    )
    html_content = re.sub(r"<style[^>]*>.*?</style>", "", html_content, flags=re.DOTALL)

    # Process strong/bold
    def replace_strong(m):
        inner = re.sub(r"<[^>]+>", "", m.group(1))
        inner = html_module.unescape(inner).strip()
        if not inner:
            return ""
        return f"**{inner}**"

    html_content = re.sub(
        r"<(?:strong|b)\b[^>]*>(.*?)</(?:strong|b)>",
        replace_strong,
        html_content,
        flags=re.DOTALL,
    )

    # Process emphasis
    def replace_em(m):
        inner = re.sub(r"<[^>]+>", "", m.group(1))
        inner = html_module.unescape(inner).strip()
        if not inner:
            return ""
        return f"*{inner}*"

    html_content = re.sub(
        r"<(?:em|i)\b[^>]*>(.*?)</(?:em|i)>", replace_em, html_content, flags=re.DOTALL
    )

    # Process inline code
    def replace_code(m):
        inner = re.sub(r"<[^>]+>", "", m.group(1))
        inner = html_module.unescape(inner)
        return f"`{inner}`"

    html_content = re.sub(
        r"<code[^>]*>(.*?)</code>", replace_code, html_content, flags=re.DOTALL
    )

    # Process links
    def replace_link(m):
        href_m = re.search(r'href=["\']([^"\'>\s]+)["\']?', m.group(0))
        href = href_m.group(1) if href_m else "#"
        inner = m.group(1)
        inner_text = re.sub(r"<[^>]+>", "", inner)
        inner_text = html_module.unescape(inner_text).strip()
        if href.startswith("javascript:"):
            return inner_text
        return f"[{inner_text}]({href})"

    html_content = re.sub(
        r"<a[^>]*>(.*?)</a>", replace_link, html_content, flags=re.DOTALL
    )

    # Process br
    html_content = re.sub(r"<br\s*/?>", "\n", html_content)

    # Process p tags
    def replace_p(m):
        inner = re.sub(r"<[^>]+>", "", m.group(1))
        inner = html_module.unescape(inner).strip()
        if not inner:
            return ""
        return f"{inner}\n\n"

    html_content = re.sub(
        r"<p[^>]*>(.*?)</p>", replace_p, html_content, flags=re.DOTALL
    )

    # Process span.orange - handle both quoted and unquoted
    # NOTE: [^"\'>\s]* is used to avoid matching across tag boundaries
    def replace_span_orange(m):
        inner = re.sub(r"<[^>]+>", "", m.group(1))
        inner = html_module.unescape(inner).strip()
        return f"**{inner}**"

    html_content = re.sub(
        r'<span[^>]*class=["\']?[^"\'>\s]*orange[^"\'>\s]*["\']?[^>]*>(.*?)</span>',
        replace_span_orange,
        html_content,
        flags=re.DOTALL,
    )

    # Remove remaining tags
    html_content = re.sub(r"<[^>]+>", "", html_content)

    # Unescape
    html_content = html_module.unescape(html_content)

    return html_content.strip()


def convert_file(html_path, md_path):
    """Convert a single HTML file to Markdown."""
    content = read_file(html_path)

    # Strip base64 images from the full HTML BEFORE extraction,
    # so that large base64 blobs do not consume the article content window.
    content = strip_base64_imgs(content)

    # Get title
    title = get_article_title(content)

    # Extract article content
    article_html = extract_article_content(content)

    if not article_html:
        print(f"  WARNING: No article content found in {html_path}")
        article_html = content

    # Convert to markdown
    md_content = html_node_to_markdown(article_html)

    # Clean up leading/trailing whitespace
    md_content = md_content.strip()

    # Clean up excessive blank lines (max 2 consecutive blank lines)
    md_content = re.sub(r"\n{3,}", "\n\n", md_content)

    # Build final markdown
    final_md = ""
    if title:
        final_md += f"# {title}\n\n"

    final_md += md_content

    # Final cleanup
    final_md = final_md.strip() + "\n"

    with open(md_path, "w", encoding="utf-8") as f:
        f.write(final_md)

    print(f"  OK: {os.path.basename(md_path)}")


def get_md_filename(html_filename):
    """Convert HTML filename to Markdown filename."""
    # Remove .html extension, add .md
    base = html_filename[:-5]  # remove .html
    return base + ".md"


def main():
    os.makedirs(MD_DIR, exist_ok=True)

    html_files = sorted([f for f in os.listdir(HTML_DIR) if f.endswith(".html")])
    print(f"Found {len(html_files)} HTML files to convert\n")

    for html_filename in html_files:
        html_path = os.path.join(HTML_DIR, html_filename)
        md_filename = get_md_filename(html_filename)
        md_path = os.path.join(MD_DIR, md_filename)

        print(f"Converting: {html_filename}")
        try:
            convert_file(html_path, md_path)
        except Exception as e:
            print(f"  ERROR: {e}")
            import traceback

            traceback.print_exc()

    print(f"\nDone! Markdown files saved to: {MD_DIR}")


if __name__ == "__main__":
    main()
