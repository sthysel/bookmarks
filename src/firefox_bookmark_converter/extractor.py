#!/usr/bin/env python3
"""
Extract Firefox bookmarks.jsonlz4 to JSON

Firefox stores bookmarks in a Mozilla-specific LZ4 format.
This script extracts them to standard JSON.
"""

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


def find_firefox_bookmarks():
    """Try to locate Firefox bookmarks automatically"""
    home = Path.home()

    # Try common locations
    possible_paths = [
        home / ".mozilla/firefox",  # Linux
        home / "Library/Application Support/Firefox/Profiles",  # macOS
    ]

    for base in possible_paths:
        if not base.exists():
            continue

        # Find profile directories
        for profile in base.glob("*.default*"):
            bookmark_file = profile / "bookmarks.jsonlz4"
            if bookmark_file.exists():
                return bookmark_file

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
