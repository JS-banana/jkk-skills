#!/usr/bin/env python3
"""Conservative, offline checks for common README syntax; not a Markdown renderer.

Covered forms include ordinary inline/reference Markdown links, HTML
href/src/poster/srcset attributes, URL-decoded local paths, and common
Markdown/HTML heading anchors. An <img> without an alt attribute, or a Markdown
image with empty alt text, produces an accessibility warning rather than a
failure. Code examples and HTML comments are excluded from these checks.

Complex nested Markdown, data-URL srcset entries, and some Unicode or formatted
heading slugs need manual review. When a target contains uncertain heading
syntax, unmatched anchors emit warnings rather than hard failures while file
existence remains checked.

For skill maintenance, run with `--skill /path/to/write-readme` to validate
frontmatter and declared bundled resources, and run `test_validate.py` with
Python 3 after any script change.
"""

from __future__ import annotations

import argparse
import html
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import unquote, urlsplit


INLINE_CODE = re.compile(r"(`+)(?!`)(.+?)(?<!`)\1(?!`)", re.DOTALL)
PLACEHOLDER = re.compile(r"\{\{.+?\}\}|\{(?:owner|repo)\}|\b(?:OWNER|REPO|TODO|FIXME)\b|\buser/repo\b|Project Name")


def blank(text: str) -> str:
    return re.sub(r"[^\n]", " ", text)


def visible_source(content: str) -> tuple[str, list[str]]:
    """Preserve line positions while masking comments and code in one pass."""
    rows: list[str] = []
    warnings: list[str] = []
    fence = None
    comment = False
    html_code = None
    indented = False
    previous_blank = True
    original_lines = content.splitlines(keepends=True)
    for number, raw in enumerate(original_lines, 1):
        container_line = re.sub(r"^ {0,3}(?:(?:> ?)+|(?:[-*+]|\d+[.)]) +)", "", raw)
        if fence:
            rows.append(blank(raw))
            if re.match(r"^ {0,3}" + re.escape(fence[0]) + "{" + str(fence[1]) + r",}[ \t]*$", container_line.rstrip("\r\n")):
                fence = None
            continue
        # An indented block starts after a blank line; continuations remain code.
        if not comment and not html_code and re.match(r"^(?: {4}|\t)\S*", raw) and (previous_blank or indented):
            rows.append(blank(raw))
            indented = True
            previous_blank = False
            continue
        indented = indented and not raw.strip()
        # Comments and HTML code share the fence context; examples cannot open fences.
        pieces = []
        inline_spans = [match.span() for match in INLINE_CODE.finditer(raw)]
        offset = 0
        while offset < len(raw):
            if html_code:
                closing = re.search(r"</" + html_code + r"\s*>", raw[offset:], re.IGNORECASE)
                stop = len(raw) if closing is None else offset + closing.end()
                pieces.append(blank(raw[offset:stop]))
                offset = stop
                if closing:
                    html_code = None
            elif comment:
                end = raw.find("-->", offset)
                stop = len(raw) if end < 0 else end + 3
                pieces.append(blank(raw[offset:stop]))
                offset = stop
                comment = end < 0
            else:
                opening = None
                for match in re.finditer(r"<!--|<(?:pre|code)\b[^>]*(?:>|$)", raw[offset:], re.IGNORECASE):
                    start = offset + match.start()
                    if not any(begin <= start < end for begin, end in inline_spans):
                        opening = match
                        break
                if opening is None:
                    pieces.append(raw[offset:])
                    break
                start = offset + opening.start()
                pieces.append(raw[offset:start])
                if opening[0] == "<!--":
                    offset = start
                    comment = True
                else:
                    html_code = re.match(r"<(pre|code)\b", opening[0], re.IGNORECASE)[1].lower()
                    if html_code == "code":
                        before = "".join(rows + pieces)
                        next_line = original_lines[number] if number < len(original_lines) else ""
                        if (re.search(r"(?i)(?:^|\n) {0,3}#{1,6}[^\n]*\Z|<h[1-6]\b[^>]*>(?:(?!</h[1-6]>)[\s\S])*\Z", before)
                                or re.fullmatch(r" {0,3}(?:=+|-+)[ \t]*\n?", next_line)):
                            warnings.append(f"line {number}: HTML code inside a heading is not fully parsed for anchors")
                    pieces.append(blank(opening[0]))
                    offset += opening.end()
        line = "".join(pieces)
        normalized = re.sub(r"^ {0,3}(?:(?:> ?)+|(?:[-*+]|\d+[.)]) +)", "", line)
        match = re.match(r"^ {0,3}(`{3,}|~{3,})([^\n]*)", normalized)
        if match and not (match[1][0] == "`" and "`" in match[2]):
            fence = (match[1][0], len(match[1]))
            if normalized != line:
                warnings.append(f"line {number}: container fence masked conservatively; nested Markdown containers are not fully parsed")
            if not match[2].strip():
                warnings.append(f"line {number}: code fence has no language identifier (style only)")
            rows.append(blank(raw))
        else:
            rows.append(line)
        previous_blank = not raw.strip()
    if fence:
        warnings.append("unclosed code fence; remaining text treated as code")
    if comment:
        warnings.append("unclosed HTML comment; remaining text ignored")
    if html_code:
        warnings.append(f"unclosed HTML {html_code} element; remaining text treated as code")
    return "".join(rows), warnings


def without_inline_code(source: str) -> str:
    return INLINE_CODE.sub(lambda match: blank(match[0]), source)


def line_number(source: str, offset: int) -> int:
    return source.count("\n", 0, offset) + 1


class HTMLContent(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.refs: list[tuple[int, str]] = []
        self.anchors: set[str] = set()
        self.headings: list[tuple[int, int, str]] = []
        self.warnings: list[str] = []
        self.heading: tuple[int, int, list[str]] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        number = self.getpos()[0]
        for key in ("id", "name" if tag == "a" else "id"):
            if values.get(key):
                self.anchors.add(values[key])
        for key in ("href", "src", "poster"):
            if values.get(key):
                self.refs.append((number, values[key]))
        if values.get("srcset"):
            srcset = values["srcset"]
            if "data:" in srcset.lower():
                self.warnings.append(f"line {number}: srcset containing data URLs is not checked")
            else:
                for candidate in srcset.split(","):
                    fields = candidate.split()
                    if fields:
                        self.refs.append((number, fields[0]))
        if tag == "img" and "alt" not in values:
            self.warnings.append(f"line {number}: <img> element has no alt attribute (accessibility)")
        if self.heading and tag == "img":
            self.warnings.append(f"line {number}: image inside HTML heading is not fully parsed for anchors")
        if re.fullmatch(r"h[1-6]", tag):
            self.heading = (number, int(tag[1]), [])
        if tag in {"script", "style"}:
            self.warnings.append(f"line {number}: {tag} content is outside the supported Markdown subset")

    def handle_endtag(self, tag: str) -> None:
        if self.heading and tag == f"h{self.heading[1]}":
            number, level, parts = self.heading
            self.headings.append((number, level, "".join(parts)))
            self.heading = None

    def handle_data(self, data: str) -> None:
        if self.heading:
            self.heading[2].append(data)


def label_key(label: str) -> str:
    return " ".join(label.split()).casefold()


def destination(text: str, start: int) -> tuple[str, int] | None:
    """Read a common link destination, including escaped/balanced parentheses."""
    index = start
    while index < len(text) and text[index].isspace():
        index += 1
    if index < len(text) and text[index] == "<":
        end = text.find(">", index + 1)
        if end >= 0 and "\n" not in text[index:end]:
            return text[index + 1:end], end + 1
        return None
    begin = index
    depth = 0
    while index < len(text):
        char = text[index]
        if char == "\\" and index + 1 < len(text):
            index += 2
            continue
        if char.isspace() or (char == ")" and depth == 0):
            break
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        index += 1
    if depth:
        return None
    return text[begin:index], index


def markdown_refs(source: str) -> tuple[list[tuple[int, str]], list[str]]:
    refs: list[tuple[int, str]] = []
    warnings: list[str] = []
    definitions: dict[str, str] = {}
    definition_spans = []
    for match in re.finditer(r"^ {0,3}\[([^\]\n]+)\]:[ \t]*(?:\n[ \t]*)?", source, re.MULTILINE):
        parsed = destination(source, match.end())
        if parsed and parsed[0]:
            definitions.setdefault(label_key(match[1]), parsed[0])
            refs.append((line_number(source, match.start()), parsed[0]))
            line_end = source.find("\n", parsed[1])
            definition_spans.append((match.start(), len(source) if line_end < 0 else line_end))
        else:
            warnings.append(f"line {line_number(source, match.start())}: reference definition could not be parsed")
    for start, end in reversed(definition_spans):
        source = source[:start] + blank(source[start:end]) + source[end:]
    for match in re.finditer(r"(?<!\\)!\[\s*\]\(", source):
        warnings.append(f"line {line_number(source, match.start())}: Markdown image has empty alt text (accessibility)")
    # Scan each destination, so linked images expose both the image and link.
    for match in re.finditer(r"(?<!\\)\]\(", source):
        if not re.search(r"(?<!\\)\[", source[source.rfind("\n", 0, match.start()) + 1:match.start()]):
            continue
        parsed = destination(source, match.end())
        number = line_number(source, match.start())
        if parsed:
            ref, end = parsed
            tail = source[end:]
            if re.match(r"\s*(?:(?:\"[^\"]*\"|'[^']*'|\([^)]*\))\s*)?\)", tail):
                refs.append((number, ref))
            else:
                warnings.append(f"line {number}: inline link syntax could not be fully parsed")
        else:
            warnings.append(f"line {number}: inline link destination could not be parsed")
    for match in re.finditer(r"(?<!\\)!?\[([^\]\n]+)\](?:[ \t]*\[([^\]\n]*)\])?(?!\()", source):
        key = label_key(match[2] or match[1])
        if key in definitions:
            refs.append((line_number(source, match.start()), definitions[key]))
        elif match[2] is not None:
            warnings.append(f"line {line_number(source, match.start())}: undefined reference label {key!r}; may render as plain text")
    return refs, warnings


def document(content: str) -> tuple[list[tuple[int, str]], set[str], list[str]]:
    source, warnings = visible_source(content)
    link_source = without_inline_code(source)
    parser = HTMLContent()
    parser.feed(link_source)
    warnings.extend(parser.warnings)
    # HTML attributes must not be reinterpreted as Markdown links.
    markdown = re.sub(r"</?[A-Za-z][\w:-]*(?:\s[^<>]*|/?)>", lambda match: blank(match[0]), link_source)
    refs, ref_warnings = markdown_refs(markdown)
    warnings.extend(ref_warnings)
    headings = list(parser.headings)
    lines = source.splitlines()
    for index, line in enumerate(lines):
        match = re.match(r"^ {0,3}(#{1,6})(?:\s+|$)(.*)", line)
        if match:
            headings.append((index + 1, len(match[1]), re.sub(r"\s+#+\s*$", "", match[2])))
        elif index and re.fullmatch(r" {0,3}(?:=+|-+)[ \t]*", line) and lines[index - 1].strip():
            previous = lines[index - 1].strip()
            if not re.match(r"^(?:#|>|[-*+]\s|<)", previous):
                headings.append((index, 1 if "=" in line else 2, previous))
    anchors = set(parser.anchors)
    generated: set[str] = set()
    for number, _, heading in sorted(headings):
        complex_link = re.search(r"\]\([^)]*\(", heading)
        heading = re.sub(r"!?\[([^\]]+)\]\([^)]*\)", r"\1", heading)
        # Host slug rules for reference markup, combining marks and emoji vary.
        # Retain a best-effort slug, but do not reject unmatched anchors as certain.
        if (complex_link or "[" in heading or "]" in heading
                or re.search(r":[a-z0-9_+-]+:", heading, re.IGNORECASE)
                or any(unicodedata.category(char)[0] == "M" or unicodedata.category(char) == "Cf"
                       or 0x1F000 <= ord(char) <= 0x1FAFF or 0x2600 <= ord(char) <= 0x27BF
                       for char in heading)):
            warnings.append(f"line {number}: heading inline syntax or Unicode slug is not fully parsed; verify rendered anchors")
        heading = re.sub(r"<[^>]*>", "", heading)
        # Strip emphasis only outside inline code, preserving identifiers like _name_.
        parts = []
        end = 0
        for match in INLINE_CODE.finditer(heading):
            parts.append(re.sub(r"([*_]{1,3})(\S(?:.*?\S)?)\1", r"\2", heading[end:match.start()]))
            parts.append(match[2])
            end = match.end()
        parts.append(re.sub(r"([*_]{1,3})(\S(?:.*?\S)?)\1", r"\2", heading[end:]))
        heading = html.unescape("".join(parts)).lower().strip()
        slug = "".join(char for char in heading if char in "-_" or char.isspace() or unicodedata.category(char)[0] in "LN")
        slug = re.sub(r"\s", "-", slug)
        unique = slug
        suffix = 0
        while unique in generated:
            suffix += 1
            unique = f"{slug}-{suffix}"
        generated.add(unique)
    anchors.update(generated)
    count = sum(level == 1 for _, level, _ in headings)
    if count != 1:
        warnings.append(f"found {count} H1 headings (style only)")
    for number, line in enumerate(link_source.splitlines(), 1):
        if PLACEHOLDER.search(line):
            warnings.append(f"line {number}: possible placeholder; review its explanatory context")
    if re.search(r"(?m)^\s*(?:>\s*|[-*+]\s+|\d+[.)]\s+)(?:`{3,}|~{3,})", source):
        warnings.append("fences inside list/blockquote containers are not fully parsed")
    return list(dict.fromkeys(refs + parser.refs)), anchors, warnings


def repo_root(start: Path) -> Path:
    for candidate in [start, *start.parents]:
        if (candidate / ".git").exists():
            return candidate
    return start


def check_refs(path: Path, refs: list[tuple[int, str]], anchors: set[str], uncertain: bool = False) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    cached = {path.resolve(): (anchors, uncertain)}
    for number, original in refs:
        ref = html.unescape(re.sub(r"\\([!\"#$%&'()*+,\-./:;<=>?@\[\]\\^_`{|}~])", r"\1", original))
        if PLACEHOLDER.search(ref) or re.search(r"\$\{|<[^>]+>|\{[^}]+\}", ref):
            warnings.append(f"line {number}: template reference {original!r} not resolved")
            continue
        try:
            url = urlsplit(ref)
        except ValueError:
            errors.append(f"line {number}: malformed URL {original!r}")
            continue
        if url.scheme or url.netloc or ref.startswith("//"):
            # Remote URLs and application-specific schemes are intentionally offline.
            if url.scheme.lower() in {"http", "https"} and not url.netloc:
                errors.append(f"line {number}: HTTP URL has no host: {original!r}")
            continue
        if re.search(r"%(?![0-9a-fA-F]{2})", ref):
            warnings.append(f"line {number}: ambiguous percent encoding in {original!r}")
        target_name = unquote(url.path)
        target = path if not target_name else ((repo_root(path.parent) / target_name.lstrip("/")) if target_name.startswith("/") else path.parent / target_name)
        if not target.exists():
            errors.append(f"line {number}: broken relative reference {original!r}")
            continue
        if not url.fragment:
            continue
        if target.suffix.lower() not in {".md", ".markdown", ".html", ".htm"} or not target.is_file():
            warnings.append(f"line {number}: fragment in non-document target {original!r} not checked")
            continue
        key = target.resolve()
        if key not in cached:
            try:
                _, target_anchors, target_warnings = document(target.read_text(encoding="utf-8"))
                cached[key] = (target_anchors, uncertain_syntax(target_warnings))
            except (OSError, UnicodeError) as exc:
                warnings.append(f"line {number}: cannot inspect anchor target {original!r}: {exc}")
                continue
        target_anchors, uncertain = cached[key]
        if unquote(url.fragment) not in target_anchors:
            if uncertain:
                warnings.append(f"line {number}: target uses unsupported syntax; anchor {original!r} needs review")
            else:
                errors.append(f"line {number}: missing document anchor {original!r}")
    return errors, warnings


def uncertain_syntax(warnings: list[str]) -> bool:
    return any("not fully parsed" in warning or "subset" in warning for warning in warnings)


def validate_readme(path: Path) -> tuple[list[str], list[str]]:
    refs, anchors, warnings = document(path.read_text(encoding="utf-8"))
    errors, link_warnings = check_refs(path, refs, anchors, uncertain_syntax(warnings))
    return errors, warnings + link_warnings


def frontmatter_error(content: str) -> str | None:
    """Validate the required scalar fields, without claiming full YAML validation."""
    match = re.match(r"\A\ufeff?---\r?\n(.*?)\r?\n---(?:\r?\n|$)", content, re.DOTALL)
    if not match:
        return "SKILL.md frontmatter is missing or not closed"
    fields: dict[str, str] = {}
    current = None
    for line in match[1].splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        field = re.match(r"^([A-Za-z_][\w-]*):(?:\s+(.*)|\s*)$", line)
        if field:
            current, value = field[1], field[2] or ""
            if current in fields:
                return f"duplicate frontmatter field: {current}"
            fields[current] = value
        elif line[0].isspace() and current:
            fields[current] += "\n" + line.strip()
        else:
            return "SKILL.md frontmatter has an invalid field line"
    for key in ("name", "description"):
        value = fields.get(key, "").strip()
        if value.startswith(("'", '"')):
            if len(value) < 2 or value[-1] != value[0]:
                return f"frontmatter {key} has an unclosed quote"
            value = value[1:-1].strip()
        value = re.sub(r"^[>|][-+]?\s*", "", value).strip()
        if not value or value.lower() in {"null", "~", "true", "false"} or value.startswith(("[", "{")):
            return f"frontmatter {key} must be a non-empty text scalar"
    return None


def validate_skill(path: Path) -> tuple[list[str], list[str]]:
    skill = path / "SKILL.md"
    content = skill.read_text(encoding="utf-8")
    error = frontmatter_error(content)
    refs, anchors, warnings = document(content)
    # Skills commonly declare bundled resources using inline-code paths.
    source, _ = visible_source(content)
    for match in INLINE_CODE.finditer(source):
        ref = match[2].strip()
        if re.fullmatch(r"(?:\./)?(?:references|scripts|assets)/[^\s`]+", ref):
            refs.append((line_number(source, match.start()), ref))
    errors, link_warnings = check_refs(skill, list(dict.fromkeys(refs)), anchors, uncertain_syntax(warnings))
    if error:
        errors.insert(0, error)
    return errors, warnings + link_warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill", type=Path, help="Skill directory (default: this script's parent package)")
    parser.add_argument("--readme", type=Path, help="README file; relative paths resolve from the current directory")
    args = parser.parse_args()
    if not args.skill and not args.readme:
        args.skill = Path(__file__).resolve().parents[1]
    errors: list[str] = []
    warnings: list[str] = []
    for kind, path, validator in (("skill", args.skill, validate_skill), ("readme", args.readme, validate_readme)):
        if path is None:
            continue
        try:
            found_errors, found_warnings = validator(path.resolve())
            errors.extend(f"{kind}: {item}" for item in found_errors)
            warnings.extend(f"{kind}: {item}" for item in found_warnings)
        except (OSError, UnicodeError, ValueError) as exc:
            errors.append(f"{kind}: cannot inspect {path}: {exc}")
    for warning in dict.fromkeys(warnings):
        print(f"WARN {warning}")
    for error in dict.fromkeys(errors):
        print(f"FAIL {error}")
    if errors:
        return 1
    print("PASS static checks only; rendering, factual accuracy, and external URLs are not verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
