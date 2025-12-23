# Firefox Bookmark Management Tool

Complete bookmark management solution: convert, deduplicate, and organize your Firefox bookmarks with AI-powered tagging.

## Features

- ✅ **Direct SQLite extraction** from Firefox's live database (`places.sqlite`)
- ✅ Parses Firefox JSON bookmark exports (`.jsonlz4` backups)
- ✅ Auto-detects Firefox profile and bookmarks
- ✅ Smart URL-based tagging (detects GitHub, Stack Overflow, docs sites, etc.)
- ✅ Preserves Firefox folder structure as categories
- ✅ **Deduplicates bookmarks** with smart URL normalization
- ✅ **AI-powered organization** with local LLMs (Ollama)
- ✅ Generates clean org-mode entries with properties
- ✅ Multiple organization methods (flat/category/tag)
- ✅ Spacemacs-compatible format

## Quick Start

### 1. Install and Run

**Simplest method** (auto-detects your bookmarks):

```bash
# Run directly with uv (no installation needed)
uv run bookmarks convert

# Or install as a tool
uv tool install .
bookmarks convert
```

The converter will automatically:
- Find your Firefox profile
- Extract bookmarks from `places.sqlite` (current bookmarks)
- Convert to org-mode format
- Generate auto-tags

### 2. Convert with Options

```bash
# Choose organization method
uv run bookmarks convert --organize-by flat      # All in Inbox
uv run bookmarks convert --organize-by category  # By Firefox folders (default)
uv run bookmarks convert --organize-by tag       # By auto-detected tags

# Specify output location
uv run bookmarks convert -o ~/bookmarks/bookmarks.org

# Use specific database or backup file
uv run bookmarks convert ~/.mozilla/firefox/PROFILE/places.sqlite
uv run bookmarks convert ~/.mozilla/firefox/PROFILE/bookmarkbackups/bookmarks-*.jsonlz4
```

### 3. Deduplicate Bookmarks

Remove duplicate bookmarks from your org-mode file:

```bash
# Dry run to see what would be removed
bookmarks deduplicate ~/bookmarks.org --dry-run

# Actually deduplicate
bookmarks deduplicate ~/bookmarks.org -o ~/bookmarks.deduped.org

# Also find similar titles (slower)
bookmarks deduplicate ~/bookmarks.org --similar-titles --similarity-threshold 0.9
```

### 4. Organize with AI

Use local LLMs to suggest tags and categories:

```bash
# Install Ollama first: https://ollama.com
# Pull a model: ollama pull llama3.2:3b

# Suggest tags for bookmarks
bookmarks organize ~/bookmarks.org --task suggest-tags --limit 10

# Suggest categories
bookmarks organize ~/bookmarks.org --task suggest-categories -m mistral:7b

# Generate summaries
bookmarks organize ~/bookmarks.org --task summarize -o tags.json
```

See [docs/LLM_ORGANIZATION.md](docs/LLM_ORGANIZATION.md) for detailed guide.

### 5. Manual Export (Optional)

If auto-detection fails, you can manually export:

**From SQLite database:**
```bash
# Specify your Firefox profile path
bookmarks convert ~/.mozilla/firefox/xxx.default-release/places.sqlite
```

**From Firefox UI:**
1. In Firefox: `Ctrl+Shift+O` → `Import and Backup` → `Export Bookmarks to HTML`
2. Convert HTML to JSON (external tool required)
3. Run: `bookmarks convert bookmarks.json`

### 6. Import to Spacemacs

```bash
# Move to your bookmarks directory
mv bookmarks.org ~/bookmarks/

# Open in Spacemacs
emacs ~/bookmarks/bookmarks.org
# or SPC f f ~/bookmarks/bookmarks.org
```

## Organization Methods

### `--organize-by flat` (default for first import)

All bookmarks in one "Inbox" heading - manually organize later

```org
* Inbox
** [[url][Title]] :tag1:tag2:
** [[url][Title]] :tag3:tag4:
```

### `--organize-by category`

Grouped by Firefox folder structure

```org
* Work
** [[url][Title]] :work:kubernetes:
* Personal
** [[url][Title]] :personal:learning:
```

### `--organize-by tag`

Grouped by primary auto-detected tag

```org
* Github
** [[url][repo1]] :github:code:
** [[url][repo2]] :github:code:
* Documentation
** [[url][docs]] :docs:kubernetes:
```

## Auto-Tagging Patterns

The converter automatically tags bookmarks based on URL patterns:

| Pattern             | Tags                                                |
|---------------------|-----------------------------------------------------|
| `github.com`        | `github`, `code`                                    |
| `stackoverflow.com` | `stackoverflow`, `troubleshooting`, `reference`     |
| `kubernetes.io`     | `kubernetes`, `devops`, `docs`                      |
| `archlinux.org`     | `archlinux`, `linux`, `docs`                        |
| `home-assistant.io` | `homeassistant`, `automation`, `iot`                |
| `youtube.com`       | `video`, `learning`                                 |
| Domain name         | Extracted as tag (e.g., `gitlab` from `gitlab.com`) |

See `BookmarkTagger.PATTERNS` in the code for full list.

## Output Format

Each bookmark becomes an org-mode entry:

```org
* [[https://example.com][Page Title]] :tag1:tag2:tag3:
:PROPERTIES:
:ADDED: [2024-12-23 Mon]
:CATEGORY: Work
:FIREFOX_PATH: Bookmarks Toolbar > Development > DevOps
:END:

Optional notes or description here
```

## Customizing Auto-Tags

Edit `BookmarkTagger.PATTERNS` in `src/firefox_bookmark_converter/converter.py`:

```python
PATTERNS = {
    r'your-company\.com': ['work', 'internal'],
    r'jira\.': ['jira', 'project-management'],
    # Add your patterns here
}
```

## Integration with Spacemacs

After import, use these keybindings to organize:

```
SPC a b         → Open bookmarks.org (if configured)
SPC m :         → Add/edit tags
SPC m w         → Refile to category
SPC m z         → Add notes
SPC /           → Search in file
SPC m / t       → Filter by tag
```

Set up in `dotspacemacs/user-config`:

```elisp
(spacemacs/set-leader-keys "ab"
  (lambda () (interactive) (find-file "~/bookmarks/bookmarks.org")))
```

## Workflow Recommendation

1. **Initial import**: Use `--organize-by flat` to dump everything into Inbox
2. **First pass**: Spend 30 minutes reviewing, adding custom tags with `SPC m :`
3. **Organize**: Refile important bookmarks to categories with `SPC m w`
4. **Maintenance**:
   - Use org-protocol extension for new bookmarks (captures directly to org)
   - Weekly review: tag and refile new captures
   - Git commit regularly

## How It Works

### SQLite Extraction (Recommended)

The converter directly reads Firefox's `places.sqlite` database:

1. **Auto-detects** your Firefox profile directory
2. **Copies** the database to avoid lock conflicts (Firefox keeps it open)
3. **Queries** `moz_bookmarks` and `moz_places` tables
4. **Reconstructs** the folder hierarchy
5. **Converts** to org-mode format with auto-tags

**Advantages:**
- ✅ Always up-to-date (reads current bookmarks)
- ✅ No manual export needed
- ✅ Works while Firefox is running
- ✅ Preserves complete hierarchy

See [docs/FIREFOX_SCHEMA.md](docs/FIREFOX_SCHEMA.md) for database schema details.

### Backup File Support

Also supports Firefox's automatic backup files:
- Location: `~/.mozilla/firefox/PROFILE/bookmarkbackups/`
- Format: `bookmarks-YYYY-MM-DD_*.jsonlz4`
- These are LZ4-compressed JSON exports

## All Commands

```bash
# Convert Firefox bookmarks to org-mode
bookmarks convert [INPUT] [-o OUTPUT] [--organize-by METHOD]

# Deduplicate org-mode bookmarks
bookmarks deduplicate ORG_FILE [-o OUTPUT] [--dry-run] [--similar-titles]

# Organize with AI (requires Ollama)
bookmarks organize ORG_FILE [-o OUTPUT] [-m MODEL] [--task TASK] [-n LIMIT]

# Get help
bookmarks --help
bookmarks convert --help
bookmarks deduplicate --help
bookmarks organize --help
```

## Troubleshooting

### Auto-detection not finding bookmarks

```bash
# Manually specify your profile
ls ~/.mozilla/firefox/
bookmarks convert ~/.mozilla/firefox/YOUR_PROFILE.default-release/places.sqlite

# Or use a backup file
bookmarks convert ~/.mozilla/firefox/YOUR_PROFILE.default-release/bookmarkbackups/bookmarks-*.jsonlz4
```

### Database is locked

**This is handled automatically!** The converter makes a temporary copy of `places.sqlite` to avoid conflicts.

If you still see errors:
```bash
# Close Firefox first
pkill firefox

# Or use a backup file instead
bookmarks convert ~/.mozilla/firefox/PROFILE/bookmarkbackups/bookmarks-*.jsonlz4
```

### Import shows 0 bookmarks

The converter requires either:
- `places.sqlite` database
- `.jsonlz4` backup files
- Plain JSON exports

If using JSON, check the structure has nested 'children' arrays (Firefox format).

### Tags look wrong

- Edit `BookmarkTagger.PATTERNS` to add your own patterns
- You can manually add/fix tags in Spacemacs after import with `SPC m :`

## Future Enhancements

Ideas for extending the script:

- [ ] Dead link checker (HTTP status codes)
- [ ] Favicon download
- [ ] Wayback Machine archival
- [ ] Duplicate detection with fuzzy matching
- [ ] Import from Chrome/Buku/Linkding
- [ ] Export back to Firefox-compatible format

## License

MIT - Do whatever you want with it
