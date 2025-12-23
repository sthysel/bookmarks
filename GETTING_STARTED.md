# Getting Started - Firefox Bookmark Management Tool

Complete guide to convert, deduplicate, and organize your Firefox bookmarks with AI-powered tagging.

## What You're Getting

A comprehensive bookmark management tool that:

- ✅ Automatically extracts Firefox's SQLite database and compressed formats
- ✅ Smart auto-tagging based on 50+ URL patterns (GitHub, Stack Overflow, Kubernetes docs, etc.)
- ✅ Deduplicates bookmarks with intelligent URL normalization
- ✅ AI-powered organization with local LLMs (Ollama)
- ✅ Preserves your Firefox folder structure
- ✅ Generates clean Spacemacs-compatible org-mode files
- ✅ Multiple organization strategies

## Files Included

```
src/firefox_bookmark_converter/
  ├── cli.py           # All-in-one script (main entry point)
  ├── converter.py     # Core converter (JSON → org-mode)
  └── extractor.py     # Decompress Firefox format
pyproject.toml         # uv package config
README.md              # Full documentation
USAGE.sh               # Quick command reference
```

## Quick Start (5 minutes)

### 1. Download and Setup

```bash
# Create project directory
mkdir ~/firefox-bookmark-converter
cd ~/firefox-bookmark-converter

# Copy the files from your downloads here

# Test it works
uv run bookmarks --help
```

### 2. Convert Your Bookmarks

**Easiest method** (auto-detect Firefox bookmarks):

```bash
uv run bookmarks convert -o ~/bookmarks/bookmarks.org --organize-by flat
```

This will:

- Find your Firefox profile automatically
- Extract bookmarks from SQLite database (current bookmarks)
- Convert to org-mode
- Save to `~/bookmarks/bookmarks.org`
- Use "flat" organization (all in Inbox for you to sort)

**Manual method** (if auto-detect fails):

```bash
# Find your Firefox profile
ls ~/.mozilla/firefox/

# Convert specific database
uv run bookmarks convert \
    ~/.mozilla/firefox/abc123.default-release/places.sqlite \
    -o ~/bookmarks/bookmarks.org
```

### 3. Open in Spacemacs

```bash
# Create bookmarks directory if needed
mkdir -p ~/bookmarks

# Open the file
emacs ~/bookmarks/bookmarks.org
```

Or in Spacemacs: `SPC f f ~/bookmarks/bookmarks.org`

### 4. Set Up Git Tracking

```bash
cd ~/bookmarks
git init
git add bookmarks.org
git commit -m "Initial bookmark import from Firefox"
```

## Organization Strategies

### Strategy 1: Flat Import → Manual Organization (Recommended First Time)

```bash
uv run bookmarks convert --organize-by flat
```

All bookmarks go into "Inbox" heading. Then in Spacemacs:

1. Open bookmarks: `SPC f f ~/bookmarks/bookmarks.org`
2. Navigate to a bookmark
3. Add tags: `SPC m :`
4. Refile to category: `SPC m w`
5. Repeat for important bookmarks

Benefits:

- Full control over organization
- Learn your tagging system
- Process incrementally

### Strategy 2: Auto-Categorize by Firefox Folders

```bash
uv run bookmarks convert --organize-by category
```

Creates headings based on Firefox folder structure:

```org
* Work
* Personal
* Development
* Reading
```

### Strategy 3: Group by Auto-Detected Tags

```bash
uv run bookmarks convert --organize-by tag
```

Groups by primary tag (GitHub, docs, kubernetes, etc.)

### Strategy 4: Deduplicate After Import

After converting, clean up duplicates:

```bash
# See what would be removed (dry run)
bookmarks deduplicate ~/bookmarks/bookmarks.org --dry-run

# Actually deduplicate
bookmarks deduplicate ~/bookmarks/bookmarks.org -o ~/bookmarks/cleaned.org

# Find similar titles too (slower)
bookmarks deduplicate ~/bookmarks/bookmarks.org --similar-titles
```

### Strategy 5: AI-Powered Organization

Use local LLMs to suggest better tags:

```bash
# Install Ollama first: https://ollama.com
# Pull a model: ollama pull llama3.2:3b

# Suggest tags for first 20 bookmarks
bookmarks organize ~/bookmarks/bookmarks.org --limit 20 -o suggestions.json

# Review suggestions.json and apply manually
```

See [docs/LLM_ORGANIZATION.md](docs/LLM_ORGANIZATION.md) for detailed guide.

## Spacemacs Configuration

Add to `~/.spacemacs` in `dotspacemacs/user-config`:

```elisp
(defun dotspacemacs/user-config ()
  ;; ... existing config ...

  ;; org-protocol for browser capture
  (require 'org-protocol)
  (server-start)

  ;; Bookmark capture template
  (setq org-capture-templates
        '(("b" "Bookmark" entry
           (file+headline "~/bookmarks/bookmarks.org" "Inbox")
           "* [[%:link][%:description]] %^g
:PROPERTIES:
:ADDED: %U
:END:

%?%i"
           :immediate-finish t)))

  ;; Quick access to bookmarks
  (spacemacs/set-leader-keys "ab"
    (lambda () (interactive) (find-file "~/bookmarks/bookmarks.org")))

  ;; Bookmark-specific agenda view
  (add-to-list 'org-agenda-custom-commands
               '("b" "Bookmarks to review"
                 ((tags "toread"
                        ((org-agenda-overriding-header "Bookmarks to Read")))
                  (tags "important"
                        ((org-agenda-overriding-header "Important Bookmarks")))))))
```

Reload config: `SPC f e R`

## Daily Workflow

### Adding New Bookmarks

**Option 1: Browser extension** (after setup)

- Install [org-capture extension](https://github.com/sprig/org-capture-extension)
- Click extension → Bookmark captured automatically

**Option 2: Manual capture**

- In Spacemacs: `SPC a o c` → select `b` (bookmark)
- Paste URL and title
- Add tags with `C-c C-q`

### Organizing Bookmarks

Weekly 15-minute review:

```
SPC a b          → Open bookmarks
Navigate to Inbox heading
For each bookmark:
  SPC m :        → Tag it (work, learning, reference, etc.)
  SPC m w        → Refile to proper category
  SPC m z        → Add note if needed

SPC g s          → Git status (magit)
s                → Stage changes
c c              → Commit
Write message: "Weekly bookmark organization"
C-c C-c          → Finish commit
```

### Searching Bookmarks

```
SPC /               → Search in file (ripgrep)
SPC m / t           → Filter by tag
SPC m s             → Org sparse tree
SPC a o m           → Org tags match
  Type: work+kubernetes+docs

SPC s s             → swiper search (in buffer)
```

## Auto-Tagging Reference

The converter automatically adds these tags based on URL:

| Domain | Tags Added |
|--------|-----------|
| `github.com` | `github`, `code` |
| `stackoverflow.com` | `stackoverflow`, `troubleshooting`, `reference` |
| `kubernetes.io` | `kubernetes`, `devops`, `docs` |
| `docs.python.org` | `python`, `docs` |
| `archlinux.org` | `archlinux`, `linux`, `docs` |
| `home-assistant.io` | `homeassistant`, `automation`, `iot` |
| `zigbee2mqtt.io` | `zigbee`, `mqtt`, `iot` |
| `youtube.com` | `video`, `learning` |
| `reddit.com` | `reddit`, `discussion` |
| Plus 40+ more patterns... |

## Customizing Auto-Tags

Edit `src/firefox_bookmark_converter/converter.py`, find `BookmarkTagger.PATTERNS`:

```python
PATTERNS = {
    # Add your custom patterns
    r'bhp\.com': ['work', 'bhp', 'internal'],
    r'confluence\.': ['wiki', 'docs', 'work'],
    r'jira\.': ['jira', 'project', 'work'],
    r'netbox\.': ['netbox', 'ipam', 'network'],

    # Existing patterns continue...
    r'github\.com': ['github', 'code'],
    # ...
}
```

Re-run converter to apply new patterns.

## Troubleshooting

### "No bookmarks found"

```bash
# Check Firefox profile location
ls ~/.mozilla/firefox/*/places.sqlite

# Try manual path
uv run bookmarks convert ~/.mozilla/firefox/xxx.default-release/places.sqlite
```

### "lz4 module not found"

```bash
# Already in pyproject.toml, but if needed:
uv pip install lz4
```

### Tags look wrong

- Edit `BookmarkTagger.PATTERNS` in the script
- Or manually fix in Spacemacs with `SPC m :`

### Spacemacs org-capture not working

```bash
# Check server is running
emacs --eval "(server-start)"

# Check org-protocol is loaded
# In Spacemacs: M-x describe-variable RET org-protocol-protocol-alist
```

## Next Steps

1. **First week**: Capture new bookmarks via org-protocol
2. **Weekend**: Spend 1 hour organizing imported bookmarks
3. **Ongoing**: 15-minute weekly review
4. **Advanced**: Set up org-brain or org-roam for interconnected bookmarks

## Advanced: Browser Integration

Install org-capture browser extension:

**Firefox**: [org-capture extension](https://addons.mozilla.org/en-US/firefox/addon/org-capture/)

Configuration:

- Template: `b`
- Emacs path: Usually auto-detected
- Test: Click extension → Should create entry in bookmarks.org

## Support

For questions about the converter:

- Check `README.md` for detailed docs
- Examine example output in generated `bookmarks.org`
- Run with `--organize-by` different options to find what works

For Spacemacs org-mode questions:

- `, ?` in org-mode buffer shows all keybindings
- `SPC h d k` describes any keybinding
- [Spacemacs org layer docs](https://develop.spacemacs.org/layers/+emacs/org/README.html)

---

**You're all set!** Run `uv run bookmarks convert` to convert, `bookmarks deduplicate` to clean up, and `bookmarks organize` for AI-powered tagging.
