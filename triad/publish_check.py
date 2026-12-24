#!/usr/bin/env python3
"""publish_check.py -- what a publish may carry, read from the bytes git is about to commit.

Called by put_covenant_memory.sh with a folder it filled from the index: `new/<n>`, and `old/<n>` for the same path at
HEAD (empty when the path is new), listed in `paths`, one name a line. Exit 0: publish. Exit 1: refuse, with the
reason. A refusal names the file, the line and the kind of thing found, never the value.

  audit.jsonl   every added line holds only the store's metadata fields. A changed file in which no added line could be
                read is a refusal, not a pass: a check that read nothing has measured nothing.
  every .md     no email address, private or carrier-range IPv4 address, phone number, street address or credential shape.

What it cannot see: a name, a face, or a private fact in plain prose. Patterns find shapes. Standard library only.
"""
import collections
import json
import os
import re
import sys

ALLOWED = {"action", "agent", "at", "content_sha", "name", "prev", "sha256"}
OCT = r"(?:25[0-5]|2[0-4]\d|1?\d?\d)"
KINDS = [
    ("an email address", re.compile(r"[A-Za-z0-9._%+-]+@(?![\w.-]*(?:noreply|example)\b)[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\."
                                    r"(?!(?:invalid|local|localhost|test|example)\b)[A-Za-z]{2,}\b")),
    ("a private network address", re.compile(r"(?<![\d.])(?:10\.%s|192\.168|172\.(?:1[6-9]|2\d|3[01])|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7]))"
                                             r"\.%s\.%s(?![\d.]*\d)" % (OCT, OCT, OCT))),
    ("a phone number", re.compile(r"(?<![\w-])(?:\(\d{3}\) ?|\d{3}-)\d{3}-\d{4}(?![\w-])")),
    ("a street address", re.compile(r"\b\d{1,5} (?:[NSEW]\.? )?(?:[A-Z][a-z]+ ){1,3}(?:Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Lane|Ln|"
                                    r"Boulevard|Blvd|Court|Ct)\b")),
    ("a credential", re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|sk-(?:ant-|proj-)[\w-]{16,}|hf_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})"
                                r"|-----BEGIN [A-Z ]*PRIVATE KEY-----")),
]


def audit_problems(old, new):
    if old == new:
        return []
    added = collections.Counter(new.splitlines())
    added.subtract(old.splitlines())
    lines = [ln for ln, n in added.items() if n > 0 and ln.strip()]
    if not lines:
        return ["audit.jsonl changed and no added line could be read"]
    out = []
    for ln in lines:
        try:
            row = json.loads(ln)
            extra = sorted(set(row) - ALLOWED) if isinstance(row, dict) else ["<not an object>"]
        except ValueError:
            extra = ["<not json>"]
        if extra:
            out.append("audit.jsonl would carry more than metadata: %s" % extra)
    return out


def text_problems(name, text):
    return ["%s line %d holds %s" % (name, i, kind) for i, ln in enumerate(text.splitlines(), 1)
            for kind, rx in KINDS if rx.search(ln)]


def main(folder):
    def body(side, n):
        with open(os.path.join(folder, side, str(n)), "rb") as fh:
            return fh.read().decode("utf-8", "replace")
    with open(os.path.join(folder, "paths"), encoding="utf-8") as fh:
        names = [ln.rstrip("\r\n") for ln in fh if ln.strip()]
    if not names:
        print("nothing was handed to the publish check", file=sys.stderr)
        return 1
    problems = []
    for n, name in enumerate(names):
        problems += audit_problems(body("old", n), body("new", n)) if name == "audit.jsonl" else text_problems(name, body("new", n))
    for p in problems:
        print(p, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
