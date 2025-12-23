#!/usr/bin/env python3
"""
All-in-one Firefox to Org-mode converter

Handles both extraction from Firefox's compressed format
and conversion to org-mode in a single command.
"""

import tempfile
from pathlib import Path

import click


@click.command()
@click.argument(
    "input",
    type=click.Path(path_type=Path),
    required=False,
)
@click.option(
    "-o",
    "--output",
    type=click.Path(path_type=Path),
    default="bookmarks.org",
    help="Output org-mode file",
    show_default=True,
)
@click.option(
    "--organize-by",
    type=click.Choice(["flat", "category", "tag"], case_sensitive=False),
    default="category",
    help="Organization method",
    show_default=True,
)
def main(input, output, organize_by):
    """Convert Firefox bookmarks to org-mode format.

    INPUT is the Firefox bookmarks file (.jsonlz4 or .json).
    If not provided, will auto-detect from Firefox profile.
    """
    # Step 1: Find/extract bookmarks
    input_path = input

    # Auto-detect Firefox bookmarks
    if not input_path:
        click.echo("🔍 Auto-detecting Firefox bookmarks...")
        from firefox_bookmark_converter.extractor import find_firefox_bookmarks

        input_path = find_firefox_bookmarks()
        if not input_path:
            click.echo("❌ Could not find Firefox bookmarks automatically", err=True)
            click.echo("\nPlease provide the path manually:", err=True)
            click.echo(
                "  bookmark-convert ~/.mozilla/firefox/PROFILE.default/bookmarks.jsonlz4", err=True
            )
            click.echo("\nOr export from Firefox:", err=True)
            click.echo("  1. Open Firefox: Ctrl+Shift+O", err=True)
            click.echo("  2. Import and Backup → Export Bookmarks to HTML", err=True)
            click.echo("  3. Use the HTML file with this script", err=True)
            raise click.Abort()
        click.echo(f"✓ Found: {input_path}")

    if not input_path.exists():
        click.echo(f"❌ Error: Input file not found: {input_path}", err=True)
        raise click.Abort()

    # Check if we need to decompress
    json_path = input_path
    temp_json = None

    if input_path.suffix == ".jsonlz4" or input_path.name.endswith(".jsonlz4"):
        click.echo("📦 Extracting compressed Firefox bookmarks...")
        from firefox_bookmark_converter.extractor import extract_jsonlz4

        # Create temp file for JSON
        temp_json = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False)
        temp_json.close()
        json_path = Path(temp_json.name)

        result = extract_jsonlz4(input_path, json_path)
        if result != 0:
            json_path.unlink()
            raise click.Abort()

    # Step 2: Convert to org-mode
    click.echo("🔄 Converting to org-mode format...")
    from firefox_bookmark_converter.converter import FirefoxBookmarkParser, OrgFileGenerator

    try:
        parser_obj = FirefoxBookmarkParser(json_path)
        bookmarks = parser_obj.parse()

        if not bookmarks:
            click.echo("⚠️  Warning: No bookmarks found!", err=True)
            click.echo("Check if the file format is correct.", err=True)
            raise click.Abort()

        click.echo(f"✓ Found {len(bookmarks)} bookmarks")
        click.echo("📝 Generating org-mode file...")

        generator = OrgFileGenerator(bookmarks)
        generator.generate(output, organize_by=organize_by)

        click.echo("\n✅ Conversion complete!")
        click.echo(f"\n📄 Output: {output.absolute()}")
        click.echo(f"📊 Total bookmarks: {len(bookmarks)}")

        # Count tags
        all_tags = set()
        for b in bookmarks:
            all_tags.update(b.tags)
        click.echo(f"🏷️  Unique tags: {len(all_tags)}")

        click.echo("\n📖 Next steps:")
        click.echo(f"  1. Open in Spacemacs: emacs {output}")
        click.echo("  2. Or: SPC f f " + str(output))
        click.echo("  3. Organize with: SPC m : (tags) and SPC m w (refile)")
        click.echo("  4. Set up git: cd ~/bookmarks && git init && git add bookmarks.org")

    finally:
        # Clean up temp file
        if temp_json and json_path.exists():
            json_path.unlink()


if __name__ == "__main__":
    main()
