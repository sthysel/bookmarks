"""
Deduplicate bookmarks from org-mode file

Finds and removes duplicate bookmarks based on:
- Exact URL matches
- Normalized URLs (http/https, www, trailing slash)
- Similar titles (fuzzy matching)
"""

import re
from collections import defaultdict
from difflib import SequenceMatcher
from pathlib import Path

import click


class Bookmark:
    """Represents a bookmark entry"""

    def __init__(self, url: str, title: str, tags: str, properties: str, full_text: str):
        self.url = url
        self.title = title
        self.tags = tags
        self.properties = properties
        self.full_text = full_text
        self.normalized_url = self._normalize_url(url)

    @staticmethod
    def _normalize_url(url: str) -> str:
        """Normalize URL for comparison"""
        # Remove protocol
        url = re.sub(r"^https?://", "", url)
        # Remove www prefix
        url = re.sub(r"^www\.", "", url)
        # Remove trailing slash
        url = url.rstrip("/")
        # Convert to lowercase
        url = url.lower()
        # Remove query parameters (optional)
        url = url.split("?")[0]
        # Remove fragments
        url = url.split("#")[0]
        return url

    def __repr__(self):
        return f"<Bookmark: {self.title[:50]}>"


def parse_org_bookmarks(org_file: Path) -> list[Bookmark]:
    """Parse bookmarks from org-mode file"""
    bookmarks = []

    with open(org_file, encoding="utf-8") as f:
        content = f.read()

    # Split into sections starting with "* [["
    sections = re.split(r"(?=^\* \[\[)", content, flags=re.MULTILINE)

    for section in sections:
        # Match: * [[URL][Title]] :tags:
        match = re.match(
            r"^\* \[\[([^\]]+)\]\[([^\]]+)\]\] (:[\w:]+:)?\s*\n(:PROPERTIES:.*?:END:\s*\n)?",
            section,
            re.DOTALL | re.MULTILINE,
        )

        if match:
            url, title, tags, properties = match.groups()
            bookmarks.append(
                Bookmark(
                    url=url,
                    title=title,
                    tags=tags or "",
                    properties=properties or "",
                    full_text=section,
                )
            )

    return bookmarks


def find_exact_duplicates(bookmarks: list[Bookmark]) -> dict[str, list[Bookmark]]:
    """Find bookmarks with identical URLs"""
    url_map = defaultdict(list)

    for bookmark in bookmarks:
        url_map[bookmark.url].append(bookmark)

    # Return only URLs with duplicates
    return {url: bms for url, bms in url_map.items() if len(bms) > 1}


def find_normalized_duplicates(bookmarks: list[Bookmark]) -> dict[str, list[Bookmark]]:
    """Find bookmarks with similar URLs (normalized)"""
    norm_map = defaultdict(list)

    for bookmark in bookmarks:
        norm_map[bookmark.normalized_url].append(bookmark)

    # Return only normalized URLs with duplicates
    return {url: bms for url, bms in norm_map.items() if len(bms) > 1}


def string_similarity(a: str, b: str) -> float:
    """Calculate string similarity (0-1)"""
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def find_similar_titles(
    bookmarks: list[Bookmark], threshold: float = 0.85
) -> list[tuple[Bookmark, Bookmark, float]]:
    """Find bookmarks with similar titles"""
    similar = []

    for i, bm1 in enumerate(bookmarks):
        for bm2 in bookmarks[i + 1 :]:
            # Skip if same bookmark
            if bm1.url == bm2.url:
                continue

            # Check title similarity
            similarity = string_similarity(bm1.title, bm2.title)

            if similarity >= threshold:
                similar.append((bm1, bm2, similarity))

    return sorted(similar, key=lambda x: x[2], reverse=True)


def select_best_bookmark(duplicates: list[Bookmark]) -> Bookmark:
    """Select the 'best' bookmark from duplicates

    Criteria (in order):
    1. Most tags
    2. Longest title
    3. Most properties
    4. First one
    """

    def score(bm: Bookmark) -> tuple:
        tag_count = len(bm.tags.split(":")) if bm.tags else 0
        title_len = len(bm.title)
        props_len = len(bm.properties)
        return (tag_count, title_len, props_len)

    return max(duplicates, key=score)


def deduplicate_bookmarks(
    bookmarks: list[Bookmark], keep_first: bool = False
) -> tuple[list[Bookmark], list[Bookmark]]:
    """Remove duplicate bookmarks

    Returns: (unique_bookmarks, removed_bookmarks)
    """
    url_groups = defaultdict(list)
    for bm in bookmarks:
        url_groups[bm.normalized_url].append(bm)

    unique = []
    removed = []

    for _, bms in url_groups.items():
        if len(bms) == 1:
            unique.append(bms[0])
        else:
            # Multiple bookmarks with same normalized URL
            if keep_first:
                best = bms[0]
                removed.extend(bms[1:])
            else:
                best = select_best_bookmark(bms)
                removed.extend([bm for bm in bms if bm != best])
            unique.append(best)

    return unique, removed


def write_org_file(bookmarks: list[Bookmark], output: Path, header: str = ""):
    """Write bookmarks to org-mode file"""
    with open(output, "w", encoding="utf-8") as f:
        # Write header
        if header:
            f.write(header)
            if not header.endswith("\n\n"):
                f.write("\n\n")

        # Write bookmarks
        for bm in bookmarks:
            f.write(bm.full_text)
            if not bm.full_text.endswith("\n"):
                f.write("\n")


@click.command("deduplicate")
@click.argument("org_file", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--output",
    "-o",
    type=click.Path(path_type=Path),
    help="Output file (default: INPUT.deduped.org)",
)
@click.option(
    "--keep-first",
    is_flag=True,
    help="Keep first occurrence instead of 'best' bookmark",
)
@click.option(
    "--dry-run",
    is_flag=True,
    help="Show what would be removed without actually removing",
)
@click.option(
    "--similar-titles",
    is_flag=True,
    help="Also find bookmarks with similar titles (slower)",
)
@click.option(
    "--similarity-threshold",
    type=float,
    default=0.85,
    help="Title similarity threshold (0-1)",
    show_default=True,
)
def deduplicate_command(
    org_file: Path,
    output: Path,
    keep_first: bool,
    dry_run: bool,
    similar_titles: bool,
    similarity_threshold: float,
):
    """Deduplicate bookmarks in org-mode file

    Finds and removes duplicate bookmarks based on normalized URLs.
    Optionally finds similar titles with fuzzy matching.
    """
    click.echo(f"📚 Reading bookmarks from {org_file}")
    bookmarks = parse_org_bookmarks(org_file)

    if not bookmarks:
        click.echo("❌ No bookmarks found!", err=True)
        raise click.Abort()

    click.echo(f"✓ Found {len(bookmarks)} total bookmarks\n")

    # Find duplicates
    click.echo("🔍 Finding duplicates...")

    # Exact URL duplicates
    exact_dupes = find_exact_duplicates(bookmarks)
    click.echo(f"  • {len(exact_dupes)} exact URL duplicates")

    # Normalized URL duplicates
    norm_dupes = find_normalized_duplicates(bookmarks)
    click.echo(f"  • {len(norm_dupes)} normalized URL duplicates")

    # Count total duplicate bookmarks
    total_dupes = sum(len(bms) - 1 for bms in norm_dupes.values())
    click.echo(f"  • {total_dupes} bookmarks will be removed\n")

    # Show sample duplicates
    if norm_dupes:
        click.echo("📋 Sample duplicates (first 5):")
        for i, (url, bms) in enumerate(list(norm_dupes.items())[:5], 1):
            click.echo(f"\n{i}. {url}")
            for bm in bms:
                tags_display = f" {bm.tags}" if bm.tags else ""
                click.echo(f"   - {bm.title[:60]}{tags_display}")

    # Similar titles
    if similar_titles:
        click.echo("\n🔍 Finding similar titles...")
        similar = find_similar_titles(bookmarks, similarity_threshold)
        click.echo(f"  • {len(similar)} pairs with similar titles\n")

        if similar:
            click.echo("📋 Sample similar titles (first 5):")
            for i, (bm1, bm2, sim) in enumerate(similar[:5], 1):
                click.echo(f"\n{i}. Similarity: {sim:.2%}")
                click.echo(f"   A: {bm1.title}")
                click.echo(f"      {bm1.url}")
                click.echo(f"   B: {bm2.title}")
                click.echo(f"      {bm2.url}")

    if dry_run:
        click.echo("\n🔍 Dry run - no changes made")
        return

    # Deduplicate
    click.echo("\n🧹 Deduplicating...")
    unique, removed = deduplicate_bookmarks(bookmarks, keep_first)

    click.echo(f"✓ Kept {len(unique)} unique bookmarks")
    click.echo(f"✓ Removed {len(removed)} duplicates")

    # Save removed bookmarks
    if removed:
        removed_file = org_file.parent / f"{org_file.stem}.removed.org"
        write_org_file(
            removed,
            removed_file,
            header="#+TITLE: Removed Duplicate Bookmarks\n"
            f"#+DATE: {Path(__file__).stat().st_mtime}\n\n"
            "* Duplicates Removed\n\n",
        )
        click.echo(f"💾 Removed bookmarks saved to: {removed_file}")

    # Write deduplicated file
    if not output:
        output = org_file.parent / f"{org_file.stem}.deduped.org"

    # Read header from original file
    with open(org_file) as f:
        content = f.read()
        header_match = re.match(
            r"(#\+TITLE:.*?\n#\+DATE:.*?\n.*?\n\*)",
            content,
            re.DOTALL | re.MULTILINE,
        )
        header = header_match.group(1)[:-1] if header_match else ""

    write_org_file(unique, output, header)

    click.echo(f"✅ Deduplicated bookmarks saved to: {output}")

    # Statistics
    duplicate_pct = (len(removed) / len(bookmarks)) * 100
    click.echo("\n📊 Statistics:")
    click.echo(f"  Original: {len(bookmarks)} bookmarks")
    click.echo(f"  Unique:   {len(unique)} bookmarks")
    click.echo(f"  Removed:  {len(removed)} duplicates ({duplicate_pct:.1f}%)")
