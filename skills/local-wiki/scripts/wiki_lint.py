#!/usr/bin/env python3
"""Mechanical health check for a Markdown knowledge base.

Finds the drift that accumulates silently and that an agent should never burn
context re-deriving by reading every page: dead links, orphan pages, index and
filesystem disagreement, malformed or missing frontmatter, an index that has
outgrown its load budget, pages whose underlying code has moved on, expired
pages, and superseded pages that do not point forward.

It deliberately does not judge content. Contradictions between pages, redundant
coverage, and pages filed under the wrong type need a reader, and the skill's
Lint mode hands those to the agent using this report as the starting point.

Usage:
    wiki_lint.py <wiki-root> [--json] [--types t1,t2] [--stale-days N] [--limit N]
                            [--project-root DIR] [--index NAME] [--no-log]
                            [--no-frontmatter] [--exclude GLOB ...]
                            [--index-max-lines N] [--index-max-bytes N]

<wiki-root> is the wiki directory, i.e. the one holding the root index.
Exit status is 0 when no error/warning findings exist, 1 when error/warning
findings exist, 2 on usage error.
"""

from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import json
import os
import re
import subprocess
import sys
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".venv", "__pycache__", ".obsidian"}

# An index is only useful if it survives being loaded in full every time the
# knowledge base is opened. These mirror the budget Claude Code enforces on its
# own always-loaded memory index; past it, entries silently stop being read.
INDEX_MAX_LINES = 200
INDEX_MAX_BYTES = 25 * 1024

# Long pages get previewed rather than read whole, so they need their own map.
TOC_THRESHOLD_LINES = 100

# Two different questions get tracked in `status`, and one vocabulary cannot
# answer both: whether a finding was checked, and whether a choice was adopted.
# Collapsing them is what lets a thorough investigation read as a commitment.
EVIDENCE_STATUS = {"draft", "verified", "stale", "superseded", "archived"}
ADOPTION_STATUS = {"proposed", "accepted", "rejected", "superseded", "archived"}
ADOPTION_TYPES = {"decision"}

# Statuses that take a page out of circulation, for every vocabulary.
RETIRED_STATUS = {"archived", "superseded", "rejected"}

FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---\s*(?:\r?\n|\Z)", re.DOTALL)
# Markdown inline links (ignoring images) and reference link definitions.
INLINE_LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
REF_LINK_DEF_RE = re.compile(r"^[ \t]{0,3}\[[^\]]+\]:[ \t]*<?([^>\s]+)>?", re.MULTILINE)
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
LOG_ENTRY_RE = re.compile(r"^##\s+\[(\d{4}-\d{2}-\d{2})\]\s+(\S+)\s*\|", re.MULTILINE)
BLOCK_SCALAR_RE = re.compile(r"^[>|][+-]?\d*$")


def is_index(rel: str, index_name: str) -> bool:
    return rel.rsplit("/", 1)[-1] == index_name


def is_reserved(rel: str, index_name: str, check_log: bool) -> bool:
    """Reserved at any depth, so per-directory indexes (and optional log) are
    not held to the page rules they exist to organize."""
    name = rel.rsplit("/", 1)[-1]
    if name == index_name:
        return True
    return check_log and rel == "log.md"


def is_excluded(rel: str, excludes: list[str]) -> bool:
    for pat in excludes:
        if fnmatch.fnmatch(rel, pat) or fnmatch.fnmatch(rel.rsplit("/", 1)[-1], pat):
            return True
    return False


# --------------------------------------------------------------------------
# Minimal frontmatter parsing (stdlib only)
# --------------------------------------------------------------------------
def _strip_inline_comment(raw: str) -> str:
    """Strip an unquoted YAML `# comment` (requires leading whitespace or start)."""
    in_single = False
    in_double = False
    i = 0
    while i < len(raw):
        ch = raw[i]
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            if i == 0 or raw[i - 1] != "\\":
                in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if i == 0 or raw[i - 1].isspace():
                return raw[:i].rstrip()
        i += 1
    return raw.rstrip()


def _split_inline_list(inner: str) -> list[str]:
    """Split a YAML inline list on commas outside quotes."""
    parts: list[str] = []
    buf: list[str] = []
    in_single = False
    in_double = False
    for i, ch in enumerate(inner):
        if ch == "'" and not in_double:
            in_single = not in_single
            buf.append(ch)
        elif ch == '"' and not in_single:
            if i == 0 or inner[i - 1] != "\\":
                in_double = not in_double
            buf.append(ch)
        elif ch == "," and not in_single and not in_double:
            parts.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _scalar(raw: str):
    """Coerce a YAML scalar without pulling in a YAML dependency."""
    v = _strip_inline_comment(raw).strip()
    if not v:
        return None
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        if not inner:
            return []
        return [_scalar(p) for p in _split_inline_list(inner)]
    if v in {"true", "True"}:
        return True
    if v in {"false", "False"}:
        return False
    return v


def parse_frontmatter(text: str):
    """Return (fields, error). Handles flat keys, inline lists, block lists,
    folded/literal block scalars (`>`, `>-`, `|`, `|-`), inline comments, and
    one level of nesting."""
    m = FRONTMATTER_RE.match(text)
    if not m:
        return None, "no YAML frontmatter block"

    lines = m.group(1).splitlines()
    fields: dict = {}
    stack: list[tuple[int, dict]] = [(-1, fields)]
    # When a key has an empty rest, it may receive nested keys (dict) OR block
    # list items (list). Track its owning container and key so a block list
    # replaces the placeholder directly on the parent container.
    pending_owner: tuple[dict, str, int] | None = None

    idx = 0
    while idx < len(lines):
        line = lines[idx]
        if not line.strip() or line.lstrip().startswith("#"):
            idx += 1
            continue

        indent = len(line) - len(line.lstrip())
        stripped = line.strip()

        if stripped.startswith("- ") or stripped == "-":
            if pending_owner is None or indent < pending_owner[2]:
                return None, f"unexpected list item: {stripped[:40]!r}"
            owner_dict, owner_key, _ = pending_owner
            cur = owner_dict.get(owner_key)
            if isinstance(cur, dict) and not cur:
                owner_dict[owner_key] = []
                # Pop the placeholder dict that was speculatively pushed.
                if len(stack) > 1 and stack[-1][1] is cur:
                    stack.pop()
            if not isinstance(owner_dict.get(owner_key), list):
                return None, f"cannot mix mapping and list under `{owner_key}`"
            item_raw = stripped[2:] if stripped.startswith("- ") else ""
            owner_dict[owner_key].append(_scalar(item_raw))
            idx += 1
            continue

        if ":" not in stripped:
            return None, f"malformed line: {stripped[:40]!r}"

        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()

        key, _, rest = stripped.partition(":")
        key = key.strip()
        rest_clean = _strip_inline_comment(rest).strip()
        container = stack[-1][1]

        if BLOCK_SCALAR_RE.match(rest_clean):
            style = rest_clean[0]
            block_lines: list[str] = []
            idx += 1
            while idx < len(lines):
                nxt = lines[idx]
                if not nxt.strip():
                    block_lines.append("")
                    idx += 1
                    continue
                nxt_indent = len(nxt) - len(nxt.lstrip())
                if nxt_indent <= indent:
                    break
                block_lines.append(nxt.strip() if style == ">" else nxt[indent + 1:].lstrip() if nxt_indent > indent else nxt)
                idx += 1
            if style == ">":
                val = " ".join(part for part in block_lines if part).strip()
            else:
                val = "\n".join(block_lines).strip()
            container[key] = val
            pending_owner = None
            continue

        if rest_clean == "":
            child: dict = {}
            container[key] = child
            stack.append((indent, child))
            pending_owner = (container, key, indent)
        else:
            container[key] = _scalar(rest)
            pending_owner = None
        idx += 1

    def collapse(d: dict) -> dict:
        for k, v in list(d.items()):
            if isinstance(v, dict):
                if not v:
                    d[k] = None
                else:
                    collapse(v)
        return d

    return collapse(fields), None


def as_date(value) -> dt.date | None:
    if value is None:
        return None
    if isinstance(value, dict):
        value = value.get("at")
    if not isinstance(value, str):
        return None
    m = DATE_RE.search(value)
    if not m:
        return None
    try:
        return dt.date.fromisoformat(m.group(0))
    except ValueError:
        return None


# --------------------------------------------------------------------------
# Markdown stripping (code fences & inline code)
# --------------------------------------------------------------------------
def strip_code(text: str) -> str:
    """Return text with fenced code blocks and inline code spans blanked out so
    example links inside code do not trigger false dead-link findings."""
    out_lines: list[str] = []
    fence_char = ""
    fence_len = 0

    for line in text.splitlines():
        stripped = line.lstrip()
        if not fence_char:
            m = re.match(r"^(`{3,}|~{3,})", stripped)
            if m:
                fence_char = m.group(1)[0]
                fence_len = len(m.group(1))
                continue
            # Blank out inline code spans (handles multi-backtick spans).
            cleaned = re.sub(r"(`+)(?:(?!\1).)+\1", "", line)
            out_lines.append(cleaned)
        else:
            if re.match(rf"^{re.escape(fence_char)}{{{fence_len},}}\s*$", stripped):
                fence_char = ""
                fence_len = 0

    return "\n".join(out_lines)


# --------------------------------------------------------------------------
# Git watch helpers (supports nested git repositories)
# --------------------------------------------------------------------------
def _static_prefix(pattern: str) -> Path:
    parts: list[str] = []
    for part in Path(pattern).parts:
        if any(ch in part for ch in "*?["):
            break
        parts.append(part)
    return Path(*parts) if parts else Path(".")


def _find_git_root(start: Path, stop_at: Path | None = None) -> Path | None:
    cur = start if start.is_dir() else start.parent
    cur = cur.resolve()
    stop = stop_at.resolve() if stop_at is not None else None
    while True:
        if (cur / ".git").exists():
            return cur
        if stop is not None and cur == stop:
            return None
        if cur.parent == cur:
            return None
        cur = cur.parent


def git_last_change(project_root: Path, patterns: list[str]) -> tuple[dt.date | None, str | None]:
    """Date of the newest commit touching any watched path, or (None, reason).

    Resolves each watched pattern to its nearest enclosing git repository so
    workspaces holding cloned upstream repos work alongside single-repo setups.
    """
    if not patterns:
        return None, "no patterns"

    root_resolved = project_root.resolve()
    by_repo: dict[Path, list[str]] = {}
    unresolved: list[str] = []

    for pat in patterns:
        raw_path = Path(pat)
        abs_prefix = raw_path if raw_path.is_absolute() else (root_resolved / _static_prefix(pat))
        probe = abs_prefix
        while not probe.exists() and probe.parent != probe:
            probe = probe.parent
        repo = _find_git_root(probe)
        if repo is None:
            unresolved.append(pat)
            continue
        abs_pat = raw_path if raw_path.is_absolute() else (root_resolved / pat)
        try:
            rel_pat = abs_pat.relative_to(repo).as_posix()
        except ValueError:
            rel_pat = os.path.relpath(abs_pat, repo)
        by_repo.setdefault(repo, []).append(rel_pat)

    if not by_repo:
        return None, f"not inside a git repository: {', '.join(unresolved)}"

    newest: dt.date | None = None
    last_reason: str | None = None
    for repo, repo_pats in by_repo.items():
        try:
            proc = subprocess.run(
                ["git", "-C", str(repo), "log", "-1", "--format=%cI", "--", *repo_pats],
                capture_output=True, text=True, timeout=20, check=False,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            last_reason = f"git unavailable: {exc}"
            continue
        if proc.returncode != 0:
            last_reason = (proc.stderr.strip().splitlines() or ["git log failed"])[0]
            continue
        stamp = proc.stdout.strip()
        if not stamp:
            last_reason = "no commits touch the watched paths"
            continue
        parsed = as_date(stamp)
        if not parsed:
            last_reason = f"unparseable commit date {stamp!r}"
            continue
        if newest is None or parsed > newest:
            newest = parsed

    if newest is not None:
        return newest, None
    return None, last_reason or "no commits touch the watched paths"


def has_toc(text: str) -> bool:
    """True when the page opens with something that maps its own contents."""
    body = FRONTMATTER_RE.sub("", text, count=1)
    head = body.splitlines()[:40]
    links = sum(1 for line in head if re.match(r"\s*(?:[-*+]|\d+\.)\s+\[.+\]\(#", line))
    if links >= 3:
        return True
    return any(re.match(r"\s*#{2,}\s*(table of contents|contents|toc|目录)\s*$",
                        line, re.IGNORECASE) for line in head)


# --------------------------------------------------------------------------
# Model & collection
# --------------------------------------------------------------------------
@dataclass
class Page:
    path: Path
    rel: str
    text: str
    fields: dict | None = None
    fm_error: str | None = None
    outgoing: set[str] = field(default_factory=set)
    incoming: set[str] = field(default_factory=set)
    broken: list[str] = field(default_factory=list)


@dataclass
class Finding:
    check: str
    severity: str
    page: str
    detail: str


def collect_pages(root: Path, parse_fm: bool = True) -> dict[str, Page]:
    """Walk the wiki directory while pruning SKIP_DIRS and nested git repos."""
    pages: dict[str, Page] = {}
    root_resolved = root.resolve()

    for dirpath, dirnames, filenames in os.walk(root_resolved):
        cur_dir = Path(dirpath)
        pruned: list[str] = []
        for d in sorted(dirnames):
            if d in SKIP_DIRS:
                continue
            sub = cur_dir / d
            # Skip nested git repositories (e.g. cloned upstream source repos).
            if (sub / ".git").exists():
                continue
            pruned.append(d)
        dirnames[:] = pruned

        for fname in sorted(filenames):
            if not fname.endswith(".md"):
                continue
            p = cur_dir / fname
            rel = p.relative_to(root_resolved).as_posix()
            try:
                text = p.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                pages[rel] = Page(path=p, rel=rel, text="", fm_error=f"unreadable: {exc}")
                continue
            page = Page(path=p, rel=rel, text=text)
            if parse_fm:
                page.fields, page.fm_error = parse_frontmatter(text)
            pages[rel] = page

    return pages


def _extract_links(text: str) -> list[str]:
    clean = strip_code(text)
    found = INLINE_LINK_RE.findall(clean)
    found.extend(REF_LINK_DEF_RE.findall(clean))
    return found


def resolve_links(root: Path, pages: dict[str, Page]) -> None:
    root_resolved = root.resolve()
    for rel, page in pages.items():
        base = page.path.parent
        for raw in _extract_links(page.text):
            target = raw.split("#", 1)[0].strip()
            if not target:
                continue
            low = target.lower()
            if low.startswith(("http://", "https://", "mailto:", "tel:", "data:", "file:", "//")):
                continue
            target = urllib.parse.unquote(target)
            if target.startswith("/"):
                candidate = (root_resolved / target.lstrip("/")).resolve()
            else:
                candidate = (base / target).resolve()

            # Links outside the wiki root (e.g. ../AGENTS.md or ../src/x.ts)
            # are valid when their target exists on disk.
            try:
                t_rel = candidate.relative_to(root_resolved).as_posix()
                inside_root = True
            except ValueError:
                t_rel = ""
                inside_root = False

            if candidate.exists():
                if inside_root and t_rel in pages:
                    page.outgoing.add(t_rel)
                    pages[t_rel].incoming.add(rel)
                continue

            # Tolerate extension-less wiki-style links to an existing page.
            if inside_root and not target.endswith(".md") and f"{t_rel}.md" in pages:
                page.outgoing.add(f"{t_rel}.md")
                pages[f"{t_rel}.md"].incoming.add(rel)
                continue

            page.broken.append(raw)


# --------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------
def run_checks(root: Path, pages: dict[str, Page], types: set[str], stale_days: int,
               today: dt.date, project_root: Path, index_max_lines: int,
               index_max_bytes: int, index_name: str = "index.md",
               check_log: bool = True, check_frontmatter: bool = True,
               excludes: list[str] | None = None) -> list[Finding]:
    out: list[Finding] = []
    excludes = excludes or []
    index = pages.get(index_name)

    if index is None:
        out.append(Finding("reserved-file", "error", index_name,
                           "missing; the knowledge base has no entry point"))
    if check_log and "log.md" not in pages:
        out.append(Finding("reserved-file", "error", "log.md",
                           "missing; changes are not being recorded (pass --no-log if git commits serve as the log)"))

    for rel, page in sorted(pages.items()):
        if is_excluded(rel, excludes):
            continue
        if not is_index(rel, index_name):
            continue
        lines = len(page.text.splitlines())
        size = len(page.text.encode("utf-8"))
        if lines > index_max_lines or size > index_max_bytes:
            out.append(Finding(
                "index-budget", "warning", rel,
                f"{lines} lines / {size} bytes exceeds the {index_max_lines}-line / "
                f"{index_max_bytes}-byte load budget; compact to one routing line per "
                f"entry and split into per-directory indexes"))

    for rel, page in sorted(pages.items()):
        if is_excluded(rel, excludes):
            continue

        for target in page.broken:
            out.append(Finding("dead-link", "error", rel, f"link target not found: {target}"))

        if is_reserved(rel, index_name, check_log):
            continue

        status_str: str | None = None
        if check_frontmatter:
            if page.fm_error:
                out.append(Finding("frontmatter", "error", rel, page.fm_error))
                continue

            fm = page.fields or {}
            ftype = fm.get("type")
            if not ftype:
                out.append(Finding("frontmatter", "error", rel, "missing required field `type`"))
            elif not isinstance(ftype, str):
                out.append(Finding("frontmatter", "error", rel,
                                   f"field `type` must be a string, got {type(ftype).__name__}"))
            elif types and ftype not in types:
                out.append(Finding("frontmatter", "warning", rel,
                                   f"type `{ftype}` is not one of the declared types "
                                   f"({', '.join(sorted(types))})"))

            raw_status = fm.get("status")
            if raw_status is not None and not isinstance(raw_status, str):
                out.append(Finding("frontmatter", "error", rel,
                                   f"field `status` must be a string, got {type(raw_status).__name__}"))
            else:
                status_str = raw_status

            if status_str == "superseded" and not page.outgoing:
                out.append(Finding("lifecycle", "warning", rel,
                                   "marked superseded but links to no replacement"))

            adoption = isinstance(ftype, str) and ftype in ADOPTION_TYPES
            allowed = ADOPTION_STATUS if adoption else EVIDENCE_STATUS
            if status_str is None:
                if adoption:
                    out.append(Finding(
                        "lifecycle", "warning", rel,
                        "decision has no adoption status; a decision nobody marked accepted "
                        "cannot be distinguished from one that was only proposed"))
            elif status_str not in allowed:
                other = EVIDENCE_STATUS if adoption else ADOPTION_STATUS
                hint = (" — that word belongs to the "
                        f"{'evidence' if adoption else 'adoption'} vocabulary, which tracks a "
                        f"different question") if status_str in other else ""
                out.append(Finding(
                    "lifecycle", "warning", rel,
                    f"status `{status_str}` is not valid for type `{ftype}` "
                    f"(expected one of {', '.join(sorted(allowed))}){hint}"))

            is_capture = isinstance(ftype, str) and ftype == "capture"

            updated = as_date(fm.get("updated") or fm.get("timestamp") or fm.get("generated"))
            if updated is None and not is_capture:
                out.append(Finding("frontmatter", "warning", rel,
                                   "no parseable update date (`updated`, `timestamp` or `generated.at`)"))

            reviewed = as_date(fm.get("reviewed"))
            watch = fm.get("watch")
            if isinstance(watch, str):
                watch = [watch]
            elif watch is not None and not isinstance(watch, list):
                out.append(Finding("frontmatter", "error", rel,
                                   f"field `watch` must be a string or list, got {type(watch).__name__}"))
                watch = None
            if watch:
                changed, reason = git_last_change(project_root, [str(w) for w in watch if w is not None])
                baseline = reviewed or updated
                if reason:
                    out.append(Finding("watch", "info", rel,
                                       f"cannot check watched paths: {reason}"))
                elif changed and baseline and changed > baseline:
                    out.append(Finding(
                        "code-drift", "warning", rel,
                        f"watched code changed {changed.isoformat()}, after this page was last "
                        f"{'reviewed' if reviewed else 'updated'} {baseline.isoformat()}"))
                elif changed and not baseline:
                    out.append(Finding("code-drift", "info", rel,
                                       "watches code but carries no date to compare against"))

            if len(page.text.splitlines()) > TOC_THRESHOLD_LINES and not has_toc(page.text):
                out.append(Finding("toc", "info", rel,
                                   f"over {TOC_THRESHOLD_LINES} lines with no table of contents; "
                                   f"a partial read will miss its scope"))

            expiry = as_date(fm.get("stale_after"))
            if expiry and expiry < today and status_str not in RETIRED_STATUS:
                out.append(Finding("stale", "warning", rel,
                                   f"stale_after {expiry.isoformat()} has passed and status is "
                                   f"`{status_str or 'unset'}`"))
            elif (updated and stale_days > 0 and status_str not in RETIRED_STATUS
                  and (today - updated).days > stale_days):
                out.append(Finding("stale", "info", rel,
                                   f"not updated in {(today - updated).days} days "
                                   f"(last {updated.isoformat()})"))

            if ftype == "research" and not fm.get("sources"):
                out.append(Finding("provenance", "warning", rel,
                                   "research page has no `sources` field"))

            if is_capture:
                continue

        if not page.incoming and status_str not in RETIRED_STATUS:
            out.append(Finding("orphan", "warning", rel,
                               "no page links here; unreachable except by search"))

    if index is not None:
        listed = set(index.outgoing)
        for rel in sorted(pages):
            if is_excluded(rel, excludes) or is_reserved(rel, index_name, check_log):
                continue
            page = pages[rel]
            fm = (page.fields or {}) if check_frontmatter else {}
            status_val = fm.get("status")
            status_str = status_val if isinstance(status_val, str) else None
            if check_frontmatter and fm.get("type") == "capture":
                continue
            if rel not in listed and status_str not in RETIRED_STATUS:
                reachable = any(is_index(src, index_name) for src in page.incoming)
                if not reachable:
                    out.append(Finding("index-drift", "warning", rel,
                                       f"on disk but not reachable from {index_name} or any sub-index"))

        for rel in sorted(pages):
            if is_excluded(rel, excludes):
                continue
            if rel == index_name or not is_index(rel, index_name):
                continue
            if not any(is_index(src, index_name) for src in pages[rel].incoming):
                out.append(Finding("index-drift", "error", rel,
                                   f"sub-index is not linked from {index_name}; everything "
                                   f"it routes to is unreachable by navigation"))

    if check_log:
        log = pages.get("log.md")
        if log is not None:
            entries = LOG_ENTRY_RE.findall(log.text)
            if not entries:
                out.append(Finding("log-format", "warning", "log.md",
                                   "no entries match `## [YYYY-MM-DD] <op> | <title>`"))
            else:
                dates = [dt.date.fromisoformat(d) for d, _ in entries]
                if dates != sorted(dates) and dates != sorted(dates, reverse=True):
                    out.append(Finding("log-format", "info", "log.md",
                                       "entries are not in a consistent chronological order"))

    return out


SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", type=Path, help="wiki directory (the one holding the root index)")
    ap.add_argument("--json", action="store_true", help="emit JSON instead of text")
    ap.add_argument("--types", default="",
                    help="comma-separated list of allowed `type` values from the project schema")
    ap.add_argument("--stale-days", type=int, default=0,
                    help="flag pages not updated in this many days (0 disables)")
    ap.add_argument("--limit", type=int, default=40,
                    help="max findings to print per check in text mode (0 for all)")
    ap.add_argument("--project-root", type=Path, default=None,
                    help="root that `watch` globs resolve against (default: the KB root)")
    ap.add_argument("--index", default="index.md",
                    help="filename for the root and per-directory index (default: index.md)")
    ap.add_argument("--no-log", action="store_true",
                    help="do not require or validate log.md (use when git commits serve as the log)")
    ap.add_argument("--no-frontmatter", action="store_true",
                    help="skip YAML frontmatter checks; keep link, orphan, and index reachability checks")
    ap.add_argument("--exclude", action="append", default=[], metavar="GLOB",
                    help="exclude matching relative paths or filenames (repeatable)")
    ap.add_argument("--index-max-lines", type=int, default=INDEX_MAX_LINES,
                    help=f"index load budget in lines (default {INDEX_MAX_LINES})")
    ap.add_argument("--index-max-bytes", type=int, default=INDEX_MAX_BYTES,
                    help=f"index load budget in bytes (default {INDEX_MAX_BYTES})")
    ap.add_argument("--today", default="", help="override today's date, YYYY-MM-DD (for tests)")
    args = ap.parse_args(argv)

    root = args.root.expanduser()
    if not root.is_dir():
        print(f"error: {root} is not a directory", file=sys.stderr)
        return 2
    project_root = (args.project_root or root).expanduser()

    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    types = {t.strip() for t in args.types.split(",") if t.strip()}

    pages = collect_pages(root, parse_fm=not args.no_frontmatter)
    resolve_links(root, pages)
    findings = run_checks(
        root, pages, types, args.stale_days, today, project_root,
        args.index_max_lines, args.index_max_bytes,
        index_name=args.index,
        check_log=not args.no_log,
        check_frontmatter=not args.no_frontmatter,
        excludes=args.exclude,
    )
    findings.sort(key=lambda f: (SEVERITY_ORDER.get(f.severity, 9), f.check, f.page))

    has_blocking = any(f.severity in ("error", "warning") for f in findings)

    if args.json:
        print(json.dumps({
            "root": str(root),
            "pages": len(pages),
            "findings": [f.__dict__ for f in findings],
            "counts": {
                s: sum(1 for f in findings if f.severity == s)
                for s in ("error", "warning", "info")
            },
        }, ensure_ascii=False, indent=2))
        return 1 if has_blocking else 0

    print(f"knowledge base: {root}")
    print(f"pages scanned: {len(pages)}")
    if not findings:
        print("no mechanical findings")
        return 0

    by_check: dict[str, list[Finding]] = {}
    for f in findings:
        by_check.setdefault(f.check, []).append(f)

    counts = {s: sum(1 for f in findings if f.severity == s)
              for s in ("error", "warning", "info")}
    print(f"findings: {counts['error']} error, {counts['warning']} warning, {counts['info']} info")
    for check, items in by_check.items():
        print(f"\n## {check} ({len(items)})")
        shown = items if args.limit == 0 else items[:args.limit]
        for f in shown:
            print(f"  [{f.severity}] {f.page}: {f.detail}")
        if len(items) > len(shown):
            print(f"  ... and {len(items) - len(shown)} more")
    return 1 if has_blocking else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
