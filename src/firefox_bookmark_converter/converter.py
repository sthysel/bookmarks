#!/usr/bin/env python3
"""
Firefox Bookmark to Org-mode Converter
Converts Firefox bookmarks.json to Spacemacs-friendly org-mode format
"""

import json
import re
from datetime import datetime
from pathlib import Path
from typing import List, Set, Dict, Optional
from urllib.parse import urlparse
from dataclasses import dataclass, field


@dataclass
class Bookmark:
    """Represents a single bookmark entry"""
    url: str
    title: str
    added: datetime
    tags: Set[str] = field(default_factory=set)
    category: str = ""
    notes: str = ""
    folder_path: List[str] = field(default_factory=list)

    def to_org_entry(self) -> str:
        """Convert bookmark to org-mode entry format"""
        # Clean title for org link
        clean_title = self.title.strip() or "Untitled"

        # Format tags
        tag_str = ":" + ":".join(sorted(self.tags)) + ":" if self.tags else ""

        # Build org entry
        entry = f"* [[{self.url}][{clean_title}]] {tag_str}\n"
        entry += ":PROPERTIES:\n"
        entry += f":ADDED: [{self.added.strftime('%Y-%m-%d %a')}]\n"
        if self.category:
            entry += f":CATEGORY: {self.category}\n"
        if self.folder_path:
            entry += f":FIREFOX_PATH: {' > '.join(self.folder_path)}\n"
        entry += ":END:\n"

        if self.notes:
            entry += f"\n{self.notes}\n"

        entry += "\n"
        return entry


class BookmarkTagger:
    """Smart tagging based on URL patterns"""

    # URL pattern -> tags mapping
    PATTERNS = {
        # Code & Development
        r'github\.com': ['github', 'code'],
        r'gitlab\.com': ['gitlab', 'code'],
        r'stackoverflow\.com': ['stackoverflow', 'troubleshooting', 'reference'],
        r'stackexchange\.com': ['stackexchange', 'reference'],

        # Documentation
        r'docs\.|documentation\.': ['docs'],
        r'readthedocs\.': ['docs'],
        r'/docs/|/documentation/': ['docs'],
        r'man\d?\.': ['manpage', 'docs'],

        # Learning
        r'youtube\.com|youtu\.be': ['video', 'learning'],
        r'coursera\.org|udemy\.com|pluralsight\.com': ['course', 'learning'],
        r'medium\.com|dev\.to|hackernoon\.com': ['article', 'learning'],

        # Tools & Infrastructure
        r'kubernetes\.io|k8s\.io': ['kubernetes', 'devops', 'docs'],
        r'docker\.com|docker\.io': ['docker', 'devops'],
        r'ansible\.com': ['ansible', 'automation', 'devops'],
        r'terraform\.io': ['terraform', 'iac', 'devops'],
        r'nvidia\.com': ['nvidia', 'gpu'],
        r'aws\.amazon\.com': ['aws', 'cloud'],
        r'azure\.microsoft\.com': ['azure', 'cloud'],
        r'cloud\.google\.com': ['gcp', 'cloud'],

        # Networking
        r'cisco\.com': ['cisco', 'networking'],
        r'juniper\.net': ['juniper', 'networking'],
        r'mikrotik\.com': ['mikrotik', 'networking'],

        # Linux & System Admin
        r'archlinux\.org|wiki\.archlinux\.org': ['archlinux', 'linux', 'docs'],
        r'kernel\.org': ['linux', 'kernel'],
        r'systemd\.io': ['systemd', 'linux'],

        # Programming Languages
        r'python\.org|pypi\.org|docs\.python\.org': ['python', 'docs'],
        r'rust-lang\.org|doc\.rust-lang\.org': ['rust', 'docs'],
        r'golang\.org|go\.dev': ['golang', 'docs'],
        r'nodejs\.org': ['nodejs', 'javascript', 'docs'],

        # Home Automation
        r'home-assistant\.io': ['homeassistant', 'automation', 'iot'],
        r'zigbee2mqtt\.io': ['zigbee', 'mqtt', 'iot'],
        r'esphome\.io': ['esphome', 'esp32', 'iot'],

        # Package Management
        r'npmjs\.com|npm\.': ['npm', 'javascript'],
        r'crates\.io': ['rust', 'cargo'],
        r'pypi\.org': ['python', 'pip'],

        # Security
        r'cve\.org|nvd\.nist\.gov': ['security', 'cve'],
        r'owasp\.org': ['security', 'appsec'],

        # News & Blogs
        r'arstechnica\.com|theregister\.com|lwn\.net': ['news', 'tech'],
        r'reddit\.com': ['reddit', 'discussion'],
        r'news\.ycombinator\.com': ['hackernews', 'discussion'],
    }

    @classmethod
    def tag_url(cls, url: str) -> Set[str]:
        """Generate tags based on URL patterns"""
        tags = set()
        url_lower = url.lower()

        for pattern, pattern_tags in cls.PATTERNS.items():
            if re.search(pattern, url_lower):
                tags.update(pattern_tags)

        # Add domain-based tag
        try:
            domain = urlparse(url).netloc
            # Remove www. and common subdomains
            domain = re.sub(r'^(www\.|docs\.|blog\.)', '', domain)
            # Take first part of domain as tag (e.g., 'github' from 'github.com')
            domain_tag = domain.split('.')[0]
            if len(domain_tag) > 2:  # Avoid short meaningless tags
                tags.add(domain_tag)
        except:
            pass

        return tags


class FirefoxBookmarkParser:
    """Parse Firefox bookmarks JSON format"""

    def __init__(self, json_path: Path):
        self.json_path = json_path
        self.bookmarks: List[Bookmark] = []
        self.seen_urls: Set[str] = set()

    def parse(self) -> List[Bookmark]:
        """Parse Firefox bookmarks JSON and return list of Bookmarks"""
        with open(self.json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Firefox bookmarks are nested in a tree structure
        self._parse_node(data, [])

        return self.bookmarks

    def _parse_node(self, node: Dict, folder_path: List[str]):
        """Recursively parse bookmark tree nodes"""
        node_type = node.get('type')

        if node_type == 'text/x-moz-place':
            # This is a bookmark
            uri = node.get('uri', '')
            if uri and uri not in self.seen_urls:
                self.seen_urls.add(uri)

                # Parse timestamp (Firefox uses microseconds since epoch)
                added_ts = node.get('dateAdded', 0) / 1000000
                added = datetime.fromtimestamp(added_ts) if added_ts else datetime.now()

                # Create bookmark
                bookmark = Bookmark(
                    url=uri,
                    title=node.get('title', ''),
                    added=added,
                    folder_path=folder_path.copy(),
                    category=folder_path[-1] if folder_path else "Uncategorized"
                )

                # Auto-tag based on URL
                bookmark.tags = BookmarkTagger.tag_url(uri)

                # Add folder as tag
                if folder_path:
                    bookmark.tags.add(folder_path[-1].lower().replace(' ', '_'))

                self.bookmarks.append(bookmark)

        # Recursively process children
        children = node.get('children', [])
        title = node.get('title', '')

        for child in children:
            # Build folder path for categorization
            new_path = folder_path + [title] if title else folder_path
            self._parse_node(child, new_path)


class OrgFileGenerator:
    """Generate org-mode file from bookmarks"""

    def __init__(self, bookmarks: List[Bookmark]):
        self.bookmarks = bookmarks

    def generate(self, output_path: Path, organize_by: str = "category"):
        """
        Generate org-mode file

        organize_by: 'category', 'tag', or 'flat'
        """
        with open(output_path, 'w', encoding='utf-8') as f:
            # Write header
            f.write("#+TITLE: Firefox Bookmarks\n")
            f.write(f"#+DATE: {datetime.now().strftime('%Y-%m-%d')}\n")
            f.write("#+STARTUP: overview\n")
            f.write("#+FILETAGS: :bookmarks:\n\n")

            f.write("* About\n")
            f.write("Bookmarks imported from Firefox\n")
            f.write(f"Import Date: [{datetime.now().strftime('%Y-%m-%d %a')}]\n")
            f.write(f"Total Bookmarks: {len(self.bookmarks)}\n\n")

            if organize_by == "flat":
                f.write("* Inbox\n")
                f.write("All imported bookmarks - organize these!\n\n")
                for bookmark in sorted(self.bookmarks, key=lambda b: b.added, reverse=True):
                    f.write(bookmark.to_org_entry())

            elif organize_by == "category":
                # Group by category
                categories: Dict[str, List[Bookmark]] = {}
                for bookmark in self.bookmarks:
                    cat = bookmark.category or "Uncategorized"
                    categories.setdefault(cat, []).append(bookmark)

                for category in sorted(categories.keys()):
                    f.write(f"* {category}\n\n")
                    for bookmark in sorted(categories[category], key=lambda b: b.title):
                        f.write(bookmark.to_org_entry())

            elif organize_by == "tag":
                # Group by primary tag
                tag_groups: Dict[str, List[Bookmark]] = {}
                for bookmark in self.bookmarks:
                    primary_tag = sorted(bookmark.tags)[0] if bookmark.tags else "untagged"
                    tag_groups.setdefault(primary_tag, []).append(bookmark)

                for tag in sorted(tag_groups.keys()):
                    f.write(f"* {tag.title()}\n\n")
                    for bookmark in sorted(tag_groups[tag], key=lambda b: b.title):
                        f.write(bookmark.to_org_entry())

        print(f"✓ Generated org-mode file: {output_path}")
        print(f"  Total bookmarks: {len(self.bookmarks)}")
        print(f"  Unique URLs: {len(self.seen_urls)}")


def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(
        description="Convert Firefox bookmarks to org-mode format"
    )
    parser.add_argument(
        'input',
        type=Path,
        help='Firefox bookmarks JSON file (from about:support → Profile Folder → bookmarks.jsonlz4 or export)'
    )
    parser.add_argument(
        '-o', '--output',
        type=Path,
        default=Path('bookmarks.org'),
        help='Output org-mode file (default: bookmarks.org)'
    )
    parser.add_argument(
        '--organize-by',
        choices=['flat', 'category', 'tag'],
        default='category',
        help='Organization method (default: category)'
    )

    args = parser.parse_args()

    if not args.input.exists():
        print(f"Error: Input file not found: {args.input}")
        return 1

    print(f"Parsing Firefox bookmarks from: {args.input}")
    parser = FirefoxBookmarkParser(args.input)
    bookmarks = parser.parse()

    print(f"Found {len(bookmarks)} bookmarks")
    print("Generating org-mode file...")

    generator = OrgFileGenerator(bookmarks)
    generator.generate(args.output, organize_by=args.organize_by)

    print("\nNext steps:")
    print(f"1. Review the generated file: {args.output}")
    print("2. Move it to your bookmarks directory: mv bookmarks.org ~/bookmarks/")
    print("3. Open in Spacemacs: SPC f f ~/bookmarks/bookmarks.org")
    print("4. Start organizing with SPC m : (add tags) and SPC m w (refile)")

    return 0


if __name__ == '__main__':
    exit(main())
