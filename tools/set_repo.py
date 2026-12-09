#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Fill in your GitHub username and name before publishing.

Usage:
    python tools/set_repo.py <github-username>
    python tools/set_repo.py <github-username> --author "Given Family"

It rewrites the placeholders in README.md, CITATION.cff and docs/index.html.
"""
from __future__ import annotations

import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ["README.md", "CITATION.cff", "docs/index.html"]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 1
    user = args[0].strip()
    author = None
    if "--author" in sys.argv:
        idx = sys.argv.index("--author")
        if idx + 1 < len(sys.argv):
            author = sys.argv[idx + 1].strip()

    repo_url = "https://github.com/%s/paperlingo" % user
    for rel in FILES:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        text = io.open(path, encoding="utf-8").read()
        text = text.replace("https://github.com/your-name/paperlingo", repo_url)
        text = text.replace("your-name/paperlingo", "%s/paperlingo" % user)
        if author:
            text = text.replace("PaperLingo contributors", author)
        io.open(path, "w", encoding="utf-8", newline="\n").write(text)
        print("updated", rel)

    if author and os.path.exists(os.path.join(ROOT, "CITATION.cff")):
        path = os.path.join(ROOT, "CITATION.cff")
        text = io.open(path, encoding="utf-8").read()
        parts = author.split()
        if len(parts) >= 2:
            given = " ".join(parts[:-1])
            family = parts[-1]
            text = text.replace(
                "  - name: \"%s\"" % author,
                "  - family-names: \"%s\"\n    given-names: \"%s\"" % (family, given),
            )
        io.open(path, "w", encoding="utf-8", newline="\n").write(text)

    print("")
    print("repository set to:", repo_url)
    print("remember to enable GitHub Pages: Settings -> Pages -> Deploy from a branch -> main /docs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
