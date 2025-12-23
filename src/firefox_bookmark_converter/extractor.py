#!/usr/bin/env python3
"""
Extract Firefox bookmarks.jsonlz4 to JSON

Firefox stores bookmarks in a Mozilla-specific LZ4 format or SQLite database.
This script extracts them to standard JSON.
"""

import json
import sqlite3
import sys
from pathlib import Path


def extract_jsonlz4(input_path: Path, output_path: Path):
    """Extract Mozilla LZ4 JSON format"""
    try:
        import lz4.block
    except ImportError:
        print("Error: lz4 package not found")
        print("Install with: pip install lz4")
        print("Or: uv pip install lz4")
        return 1

    with open(input_path, "rb") as f:
        # Mozilla LZ4 format has 8-byte header
        magic = f.read(8)
        if magic != b"mozLz40\0":
            print("Warning: File doesn't have expected mozLz40 header")
            print(f"Got: {magic!r}")
            print("Trying to decompress anyway...")

        # Rest is LZ4 compressed JSON
        compressed = f.read()

    try:
        decompressed = lz4.block.decompress(compressed)
    except Exception as e:
        print(f"Error decompressing: {e}")
        return 1

    with open(output_path, "wb") as f:
        f.write(decompressed)

    print(f"✓ Extracted to: {output_path}")
    return 0


def extract_from_places_sqlite(db_path: Path, output_path: Path):
    """Extract bookmarks from Firefox places.sqlite database"""
    import shutil
    import tempfile

    # Copy database to temp location (Firefox locks the original)
    temp_db = tempfile.NamedTemporaryFile(mode="wb", suffix=".sqlite", delete=False)
    temp_db.close()
    temp_db_path = Path(temp_db.name)

    try:
        shutil.copy2(db_path, temp_db_path)
        conn = sqlite3.connect(temp_db_path)
        conn.row_factory = sqlite3.Row
    except Exception as e:
        temp_db_path.unlink(missing_ok=True)
        print(f"Error copying database: {e}")
        return 1

    try:
        # Query bookmarks with their URLs and hierarchy
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT
                b.id,
                b.type,
                b.parent,
                b.position,
                b.title,
                b.dateAdded,
                b.lastModified,
                p.url
            FROM moz_bookmarks b
            LEFT JOIN moz_places p ON b.fk = p.id
            ORDER BY b.parent, b.position
        """
        )

        bookmarks = {}
        for row in cursor:
            bookmark_id = row["id"]
            bookmarks[bookmark_id] = {
                "id": bookmark_id,
                "type": "text/x-moz-place" if row["type"] == 1 else "text/x-moz-place-container",
                "parent": row["parent"],
                "title": row["title"] or "",
                "dateAdded": row["dateAdded"],
                "lastModified": row["lastModified"],
                "children": [],
            }
            if row["url"]:
                bookmarks[bookmark_id]["uri"] = row["url"]

        # Build tree structure
        root_items = []
        for bookmark in bookmarks.values():
            parent_id = bookmark["parent"]
            if parent_id and parent_id in bookmarks:
                bookmarks[parent_id]["children"].append(bookmark)
            elif parent_id == 0 or parent_id == 1:  # Root folders
                root_items.append(bookmark)

        # Find the bookmarks menu root (usually has title "Bookmarks Menu" or empty)
        bookmarks_root = None
        for item in root_items:
            if item.get("title") in ("", "Bookmarks Menu", "menu"):
                bookmarks_root = item
                break

        if not bookmarks_root:
            bookmarks_root = {
                "title": "root",
                "type": "text/x-moz-place-container",
                "children": root_items,
            }

        # Write to JSON
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(bookmarks_root, f, indent=2, ensure_ascii=False)

        print(f"✓ Extracted {len(bookmarks)} items to: {output_path}")
        return 0

    finally:
        conn.close()
        temp_db_path.unlink(missing_ok=True)


def find_firefox_bookmarks():
    """Try to locate Firefox bookmarks automatically

    Returns the most recent profile's bookmarks (places.sqlite or backup .jsonlz4)
    """
    home = Path.home()

    # Try common locations
    possible_paths = [
        home / ".mozilla/firefox",  # Linux
        home / "Library/Application Support/Firefox/Profiles",  # macOS
    ]

    for base in possible_paths:
        if not base.exists():
            continue

        # Find the most recently used profile (by modification time)
        profiles = sorted(
            [p for p in base.iterdir() if p.is_dir() and "default" in p.name.lower()],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )

        for profile in profiles:
            # First try places.sqlite (current bookmarks)
            places_db = profile / "places.sqlite"
            if places_db.exists():
                return places_db

            # Fall back to jsonlz4 backups
            bookmark_file = profile / "bookmarks.jsonlz4"
            if bookmark_file.exists():
                return bookmark_file

            # Try backup directory
            backup_dir = profile / "bookmarkbackups"
            if backup_dir.exists():
                backups = sorted(backup_dir.glob("bookmarks-*.jsonlz4"), reverse=True)
                if backups:
                    return backups[0]

    return None


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Extract Firefox bookmarks.jsonlz4 to JSON")
    parser.add_argument(
        "input",
        nargs="?",
        type=Path,
        help="Path to bookmarks.jsonlz4 (auto-detected if not provided)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("bookmarks.json"),
        help="Output JSON file (default: bookmarks.json)",
    )

    args = parser.parse_args()

    # Auto-detect if no input provided
    input_path = args.input
    if not input_path:
        print("Auto-detecting Firefox bookmarks...")
        input_path = find_firefox_bookmarks()
        if not input_path:
            print("Error: Could not find Firefox bookmarks automatically")
            print("Please provide the path manually:")
            print(
                "  extract_firefox_bookmarks.py ~/.mozilla/firefox/PROFILE.default/bookmarks.jsonlz4"
            )
            return 1
        print(f"Found: {input_path}")

    if not input_path.exists():
        print(f"Error: Input file not found: {input_path}")
        return 1

    return extract_jsonlz4(input_path, args.output)


if __name__ == "__main__":
    sys.exit(main())
