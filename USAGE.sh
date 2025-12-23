#!/bin/bash
# Quick usage examples for the bookmark converter

set -e

echo "Firefox to Org-mode Bookmark Converter"
echo "======================================="
echo ""

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    echo "❌ uv not found. Install with:"
    echo "   curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

echo "Installation complete!"
echo ""
echo "Usage Examples:"
echo "==============="
echo ""
echo "1. Auto-detect and convert Firefox bookmarks:"
echo "   uv run bookmark-convert"
echo ""
echo "2. Convert specific file:"
echo "   uv run bookmark-convert ~/.mozilla/firefox/xxx.default/bookmarks.jsonlz4"
echo ""
echo "3. Organize as flat inbox (easier for manual sorting):"
echo "   uv run bookmark-convert --organize-by flat"
echo ""
echo "4. Organize by tags:"
echo "   uv run bookmark-convert --organize-by tag -o ~/bookmarks/bookmarks.org"
echo ""
echo "5. Install globally and use from anywhere:"
echo "   uv tool install ."
echo "   bookmark-convert --organize-by flat -o ~/bookmarks/bookmarks.org"
echo ""
echo "Quick Start:"
echo "============"
echo "Run this now:"
echo ""
echo "  uv run bookmark-convert -o ~/bookmarks/bookmarks.org --organize-by flat"
echo ""
echo "Then open in Spacemacs:"
echo "  emacs ~/bookmarks/bookmarks.org"
echo ""
