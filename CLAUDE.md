# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Firefox to Org-mode Bookmark Converter - Converts Firefox bookmarks to Spacemacs-friendly org-mode format with smart auto-tagging.

**Tech Stack**: Python 3.10+, managed with `uv` (no virtualenv needed)

**Key Dependencies**:

- `lz4>=4.0.0` - For decompressing Firefox's mozLz40 bookmark format

## Common Commands

### Running the Converter

```bash
# All-in-one converter (recommended) - auto-detects Firefox bookmarks
uv run bookmark-convert -o ~/bookmarks/bookmarks.org --organize-by flat

# Convert specific file
uv run bookmark-convert ~/.mozilla/firefox/xxx.default/bookmarks.jsonlz4 -o output.org

# Organize by category or tags
uv run bookmark-convert --organize-by category -o bookmarks.org
uv run bookmark-convert --organize-by tag -o bookmarks.org
```

### Installation Options

```bash
# Run directly with uv (no installation needed)
uv run bookmark-convert

# Install as global tool
uv tool install .
bookmark-convert --organize-by flat -o ~/bookmarks/bookmarks.org
```

### Organization Methods

- `--organize-by flat` - All bookmarks in single "Inbox" heading (recommended for first import)
- `--organize-by category` - Group by Firefox folder structure (default)
- `--organize-by tag` - Group by primary auto-detected tag

## Code Architecture

### Package Structure (src/ layout)

```
src/firefox_bookmark_converter/
├── __init__.py      # Package metadata and public API exports
├── cli.py           # Main entry point (bookmark-convert command)
├── converter.py     # Core conversion logic
└── extractor.py     # Firefox format handler
```

### Three-Module Design

1. **`extractor.py`** - Firefox format handler
   - Decompresses Firefox's proprietary mozLz40 format (LZ4 with 8-byte header)
   - Auto-detects bookmark location on Linux (`~/.mozilla/firefox/`) and macOS
   - Functions: `extract_jsonlz4()`, `find_firefox_bookmarks()`
   - Can be imported: `from firefox_bookmark_converter.extractor import find_firefox_bookmarks`

2. **`converter.py`** - Core conversion logic
   - **`Bookmark` dataclass**: Represents a single bookmark with URL, title, tags, category, folder path
   - **`BookmarkTagger`**: Pattern-based URL tagger (50+ patterns for common sites)
   - **`FirefoxBookmarkParser`**: Recursively traverses Firefox's nested JSON tree structure
   - **`OrgFileGenerator`**: Writes org-mode format with properties drawer, tags, categories
   - Import: `from firefox_bookmark_converter.converter import FirefoxBookmarkParser, OrgFileGenerator`

3. **`cli.py`** - Orchestrator script (main entry point)
   - Auto-detects Firefox bookmarks if no input provided
   - Handles both `.jsonlz4` (compressed) and `.json` formats
   - Uses temp files for decompression, cleans up automatically
   - Provides user-friendly output with emojis and next steps
   - Entry point: `firefox_bookmark_converter.cli:main`

### Data Flow

```
Firefox bookmarks.jsonlz4
    ↓ (extractor.py: extract_jsonlz4)
Decompressed JSON
    ↓ (converter.py: FirefoxBookmarkParser)
List[Bookmark] with auto-tags
    ↓ (converter.py: OrgFileGenerator)
Org-mode file with properties
```

### Firefox JSON Structure

Firefox bookmarks are stored as a recursive tree:

```python
{
  "type": "text/x-moz-place-container",  # Folder
  "children": [
    {
      "type": "text/x-moz-place",  # Bookmark
      "uri": "https://example.com",
      "title": "Example",
      "dateAdded": 1234567890000000  # Microseconds since epoch
    }
  ]
}
```

Parser recursively walks this tree, building `folder_path` list as it descends.

### Auto-Tagging System

`BookmarkTagger.PATTERNS` is a dict mapping regex patterns to tag lists:

```python
PATTERNS = {
    r'github\.com': ['github', 'code'],
    r'stackoverflow\.com': ['stackoverflow', 'troubleshooting', 'reference'],
    # 50+ more patterns...
}
```

Additional domain-based tag extracted from netloc (e.g., "kubernetes" from kubernetes.io).

### Org-mode Output Format

Each bookmark becomes:

```org
* [[URL][Title]] :tag1:tag2:tag3:
:PROPERTIES:
:ADDED: [2024-12-23 Mon]
:CATEGORY: Work
:FIREFOX_PATH: Bookmarks Toolbar > Development
:END:

Optional notes
```

## Customization

### Adding New Auto-Tag Patterns

Edit `BookmarkTagger.PATTERNS` in `src/firefox_bookmark_converter/converter.py`:

```python
PATTERNS = {
    r'your-company\.com': ['work', 'internal'],
    r'jira\.': ['jira', 'project-management'],
    # Existing patterns...
}
```

### Modifying Org-mode Format

Key method: `Bookmark.to_org_entry()` in src/firefox_bookmark_converter/converter.py:27-49

### Changing Deduplication Logic

Currently uses simple URL set in `FirefoxBookmarkParser.seen_urls`. For fuzzy matching, modify `_parse_node()` method.

### Using as a Library

The package can be imported and used programmatically:

```python
from firefox_bookmark_converter import (
    find_firefox_bookmarks,
    extract_jsonlz4,
    FirefoxBookmarkParser,
    OrgFileGenerator
)

# Auto-detect and extract
bookmark_file = find_firefox_bookmarks()
json_file = Path("bookmarks.json")
extract_jsonlz4(bookmark_file, json_file)

# Parse and convert
parser = FirefoxBookmarkParser(json_file)
bookmarks = parser.parse()

generator = OrgFileGenerator(bookmarks)
generator.generate(Path("output.org"), organize_by="category")
```

## File Locations

Firefox bookmark locations by platform:

- **Linux**: `~/.mozilla/firefox/PROFILE.default*/bookmarks.jsonlz4`
- **macOS**: `~/Library/Application Support/Firefox/Profiles/PROFILE.default*/bookmarks.jsonlz4`

Auto-detection logic in `find_firefox_bookmarks()` at src/firefox_bookmark_converter/extractor.py:47-67.
