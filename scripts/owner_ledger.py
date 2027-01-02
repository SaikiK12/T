"""Append to docs/OWNER_LEDGER.md every message the owner typed that it does not hold yet, verbatim, from the session
transcript, with secrets redacted and notifications, hooks, summaries and subagent reports excluded.

It only appends: a new container's transcript is short, and rebuilding the file from it dropped 432 lines on
2026-12-22 (restored from git; L123). Messages sent while a turn runs are read too (queued_command attachments).

Why: the owner, 2026-11-25: "Tu connais pas tout, souviens-toi de tout ça et autre truc que j'ai déjà dit avant tes
compressions." The context is summarized when it grows long; this file keeps the words. Run at the open step.

usage: python scripts/owner_ledger.py [--transcript PATH] [--out docs/OWNER_LEDGER.md]
"""
import argparse
import glob
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HEADER = [
    "# The owner's messages, verbatim (the ledger that survives my context compressions)", "",
    "- **Why this file.** The owner, 2026-11-25: \"Tu connais pas tout, souviens-toi de tout ça et autre truc que j'ai "
    "déjà",
    "  dit avant tes compressions.\" My context is summarized when it grows long, and summaries lose words. This file "
    "keeps",
    "  the words.",
    "- **What it holds.** Every message the owner typed in this session (from 2026-11-17), extracted from the session",
    "  transcript with `scripts/owner_ledger.py`.",
    "  - Secrets are redacted (an API key the owner pasted on 2026-11-17 is kept only in "
    "`/root/.config/databento/env`).",
    "  - Notifications, hooks and subagent reports are excluded.",
    "- **Earlier messages** (before 2026-11-17) live in `docs/archive/claude_rules_20261231.md` "
    "(\"The owner, in their words\") and `docs/STATUS.md`.",
    "- **The open step reads the newest entries every cycle.** The standing instructions they produced are in "
    "`CLAUDE.md`.", ""]
SKIP_START = ("<task-notification", "This session is being continued", "This session's worker process was restarted",
              "<system-reminder", "<command-", "<local-command", "Tool loaded.", "Caveat:", "Stop hook feedback", "Another Claude session sent",
              "The built-in GitHub MCP server has been retired", "Base directory for this skill:",
              "Quickstart, for the Artifact types")


IMAGE_NOTE = re.compile(r"\[Image: original \d+x\d+, displayed at \d+x\d+\.[^\]]*\]")


def is_owner(s):
    if not s or s.startswith(SKIP_START):
        return False
    if IMAGE_NOTE.fullmatch(s.strip()):  # the harness's scale note after an image I read, not owner text
        return False
    if "This session is being continued from a previous conversation" in s[:2000]:  # my own summary, whatever the harness puts before it (L193: 379 lines of it went public)
        return False
    if "SYSTEM NOTIFICATION" in s[:300] or "agent-message" in s[:200] or "Subagent hand-back" in s[:400]:
        return False
    return True


def redact(s):
    s = re.sub(r"\bdb-[A-Za-z0-9]{8,}\b", "[API key redacted]", s)
    s = re.sub(r"\b(sk|pk|ghp|gho|xox[abp])[-_][A-Za-z0-9_-]{12,}\b", "[token redacted]", s)
    return s


def messages(path):
    out, seen = [], set()
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            att = d.get("attachment") or {}
            if d.get("sourceToolUseID") or "toolUseResult" in d:  # a skill's text or a tool's output, not the owner
                continue
            if d.get("type") == "user":
                if d.get("promptSource") == "sdk" and (d.get("origin") or {}).get("kind") != "human":
                    continue  # what a program told a nested session (an Essaim member's brief), not the owner
                c = d.get("message", {}).get("content")
            elif att.get("type") == "queued_command" and (att.get("origin") or {}).get("kind") == "human":
                c = att.get("prompt")
            else:
                continue
            texts = [c] if isinstance(c, str) else [it.get("text", "") for it in (c or [])
                                                     if isinstance(it, dict) and it.get("type") == "text"]
            for t in texts:
                s = t.strip()
                if not is_owner(s):
                    continue
                ts = d.get("timestamp", "")[:16].replace("T", " ")
                if (ts, s[:80]) in seen:
                    continue
                seen.add((ts, s[:80]))
                out.append((ts, redact(s)))
    return out


def entries(msgs):
    lines = []
    for ts, s in msgs:
        lines += [f"## {ts} UTC", ""]
        lines += [("> " + p) if p.strip() else ">" for p in s.splitlines()]
        lines.append("")
    return "\n".join(lines) + "\n" if lines else ""


def missing(old, msgs):
    """The messages whose entry the ledger text does not hold. The time stamp is part of the match, so a repeated
    "Continue" is kept each time."""
    return [m for m in msgs if entries([m]).strip() not in old]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--transcript", default=None)
    ap.add_argument("--out", default=str(ROOT / "docs" / "OWNER_LEDGER.md"))
    a = ap.parse_args()
    paths = [a.transcript] if a.transcript else sorted(glob.glob("/root/.claude/projects/-home-user-T/*.jsonl"))
    msgs = []
    for p in paths:
        msgs += messages(p)
    msgs.sort()
    out = Path(a.out)
    old = out.read_text(encoding="utf-8") if out.exists() else "\n".join(HEADER) + "\n"
    new = missing(old, msgs)
    if new:                                                                      # append only: a no-op must not rewrite the public ledger
        piece = entries(new)
        if out.exists():
            with out.open("a", encoding="utf-8", newline="\n") as f:
                if old and not old.endswith("\n"):
                    f.write("\n")
                f.write(("\n" if old.rstrip("\n") else "") + piece)
        else:
            out.write_text(old.rstrip("\n") + "\n\n" + piece, encoding="utf-8", newline="\n")
    print(len(new), "new owner messages appended to", a.out)


if __name__ == "__main__":
    main()
