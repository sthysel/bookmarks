# Firefox to Org-mode Bookmark Converter

Converts Firefox bookmarks to Spacemacs-friendly org-mode format with smart auto-tagging.

## Features

- ✅ Parses Firefox JSON bookmark exports
- ✅ Smart URL-based tagging (detects GitHub, Stack Overflow, docs sites, etc.)
- ✅ Preserves Firefox folder structure as categories
- ✅ Deduplicates bookmarks
- ✅ Generates clean org-mode entries with properties
- ✅ Multiple organization methods (flat/category/tag)
- ✅ Spacemacs-compatible format

## Quick Start

### 1. Export Firefox Bookmarks

**Option A: Direct JSON access** (easiest)

```bash
# Find your Firefox profile directory
firefox --ProfileManager  # or go to about:support in Firefox

# Copy bookmarks.jsonlz4 (it's actually readable JSON despite the name)
cp ~/.mozilla/firefox/*.default*/bookmarks.jsonlz4 bookmarks.json
```

**Option B: HTML export then convert**

1. In Firefox: `Ctrl+Shift+O` → `Import and Backup` → `Export Bookmarks to HTML`
2. Use a tool like `firefox-html-to-json` or the Python script below

### 2. Run the Converter

```bash
# Run with uv (auto-detects Firefox bookmarks)
uv run bookmark-convert

# Or install globally
uv tool install .
bookmark-convert

# With options
uv run bookmark-convert \
    --output ~/bookmarks/bookmarks.org \
    --organize-by category

# Or specify a file
uv run bookmark-convert bookmarks.json
```

### 3. Import to Spacemacs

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

## Troubleshooting

### Firefox bookmarks.jsonlz4 is compressed

The file is actually LZ4-compressed. Try:

```bash
# Install lz4json if needed
pip install lz4

# Or use this Python snippet
python3 -c "
import lz4.block
import sys
with open('bookmarks.jsonlz4', 'rb') as f:
    f.read(8)  # skip header
    data = lz4.block.decompress(f.read())
    sys.stdout.buffer.write(data)
" > bookmarks.json
```

### Import shows 0 bookmarks

- Make sure you're using the JSON export, not HTML
- Check the JSON structure - Firefox format has nested 'children' arrays
- Try exporting via Firefox UI: `Ctrl+Shift+O` → `Import and Backup`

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
