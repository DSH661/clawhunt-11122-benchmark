#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build / verify MANIFEST.sha256 for the #11122 package.

Usage:
    python tools/make_manifest.py          # write MANIFEST.sha256 (sorted "sha256  relpath" lines, LF)
    python tools/make_manifest.py --check  # verify existing MANIFEST.sha256 without writing
Excluded from the manifest: MANIFEST.sha256 itself, and __pycache__/.pytest_cache/.work/.git/node_modules/venv
dirs, *.pyc/*.pyo, .DS_Store/Thumbs.db. package-report.json IS included.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_NAME = "MANIFEST.sha256"
EXCLUDED_DIRS = {"node_modules", "__pycache__", ".pytest_cache", ".git", ".venv", "venv", ".work", ".tmp"}
EXCLUDED_FILES = {MANIFEST_NAME, ".DS_Store", "Thumbs.db"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}


def is_excluded(rel: Path) -> bool:
    if any(part in EXCLUDED_DIRS for part in rel.parts[:-1]):
        return True
    if rel.name in EXCLUDED_FILES or rel.suffix in EXCLUDED_SUFFIXES:
        return True
    return False


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def package_files():
    out = []
    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT)
        if is_excluded(rel):
            continue
        out.append(rel)
    out.sort(key=lambda r: r.as_posix())
    return out


def build_text():
    lines = []
    for rel in package_files():
        lines.append("%s  %s" % (sha256_file(ROOT / rel), rel.as_posix()))
    return "\n".join(lines) + "\n", len(lines)


def main():
    check = "--check" in sys.argv
    text, n = build_text()
    mp = ROOT / MANIFEST_NAME
    if check:
        if not mp.is_file():
            print("manifest: missing")
            sys.exit(1)
        cur = mp.read_text(encoding="utf-8")
        print("manifest: %s (%d files)" % ("ok" if cur == text else "MISMATCH", n))
        sys.exit(0 if cur == text else 1)
    mp.write_bytes(text.encode("utf-8"))
    print("wrote %s (%d files, %d bytes)" % (MANIFEST_NAME, n, len(text.encode("utf-8"))))


if __name__ == "__main__":
    main()
