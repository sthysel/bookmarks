# Firefox Places SQLite Schema Reference

Documentation of Firefox's `places.sqlite` database schema for bookmark extraction.

## Overview

Firefox stores bookmarks, history, and other browsing data in `places.sqlite`, a SQLite database located in the Firefox profile directory.

**Database Location:**
- **Linux**: `~/.mozilla/firefox/PROFILE.default*/places.sqlite`
- **macOS**: `~/Library/Application Support/Firefox/Profiles/PROFILE.default*/places.sqlite`
- **Windows**: `%APPDATA%\Mozilla\Firefox\Profiles\PROFILE.default*\places.sqlite`

## Key Tables

### `moz_bookmarks`

Stores the bookmark hierarchy and metadata.

```sql
CREATE TABLE moz_bookmarks (
  id INTEGER PRIMARY KEY,
  type INTEGER,                    -- 1=bookmark, 2=folder, 3=separator
  fk INTEGER DEFAULT NULL,         -- Foreign key to moz_places.id
  parent INTEGER,                  -- Parent folder ID
  position INTEGER,                -- Position within parent folder
  title LONGVARCHAR,               -- Bookmark/folder title
  keyword_id INTEGER,              -- Keyword ID for quick searches
  folder_type TEXT,                -- Special folder types
  dateAdded INTEGER,               -- Timestamp in microseconds
  lastModified INTEGER,            -- Timestamp in microseconds
  guid TEXT,                       -- Global unique identifier
  syncStatus INTEGER NOT NULL DEFAULT 0,
  syncChangeCounter INTEGER NOT NULL DEFAULT 1
);
```

**Indexes:**
- `moz_bookmarks_itemindex` on (fk, type)
- `moz_bookmarks_parentindex` on (parent, position)
- `moz_bookmarks_itemlastmodifiedindex` on (fk, lastModified)
- `moz_bookmarks_dateaddedindex` on (dateAdded)
- `moz_bookmarks_guid_uniqueindex` on (guid) UNIQUE

### `moz_places`

Stores URLs and associated metadata.

```sql
CREATE TABLE moz_places (
  id INTEGER PRIMARY KEY,
  url LONGVARCHAR,                 -- Full URL
  title LONGVARCHAR,               -- Page title
  rev_host LONGVARCHAR,            -- Reversed hostname for indexing
  visit_count INTEGER DEFAULT 0,
  hidden INTEGER DEFAULT 0 NOT NULL,
  typed INTEGER DEFAULT 0 NOT NULL,
  frecency INTEGER DEFAULT -1 NOT NULL,  -- Frequency + recency score
  last_visit_date INTEGER,
  guid TEXT,
  foreign_count INTEGER DEFAULT 0 NOT NULL,
  url_hash INTEGER DEFAULT 0 NOT NULL,
  description TEXT,
  preview_image_url TEXT,
  site_name TEXT,
  origin_id INTEGER REFERENCES moz_origins(id),
  recalc_frecency INTEGER NOT NULL DEFAULT 0,
  alt_frecency INTEGER,
  recalc_alt_frecency INTEGER NOT NULL DEFAULT 0
);
```

**Indexes:**
- `moz_places_url_hashindex` on (url_hash)
- `moz_places_hostindex` on (rev_host)
- `moz_places_visitcount` on (visit_count)
- `moz_places_frecencyindex` on (frecency)
- `moz_places_lastvisitdateindex` on (last_visit_date)
- `moz_places_guid_uniqueindex` on (guid) UNIQUE
- `moz_places_originidindex` on (origin_id)
- `moz_places_altfrecencyindex` on (alt_frecency)

## Bookmark Types

| Type | Description    | Count (typical) |
|------|----------------|-----------------|
| `1`  | Bookmark (URL) | ~17,000+        |
| `2`  | Folder         | ~200            |
| `3`  | Separator      | ~2-5            |

## Extracting Bookmarks

### Basic Query

```sql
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
ORDER BY b.parent, b.position;
```

### With Hierarchy

To build the folder hierarchy, you need to:
1. Fetch all bookmarks with the query above
2. Build a tree structure by linking `parent` to `id`
3. Root folders typically have `parent = 0` or `parent = 1`

### Special Folders

Common root folders:
- **Bookmarks Menu** (`parent = 1 or 2`)
- **Bookmarks Toolbar** (`parent = 3 or 4`)
- **Unfiled Bookmarks** (other bookmarks)
- **Tags** (virtual folders for tags)

## Timestamp Format

Firefox uses **microseconds since Unix epoch**:

```python
# Convert to Python datetime
timestamp_us = row['dateAdded']
timestamp_s = timestamp_us / 1000000
dt = datetime.fromtimestamp(timestamp_s)
```

## JSON Export Format

Firefox's backup format (`.jsonlz4`) uses this structure:

```json
{
  "title": "Folder Name",
  "type": "text/x-moz-place-container",
  "children": [
    {
      "type": "text/x-moz-place",
      "uri": "https://example.com",
      "title": "Example Bookmark",
      "dateAdded": 1234567890000000,
      "lastModified": 1234567890000000
    }
  ]
}
```

## Important Notes

### Database Locking

⚠️ **Firefox locks `places.sqlite` while running!**

**Solutions:**
1. Close Firefox before reading
2. Make a temporary copy: `cp places.sqlite /tmp/places_copy.sqlite`
3. Use read-only mode: `sqlite3 -readonly places.sqlite` (still may fail)

**Our Implementation:**
```python
# Copy to temp location first
import shutil, tempfile
temp_db = tempfile.NamedTemporaryFile(suffix=".sqlite", delete=False)
shutil.copy2(db_path, temp_db.name)
conn = sqlite3.connect(temp_db.name)
```

### Character Encoding

- SQLite stores text as UTF-8
- Always use `encoding='utf-8'` when writing JSON output
- Some bookmark titles may contain emoji or special characters

### Performance

- Database size: typically 50-100MB
- Query time: ~1-2 seconds for 10,000+ bookmarks
- Use indexes when querying by `parent`, `dateAdded`, or `fk`

## Example: Full Extraction

```python
import sqlite3
import json
from pathlib import Path

def extract_bookmarks(db_path: Path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            b.id, b.type, b.parent, b.position,
            b.title, b.dateAdded, b.lastModified,
            p.url
        FROM moz_bookmarks b
        LEFT JOIN moz_places p ON b.fk = p.id
        ORDER BY b.parent, b.position
    """)

    bookmarks = {}
    for row in cursor:
        bookmark_id = row['id']
        bookmarks[bookmark_id] = {
            'id': bookmark_id,
            'type': 'text/x-moz-place' if row['type'] == 1
                    else 'text/x-moz-place-container',
            'title': row['title'] or '',
            'dateAdded': row['dateAdded'],
            'lastModified': row['lastModified'],
            'children': []
        }
        if row['url']:
            bookmarks[bookmark_id]['uri'] = row['url']

    # Build tree structure
    for bookmark in bookmarks.values():
        parent_id = bookmark.get('parent')
        if parent_id and parent_id in bookmarks:
            bookmarks[parent_id]['children'].append(bookmark)

    conn.close()
    return bookmarks
```

## References

- [Mozilla Source: Places Database](https://searchfox.org/mozilla-central/source/toolkit/components/places)
- [Firefox Places Documentation](https://wiki.mozilla.org/Places)
- [SQLite Documentation](https://www.sqlite.org/docs.html)

## Schema Version

This schema is from **Firefox 133** (December 2025). Schema may change in future versions.

Check current schema version:
```sql
SELECT * FROM moz_meta WHERE key = 'version';
```
