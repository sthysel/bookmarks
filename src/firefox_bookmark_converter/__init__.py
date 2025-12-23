"""
Firefox to Org-mode Bookmark Converter

Converts Firefox bookmarks to Spacemacs-friendly org-mode format with smart auto-tagging.
"""

__version__ = "0.1.0"

# Public API exports
from firefox_bookmark_converter.converter import (
    Bookmark,
    BookmarkTagger,
    FirefoxBookmarkParser,
    OrgFileGenerator,
)
from firefox_bookmark_converter.extractor import (
    extract_jsonlz4,
    find_firefox_bookmarks,
)

__all__ = [
    "Bookmark",
    "BookmarkTagger",
    "FirefoxBookmarkParser",
    "OrgFileGenerator",
    "extract_jsonlz4",
    "find_firefox_bookmarks",
]
