# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Firefox Bookmark Management Tool - Complete bookmark management solution: convert, deduplicate, and organize your Firefox bookmarks with AI-powered tagging.

**Tech Stack**: Python 3.10+, managed with `uv` (no virtualenv needed), click for CLI

**Key Dependencies**:

- `lz4>=4.0.0` - For decompressing Firefox's mozLz40 bookmark format
- `click>=8.0.0` - For multi-command CLI interface

## Common Commands

### All Commands (Multi-Command CLI)

The tool provides three main commands via a unified `bookmarks` CLI:

```bash
# View all available commands
bookmarks --help

# Get help for specific command
bookmarks convert --help
bookmarks deduplicate --help
bookmarks organize --help
```

### Convert Command

```bash
# Auto-detect and convert Firefox bookmarks
uv run bookmarks convert -o ~/bookmarks/bookmarks.org --organize-by flat

# Convert specific SQLite database (current bookmarks)
uv run bookmarks convert ~/.mozilla/firefox/xxx.default-release/places.sqlite -o output.org

# Convert backup file
uv run bookmarks convert ~/.mozilla/firefox/xxx.default/bookmarkbackups/bookmarks-*.jsonlz4

# Organize by category or tags
uv run bookmarks convert --organize-by category -o bookmarks.org
uv run bookmarks convert --organize-by tag -o bookmarks.org
```

### Deduplicate Command

```bash
# Dry run to see what would be removed
bookmarks deduplicate ~/bookmarks.org --dry-run

# Actually deduplicate
bookmarks deduplicate ~/bookmarks.org -o ~/bookmarks/cleaned.org

# Find similar titles (slower)
bookmarks deduplicate ~/bookmarks.org --similar-titles --similarity-threshold 0.9
```

### Organize Command (Requires Ollama)

```bash
# Suggest tags using local LLM
bookmarks organize ~/bookmarks.org --task suggest-tags --limit 10

# Suggest categories
bookmarks organize ~/bookmarks.org --task suggest-categories -m mistral:7b

# Generate summaries
bookmarks organize ~/bookmarks.org --task summarize -o tags.json
```

### Installation Options

```bash
# Run directly with uv (no installation needed)
uv run bookmarks convert

# Install as global tool
uv tool install .
bookmarks convert --organize-by flat -o ~/bookmarks/bookmarks.org
bookmarks deduplicate ~/bookmarks.org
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
├── cli.py           # Main CLI entry point (click.Group with subcommands)
├── converter.py     # Core conversion logic
├── extractor.py     # Firefox format handler (SQLite + JSONLZ4)
├── deduplicate.py   # Bookmark deduplication logic
└── organize.py      # LLM-powered organization
```

### Module Design

1. **`extractor.py`** - Firefox format handler
   - Extracts from Firefox's SQLite database (`places.sqlite`) - RECOMMENDED
   - Decompresses Firefox's mozLz40 format (LZ4 with 8-byte header) for backups
   - Auto-detects bookmark location on Linux (`~/.mozilla/firefox/`) and macOS
   - Functions: `extract_from_places_sqlite()`, `extract_jsonlz4()`, `find_firefox_bookmarks()`
   - Import: `from firefox_bookmark_converter.extractor import find_firefox_bookmarks`

2. **`converter.py`** - Core conversion logic
   - **`Bookmark` dataclass**: Represents a single bookmark with URL, title, tags, category, folder path
   - **`BookmarkTagger`**: Pattern-based URL tagger (50+ patterns for common sites)
   - **`FirefoxBookmarkParser`**: Recursively traverses Firefox's nested JSON tree structure
   - **`OrgFileGenerator`**: Writes org-mode format with properties drawer, tags, categories
   - Import: `from firefox_bookmark_converter.converter import FirefoxBookmarkParser, OrgFileGenerator`

3. **`deduplicate.py`** - Deduplication logic
   - **`Bookmark` class**: Org-mode bookmark representation with URL normalization
   - **URL normalization**: Removes protocol, www, trailing slashes, query params, fragments
   - **Fuzzy title matching**: Uses `SequenceMatcher` for similar title detection
   - **Smart selection**: Keeps "best" bookmark based on tags, title length, properties
   - Command: `@click.command("deduplicate")` with function `deduplicate_command()`

4. **`organize.py`** - LLM-powered organization
   - **Ollama integration**: Calls local LLM via subprocess
   - **Tasks**: suggest-tags, suggest-categories, summarize, all
   - **Output**: JSON file with suggestions for manual review
   - **Models**: Supports any Ollama model (llama3.2:3b, mistral:7b, etc.)
   - Command: `@click.command("organize")` with function `organize_command()`

5. **`cli.py`** - Multi-command CLI (main entry point)
   - **Click Group pattern**: `@click.group()` with three subcommands
   - **Subcommands**:
     - `convert`: Firefox to org-mode conversion
     - `deduplicate`: Remove duplicate bookmarks
     - `organize`: AI-powered tagging (requires Ollama)
   - Entry point: `firefox_bookmark_converter.cli:cli`
   - Registers commands: `cli.add_command(deduplicate_command)`, `cli.add_command(organize_command)`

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
