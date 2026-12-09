#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One-shot GitHub uploader for PaperLingo (uses the REST contents API).

Requires a personal access token in ~/.paperlingo_token (or $PAPERLINGO_TOKEN_FILE),
with `repo` scope. Creates the repository if needed, then uploads every file in the repo
folder. No git installation required.

Usage:
    python tools/upload_github.py [--repo paperlingo] [--dir <path>]
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.github.com"
TOKEN_FILE = os.environ.get("PAPERLINGO_TOKEN_FILE", os.path.join(os.path.expanduser("~"), ".paperlingo_token"))
SKIP_DIRS = {".git", "__pycache__", "library", "browser-profile", "out"}
SKIP_FILES = {"config.json", "run.log", "launch.log", "start-log.txt", "dict.json.gz"}
DEFAULT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def token():
    if not os.path.exists(TOKEN_FILE):
        raise SystemExit("token file not found: %s" % TOKEN_FILE)
    value = io.open(TOKEN_FILE, encoding="utf-8").read().strip()
    if not value:
        raise SystemExit("token file is empty")
    return value


def call(method, path, payload=None, tok=""):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        API + path,
        data=data,
        method=method,
        headers={
            "Authorization": "token " + tok,
            "Accept": "application/vnd.github+json",
            "User-Agent": "paperlingo-uploader",
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8", "ignore")
            return resp.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "ignore")
        try:
            body = json.loads(raw)
        except Exception:
            body = {"message": raw[:200]}
        return exc.code, body


def collect(root):
    files = []
    for base, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".git")]
        for name in sorted(names):
            if name in SKIP_FILES or name.endswith(".pyc"):
                continue
            full = os.path.join(base, name)
            rel = os.path.relpath(full, root).replace("\\", "/")
            files.append((full, rel))
    return files


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default="paperlingo")
    parser.add_argument("--dir", default=DEFAULT_DIR)
    parser.add_argument("--description", default="Read papers in your field, learn the English of your field. Local-first academic reading trainer and text-as-data pipeline.")
    args = parser.parse_args()

    tok = token()
    status, user = call("GET", "/user", tok=tok)
    if status != 200:
        raise SystemExit("auth failed (%s): %s" % (status, user.get("message")))
    owner = user["login"]
    print("authenticated as:", owner)

    status, repo = call("GET", "/repos/%s/%s" % (owner, args.repo), tok=tok)
    if status == 404:
        status, repo = call(
            "POST",
            "/user/repos",
            {
                "name": args.repo,
                "description": args.description,
                "private": False,
                "has_issues": True,
                "has_wiki": False,
                "auto_init": False,
            },
            tok=tok,
        )
        if status not in (200, 201):
            raise SystemExit("create repo failed (%s): %s" % (status, repo.get("message")))
        print("created repo:", repo["html_url"])
    else:
        print("repo exists:", repo.get("html_url"))

    branch = repo.get("default_branch") or "main"
    files = collect(args.dir)
    print("uploading %d files to %s (branch %s)" % (len(files), args.repo, branch))

    first = True
    failed = []
    for i, (full, rel) in enumerate(files, 1):
        with open(full, "rb") as fh:
            content = base64.b64encode(fh.read()).decode("ascii")
        payload = {
            "message": "Add %s" % rel,
            "content": content,
        }
        if not first:
            payload["branch"] = branch
        path = "/repos/%s/%s/contents/%s" % (owner, args.repo, urllib.parse.quote(rel))
        status, data = call("PUT", path, payload, tok=tok)
        if status in (200, 201):
            if first:
                first = False
                status2, info = call("GET", "/repos/%s/%s" % (owner, args.repo), tok=tok)
                branch = (info or {}).get("default_branch", branch)
        else:
            failed.append((rel, status, data.get("message")))
            print("  FAIL %-40s %s %s" % (rel, status, data.get("message")))
        if i % 10 == 0 or i == len(files):
            print("  %d/%d" % (i, len(files)))

    # topics and description
    call(
        "PUT",
        "/repos/%s/%s/topics" % (owner, args.repo),
        {"names": ["academic-english", "paper-reading", "text-as-data", "computational-social-science", "anki", "pdf", "local-first"]},
        tok=tok,
    )
    # enable GitHub Pages from /docs
    status, pages = call(
        "POST",
        "/repos/%s/%s/pages" % (owner, args.repo),
        {"source": {"branch": branch, "path": "/docs"}},
        tok=tok,
    )
    if status in (201, 204):
        print("pages enabled")
    elif status == 409:
        print("pages already enabled")
    else:
        print("pages not enabled (%s): %s" % (status, pages.get("message")))

    print("")
    print("repo:  https://github.com/%s/%s" % (owner, args.repo))
    print("pages: https://%s.github.io/%s/" % (owner, args.repo))
    if failed:
        print("failed files:", failed)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
