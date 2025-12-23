"""
Organize bookmarks using local LLM (via Ollama)

This module:
1. Reads bookmarks from org-mode file
2. Uses local LLM to suggest better tags and categories
3. Generates summaries for bookmarks
4. Detects duplicates and related bookmarks
"""

import json
import re
import subprocess  # nosec B404 - needed for Ollama
from pathlib import Path

import click


def call_ollama(prompt: str, model: str = "llama3.2:3b") -> str:
    """Call Ollama API with a prompt"""
    try:
        result = subprocess.run(  # nosec B603, B607 - Ollama is user-installed tool
            ["ollama", "run", model, prompt],
            capture_output=True,
            text=True,
            timeout=30,
        )
        return result.stdout.strip()
    except subprocess.TimeoutExpired:
        return ""
    except FileNotFoundError:
        click.echo("Error: Ollama not found. Install from https://ollama.com", err=True)
        raise click.Abort() from None


def extract_bookmarks(org_file: Path) -> list[dict[str, str]]:
    """Extract bookmarks from org-mode file"""
    bookmarks = []

    with open(org_file, encoding="utf-8") as f:
        content = f.read()

    # Match org-mode bookmark entries: * [[URL][Title]] :tags:
    pattern = r"\* \[\[([^\]]+)\]\[([^\]]+)\]\] (:[\w:]+:)?"

    for match in re.finditer(pattern, content):
        url, title, tags = match.groups()
        bookmarks.append(
            {
                "url": url,
                "title": title,
                "tags": tags or "",
            }
        )

    return bookmarks


def suggest_tags(title: str, url: str, model: str) -> list[str]:
    """Use LLM to suggest relevant tags"""
    prompt = f"""Given this bookmark:
Title: {title}
URL: {url}

Suggest 3-5 relevant tags (single words, lowercase). Output only the tags, comma-separated.
Example: python,documentation,tutorial,web

Tags:"""

    response = call_ollama(prompt, model)

    # Parse comma-separated tags
    if response:
        tags = [t.strip().lower() for t in response.split(",") if t.strip()]
        return tags[:5]  # Max 5 tags
    return []


def suggest_category(title: str, url: str, existing_tags: str, model: str) -> str:
    """Use LLM to suggest category"""
    prompt = f"""Given this bookmark:
Title: {title}
URL: {url}
Current tags: {existing_tags}

Suggest ONE category name (2-3 words max) that best describes this bookmark.
Examples: "Development Tools", "Python Learning", "Data Science", "DevOps"

Output only the category name, nothing else.

Category:"""

    response = call_ollama(prompt, model)
    return response.strip() if response else "Uncategorized"


def generate_summary(title: str, url: str, model: str) -> str:
    """Use LLM to generate bookmark summary"""
    prompt = f"""Given this bookmark:
Title: {title}
URL: {url}

Write a one-sentence summary (max 15 words) of what this bookmark is about.

Summary:"""

    response = call_ollama(prompt, model)
    return response.strip() if response else ""


@click.command("organize")
@click.argument("org_file", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--output",
    "-o",
    type=click.Path(path_type=Path),
    help="Output file (default: same as input with .organized suffix)",
)
@click.option(
    "--model",
    "-m",
    default="llama3.2:3b",
    help="Ollama model to use",
    show_default=True,
)
@click.option(
    "--task",
    type=click.Choice(["suggest-tags", "suggest-categories", "summarize", "all"]),
    default="suggest-tags",
    help="What to do with bookmarks",
    show_default=True,
)
@click.option(
    "--limit",
    "-n",
    type=int,
    default=10,
    help="Number of bookmarks to process (for testing)",
    show_default=True,
)
def organize_command(org_file: Path, output: Path | None, model: str, task: str, limit: int):
    """Organize bookmarks using local LLM via Ollama

    First install Ollama: https://ollama.com
    Then pull a model: ollama pull llama3.2:3b
    """
    click.echo(f"📚 Reading bookmarks from {org_file}")
    bookmarks = extract_bookmarks(org_file)

    if not bookmarks:
        click.echo("❌ No bookmarks found!", err=True)
        raise click.Abort()

    click.echo(f"✓ Found {len(bookmarks)} bookmarks")

    # Limit for testing
    if limit and limit < len(bookmarks):
        click.echo(f"📝 Processing first {limit} bookmarks (use --limit -1 for all)")
        bookmarks = bookmarks[:limit]

    click.echo(f"🤖 Using model: {model}")

    # Process bookmarks
    results = []

    with click.progressbar(bookmarks, label="Processing") as bar:
        for bookmark in bar:
            result = bookmark.copy()

            if task in ("suggest-tags", "all"):
                suggested = suggest_tags(bookmark["title"], bookmark["url"], model)
                result["suggested_tags"] = suggested  # type: ignore[assignment]

            if task in ("suggest-categories", "all"):
                category = suggest_category(
                    bookmark["title"], bookmark["url"], bookmark["tags"], model
                )
                result["suggested_category"] = category

            if task in ("summarize", "all"):
                summary = generate_summary(bookmark["title"], bookmark["url"], model)
                result["summary"] = summary

            results.append(result)

    # Output results
    if not output:
        output = org_file.parent / f"{org_file.stem}.organized.json"

    with open(output, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    click.echo(f"\n✅ Results saved to: {output}")

    # Show sample results
    click.echo("\n📊 Sample results:")
    for i, result in enumerate(results[:3], 1):
        click.echo(f"\n{i}. {result['title'][:60]}...")
        if "suggested_tags" in result:
            click.echo(f"   Tags: {', '.join(result['suggested_tags'])}")
        if "suggested_category" in result:
            click.echo(f"   Category: {result['suggested_category']}")
        if "summary" in result:
            click.echo(f"   Summary: {result['summary']}")
