"""humanize_scan: the scanner behind /genprompt:humanize. Evidence before edits, facts checked by code.

Usage (through the launcher, `sh "<plugin root>/tools/genprompt-humanize" ...`, or directly):
  humanize_scan.py --where                      scratch folder, a run id, the Python version
  humanize_scan.py scan  <file> [--register R] [--voice V] [--format md|plain] [--json] [--readability]
  humanize_scan.py check <orig> <new> [--register R] [--voice V] [--keep ID ...] [--diff] [--json] [--readability]
  humanize_scan.py verify <target> <expected>   the applied file equals the checked rewrite
  humanize_scan.py explain <ID> [<ID> ...]      a catalog entry
  humanize_scan.py clean <run>                  delete that run's scratch files

`scan` reports the tells in a text and a verdict (review or leave). `check` compares a rewrite with
its original: hard facts (numbers, dates, money, names, quotations, links, code, paths, citations)
lost or added FAIL; protected spans (code, front matter, link targets, comments) must be byte-for-
byte the same; it also catches a rewrite that only swapped synonyms, kept a strong tell, brought in
a tell of its own, or settled into a new monotone (casual filler, even rhythm, wiped punctuation).

Exit codes: 0 done, or check PASS/WARN, or verify same; 1 check FAIL or verify differs; 2 usage
(unknown flag or id); 3 input error (missing, refused, not UTF-8, binary, too large); 4 internal
error (one line; the traceback only with GENPROMPT_DEBUG=1).

It reads only the paths on its command line, writes only inside its scratch folder (--where, clean),
never runs, imports or evaluates anything from a text, and uses no network. The data lives in
tools/humanize_patterns.py. Standard library only; Python 3.9+.
"""
from __future__ import annotations

import argparse
import bisect
import collections
import dataclasses
import difflib
import functools
import importlib.util
import json
import math
import os
import re
import secrets
import stat
import sys
import time
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                                   # the plugin root
VERSION = "1.14.0"
EXIT_OK, EXIT_FAIL, EXIT_USAGE, EXIT_INPUT, EXIT_INTERNAL = 0, 1, 2, 3, 4
MAX_BYTES = 102_400                                  # 100 KB: larger files are scanned a section at a time
MAX_PROSE_WORDS = 15_000
RUN_RE = re.compile(r"^\d{8}-\d{6}-[0-9a-f]{4}$")
RUN_FILE_RE = re.compile(r"^(\d{8}-\d{6}-[0-9a-f]{4})-(?:orig|new)\.(?:txt|md|markdown)$")
PRUNE_AGE_S = 24 * 3600


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, HERE / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


HP = _load("genprompt_humanize_patterns", "humanize_patterns.py")
_DOCTOR = None


def doctor():
    """tools/doctor.py, loaded on first use: the one place a tool resolves the home (E-21)."""
    global _DOCTOR
    if _DOCTOR is None:
        _DOCTOR = _load("genprompt_doctor_hz", "doctor.py")
    return _DOCTOR


if __name__ == "__main__" and sys.version_info < (3, 9):
    sys.exit(f"genprompt humanize_scan: Python {'.'.join(map(str, sys.version_info[:3]))} is older than 3.9: "
             f"{doctor().INSTALL_PYTHON}")


class InputError(Exception):
    """A file the scanner will not read: exit 3 with one line."""


# ---------------------------------------------------------------------------------------- loading
@dataclasses.dataclass
class Doc:
    name: str
    text: str
    bom: bool = False
    fmt: str = "plain"
    path: str = ""


def _inside(rp: Path, root: Path | None) -> bool:
    """rp is root or under it, by file identity (st_dev, st_ino), not by path text: another
    spelling of the same folder (case, 8.3, a device prefix) still matches (R-humanize-build MUST-1)."""
    if root is None:
        return False
    try:
        st = root.stat()
    except OSError:
        return False
    for q in (rp, *rp.parents):
        try:
            s = q.stat()
        except OSError:
            continue
        if (s.st_dev, s.st_ino) == (st.st_dev, st.st_ino):
            return True
    return False


def _real(p: Path | None) -> Path | None:
    try:
        return p.resolve() if p is not None else None
    except OSError:
        return None


TEXT_EXTS = (".md", ".markdown", ".txt")


def _plain_dir(p: Path) -> bool:
    """p and its parent are real folders: no symlink, junction or other reparse point."""
    for q in (p, p.parent):
        try:
            st = os.lstat(q)
        except OSError:
            return False
        if stat.S_ISLNK(st.st_mode) or getattr(st, "st_file_attributes", 0) & 0x400:
            return False
        if not stat.S_ISDIR(st.st_mode):
            return False
    return True


def refuse_reason(path: Path) -> str | None:
    """M3: a target the scanner will not read. UNC and device paths, symlinks, hard links,
    non-regular files, a type other than .md/.markdown/.txt, anything under .git/, ~/.claude/, the
    plugin root (its own test fixtures excepted) or the genprompt home (its humanize scratch folder
    excepted). Folders are compared by identity, so another spelling of one does not get past."""
    raw = str(path).replace("/", "\\")
    if raw.startswith("\\\\"):
        return "a UNC or device path: use a local drive path"
    if path.is_symlink():
        return "a symlink"
    rp = _real(path)
    if rp is None or not rp.exists():
        return "not found"
    if rp.is_dir():
        return "a folder"
    if not rp.is_file():
        return "not a regular file"
    if any(part.casefold() == ".git" for part in rp.parts):
        return "under a .git folder"
    try:
        if rp.stat().st_nlink > 1:
            return "a hard link: edit the file it links to"
    except OSError:
        return "unreadable"
    home = doctor().user_home()
    if home is not None and _inside(rp, home / ".claude"):
        return "under ~/.claude"
    # a repo's .claude/ holds agent and command files: instructions, not prose. rp is the resolved
    # path, so a junction or another spelling into one is caught too
    if any(part.casefold() == ".claude" for part in rp.parts[:-1]):
        return "under a .claude folder: agent and command files are instructions, not prose"
    gp = doctor().genprompt_home()
    scratch = gp / "tmp" / "humanize"
    if _inside(rp, gp) and not (_plain_dir(scratch) and _inside(rp, scratch)):
        return "under the genprompt home"
    if _inside(rp, ROOT) and not any(_inside(rp, ROOT / sub) for sub in
                                     ("tools/tests/fixtures", "evals/fixtures")):
        return "under the genprompt plugin"
    if rp.suffix.lower() not in TEXT_EXTS:     # last, so a location refusal names the real reason
        return "unsupported file type: .md, .markdown or .txt only"
    return None


def detect_fmt(name: str, text: str) -> str:
    ext = Path(name).suffix.lower()
    if ext in (".md", ".markdown"):
        return "md"
    sniff = re.compile(r"^(?: {0,3}(?:```|~~~)|#{1,6} |\s{0,6}(?:[-*+]|\d{1,3}[.)]) |\|.{0,200}\|)|\]\(|\*\*", re.M)
    return "md" if sniff.search(text[:20000]) else "plain"


def decode(data: bytes, name: str) -> tuple[str, bool]:
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        raise InputError(f"{name}: a UTF-16 file: save it as UTF-8")
    if b"\x00" in data[:8192]:
        raise InputError(f"{name}: a binary file")
    bom = data.startswith(b"\xef\xbb\xbf")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise InputError(f"{name}: not UTF-8") from None
    return text.replace("\r\n", "\n").replace("\r", "\n"), bom


def load_text(path: str, fmt: str | None = None, guard: bool = True) -> Doc:
    p = Path(path)
    name = p.name
    if guard:
        why = refuse_reason(p)
        if why:
            raise InputError(f"{name}: refused: {why}" if why != "not found" else f"{name}: not found")
    elif not p.is_file():
        raise InputError(f"{name}: not found")
    if p.stat().st_size > MAX_BYTES:
        raise InputError(f"{name}: over 100 KB: scan a section (a heading or a line range)")
    text, bom = decode(p.read_bytes(), name)
    return Doc(name, text, bom, fmt or detect_fmt(name, text), str(p))


def doc_from_text(text: str, name: str = "text.txt", fmt: str | None = None) -> Doc:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if text.startswith("﻿"):
        text = text[1:]
    return Doc(name, text, False, fmt or detect_fmt(name, text))


# ----------------------------------------------------------------------------------- segmentation
@dataclasses.dataclass
class Block:
    kind: str           # para | heading | item | cell
    start: int
    end: int
    level: int = 0


@dataclasses.dataclass
class Seg:
    text: str
    fmt: str
    protected: list     # (kind, start, end)
    code_masked: str    # code, front matter, comments masked (URLs and quotes kept)
    tell: str           # also URLs, HTML tags and quotations masked; curly apostrophes straightened
    blocks: list
    sentences: list     # (start, end, block index)
    line_starts: list
    warnings: list
    fence_info: list
    headings: list      # (level, text, start, line)
    table_rows: list    # pipe counts
    quotes: list        # (start, end)


FENCE_RE = re.compile(r"^ {0,3}(`{3,40}|~{3,40})([^\n]{0,200})$")
TABLE_RULE_RE = re.compile(r"^ {0,3}\|? {0,3}:?-{3,40}:? {0,3}(?:\| {0,3}:?-{1,40}:? {0,3}){1,40}\|? {0,3}$")
REFDEF_RE = re.compile(r"^ {0,3}\[[^\]\n]{1,200}\]: {0,5}\S{1,1000}[^\n]{0,300}$")
HEADING_RE = re.compile(r"^ {0,3}(#{1,6})[ \t]{1,10}([^\n]{0,500}?)[ \t#]{0,40}$")
WIKI_HEADING_RE = re.compile(r"^(={1,6}) {0,3}([^=\n]{1,300}?) {0,3}\1 {0,3}$")
ITEM_RE = re.compile(r"^( {0,8})(?:[-*+•]|\d{1,3}[.)])[ \t]{1,6}")
BACKTICKS_RE = re.compile(r"`{1,10}")
AUTOLINK_RE = re.compile(r"<(?:https?|ftp|mailto):[^>\s]{1,2000}>")
LINK_TARGET_RE = re.compile(r"\]\(([^()\s]{0,2000}(?: {1,3}\"[^\"\n]{0,200}\")?)\)")
BARE_URL_RE = re.compile(r"(?<![\w/@.])(?:https?://|www\.)[^\s<>()\[\]\"'`]{1,2000}")
HTML_TAG_RE = re.compile(r"</?[A-Za-z][A-Za-z0-9-]{0,30}(?:\s[^<>\n]{0,300})?/?>")
QUOTE_RES = (re.compile(r"(?<![^\s(\[—-])\"([^\"\n]{1,400})\""),
             re.compile(r"“([^”\n]{1,400})”"),
             re.compile(r"(?<![^\s(\[—-])‘([^’\n]{1,400})’(?![A-Za-z])"),
             re.compile(r"«([^»\n]{1,400})»"))
ABBREV = frozenset("mr mrs ms dr prof st vs etc e.g i.e inc ltd jr sr no fig cf al approx dept est mt u.s u.k "
                   "jan feb mar apr jun jul aug sep sept oct nov dec p pp vol ed eds co corp".split())
SENT_END_RE = re.compile(r"[.!?…][\"'”’)\]]{0,3}[ \t\n]{1,10}")
WORD_RE = re.compile(r"[A-Za-z0-9À-ɏ][A-Za-z0-9À-ɏ'’-]{0,40}")


def _mask(chars: list, start: int, end: int) -> None:
    for i in range(start, min(end, len(chars))):
        if chars[i] != "\n":
            chars[i] = " "


def _line_starts(text: str) -> list:
    out = [0]
    for m in re.finditer("\n", text):
        out.append(m.end())
    return out


def line_of(starts: list, pos: int) -> int:
    lo, hi = 0, len(starts)
    while lo < hi:
        mid = (lo + hi) // 2
        if starts[mid] <= pos:
            lo = mid + 1
        else:
            hi = mid
    return lo


def segment(doc: Doc) -> Seg:
    text = doc.text
    md = doc.fmt == "md"
    starts = _line_starts(text)
    lines = text.split("\n")
    prot: list = []
    warnings: list = []
    fence_info: list = []
    occupied = [False] * len(lines)           # a line wholly inside a protected block
    i = 0
    if md and lines and lines[0].strip() in ("---", "+++"):
        mark = lines[0].strip()
        for j in range(1, min(len(lines), 400)):
            if lines[j].strip() == mark:
                end = starts[j] + len(lines[j])
                prot.append(("front_matter", 0, end))
                for k in range(0, j + 1):
                    occupied[k] = True
                i = j + 1
                break
    while i < len(lines):
        line = lines[i]
        fm = FENCE_RE.match(line) if md or line.lstrip().startswith(("```", "~~~")) else None
        if fm:
            mark = fm.group(1)
            fence_info.append((fm.group(2).strip().split(" ")[0].lower() if fm.group(2).strip() else "", i + 1))
            close = None
            for j in range(i + 1, len(lines)):
                cm = re.match(r"^ {0,3}(" + re.escape(mark[0]) + "{" + str(len(mark)) + ",60}) {0,40}$", lines[j])
                if cm:
                    close = j
                    break
            last = close if close is not None else len(lines) - 1
            if close is None:
                warnings.append(f"unclosed code fence at L{i + 1}: protected to the end")
            prot.append(("code_block", starts[i], starts[last] + len(lines[last])))
            for k in range(i, last + 1):
                occupied[k] = True
            i = last + 1
            continue
        if md and line.startswith(("    ", "\t")) and line.strip() and (i == 0 or not lines[i - 1].strip()):
            prev = next((lines[k] for k in range(i - 1, -1, -1) if lines[k].strip()), "")
            if not ITEM_RE.match(prev) and not prev.startswith(("    ", "\t")):
                j = i
                while j + 1 < len(lines) and (lines[j + 1].startswith(("    ", "\t")) or not lines[j + 1].strip()):
                    j += 1
                while j > i and not lines[j].strip():
                    j -= 1
                prot.append(("code_block", starts[i], starts[j] + len(lines[j])))
                for k in range(i, j + 1):
                    occupied[k] = True
                i = j + 1
                continue
        if md and TABLE_RULE_RE.match(line):
            prot.append(("table_rule", starts[i], starts[i] + len(line)))
            occupied[i] = True
        elif md and REFDEF_RE.match(line):
            prot.append(("refdef", starts[i], starts[i] + len(line)))
            occupied[i] = True
        i += 1
    # HTML comments, anywhere outside code
    for m in re.finditer(r"<!--", text):
        if any(k in ("code_block", "front_matter") and s <= m.start() < e for k, s, e in prot):
            continue
        end = text.find("-->", m.end())
        end = len(text) if end < 0 else end + 3
        if not any(k == "comment" and s <= m.start() < e for k, s, e in prot):
            prot.append(("comment", m.start(), end))
    block_spans = [(s, e) for k, s, e in prot]

    def free(a: int, b: int) -> bool:
        return not any(s < b and a < e for s, e in block_spans)

    # inline spans, line by line outside the blocks
    inline: list = []
    for li, line in enumerate(lines):
        if occupied[li] or not line:
            continue
        base = starts[li]
        taken: list = []
        if md or "`" in line:
            pos = 0
            while True:
                m = BACKTICKS_RE.search(line, pos)
                if not m:
                    break
                run = m.group(0)
                close = re.compile(r"(?<!`)" + "`" * len(run) + r"(?!`)").search(line, m.end())
                if close:
                    taken.append((m.start(), close.end()))
                    inline.append(("code", base + m.start(), base + close.end()))
                    pos = close.end()
                else:
                    pos = m.end()

        def clear(a: int, b: int) -> bool:
            return not any(s < b and a < e for s, e in taken)

        for rx, kind, grp in ((AUTOLINK_RE, "url", 0), (LINK_TARGET_RE, "url", 1), (BARE_URL_RE, "url", 0),
                              (HTML_TAG_RE, "html", 0)):
            for m in rx.finditer(line):
                a, b = m.span(grp)
                if kind == "url" and grp == 0 and rx is BARE_URL_RE:
                    while b > a and line[b - 1] in ".,;:!?":
                        b -= 1
                    if line[a:b].count(")") > line[a:b].count("("):
                        b = a + line[a:b].rfind(")")
                if b > a and clear(a, b) and free(base + a, base + b):
                    taken.append((a, b))
                    inline.append((kind, base + a, base + b))
    prot += inline
    prot.sort(key=lambda t: t[1])
    chars = list(text)
    for k, s, e in prot:
        if k != "url" and k != "html":
            _mask(chars, s, e)
    code_masked = "".join(chars)
    for k, s, e in prot:
        if k in ("url", "html"):
            _mask(chars, s, e)
    quotes = []
    masked_for_quotes = "".join(chars)
    for rx in QUOTE_RES:
        for m in rx.finditer(masked_for_quotes):
            inner = m.group(1)
            if len(WORD_RE.findall(inner)) >= 2:
                quotes.append((m.start(), m.end()))
                _mask(chars, m.start(), m.end())
    tell = "".join(chars).replace("’", "'").replace(" ", " ")
    blocks, headings, table_rows = _blocks(tell, lines, starts, occupied, md)
    sentences = []
    for bi, b in enumerate(blocks):
        for s, e in split_sentences(tell, b.start, b.end):
            sentences.append((s, e, bi))
    return Seg(text, doc.fmt, prot, code_masked, tell, blocks, sentences, starts, warnings, fence_info,
               headings, table_rows, quotes)


def _blocks(tell: str, lines: list, starts: list, occupied: list, md: bool):
    blocks: list = []
    headings: list = []
    table_rows: list = []
    cur = None
    for li, raw in enumerate(lines):
        line = tell[starts[li]:starts[li] + len(raw)]
        if occupied[li] or not line.strip():
            cur = None
            continue
        base = starts[li]
        hm = HEADING_RE.match(line) if md else None
        wm = WIKI_HEADING_RE.match(line.strip()) if not hm else None
        if hm or wm:
            level = len((hm or wm).group(1))
            g = hm or wm
            off = line.find(g.group(2)) if g.group(2) else len(line)
            blocks.append(Block("heading", base + off, base + off + len(g.group(2)), level))
            headings.append((level, g.group(2).strip(), base + off, li + 1))
            cur = None
            continue
        if md and line.lstrip().startswith("|") and line.rstrip().endswith("|"):
            table_rows.append(raw.count("|") - raw.count("\\|"))
            pos = line.find("|") + 1
            for cell in line.strip().strip("|").split("|"):
                cs = line.find(cell, pos)
                if cell.strip():
                    lead = len(cell) - len(cell.lstrip())
                    blocks.append(Block("cell", base + cs + lead, base + cs + len(cell.rstrip())))
                pos = cs + len(cell) + 1
            cur = None
            continue
        im = ITEM_RE.match(line)
        if im:
            cur = Block("item", base + im.end(), base + len(line.rstrip()))
            blocks.append(cur)
            continue
        if cur is not None and cur.kind in ("para", "item"):
            cur.end = base + len(line.rstrip())
        else:
            lead = len(line) - len(line.lstrip())
            cur = Block("para", base + lead, base + len(line.rstrip()))
            blocks.append(cur)
    return blocks, headings, table_rows


def split_sentences(text: str, start: int, end: int) -> list:
    out = []
    s = start
    while s < end and text[s].isspace():
        s += 1
    for m in SENT_END_RE.finditer(text, start, end):
        cut = m.end()
        if cut >= end:
            break
        nxt = text[cut] if cut < len(text) else ""
        if not (nxt.isupper() or nxt.isdigit() or nxt in "\"'“‘(["):
            continue
        before = text[max(s, m.start() - 12):m.start()]
        tok = re.findall(r"(?<![0-9])[A-Za-z.]{1,10}$", before)     # "the 1990s." ends a sentence: no initial
        if text[m.start()] == "." and tok:
            word = tok[0].lower().rstrip(".")
            if word in ABBREV or (len(word) == 1 and word.isalpha()):
                continue
        e = m.end()
        while e > s and text[e - 1].isspace():
            e -= 1
        if e > s:
            out.append((s, e))
        s = cut
    e = end
    while e > s and text[e - 1].isspace():
        e -= 1
    if e > s:
        out.append((s, e))
    return out


def words_in(text: str, a: int = 0, b: int | None = None) -> list:
    return [m.start() for m in WORD_RE.finditer(text, a, len(text) if b is None else b)]


# -------------------------------------------------------------------------------------- detection
@dataclasses.dataclass
class Hit:
    id: str
    start: int
    end: int
    weight: float = 1.0
    strength: str | None = None     # a per-hit override (escalation, paragraph scale)
    voice: bool = False


def _inflect(word: str) -> str:
    w = re.escape(word)
    if word.endswith("e") and len(word) > 3:
        return re.escape(word[:-1]) + r"(?:e|es|ed|ing)"
    if word.endswith("y") and len(word) > 3 and word[-2] not in "aeiou":
        return re.escape(word[:-1]) + r"(?:y|ies|ied|ying)"
    if word.endswith(("ly", "ous", "ful", "al", "ic", "ent", "ant", "ive", "less", "ing")):
        return w
    return w + r"(?:s|es|ed|ing)?"


def term_regex(t) -> str:
    if t.rx:
        return t.rx
    if t.kind == "word" and " " not in t.text:
        return r"\b" + _inflect(t.text.lower()) + r"\b"
    parts = []
    for tok in re.split(r"(\{x\}| )", t.text.lower()):
        if tok == "{x}":
            parts.append(r"[a-z'-]{1,30}(?: [a-z'-]{1,30}){0,3}")
        elif tok == " ":
            parts.append(r"\s{1,3}")
        elif tok:
            parts.append(re.escape(tok))
    body = "".join(parts)
    lead = r"\b" if t.text[:1].isalnum() else ""
    tail = r"\b" if t.text[-1:].isalnum() else ""
    return lead + body + tail


@dataclasses.dataclass
class Compiled:
    p: object
    rxs: list            # [(compiled, weight)]


_COMPILED: dict = {}


def compiled() -> dict:
    if _COMPILED:
        return _COMPILED
    by_pat: dict = {}
    for t in HP.TERMS:
        if t.scanned and t.kind != "artifact":
            by_pat.setdefault(t.pattern, []).append(t)
    for p in HP.PATTERNS:
        if not HP.active(p) or p.detect == "manual":
            continue
        flags = 0 if p.case else re.I
        rxs = [(re.compile(r, flags | re.M), 1.0) for r in p.rx]
        groups: dict = {}
        for t in by_pat.get(p.id, []):
            groups.setdefault(t.weight, []).append(term_regex(t))
        for w, parts in sorted(groups.items()):
            for k in range(0, len(parts), 60):
                rxs.append((re.compile("|".join(f"(?:{x})" for x in parts[k:k + 60]), re.I | re.M), w))
        _COMPILED[p.id] = Compiled(p, rxs)
    return _COMPILED


def _chunks(a: int, b: int, size: int):
    while a < b:
        yield a, min(b, a + size)
        a += size


class Ctx:
    """Everything a detector needs about one text."""

    def __init__(self, doc: Doc, seg: Seg, register: str):
        self.doc, self.seg, self.register = doc, seg, register
        self.tell = seg.tell
        self.word_pos = [m.start() for b in seg.blocks for m in WORD_RE.finditer(seg.tell, b.start, b.end)]
        self.word_pos.sort()
        self.prose_words = len(self.word_pos)
        self._by_block: dict = {}
        for s in seg.sentences:
            self._by_block.setdefault(s[2], []).append(s)
        self._joined: dict = {}

    def sentence_text(self, s) -> str:
        return self.tell[s[0]:s[1]]

    def block_sents(self, bi: int) -> list:
        return self._by_block.get(bi, [])

    def word_index(self, pos: int) -> int:
        return line_of(self.word_pos, pos) - 1 if self.word_pos else 0

    def joined(self, unit: str) -> tuple:
        """The units a regex runs on, each cut to chunks of at most chunk_chars, joined by a NUL
        line so no match crosses from one into the next: (text, piece starts in it, piece starts
        in the original, piece ends in the original). One pass per regex instead of one per unit."""
        if unit in self._joined:
            return self._joined[unit]
        size = HP.THRESHOLDS["chunk_chars"]
        if unit == "sentence":
            units = [(s[0], s[1]) for s in self.seg.sentences]
        elif unit == "text":
            units = [(b.start, b.end) for b in self.seg.blocks]
        else:
            units = []
            starts = self.seg.line_starts
            for li, st in enumerate(starts):
                en = starts[li + 1] - 1 if li + 1 < len(starts) else len(self.tell)
                if en > st:
                    units.append((st, en))
        src = self.seg.code_masked.replace("\u2019", "'") if unit == "raw" else self.tell
        parts, jstarts, ostarts, oends = [], [], [], []
        pos = 0
        for a, b in units:
            for ca, cb in _chunks(a, b, size):
                piece = src[ca:cb].replace("\n", " ")
                jstarts.append(pos)
                ostarts.append(ca)
                oends.append(cb)
                parts.append(piece)
                pos += len(piece) + len(JOIN)
        self._joined[unit] = (JOIN.join(parts), jstarts, ostarts, oends, parts)
        return self._joined[unit]


JOIN = "\n\x00\n"


def run_rx(ctx: Ctx, c: Compiled) -> list:
    p = c.p
    if p.unit == "last":
        return []
    text, jstarts, ostarts, oends, parts = ctx.joined(p.unit)
    out = []
    redo: set = set()
    for rx, w in c.rxs:
        for m in rx.finditer(text):
            if m.end() <= m.start():
                continue
            k = line_of(jstarts, m.start()) - 1
            if "\x00" in m.group(0) or m.end() > jstarts[k] + len(parts[k]):
                redo.add((k, id(rx)))
                redo.add((k + 1, id(rx)))
                continue
            off = ostarts[k] - jstarts[k]
            out.append(Hit(p.id, m.start() + off, m.end() + off, w))
    if redo:                    # a match ran over a boundary: those pieces again, one at a time
        by_id = {id(rx): (rx, w) for rx, w in c.rxs}
        for k, rid in sorted(redo):
            if k >= len(parts):
                continue
            rx, w = by_id[rid]
            for m in rx.finditer(parts[k]):
                if m.end() > m.start():
                    out.append(Hit(p.id, ostarts[k] + m.start(), ostarts[k] + m.end(), w))
    return out


# --- heuristics -------------------------------------------------------------------------------
ANSWER_RE = re.compile(r"^(?:yes|no|absolutely|exactly|not quite|nope|sure|simple|definitely|of course|not really|totally)\b", re.I)
EMPHASIS_CAPS = frozenset("NEVER ALWAYS EVERY NOTHING EVERYTHING ABSOLUTELY REALLY HUGE TOTALLY LITERALLY INSANE "
                          "ZERO NOBODY EVERYONE MASSIVE".split())
STOP = frozenset("a an the and or but of to in on at for with by from as is are was were be been it its this that "
                 "these those there their they them he she his her we our you your i me my not no so if then than "
                 "into over under about after before up down out more most less very just also only can will would "
                 "should could may might must do does did has have had what which who whom when where why how all "
                 "any each every some such own same other new one".split())
EMOJI_RANGES = ((0x1F300, 0x1FAFF), (0x2600, 0x27BF), (0x1F000, 0x1F2FF), (0x2B00, 0x2BFF))
ARROWS = "→➡⇒➔➙"


def is_emoji(ch: str) -> bool:
    o = ord(ch)
    return any(a <= o <= b for a, b in EMOJI_RANGES) or ch in ARROWS or unicodedata.category(ch) == "So"


def content_words(s: str) -> list:
    return [w.lower() for w in WORD_RE.findall(s) if w.lower() not in STOP and len(w) > 2]


def h_res11(ctx: Ctx, p) -> list:
    paras = [b for b in ctx.seg.blocks if b.kind == "para"]
    if not paras or len(ctx.seg.sentences) < 2:
        return []
    b = paras[-1]
    t = ctx.tell[b.start:b.end].rstrip()
    if len(WORD_RE.findall(t)) >= 6 and t[-1:].isalnum() and b.end >= len(ctx.tell.rstrip()) - 2:
        return [Hit(p.id, max(b.start, b.end - 30), b.end)]
    return []


def h_res13(ctx: Ctx, p) -> list:
    out = []
    for info, line in ctx.seg.fence_info:
        if info in ("wikitext", "wiki", "mediawiki"):
            pos = ctx.seg.line_starts[line - 1]
            out.append(Hit(p.id, pos, pos + 3 + len(info)))
    for m in re.finditer(r"<mark>", ctx.seg.text):
        out.append(Hit(p.id, m.start(), m.end()))
    t = ctx.seg.text.strip()
    if t.startswith("<nowiki>") and t.endswith("</nowiki>") and len(t) > 200:
        s = ctx.seg.text.find("<nowiki>")
        out.append(Hit(p.id, s, s + 8))
    return out


SPLIT_A = re.compile(r"^(?:this|that|it) (?:does not|doesn't|isn't|is not|was not|wasn't) (?:mean|about)\b"
                     r"|^(?:this|that|it|they)(?:'s| is| was|'re| are) not (?:just|only|merely|simply|about)\b"
                     r"|^(?:this|that|it|they) (?:isn't|wasn't|aren't) (?:just|only|merely|simply|about)\b", re.I)
SPLIT_B = re.compile(r"^(?:it|this|that|they)(?: means| is about| was about| is| was|'s|'re| are)\b", re.I)


def h_stg01(ctx: Ctx, p) -> list:
    out = []
    ss = ctx.seg.sentences
    for k in range(len(ss) - 1):
        a, b = ss[k], ss[k + 1]
        if a[2] == b[2] and SPLIT_A.search(ctx.sentence_text(a)) and SPLIT_B.search(ctx.sentence_text(b)):
            out.append(Hit(p.id, a[0], b[1]))
    return out


NOT_RE = re.compile(r"^not (?:a|an|the|just|one|some|for)\b", re.I)


def h_stg02(ctx: Ctx, p) -> list:
    out = []
    for bi in range(len(ctx.seg.blocks)):
        ss = ctx.block_sents(bi)
        k = 0
        while k < len(ss):
            j = k
            while j < len(ss) and NOT_RE.search(ctx.sentence_text(ss[j])) and len(WORD_RE.findall(ctx.sentence_text(ss[j]))) <= 8:
                j += 1
            if j - k >= 2 and j < len(ss) and not re.search(r"\bnot\b", ctx.sentence_text(ss[j]), re.I):
                out.append(Hit(p.id, ss[k][0], ss[j][1]))
                k = j + 1
            else:
                k += 1
    return out


def h_stg06(ctx: Ctx, p) -> list:
    out = []
    ss = ctx.seg.sentences
    for k in range(len(ss) - 1):
        a, b = ss[k], ss[k + 1]
        ta, tb = ctx.sentence_text(a), ctx.sentence_text(b)
        if a[2] == b[2] and ta.endswith("?") and len(WORD_RE.findall(ta)) <= 20 and \
                len(WORD_RE.findall(tb)) <= 6 and ANSWER_RE.search(tb):
            out.append(Hit(p.id, a[0], b[1]))
    return out


def h_cls01(ctx: Ctx, p) -> list:
    out = []
    rxs = [re.compile(r, re.I) for r in p.rx]
    paras = [(bi, b) for bi, b in enumerate(ctx.seg.blocks) if b.kind == "para"]
    prev_sents: list = []
    for bi, b in paras:
        ss = ctx.block_sents(bi)
        cands = []
        if len(ss) >= 2:
            cands.append((ss[-1], ss[:-1]))
        elif len(ss) == 1 and len(prev_sents) >= 3:
            cands.append((ss[0], prev_sents))
        for last, earlier in cands:
            t = ctx.sentence_text(last)
            if any(r.search(t) for r in rxs):
                out.append(Hit(p.id, last[0], last[1]))
                continue
            cw = content_words(t)
            if 0 < len(WORD_RE.findall(t)) <= 6 and cw:
                prior = set(w for s in earlier for w in content_words(ctx.sentence_text(s)))
                if sum(1 for w in cw if w in prior) / len(cw) >= 0.6:
                    out.append(Hit(p.id, last[0], last[1]))
        prev_sents = ss
    return out


def h_cls03(ctx: Ctx, p) -> list:
    out = []
    for bi in range(len(ctx.seg.blocks)):
        ss = ctx.block_sents(bi)
        run = []
        for s in ss + [None]:
            short = s is not None and len(WORD_RE.findall(ctx.sentence_text(s))) <= 3 and ctx.sentence_text(s).endswith(".")
            if short:
                run.append(s)
                continue
            if len(run) >= 3:
                out.append(Hit(p.id, run[0][0], run[-1][1]))
            run = []
    for m in re.finditer(r"\b([a-z]{1,8})\. ([a-z]{1,8})\. ([a-z]{1,8})\.", ctx.tell):
        out.append(Hit(p.id, m.start(), m.end()))
    for m in re.finditer(r"\b[A-Z]{4,12}\b", ctx.tell):
        if m.group(0) in EMPHASIS_CAPS:
            out.append(Hit(p.id, m.start(), m.end()))
    return out


TRIAD_RE = re.compile(r"\b([a-z][a-z'-]{1,20}(?: [a-z][a-z'-]{1,20})?), ([a-z][a-z'-]{1,20}(?: [a-z][a-z'-]{1,20})?),? and ([a-z][a-z'-]{1,20}(?: [a-z][a-z'-]{1,20})?)\b")


def h_cls07(ctx: Ctx, p) -> list:
    found = []
    for s in ctx.seg.sentences:
        for m in TRIAD_RE.finditer(ctx.sentence_text(s)):
            found.append(Hit(p.id, s[0] + m.start(), s[0] + m.end()))
    out = []
    if len(found) >= 2 and ctx.prose_words and len(found) * 100 / ctx.prose_words >= HP.THRESHOLDS["triad_per_100_words"]:
        out += found
    ss = ctx.seg.sentences
    for k in range(len(ss) - 2):
        heads = [tuple(w.lower() for w in WORD_RE.findall(ctx.sentence_text(s))[:2]) for s in ss[k:k + 3]]
        if len(heads[0]) == 2 and heads[0] == heads[1] == heads[2] and ss[k][2] == ss[k + 2][2]:
            out.append(Hit(p.id, ss[k][0], ss[k + 2][1], strength="medium"))
    return out


def h_cls08(ctx: Ctx, p) -> list:
    out = []
    ss = ctx.seg.sentences
    k = 0
    while k < len(ss):
        first = (WORD_RE.findall(ctx.sentence_text(ss[k]))[:1] or [""])[0].lower()
        j = k
        while j + 1 < len(ss) and (WORD_RE.findall(ctx.sentence_text(ss[j + 1]))[:1] or [""])[0].lower() == first:
            j += 1
        if first and first not in ("the", "a", "an") and j - k >= 2:
            out.append(Hit(p.id, ss[k][0], ss[j][1]))
        k = j + 1
    return out


def sentence_lengths(ctx: Ctx) -> list:
    return [len(WORD_RE.findall(ctx.sentence_text(s))) for s in ctx.seg.sentences
            if ctx.seg.blocks[s[2]].kind == "para"]


def cv(xs: list) -> float:
    if len(xs) < 2:
        return 0.0
    mean = sum(xs) / len(xs)
    if mean == 0:
        return 0.0
    return math.sqrt(sum((x - mean) ** 2 for x in xs) / len(xs)) / mean


def h_cls09(ctx: Ctx, p) -> list:
    th = HP.THRESHOLDS
    lens = sentence_lengths(ctx)
    paras = [b for b in ctx.seg.blocks if b.kind == "para"]
    if not paras:
        return []
    out = []
    prose = "".join(ctx.tell[b.start:b.end] for b in paras)
    lo, hi = th["rhythm_band"]
    if ctx.prose_words >= th["rhythm_min_words"] and not re.search(r"[;:—–()!?]", prose) and lens and \
            sum(1 for n in lens if lo <= n <= hi) / len(lens) >= th["rhythm_share"]:
        out.append(Hit(p.id, paras[0].start, paras[0].start + 1))
    if len(lens) >= th["cv_min_sentences"] and cv(lens) < th["cv_low"]:
        out.append(Hit(p.id, paras[-1].start, paras[-1].start + 1))
    return out


def h_cls12(ctx: Ctx, p) -> list:
    seen: dict = {}
    for bi, b in enumerate(ctx.seg.blocks):
        ss = ctx.block_sents(bi)
        if b.kind == "para" and len(ss) >= 2:
            key = " ".join(w.lower() for w in WORD_RE.findall(ctx.sentence_text(ss[-1])))
            if key:
                seen.setdefault(key, []).append(ss[-1])
    out = []
    for key, lst in seen.items():
        if len(lst) >= 2:
            out += [Hit(p.id, s[0], s[1]) for s in lst]
    return out


def h_cls14(ctx: Ctx, p) -> list:
    out = []
    run: list = []
    for bi, b in enumerate(ctx.seg.blocks + [None]):
        ok = b is not None and b.kind == "para" and len(ctx.block_sents(bi)) == 1 and \
            len(WORD_RE.findall(ctx.tell[b.start:b.end])) <= 12
        if ok:
            run.append(b)
            continue
        if len(run) >= 5:
            out.append(Hit(p.id, run[0].start, run[-1].end))
        run = []
    return out


def h_cls15(ctx: Ctx, p) -> list:
    hits = [Hit(p.id, s[0] + m.start(), s[0] + m.end()) for s in ctx.seg.sentences
            for m in re.finditer(r", [a-z]{3,20}ing\b", ctx.sentence_text(s))]
    if len(hits) >= 3 and ctx.prose_words and len(hits) * 100 / ctx.prose_words >= HP.THRESHOLDS["ing_tail_per_100_words"]:
        return hits
    return []


def h_cls04(ctx: Ctx, p) -> list:
    rx = re.compile(p.rx[0], re.I)
    paras = [(bi, b) for bi, b in enumerate(ctx.seg.blocks) if b.kind == "para"]
    out = []
    for bi, b in paras[-2:]:
        ss = ctx.block_sents(bi)
        if ss and rx.search(ctx.sentence_text(ss[0])):
            out.append(Hit(p.id, ss[0][0], ss[0][1]))
    if ctx.register in ("chat", "email", "pr"):
        for level, text, pos, line in ctx.seg.headings:
            if re.match(r"^conclusions?:?$", text.strip(), re.I):
                out.append(Hit(p.id, pos, pos + len(text)))
    return out


def h_lex03(ctx: Ctx, p) -> list:
    hits = run_rx(ctx, compiled()[p.id])
    win, need = HP.THRESHOLDS["lex03_window_words"], HP.THRESHOLDS["lex03_medium_hits"]
    idx = [ctx.word_index(h.start) for h in hits]
    for k in range(len(hits)):
        if sum(1 for j in range(len(hits)) if 0 <= idx[j] - idx[k] < win) >= need:
            for j in range(len(hits)):
                if 0 <= idx[j] - idx[k] < win:
                    hits[j].strength = "medium"
    return hits


BOLD_RE = re.compile(r"\*\*([^*\n]{1,60})\*\*|__([^_\n]{1,60})__")


def h_fmt01(ctx: Ctx, p) -> list:
    hits, terms = [], {}
    for b in ctx.seg.blocks:
        if b.kind in ("para", "item"):
            for m in BOLD_RE.finditer(ctx.tell, b.start, b.end):
                hits.append(Hit(p.id, m.start(), m.end()))
                key = (m.group(1) or m.group(2) or "").lower()
                terms[key] = terms.get(key, 0) + 1
    dense = ctx.prose_words and len(hits) >= 3 and len(hits) >= ctx.prose_words / HP.THRESHOLDS["bold_per_words"]
    if dense or any(v >= 3 for v in terms.values()):
        return hits
    return []


LABEL_RE = re.compile(r"\*\*([^*\n]{1,40})\*\*")


def h_fmt02(ctx: Ctx, p) -> list:
    rx = re.compile(p.rx[0])
    out = []
    lines = ctx.tell.split("\n")
    run: list = []
    for li, line in enumerate(lines + [""]):
        if rx.match(line):
            run.append(li)
            continue
        if line.strip() and run and ITEM_RE.match(line):
            run = []
            continue
        # a label used twice is a category (a changelog's Added/Fixed), not decoration: the guard
        labels = [m.group(1).strip(" :").lower() for m in (LABEL_RE.search(lines[k]) for k in run) if m]
        if len(run) >= 2 and len(set(labels)) == len(labels):
            for k in run:
                st = ctx.seg.line_starts[k]
                out.append(Hit(p.id, st, st + len(lines[k])))
        run = []
    return out


def h_fmt03(ctx: Ctx, p) -> list:
    items = [b for b in ctx.seg.blocks if b.kind == "item"]
    out = []
    stock = [h for h in ctx.seg.headings if re.match(r"^(?:overview|key (?:points|takeaways)|summary|conclusion)\b", h[1], re.I)]
    for h in stock:
        out.append(Hit(p.id, h[2], h[2] + len(h[1])))
    if ctx.prose_words < HP.THRESHOLDS["short_answer_words"] and (ctx.seg.headings or len(items) >= 3) and not out:
        first = ctx.seg.headings[0][2] if ctx.seg.headings else items[0].start
        out.append(Hit(p.id, first, first + 1))
    return out


SMALL = frozenset("a an and as at but by for from in into nor of on or the to with vs via per".split())


def _title_case(text: str) -> bool:
    ws = [w for w in re.findall(r"[A-Za-z][A-Za-z'-]{0,40}", text)]
    big = [w for w in ws[1:] if w.lower() not in SMALL]
    return len(ws) >= 4 and bool(big) and sum(1 for w in big if w[0].isupper()) / len(big) >= 0.75


def h_fmt04(ctx: Ctx, p) -> list:
    hs = ctx.seg.headings
    sentence_case = [h for h in hs if len(re.findall(r"[A-Za-z]{2,40}", h[1])) >= 2 and not _title_case(h[1])
                     and any(w[0].islower() for w in re.findall(r"[A-Za-z][A-Za-z'-]{0,40}", h[1])[1:])]
    if not sentence_case:
        return []
    return [Hit(p.id, h[2], h[2] + len(h[1])) for h in hs if _title_case(h[1])]


def h_fmt05(ctx: Ctx, p) -> list:
    out = []
    for b in ctx.seg.blocks:
        if b.kind in ("heading", "item"):
            t = ctx.seg.text[b.start:b.end].lstrip("*_ ")
            if t and is_emoji(t[0]):
                out.append(Hit(p.id, b.start, b.start + 2))
    return out


def h_fmt06(ctx: Ctx, p) -> list:
    lines = ctx.tell.split("\n")
    rules = []
    for li, line in enumerate(lines):
        if re.match(r"^ {0,3}(?:-{3,40}|\*{3,40}|_{3,40}) {0,10}$", line) and (li == 0 or not lines[li - 1].strip()):
            nxt = next((lines[k] for k in range(li + 1, len(lines)) if lines[k].strip()), "")
            if HEADING_RE.match(nxt) or WIKI_HEADING_RE.match(nxt.strip()):
                rules.append(li)
    if len(rules) >= 2 and len(rules) >= 0.6 * max(1, len(ctx.seg.headings) - 1):
        return [Hit(p.id, ctx.seg.line_starts[li], ctx.seg.line_starts[li] + 3) for li in rules]
    return []


def h_fmt07(ctx: Ctx, p) -> list:
    out = []
    blocks = ctx.seg.blocks
    for bi, b in enumerate(blocks):
        if b.kind != "heading" or bi + 1 >= len(blocks) or blocks[bi + 1].kind != "para":
            continue
        ss = ctx.block_sents(bi + 1)
        if not ss:
            continue
        first = ctx.sentence_text(ss[0])
        hw = set(content_words(ctx.tell[b.start:b.end]))
        sw = set(content_words(first))
        if hw and len(WORD_RE.findall(first)) <= 6 and len(hw & sw) / len(hw) >= 0.6:
            out.append(Hit(p.id, ss[0][0], ss[0][1]))
    return out


def h_fmt10(ctx: Ctx, p) -> list:
    rows = ctx.seg.table_rows
    rules = [s for k, s, e in ctx.seg.protected if k == "table_rule"]
    if len(rules) == 1 and 2 <= len(rows) <= 3:
        return [Hit(p.id, rules[0], rules[0] + 3)]
    return []


def _rate(n: int, words: int) -> float:
    return n * 1000 / words if words else 0.0


DASH_RE = re.compile(r"(?<!\d)[—–](?!\d)| -- ")


def prose_text(ctx: Ctx) -> str:
    return "\n".join(ctx.tell[b.start:b.end] for b in ctx.seg.blocks if b.kind in ("para", "item", "cell"))


def h_fmt11(ctx: Ctx, p) -> list:
    hits = []
    for b in ctx.seg.blocks:
        for m in DASH_RE.finditer(ctx.tell, b.start, b.end):
            hits.append(Hit(p.id, m.start(), m.end()))
    norm = HP.REGISTER_NORMS.get(ctx.register, HP.REGISTER_NORMS["technical"])["dash"]
    spaced = len(re.findall(r" [—–] ", prose_text(ctx)))
    if len(hits) >= 2 and _rate(len(hits) + spaced, ctx.prose_words) > norm:
        return hits
    return []


def h_fmt12(ctx: Ctx, p) -> list:
    t = "\n".join(ctx.seg.code_masked[b.start:b.end] for b in ctx.seg.blocks)
    if '"' in t and ("“" in t or "”" in t):
        pos = ctx.seg.code_masked.find("“")
        pos = pos if pos >= 0 else ctx.seg.code_masked.find("”")
        return [Hit(p.id, pos, pos + 1)]
    return []


def h_fmt13(ctx: Ctx, p) -> list:
    hits = [Hit(p.id, b.start + m.start(), b.start + m.end()) for b in ctx.seg.blocks
            for m in re.finditer("!", ctx.tell[b.start:b.end])]
    norm = HP.REGISTER_NORMS.get(ctx.register, HP.REGISTER_NORMS["technical"])["exclaim"]
    return hits if len(hits) >= 3 and _rate(len(hits), ctx.prose_words) > norm else []


def h_fmt14(ctx: Ctx, p) -> list:
    hs = ctx.seg.headings
    out = []
    if sum(1 for h in hs if h[0] == 1) >= 2:
        out += [Hit(p.id, h[2], h[2] + len(h[1])) for h in hs if h[0] == 1]
    for a, b in zip(hs, hs[1:]):
        if b[0] > a[0] + 1:
            out.append(Hit(p.id, b[2], b[2] + len(b[1])))
    return out


def h_fmt15(ctx: Ctx, p) -> list:
    lines = ctx.tell.split("\n")
    out, run = [], []
    for li, line in enumerate(lines + [""]):
        if re.match(r"^[A-Z][A-Za-z ]{1,20}: \S", line) and not ITEM_RE.match(line):
            run.append(li)
            continue
        if len(run) >= 3:
            out += [Hit(p.id, ctx.seg.line_starts[k], ctx.seg.line_starts[k] + len(lines[k])) for k in run]
        run = []
    return out


def h_cmt05(ctx: Ctx, p) -> list:
    lines = [(li, l) for li, l in enumerate(ctx.tell.split("\n")) if l.strip()]
    out = []
    if lines and re.match(r"^(?:dear|hi|hello|greetings)\b[^\n]{0,40},? {0,3}$", lines[0][1].strip(), re.I):
        st = ctx.seg.line_starts[lines[0][0]]
        out.append(Hit(p.id, st, st + len(lines[0][1])))
    for li, l in lines[-3:]:
        if re.match(r"^(?:best regards|kind regards|warm regards|regards|sincerely|yours sincerely|yours truly|"
                    r"thank you|thanks|cheers|best wishes),? {0,3}$", l.strip(), re.I):
            st = ctx.seg.line_starts[li]
            out.append(Hit(p.id, st, st + len(l)))
    return out


def h_wik01(ctx: Ctx, p) -> list:
    if not ctx.seg.sentences:
        return []
    s = ctx.seg.sentences[0]
    if re.search(p.rx[0], ctx.sentence_text(s), re.I):
        return [Hit(p.id, s[0], s[1])]
    return []


def h_wik05(ctx: Ctx, p) -> list:
    out = []
    for b in ctx.seg.blocks:
        found = list(re.finditer(r"\bWP:[A-Z0-9]{1,20}\b", ctx.seg.code_masked[b.start:b.end]))
        if len(found) >= 4:
            out += [Hit(p.id, b.start + m.start(), b.start + m.end()) for m in found]
        for m in re.finditer(r"\bper WP(?:,| and) WP\b", ctx.seg.code_masked[b.start:b.end]):
            out.append(Hit(p.id, b.start + m.start(), b.start + m.end()))
    return out


HEURISTICS = {
    "RES-11": h_res11, "RES-13": h_res13, "STG-01": h_stg01, "STG-02": h_stg02, "STG-06": h_stg06,
    "CLS-01": h_cls01, "CLS-03": h_cls03, "CLS-04": h_cls04, "CLS-07": h_cls07, "CLS-08": h_cls08,
    "CLS-09": h_cls09, "CLS-12": h_cls12, "CLS-14": h_cls14, "CLS-15": h_cls15, "LEX-03": h_lex03,
    "FMT-01": h_fmt01, "FMT-02": h_fmt02, "FMT-03": h_fmt03, "FMT-04": h_fmt04, "FMT-05": h_fmt05,
    "FMT-06": h_fmt06, "FMT-07": h_fmt07, "FMT-10": h_fmt10, "FMT-11": h_fmt11, "FMT-12": h_fmt12,
    "FMT-13": h_fmt13, "FMT-14": h_fmt14, "FMT-15": h_fmt15, "CMT-05": h_cmt05, "WIK-01": h_wik01,
    "WIK-05": h_wik05,
}
# Detectors whose own function replaces the generic rx run (they read p.rx themselves).
OWN_RX = {"CLS-01", "CLS-04", "LEX-03", "FMT-02", "WIK-01"}
LEXICAL_FAMILIES = ("STG", "CLS", "INF", "ATT", "LEX", "RDR", "CMT", "FIC", "WIK")
STRUCTURAL_IDS = {"CLS-03", "CLS-09", "CLS-14", "CLS-15"}

ENGLISH_HINT = frozenset("the and of to in is that it for was on are with as be this by not or have from at "
                         "but they you we his her".split())


def is_english(ctx: Ctx) -> bool:
    ws = [w.lower() for w in WORD_RE.findall(prose_text(ctx))]
    if len(ws) < 30:
        return True
    return sum(1 for w in ws if w in ENGLISH_HINT) / len(ws) >= 0.06


def detect(ctx: Ctx, ids: set | None = None, gate: bool = True, deadline: float | None = None) -> tuple:
    """Run every active detector. gate=False ignores register and scope gating (the data tests
    use it on samples). Returns (hits, notes)."""
    notes: list = []
    english = is_english(ctx)
    if not english:
        notes.append("not English: word lists skipped; residue, formatting and structure only")
    hits: list = []
    for pid, c in compiled().items():
        if ids is not None and pid not in ids:
            continue
        p = c.p
        if gate:
            if p.registers and ctx.register not in p.registers:
                continue
            if p.scope == "wiki" and ctx.register != "wiki":
                continue
            if not english and p.family in LEXICAL_FAMILIES and pid not in STRUCTURAL_IDS:
                continue
        if pid == "FMT-08" and Path(ctx.doc.name).suffix.lower() in (".md", ".markdown"):
            continue                    # a .md file renders Markdown: it is no plain target
        if deadline is not None and time.perf_counter() > deadline:
            notes.append("partial scan: the time budget ran out; some patterns were not checked")
            break
        found = [] if pid in OWN_RX else run_rx(ctx, c)
        if pid in HEURISTICS:
            found += HEURISTICS[pid](ctx, p)
        hits += found
    for pid, fn in HEURISTICS.items():
        if pid not in compiled() and (ids is None or pid in ids):
            p = HP.BY_ID[pid]
            if gate and ((p.registers and ctx.register not in p.registers) or (p.scope == "wiki" and ctx.register != "wiki")):
                continue
            hits += fn(ctx, p)
    return dedupe(hits), notes


def dedupe(hits: list) -> list:
    hits.sort(key=lambda h: (h.start, -(h.end - h.start), h.id))
    out: list = []
    seen: dict = {}
    for h in hits:
        prev = seen.get(h.id)
        if prev is not None and h.start < prev.end:          # the same id overlapping itself
            if h.strength and not prev.strength:
                prev.strength = h.strength
            continue
        out.append(h)
        seen[h.id] = h
    return out


# ------------------------------------------------------------------------------------- the verdict
RANK = {"strong": 3, "medium": 2, "weak": 1, "flag": 0, "keep": -1, "info": -1}


def base_strength(p, register: str) -> str:
    for reg, s in p.reg_strength:
        if reg == register:
            return s
    return p.strength


def resolve(hits: list, register: str) -> list:
    """Final strength per hit: escalation, per-hit overrides, register overrides; then a weak hit
    inside a stronger one is dropped (a word inside a phrase is one tell)."""
    counts: dict = {}
    for h in hits:
        counts[h.id] = counts.get(h.id, 0) + 1
    for h in hits:
        p = HP.BY_ID[h.id]
        s = base_strength(p, register)
        if h.strength and RANK[h.strength] > RANK[s] and s != "flag":
            s = h.strength
        if p.escalate and counts[h.id] >= p.escalate and s in ("medium", "weak"):
            s = "strong"
        h.strength = s
    strong = sorted((h.start, h.end) for h in hits if h.strength in ("strong", "medium"))
    starts = [a for a, _ in strong]
    reach, top = [], -1
    for _, e in strong:                 # reach[i]: the furthest end among the first i+1 spans
        top = max(top, e)
        reach.append(top)
    out = []
    for h in hits:
        k = line_of(starts, h.start) - 1
        if h.strength == "weak" and k >= 0 and reach[k] >= h.end:
            continue
        out.append(h)
    return out


@dataclasses.dataclass
class ScanResult:
    doc: Doc
    seg: Seg
    register: dict
    hits: list
    words_total: int
    words_prose: int
    verdict: str
    reasons: list
    clusters: list
    weak_per_1k: float
    voice: dict | None
    notes: list
    readability: dict | None = None


# Rate-based detectors fire only when a whole text is over a rate; each is one tell, however many
# marks it points at, so a dash-heavy writer is not a "cluster" of dashes.
RATE_IDS = frozenset(("FMT-01", "FMT-11", "FMT-13", "CLS-07", "CLS-15"))


def counted_weak(hits: list) -> list:
    out, seen = [], set()
    for h in sorted(hits, key=lambda h: h.start):
        if h.strength != "weak" or h.voice:
            continue
        if h.id in RATE_IDS:
            if h.id in seen:
                continue
            seen.add(h.id)
        out.append(h)
    return out


def clusters_of(ctx: Ctx, hits: list) -> list:
    th = HP.THRESHOLDS
    weak = counted_weak(hits)
    idx = [ctx.word_index(h.start) for h in weak]
    out = []
    k = 0
    while k < len(weak):
        j = k
        while j + 1 < len(weak) and idx[j + 1] - idx[k] < th["cluster_window_words"]:
            j += 1
        win = weak[k:j + 1]
        ids = {h.id for h in win}
        total = sum(h.weight for h in win)
        same = max((sum(1 for h in win if h.id == i) for i in ids), default=0)
        if (total >= th["cluster_min_hits"] and len(ids) >= th["cluster_min_ids"]) or same >= th["cluster_same_id"]:
            out.append({"from_word": idx[k], "to_word": idx[j],
                        "lines": [line_of(ctx.seg.line_starts, win[0].start), line_of(ctx.seg.line_starts, win[-1].start)],
                        "ids": sorted(ids)})
            k = j + 1
        else:
            k += 1
    return out


def verdict_of(hits: list, register: str, clusters: list, weak_per_1k: float, prose_words: int) -> tuple:
    counted = [h for h in hits if not h.voice]
    reasons = []
    strong = [h for h in counted if h.strength == "strong"]
    medium = [h for h in counted if h.strength == "medium"]
    if strong:
        reasons.append(f"strong {strong[0].id}")
    if medium:
        if register in HP.FORMAL:
            reasons.append(f"medium {medium[0].id} in a formal register")
        else:
            fams = sorted({h.id.split('-')[0] for h in medium})
            if len(fams) >= 2:
                reasons.append(f"medium tells from {len(fams)} families")
            elif [h for h in counted if h.strength in ("weak", "strong") and h.id.split('-')[0] not in fams]:
                reasons.append(f"medium {medium[0].id} beside another family's tell")
    if clusters:
        reasons.append(f"weak cluster ({', '.join(clusters[0]['ids'])})")
    th = HP.THRESHOLDS
    if prose_words >= th["min_words_for_density"] and weak_per_1k >= th["weak_density_per_1k"]:
        reasons.append(f"weak density {weak_per_1k:.1f} per 1,000 words")
    return ("review" if reasons else "leave"), reasons


# --------------------------------------------------------------------------------------- registers
REG_FEATURES = {
    "technical": (r"^ {0,3}(?:```|~~~)", r"^#{1,4} ", r"`[^`\n]{1,80}`", r"(?:^|\s)(?:\$ |npm |pip |git |python |sudo )", r"\b(?:install|config|api|cli|server|function|deploy|version|build|repo)\b",
                  r"(?:[\w-]{1,40}/){1,5}[\w.-]{1,40}\.\w{1,4}"),
    "academic": (r"\bet al\.", r"\(\s{0,2}[A-Z][a-z]{1,30}(?: et al\.)?,? \d{4}\)", r"\b(?:we propose|results|method|methods|findings|participants|significant|hypothesis|sample)\b"),
    "business": (r"\bQ[1-4]\b", r"\b(?:revenue|kpis?|stakeholders?|roadmap|quarter|margin|customers?|growth|budget|okrs?)\b", r"[$€£]\d"),
    "email": (r"^(?:hi|hello|dear)\b[^\n]{0,40},\s{0,3}$", r"^(?:best|thanks|regards|cheers|sincerely|kind regards|best regards)[,!]?\s{0,3}$", r"\b(?:attached|let me know|follow up|meeting|thanks)\b"),
    "casual": (r"(?-i:[.!?] {1,3}[a-z])", r"\b(?:lol|lmao|tbh|ngl|omg|gonna|wanna|kinda)\b", r"!{1,3}", r"\b(?:awesome|cool|terrible|worst|honestly|yeah)\b"),
    "fiction": (r"\b(?:said|asked|whispered|replied|shouted)\b", r"\b(?:she|he) (?:felt|looked|turned|walked|smiled|stared|pushed|knew|stepped|lifted|ran|stood|wondered)\b",
                r"[\"“][^\"”\n]{1,200}[,.!?][\"”]", r"\b(?:her|his) (?:heart|breath|eyes|hands?|fingers?|voice)\b"),
    "chat": (r"(?-i:^[a-z][^\n.]{0,60}$)", r"\b(?:lol|tbh|ngl|idk|imo|btw)\b", r"[\U0001F300-\U0001FAFF]"),
    "pr": (r"\b(?:LGTM|nit:|PR|merge|rebase|diff|commit|approve)\b", r"(?<!\w)@[A-Za-z0-9_-]{2,39}", r"\b(?:this change|the patch|the fix|ci)\b"),
    "wiki": (r"\[\[", r"\{\{", r"^={2,4}[^=\n]{1,80}={2,4}\s{0,2}$", r"\bWP:[A-Z]{1,15}"),
}
_REG_RX = {k: [re.compile(r, re.I | re.M) if k not in ("pr",) else re.compile(r, re.M) for r in v] for k, v in REG_FEATURES.items()}


def infer_register(seg: Seg) -> tuple:
    raw = seg.text[:60000]
    text = seg.code_masked[:60000]          # code is technical evidence, never chat or casual
    words = max(1, len(WORD_RE.findall(raw)))
    scores = {}
    for reg, rxs in _REG_RX.items():
        n = sum(min(20, len(r.findall(raw if reg == "technical" else text))) for r in rxs)
        scores[reg] = n * 100 / words
    scores["email"] *= 1.5
    best = sorted(scores.items(), key=lambda kv: (-kv[1], HP.REGISTERS.index(kv[0])))
    if best[0][1] == 0:
        return "technical", best[1][0], "low"
    conf = "high" if best[0][1] >= 1.5 * max(best[1][1], 0.01) else "low"
    return best[0][0], best[1][0], conf


# ------------------------------------------------------------------------------------------- voice
def style_rates(ctx: Ctx) -> dict:
    t = prose_text(ctx)
    lens = sentence_lengths(ctx)
    w = ctx.prose_words or 1
    starts = [ctx.sentence_text(s)[:1] for s in ctx.seg.sentences]
    return {
        "words": ctx.prose_words,
        "dash_per_1k": round(_rate(len(DASH_RE.findall(t)), w), 1),
        "mean_sentence": round(sum(lens) / len(lens), 1) if lens else 0.0,
        "sentence_cv": round(cv(lens), 2),
        "contractions_per_100": round(len(re.findall(r"\b\w{1,10}'(?:s|t|re|ve|ll|d|m)\b", t)) * 100 / w, 1),
        "exclaim_per_1k": round(_rate(t.count("!"), w), 1),
        "semicolon_per_1k": round(_rate(t.count(";"), w), 1),
        "colon_per_1k": round(_rate(t.count(":"), w), 1),
        "paren_per_1k": round(_rate(t.count("("), w), 1),
        "lowercase_start": round(sum(1 for c in starts if c.islower()) / len(starts), 2) if starts else 0.0,
        "emoji": sum(1 for ch in t if ord(ch) > 0x2000 and is_emoji(ch)),
    }


def count_band(expected: float, sample_count: int | None = None) -> tuple:
    """The whole counts in the central 95% of what a writer at the sample's rate puts in the rewrite
    (R-h-2 N4). The count varies with the rewrite (Poisson) and with the sample's own rate, read from
    `sample_count` marks: together a negative binomial, variance E + E^2/n. Its exact tails, not
    E +/- 2 sd, so a band near zero stays honest: CP20's 4.3 expected dashes from 15 gives 1-10 (no
    dash FAILs), CP19b's 2.4 gives 0-6, and 1 expected gives 0-3, never one count alone. Fewer
    sample marks widen the band smoothly; there is no cut-off count."""
    if sample_count is None:
        pk, step = math.exp(-expected), (lambda k: expected / (k + 1))
    else:
        r = float(sample_count)
        q = expected / (r + expected)
        pk, step = (1 - q) ** r, (lambda k: (k + r) / (k + 1) * q)
    cdf, k, lo = 0.0, 0, None
    while k < 100_000:
        cdf += pk
        if lo is None and cdf > 0.025:
            lo = k
        if cdf >= 0.975:
            break
        pk *= step(k)
        k += 1
    return lo or 0, k


VOICE_MARKS = (("dashes", DASH_RE), ("semicolons", re.compile(";")), ("parentheses", re.compile(r"\(")))


def voice_bands(vctx: Ctx, nctx: Ctx) -> list:
    """The rewrite against the voice sample (1.11.1, the voice FAIL): each mark's count in the band
    the sample's rate gives at the rewrite's length, and mean sentence length and its spread (CV)
    within half of the sample's. One list for check's FAIL lines and the eval's hz-voice-rates.
    A mark the sample never uses sets no band (it cannot forbid one), a one- or two-sentence rewrite
    has no mean to compare, a sample's spread under 0.05 sets no band a person could hit, and under
    voice_band_min_words every band is marked inform-only."""
    if not vctx.prose_words or not nctx.prose_words:
        return []
    tv, tn = prose_text(vctx), prose_text(nctx)
    out = []
    for name, rx in VOICE_MARKS:
        nv, nn = len(rx.findall(tv)), len(rx.findall(tn))
        if not nv:
            continue
        lo, hi = count_band(nv * nctx.prose_words / vctx.prose_words, nv)
        out.append({"feature": name, "value": nn, "lo": lo, "hi": hi, "ok": lo <= nn <= hi,
                    "sample": round(_rate(nv, vctx.prose_words), 1), "words": nctx.prose_words})
    lv, ln = sentence_lengths(vctx), sentence_lengths(nctx)
    if lv and len(ln) >= 3:
        mv, mn = sum(lv) / len(lv), sum(ln) / len(ln)
        out.append({"feature": "mean sentence", "value": round(mn, 1), "lo": round(0.5 * mv, 1),
                    "hi": round(1.5 * mv, 1), "ok": 0.5 * mv <= mn <= 1.5 * mv, "sample": round(mv, 1)})
        if len(lv) >= 4 and len(ln) >= 4 and cv(lv) >= 0.05:   # spread means little over fewer sentences
            v, n = cv(lv), cv(ln)
            out.append({"feature": "sentence CV", "value": round(n, 2), "lo": round(0.5 * v, 2),
                        "hi": round(1.5 * v, 2), "ok": 0.5 * v <= n <= 1.5 * v, "sample": round(v, 2)})
    if vctx.prose_words < HP.THRESHOLDS["voice_band_min_words"]:
        for b in out:
            b["inform"] = True
    return out


def voice_gap_lines(bands: list, inform: bool = False) -> list:
    """The gaps of the gating bands, or with inform=True those of a sample too short to gate."""
    out = []
    for b in bands:
        if b["ok"] or bool(b.get("inform")) != inform:
            continue
        tail = (f" (sample under {HP.THRESHOLDS['voice_band_min_words']} words: inform only)"
                if inform else "")
        if "words" in b:
            out.append(f"voice gap: {b['feature']} {b['value']} in {b['words']} words; the sample's "
                       f"{b['sample']} per 1,000 gives {b['lo']}-{b['hi']}{tail}")
        else:
            out.append(f"voice gap: {b['feature']} {b['value']}, the sample's {b['sample']} "
                       f"(band {b['lo']}-{b['hi']}){tail}")
    return out


def mark_voice(ctx: Ctx, hits: list, voice_ctx: Ctx, voice_hits: list) -> None:
    if voice_ctx.prose_words < HP.THRESHOLDS["voice_min_words"]:
        return
    vd: dict = {}
    for h in voice_hits:
        vd[h.id] = vd.get(h.id, 0) + 1
    td: dict = {}
    for h in hits:
        td[h.id] = td.get(h.id, 0) + 1
    for h in hits:
        dv = _rate(vd.get(h.id, 0), voice_ctx.prose_words)
        dt = _rate(td[h.id], ctx.prose_words)
        if dv and dv >= 0.5 * dt:
            h.voice = True


# ------------------------------------------------------------------------------------- readability
def syllables(word: str) -> int:
    w = word.lower().strip("'")
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:es|ed|e)$", "", w)
    return max(1, len(re.findall(r"[aeiouy]{1,4}", w)))


def readability(ctx: Ctx) -> dict:
    t = prose_text(ctx)
    ws = WORD_RE.findall(t)
    ns = max(1, len([s for s in ctx.seg.sentences if ctx.seg.blocks[s[2]].kind == "para"]))
    if not ws:
        return {"fre": 0.0, "fk_grade": 0.0, "words_per_sentence": 0.0, "syllables_per_word": 0.0}
    wps = len(ws) / ns
    spw = sum(syllables(w) for w in ws) / len(ws)
    return {"fre": round(206.835 - 1.015 * wps - 84.6 * spw, 1), "fk_grade": round(0.39 * wps + 11.8 * spw - 15.59, 1),
            "words_per_sentence": round(wps, 1), "syllables_per_word": round(spw, 2)}


# ------------------------------------------------------------------------------------------- scan
def make_ctx(doc: Doc, register: str | None) -> tuple:
    seg = segment(doc)
    reg_name, runner, conf = infer_register(seg)
    if register:
        reg = {"name": register, "source": "flag", "runner_up": reg_name if reg_name != register else runner,
               "confidence": "high"}
    else:
        reg = {"name": reg_name, "source": "inferred", "runner_up": runner, "confidence": conf}
    return Ctx(doc, seg, reg["name"]), reg


def scan(doc: Doc, register: str | None = None, voice: Doc | None = None, want_read: bool = False,
         budget: float | None = None, limit: bool = False) -> ScanResult:
    ctx, reg = make_ctx(doc, register)
    if limit and ctx.prose_words > MAX_PROSE_WORDS:
        raise InputError(f"{doc.name}: over {MAX_PROSE_WORDS:,} prose words: scan a section (a heading or a line range)")
    deadline = time.perf_counter() + (HP.THRESHOLDS["time_budget_s"] if budget is None else budget)
    hits, notes = detect(ctx, deadline=deadline)
    hits = resolve(hits, ctx.register)
    vinfo = None
    if voice is not None:
        vctx, _ = make_ctx(voice, ctx.register)
        vh, _ = detect(vctx)
        vh = resolve(vh, ctx.register)
        mark_voice(ctx, hits, vctx, vh)
        vinfo = style_rates(vctx)
        vinfo["name"] = voice.name
        if vctx.prose_words < HP.THRESHOLDS["voice_min_words"]:
            notes.append(f"voice sample under {HP.THRESHOLDS['voice_min_words']} words: rates only, no tells marked voice-normal")
    weak_w = sum(h.weight for h in counted_weak(hits))
    per_1k = round(_rate(weak_w, ctx.prose_words), 1)
    cl = clusters_of(ctx, hits)
    verdict, reasons = verdict_of(hits, ctx.register, cl, per_1k, ctx.prose_words)
    if not any(b.kind in ("para", "item", "cell", "heading") for b in ctx.seg.blocks) or ctx.prose_words == 0:
        notes.append("no prose found")
    notes += ctx.seg.warnings
    return ScanResult(doc, ctx.seg, reg, hits, len(WORD_RE.findall(doc.text)), ctx.prose_words, verdict, reasons,
                      cl, per_1k, vinfo, notes, readability(ctx) if want_read else None)


def quote_of(seg: Seg, h: Hit, n: int = 60) -> str:
    q = " ".join(seg.text[h.start:h.end].split())
    return q if len(q) <= n else q[:n - 3].rstrip() + "..."


def hits_by_id(hits: list) -> dict:
    by: dict = {}
    for h in hits:
        by.setdefault(h.id, []).append(h)
    return by


def protected_counts(seg: Seg) -> dict:
    c: dict = {}
    for k, s, e in seg.protected:
        c[k] = c.get(k, 0) + 1
    return c


PROT_LABELS = (("code_block", "code block"), ("code", "inline code"), ("url", "link target"),
               ("comment", "comment"), ("html", "html tag"), ("refdef", "link definition"),
               ("table_rule", "table rule"))


def protected_summary(pc: dict) -> str:
    def label(k: str, name: str) -> str:
        return name if pc[k] == 1 or k == "code" else name + "s"
    return " · ".join(f"{pc[k]} {label(k, name)}" for k, name in PROT_LABELS if pc.get(k))


def _clip(s: str, n: int) -> str:
    return s if len(s) <= n else s[:n - 3].rstrip() + "..."


_LIST_LINE = re.compile(r"\s{0,6}(?:[-*+]|\d{1,3}[.)])\s")


def paragraphs_of(text: str) -> list:
    """(start offset, paragraph number) for each line. A paragraph is a blank-line block; a bare `>`
    line also ends one (a quote's paragraphs); a list is one even with blank lines between its items,
    and a table is one (R-hz2 R2: the scan and manual.md use this one meaning)."""
    lines = text.split("\n")
    out, pos, para, prev_item = [], 0, 0, False
    pending_break = False
    for ln in lines:
        bare = not ln.strip() or re.fullmatch(r"\s{0,6}>[\s>]{0,20}", ln) is not None
        if bare:
            pending_break = True
        else:
            item = _LIST_LINE.match(ln) is not None
            if pending_break and not (item and prev_item):
                para += 1
            pending_break = False
            prev_item = item
        out.append((pos, para))
        pos += len(ln) + 1
    return out


def acting_big(hits: list, register: str | None) -> list:
    """The strong hits, and the medium hits that act by verdict_of's rule (a formal register, two
    families, or another family's weak or strong tell beside): only these make a weak tell act (R-hz2 R1)."""
    counted = [h for h in hits if not h.voice]
    strong = [h for h in counted if h.strength == "strong"]
    medium = [h for h in counted if h.strength == "medium"]
    fams = {h.id.split("-")[0] for h in medium}
    acts = register in HP.FORMAL or len(fams) >= 2 or any(
        h.strength in ("weak", "strong") and h.id.split("-")[0] not in fams for h in counted)
    return strong + (medium if acts else [])


def weak_reach(seg: Seg, hits: list, register: str | None) -> set:
    """Starts of the weak hits in the paragraph of an acting strong or medium hit, within about 150
    words of it (the cluster window): the hits the scan marks `acts:`."""
    big = acting_big(hits, register)
    if not big:
        return set()
    paras = paragraphs_of(seg.text)
    starts = [p for p, _ in paras]
    words = [m.start() for m in re.finditer(r"(?<!\S)\S", seg.text)]

    def para(pos: int) -> int:
        return paras[max(0, bisect.bisect_right(starts, pos) - 1)][1]

    def word(pos: int) -> int:
        return bisect.bisect_right(words, pos)
    reach = HP.THRESHOLDS["cluster_window_words"]
    anchors = [(para(h.start), word(h.start)) for h in big]
    return {h.start for h in hits if h.strength == "weak" and not h.voice and
            any(p == para(h.start) and abs(w - word(h.start)) <= reach for p, w in anchors)}


def render_hit_lines(seg: Seg, hits: list, limit: int = 30, register: str | None = None,
                     verdict: str | None = None) -> list:
    by = hits_by_id([h for h in hits if not h.voice])
    # a weak tell acts beside an acting strong or medium one (weak_reach); a LEAVE verdict acts on none
    near = set() if verdict == "leave" else weak_reach(seg, hits, register)
    order = sorted(by.items(), key=lambda kv: (-max(RANK[h.strength] for h in kv[1]), kv[0]))
    out = []
    for k, (pid, hs) in enumerate(order):
        if len(out) >= limit:
            out.append(f"... {len(order) - k} more ids (use --json)")
            break
        p = HP.BY_ID[pid]
        st = max((h.strength for h in hs), key=lambda s: RANK[s])
        label = {"strong": "STRONG", "medium": "MED   ", "weak": "WEAK  ", "flag": "FLAG  "}.get(st, st.upper())
        lines = [line_of(seg.line_starts, h.start) for h in hs]
        if st == "weak":
            terms = []
            for h in hs:
                t = _clip(" ".join(seg.text[h.start:h.end].split()).lower().strip(".,;:!? "), 30)
                if t not in terms:
                    terms.append(t)
            where = f"L{min(lines)}" + (f"-L{max(lines)}" if max(lines) != min(lines) else "")
            acts = sorted({line_of(seg.line_starts, h.start) for h in hs if h.start in near})
            act = f" · acts: {', '.join(f'L{n}' for n in acts)} (near an acting strong or medium tell)" if acts else ""
            out.append(f"{label} {pid} {p.name} ×{len(hs)} ({_clip(', '.join(terms[:5]), 60)}) · {where}{act}")
            continue
        spans = " · ".join(f"L{line_of(seg.line_starts, h.start)} \"{quote_of(seg, h, 40)}\"" for h in hs[:2])
        out.append(f"{label} {pid} {p.name} ×{len(hs)} · {spans}")
        out.append(f"       guard: {_clip(p.guard, 110)} | fix: {_clip(p.fix, 110)}")
    voiced = sorted({h.id for h in hits if h.voice})
    if voiced:
        out.append("voice-normal (not counted): " + ", ".join(voiced))
    return out


def counts_line(hits: list) -> dict:
    c = {"strong": 0, "medium": 0, "weak": len(counted_weak(hits)), "flag": 0}
    for h in hits:
        if not h.voice and h.strength in ("strong", "medium", "flag"):
            c[h.strength] += 1
    return c


def render_scan(r: ScanResult) -> str:
    reg = r.register
    src = "flag" if reg["source"] == "flag" else f"inferred; runner-up {reg['runner_up']}"
    pc = protected_counts(r.seg)
    c = counts_line(r.hits)
    lines = [f"humanize scan · {r.words_total} words ({r.words_prose} prose) · register {reg['name']} ({src}) · catalog {HP.CATALOG_DATE}",
             "protected " + (protected_summary(pc) or "none")
             + f" · front matter {'yes' if 'front_matter' in pc else 'no'}"]
    cl = f"; cluster L{r.clusters[0]['lines'][0]}-L{r.clusters[0]['lines'][1]}" if r.clusters else ""
    lines.append(f"verdict {r.verdict.upper()} · strong {c['strong']} · medium {c['medium']} · weak {c['weak']} "
                 f"({r.weak_per_1k} per 1,000{cl})" + (f" · flags {c['flag']}" if c["flag"] else ""))
    if r.reasons:
        lines.append("reasons " + "; ".join(r.reasons))
    lines += render_hit_lines(r.seg, r.hits, register=r.register["name"], verdict=r.verdict)
    if r.voice:
        v = r.voice
        lines.append(f"voice  {v['name']}: {v['words']} words · dashes/1k {v['dash_per_1k']} · mean sentence {v['mean_sentence']} "
                     f"· CV {v['sentence_cv']} · contractions/100 {v['contractions_per_100']} · !/1k {v['exclaim_per_1k']} "
                     f"· ;/1k {v['semicolon_per_1k']} · ()/1k {v['paren_per_1k']} · lowercase starts {v['lowercase_start']} "
                     f"· emoji {v['emoji']}")
    else:
        lines.append("voice  none")
    if r.readability:
        rd = r.readability
        lines.append(f"read FRE {rd['fre']:.0f} · FK grade {rd['fk_grade']} · words/sentence {rd['words_per_sentence']:.0f}")
    for n in r.notes:
        lines.append(f"note   {n}")
    return "\n".join(lines) + "\n"


def hits_json(seg: Seg, hits: list) -> list:
    out = []
    for pid, hs in sorted(hits_by_id(hits).items()):
        st = max((h.strength for h in hs), key=lambda s: RANK[s])
        out.append({"id": pid, "strength": st, "count": len(hs), "voice": any(h.voice for h in hs),
                    "spans": [[h.start, h.end, line_of(seg.line_starts, h.start), quote_of(seg, h)] for h in hs[:5]]})
    return out


def scan_json(r: ScanResult) -> dict:
    c = counts_line(r.hits)
    return {"tool": "humanize_scan", "version": VERSION, "catalog": HP.CATALOG_DATE, "mode": "scan",
            "register": r.register, "words": {"total": r.words_total, "prose": r.words_prose},
            "protected": {"counts": protected_counts(r.seg)},
            "hits": {"orig": hits_json(r.seg, r.hits)},
            "density": {"orig": {"strong": c["strong"], "medium": c["medium"], "weak_per_1k": r.weak_per_1k, "flags": c["flag"]}},
            "clusters": r.clusters, "verdict": {"action": r.verdict, "reasons": r.reasons},
            "voice": r.voice, "readability": r.readability, "notes": r.notes}


# ------------------------------------------------------------------------------------------- facts
@dataclasses.dataclass
class Fact:
    cls: str
    norm: str
    shown: str
    start: int
    line: int = 0
    soft: bool = False      # read from "a"/"an" before a unit: matches "1 <unit>", never lost or added alone


MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
          "november", "december")
MON3 = {m[:3]: i + 1 for i, m in enumerate(MONTHS)}
MON3["sept"] = 9
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
NUM_WORDS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
             "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
             "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
             "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
UNITS_ONLY = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9}
ORD_WORDS = {"first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8,
             "ninth": 9, "tenth": 10}
MEASURE_NOUNS = r"(?:place|round|prize|edition|floor|grade|century|time|year|day|week|month|half|anniversary|term|season|generation|largest|biggest|highest|lowest)"
UNIT_CANON = {
    "ms": "ms", "millisecond": "ms", "milliseconds": "ms",
    "s": "s", "sec": "s", "secs": "s", "second": "s", "seconds": "s",
    "min": "min", "mins": "min", "minute": "min", "minutes": "min",
    "h": "h", "hr": "h", "hrs": "h", "hour": "h", "hours": "h",
    "day": "day", "days": "day", "week": "week", "weeks": "week", "month": "month", "months": "month",
    "year": "year", "years": "year", "yr": "year", "yrs": "year",
    "km": "km", "kilometre": "km", "kilometres": "km", "kilometer": "km", "kilometers": "km",
    "m": "m", "metre": "m", "metres": "m", "meter": "m", "meters": "m",
    "cm": "cm", "centimetre": "cm", "centimetres": "cm", "centimeter": "cm", "centimeters": "cm",
    "mm": "mm", "millimetre": "mm", "millimetres": "mm", "millimeter": "mm", "millimeters": "mm",
    "kg": "kg", "kilogram": "kg", "kilograms": "kg", "g": "g", "gram": "g", "grams": "g",
    "lb": "lb", "lbs": "lb", "gb": "GB", "mb": "MB", "kb": "KB", "tb": "TB", "ghz": "GHz", "mhz": "MHz",
    "°c": "C", "°f": "F", "px": "px", "pt": "pt", "x": "x", "mile": "mile", "miles": "mile",
    "people": "people", "users": "users", "employees": "employees",
}
_UNIT_ALT = "|".join(sorted((re.escape(k) for k in UNIT_CANON), key=len, reverse=True))
# a sign right after a name or a closing bracket is an operator: `len(rows)-1` holds 1, not -1
NUMBER_CORE = r"(?<![\w.,])(?:(?<![)\]])[-+−])?(?:\d{1,3}(?:,\d{3}){1,5}|\d{1,15})(?:\.\d{1,6})?(?![\d])"
SCALE = {"k": 1e3, "thousand": 1e3, "m": 1e6, "million": 1e6, "mn": 1e6, "bn": 1e9, "b": 1e9, "billion": 1e9}
QUAL_RE = re.compile(r"(?:\b(about|around|roughly|approximately|nearly|almost|more than|over|at least|less than|under|up to|at most)\s{1,3})$", re.I)
QUAL = {"about": "~", "around": "~", "roughly": "~", "approximately": "~", "nearly": "~", "almost": "~",
        "more than": ">", "over": ">", "at least": ">=", "less than": "<", "under": "<", "up to": "<=", "at most": "<="}
COMMON_CAPS = frozenset(
    "the a an this that these those it its in on at for with by from as is are was were be but and or if then when "
    "where why how what who which we you he she they i our your his her their my me us them there here not no yes "
    "so also only just all any each every some many most more less one two three new first last next after before "
    "today tomorrow yesterday however although though while because since until unless once now still even both "
    "either neither nor overall finally additionally moreover furthermore notably importantly meanwhile instead "
    "please thanks thank hi hello dear note warning tip step see read use run add set get make keep let our "
    "speed cost setup performance security overview summary conclusion introduction background goal goals risk "
    "plan owner status result results update updates feature features fix fixes change changes".split())
CAPS_COMMON = frozenset("NEVER ALWAYS IMPORTANT NOTE WARNING TODO FIXME CAUTION TIP YES NO OK AND OR NOT THE ALL NEW "
                        "FREE NOW EVERY MUST SHOULD MAY REALLY HUGE STOP DO DONE NOTHING EVERYTHING ABSOLUTELY "
                        "TOTALLY ZERO NOBODY EVERYONE MASSIVE READ THIS THAT HERE".split())


class Masker:
    """A working copy of a text for fact extraction: NFKC per character with a map back to the
    original offsets, so later same-length masks and rewrites keep every offset."""

    def __init__(self, text: str):
        out, back = [], []
        for i, ch in enumerate(text):
            n = unicodedata.normalize("NFKC", ch) if ord(ch) > 127 else ch
            if ch in "‘’":
                n = "'"
            elif ch in "“”«»":
                n = '"'
            elif ch in "−‒":
                n = "-"
            elif ch in "   ":
                n = " "
            out.append(n)
            back.extend([i] * len(n))
        self.s = "".join(out)
        self.base = self.s          # before any mask: where sentences start (a masked date ate its period)
        self.back = back + [len(text)]
        self.soft: set = set()      # positions of a "1" read from "a"/"an" before a unit

    def orig(self, pos: int) -> int:
        return self.back[min(pos, len(self.back) - 1)]

    def mask(self, a: int, b: int) -> None:
        self.s = self.s[:a] + "".join("\n" if c == "\n" else " " for c in self.s[a:b]) + self.s[b:]

    def replace_same(self, a: int, b: int, new: str) -> None:
        new = new.rjust(b - a)
        self.s = self.s[:a] + new + self.s[b:]


def _f(x: str) -> float:
    return float(x.replace(",", "").replace("−", "-"))


def _numstr(v: float) -> str:
    return ("%f" % v).rstrip("0").rstrip(".") if v != int(v) else str(int(v))


def _finditer_chunked(rx, s: str):
    size = 4000
    pos = 0
    n = len(s)
    while pos < n:
        end = min(n, pos + size)
        if end < n:
            cut = s.rfind("\n", pos, end)
            if cut <= pos:
                cut = s.rfind(" ", pos, end)
            end = cut + 1 if cut > pos else end
        for m in rx.finditer(s, pos, end):
            yield m
        pos = end


def extract_facts(doc: Doc, seg: Seg | None = None, known_names: set | None = None) -> list:
    seg = seg or segment(doc)
    mk = Masker(doc.text)
    starts = seg.line_starts
    facts: list = []

    def add(cls: str, norm: str, shown: str, pos: int) -> None:
        o = mk.orig(pos)
        facts.append(Fact(cls, norm, shown, o, line_of(starts, o), pos in mk.soft))

    # 1-3: protected spans (their positions are original offsets; the Masker is char-aligned for ASCII)
    fwd = {}
    for i, o in enumerate(mk.back[:-1]):
        fwd.setdefault(o, i)
    fwd[len(doc.text)] = len(mk.s)

    def fpos(o: int) -> int:
        return fwd.get(o, min(len(mk.s), o))

    for k, s, e in seg.protected:
        content = doc.text[s:e]
        if k in ("code_block", "front_matter", "comment", "code"):
            facts.append(Fact(k, content.strip("\n"), _clip(" ".join(content.split()), 40), s, line_of(starts, s)))
        elif k == "url":
            u = content.strip("<>").split(" ")[0]
            facts.append(Fact("url", u, _clip(u, 60), s, line_of(starts, s)))
        if k in ("code_block", "front_matter", "comment", "code", "url", "refdef", "table_rule"):
            mk.mask(fpos(s), fpos(e))
    # ordered-list markers are structure, not facts
    for m in re.finditer(r"^ {0,8}\d{1,3}[.)](?=[ \t])", mk.s, re.M):
        mk.mask(m.start(), m.end())
    # bare URLs in plain text are already protected; emails next
    for m in _finditer_chunked(re.compile(r"(?<![\w.+-])[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63}){1,5}\b"), mk.s):
        add("email", m.group(0).lower(), m.group(0), m.start())
        mk.mask(m.start(), m.end())
    path_rx = (re.compile(r"(?<![\w./\\-])(?:[A-Za-z]:[\\/]|~/|\.{1,2}/|/)[\w.-]{1,100}(?:[\\/][\w.-]{1,100}){0,30}"),
               re.compile(r"(?<![\w./-])[A-Za-z_][\w-]{0,99}(?:/[\w.-]{1,100}){1,20}\.[A-Za-z0-9]{1,5}\b"))
    for rx in path_rx:
        for m in _finditer_chunked(rx, mk.s):
            t = m.group(0).rstrip(".")
            segs = [x for x in re.split(r"[\\/]", t) if x]
            if re.fullmatch(r"\d{1,6}/\d{1,6}", t) or (len(segs) < 2 and not re.search(r"\.[A-Za-z0-9]{1,5}$", t)):
                continue
            add("path", t.replace("\\", "/"), t, m.start())
            mk.mask(m.start(), m.start() + len(t))
    cit_rx = (r"\[\d{1,4}(?:\s{0,2}[,–-]\s{0,2}\d{1,4}){0,20}\]",
              r"\([A-Z][\w'-]{1,40}(?: et al\.| and [A-Z][\w'-]{1,40}| & [A-Z][\w'-]{1,40})?,? \d{4}[a-z]?(?:, pp?\. ?\d{1,5}(?:-\d{1,5})?)?\)",
              r"\b[A-Z][\w'-]{1,40} et al\. \(\d{4}[a-z]?\)",
              r"\bdoi: ?10\.\d{4,9}/[^\s)]{1,200}", r"\b10\.\d{4,9}/[^\s)]{1,200}",
              r"\bISBN[- ]?(?:\d[- ]?){9}[\dX]", r"\barXiv:\d{4}\.\d{4,5}(?:v\d{1,3})?", r"\bRFC ?\d{1,5}\b",
              r"\bPMID:? ?\d{1,10}\b", r"(?<![\w&])#\d{1,7}\b", r"(?<![\w.@])@[A-Za-z0-9_-]{1,39}\b")
    for r in cit_rx:
        for m in _finditer_chunked(re.compile(r), mk.s):
            g = m.group(0)
            add("citation", re.sub(r"\s{1,5}", " ", g.rstrip(".,;")), g, m.start())
            mk.mask(m.start(), m.end())
    # 7 quotations: inner text must match exactly (straightened, whitespace collapsed, edge punctuation off)
    for rx in (re.compile(r"(?<![^\s(\[-])\"([^\"\n]{1,400})\""), re.compile(r"(?<![^\s(\[-])'([^'\n]{1,400})'(?![A-Za-z])")):
        for m in _finditer_chunked(rx, mk.s):
            inner = m.group(1)
            if len(WORD_RE.findall(inner)) >= 2:
                add("quote", " ".join(inner.split()).strip(".,;:!? "), _clip(inner, 50), m.start())
                mk.mask(m.start(), m.end())
    # U.S. = US
    for m in re.finditer(r"\b([A-Z])\.([A-Z])\.(?:([A-Z])\.)?", mk.s):
        mk.replace_same(m.start(), m.end(), "".join(g for g in m.groups() if g).ljust(m.end() - m.start()))
    for m in re.finditer(r"\b24/7\b", mk.s):              # an idiom, not a fraction
        mk.mask(m.start(), m.end())
    # 8 dates
    mon =r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"

    def mnum(s: str) -> int:
        return MON3.get(s.lower()[:4] if s.lower().startswith("sept") else s.lower()[:3], 0)

    date_rx = [
        (re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"), lambda m: f"{m[1]}-{m[2]}-{m[3]}"),
        (re.compile(r"\b(\d{1,2}) (" + mon + r")\.? (\d{4})\b", re.I), lambda m: f"{m[3]}-{mnum(m[2]):02d}-{int(m[1]):02d}"),
        (re.compile(r"\b(" + mon + r")\.? (\d{1,2})(?:st|nd|rd|th)?,? (\d{4})\b", re.I), lambda m: f"{m[3]}-{mnum(m[1]):02d}-{int(m[2]):02d}"),
        (re.compile(r"\b(" + mon + r")\.? (\d{4})\b", re.I), lambda m: f"{m[2]}-{mnum(m[1]):02d}"),
        (re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{2,4})\b"), lambda m: m[0]),
        (re.compile(r"\bQ([1-4]) ?(?:FY ?)?'?(\d{2,4})\b"), lambda m: f"Q{m[1]}-{m[2]}"),
        (re.compile(r"\b(first|second|third|fourth) quarter(?: of)?(?: (\d{4}))?\b", re.I),
         lambda m: f"Q{ORD_WORDS[m[1].lower()]}" + (f"-{m[2]}" if m[2] else "")),
        (re.compile(r"\bQ([1-4])\b"), lambda m: f"Q{m[1]}"),
        (re.compile(r"\bFY ?(\d{2,4})\b"), lambda m: f"FY{m[1]}"),
        # a decade, however written (1.12.0): "1990s", "1990's", "the '90s", "the 90s", "the nineties";
        # "early", "mid" and "late" stay in it ("early 1990s" -> "late 1990s" is a change, R-hz2 M2). A
        # bare "mid-90s" is a temperature or a score as often as a decade, so only "the 90s" reads bare
        (re.compile(r"\b(?:((?i:early|mid|late))[ -]{1,3})?(\d{3}0)['’]?s\b"), lambda m: _qdec(m[1], f"{m[2]}s")),
        (re.compile(r"(?:\b(early|mid|late)[ -]{1,3}|(?<![\w'’]))['’](\d)0s\b", re.I), lambda m: _qdec(m[1], _decade(m[2]))),
        (re.compile(r"\bthe\s{1,3}(\d)0s\b", re.I), lambda m: _decade(m[1])),
        (re.compile(r"\bthe\s{1,3}(?:(early|late|mid)[ -]{1,3})?(twent|thirt|fort|fift|sixt|sevent|eight|ninet)ies\b", re.I),
         lambda m: _qdec(m[1], _decade(str(DECADE_WORDS.index(m[2].lower()) + 2)))),
        (re.compile(r"\b(\d{1,2}):(\d{2})(?: ?([ap])\.?m\.?)?", re.I), lambda m: _time(m[1], m[2], m[3])),
        (re.compile(r"\b(\d{1,2}) ?([ap])\.?m\.?(?![a-z])", re.I), lambda m: _time(m[1], "00", m[2])),
        (re.compile(r"\b(" + mon + r")\.? (\d{1,2})(?:st|nd|rd|th)?\b(?![,:]? ?\d)", re.I), lambda m: f"{mnum(m[1]):02d}-{int(m[2]):02d}"),
        (re.compile(r"(?<![\w.,$€£-])(1[5-9]\d\d|20\d\d)(?![\w%]|[.,]\d|\s{0,2}(?:%|percent))"), lambda m: m[1]),
        (re.compile(r"\b(?:(?:in|on|by|since|until|till|from|of|last|next|this|early|late|mid-|during|through) {1,3})(May|March|August)\b"),
         lambda m: f"month:{mnum(m[1])}"),
        (re.compile(r"\b(?:in|since|until|till|of|early|mid-|late) {1,3}(may|march|august)"
                    r"(?=[ \t]{0,3}(?:[,.;:!?)]|\n|$)| {1,3}(?:next|last|this) {1,3}year\b)"),
         lambda m: f"month:{mnum(m[1])}"),
        (re.compile(r"\b(January|February|April|June|July|September|October|November|December|Jan|Feb|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\b\.?"),
         lambda m: f"month:{mnum(m[1])}"),
        (re.compile(r"\b(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)s?\b"),
         lambda m: f"weekday:{WEEKDAYS.index(m[1].lower()) + 1}"),
    ]
    # a bare "mid-90s" is a temperature, a score or an age as often as a decade: no fact (R-hz2 D1)
    for m in re.finditer(r"\b(?:early|mid|late)[ -]{1,3}\d0s\b", mk.s, re.I):
        mk.mask(m.start(), m.end())
    for rx, norm in date_rx:
        for m in _finditer_chunked(rx, mk.s):
            if rx.pattern.startswith(r"\b(January") and m.group(1) in ("May", "March", "August"):
                continue
            add("date", norm(m), m.group(0), m.start())
            mk.mask(m.start(), m.end())
    # number words to digits (same length, right-aligned), before the numeric classes (M4)
    _number_words(mk)
    # 9 money
    money_rx = (re.compile(r"(?<![\w.])([$€£¥₹])\s{0,2}(\d{1,3}(?:,\d{3}){0,5}(?:\.\d{1,6})?|\d{1,15}(?:\.\d{1,6})?)\s{0,2}(k|K|m|M|mn|bn|B|million|billion|thousand)?\b"),
                re.compile(r"(?<![\w.,])(\d{1,3}(?:,\d{3}){0,5}(?:\.\d{1,6})?|\d{1,15}(?:\.\d{1,6})?)\s{0,2}(k|m|mn|bn|million|billion|thousand)?\s{0,2}(USD|EUR|GBP|JPY|INR|dollars?|euros?|pounds?)\b", re.I))
    cur = {"$": "USD", "€": "EUR", "£": "GBP", "¥": "JPY", "₹": "INR", "usd": "USD", "eur": "EUR",
           "gbp": "GBP", "jpy": "JPY", "inr": "INR", "dollar": "USD", "dollars": "USD", "euro": "EUR", "euros": "EUR",
           "pound": "GBP", "pounds": "GBP"}
    for k, rx in enumerate(money_rx):
        for m in _finditer_chunked(rx, mk.s):
            if k == 0:
                c, v, sc = cur[m[1]], _f(m[2]), (m[3] or "")
            else:
                c, v, sc = cur[m[3].lower()], _f(m[1]), (m[2] or "")
            v *= SCALE.get(sc.lower(), 1)
            add("money", f"{_qual(mk, m.start())}{c} {_numstr(v)}", m.group(0), m.start())
            mk.mask(m.start(), m.end())
    # 10 percent (percentage points apart)
    for m in _finditer_chunked(re.compile(r"(?<![\w.,])(\d{1,3}(?:,\d{3}){0,3}(?:\.\d{1,4})?)\s{0,2}(%|percent\b|per cent\b|percentage points?\b|pp\b)", re.I), mk.s):
        kind = "pp" if m[2].lower().startswith(("percentage", "pp")) else "%"
        add("percent", f"{_qual(mk, m.start())}{_numstr(_f(m[1]))}{kind}", m.group(0), m.start())
        mk.mask(m.start(), m.end())
    # 11 versions, 12 hashes
    for m in _finditer_chunked(re.compile(r"(?<![\w.])v?\d{1,4}\.\d{1,4}(?:\.\d{1,4}){1,3}(?:-[\w.]{1,30})?\b"), mk.s):
        add("version", m.group(0).lstrip("v"), m.group(0), m.start())
        mk.mask(m.start(), m.end())
    for m in _finditer_chunked(re.compile(r"\b(?=[0-9a-f]{0,39}[a-f])(?=[0-9a-f]{0,39}\d)[0-9a-f]{7,40}\b"), mk.s):
        add("hash", m.group(0), m.group(0), m.start())
        mk.mask(m.start(), m.end())
    # 13 units
    unit_rx = re.compile(r"(?<![\w.,])(\d{1,3}(?:,\d{3}){1,5}|\d{1,15})(?:\.(\d{1,6}))?\s{0,2}(?:-\s{0,1})?(" + _UNIT_ALT + r")(?![\w°])", re.I)
    for m in _finditer_chunked(unit_rx, mk.s):
        v = _f(m[1] + ("." + m[2] if m[2] else ""))
        u = UNIT_CANON[m[3].lower()]
        if u == "m" and m[3] == "M":
            continue
        add("unit", f"{_qual(mk, m.start())}{_numstr(v)} {u}", m.group(0), m.start())
        mk.mask(m.start(), m.end())
    # 14 numbers: phone shapes, ranges, fractions, ordinals, plain
    num_rx = [
        (re.compile(r"(?<![\w-])\d{3}-\d{4}\b"), lambda m: m[0]),
        (re.compile(NUMBER_CORE + r"\s{0,2}(?:-|–|to)\s{0,2}" + NUMBER_CORE[len(r"(?<![\w.,])"):]),
         lambda m: _range(m[0])),
        (re.compile(r"(?<![\w/])(?!24/7\b)\d{1,4}/\d{1,4}(?![\w/])"), lambda m: m[0]),
        (re.compile(r"\b(\d{1,4})(?:st|nd|rd|th)\b"), lambda m: f"ord:{m[1]}"),
        (re.compile(r"\b(first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth) " + MEASURE_NOUNS + r"s?\b", re.I),
         lambda m: f"ord:{ORD_WORDS[m[1].lower()]}"),
        (re.compile(NUMBER_CORE + r"(?:\s{0,2}(k|K|M|bn|million|billion|thousand)\b)?"), lambda m: _plain_num(m)),
        (re.compile(r"(?<![\w.])\.\d{1,6}\b"), lambda m: _numstr(float(m[0]))),
    ]
    for rx, norm in num_rx:
        for m in _finditer_chunked(rx, mk.s):
            add("number", f"{_qual(mk, m.start())}{norm(m)}", m.group(0), m.start())
            mk.mask(m.start(), m.end())
    # 15 names
    facts += _names(doc, seg, mk, known_names or set())
    return facts


def _time(h: str, mnt: str, ap: str | None) -> str:
    hh = int(h)
    if ap:
        if ap.lower() == "p" and hh < 12:
            hh += 12
        if ap.lower() == "a" and hh == 12:
            hh = 0
    return f"{hh:02d}:{mnt}"


DECADE_WORDS = ("twent", "thirt", "fort", "fift", "sixt", "sevent", "eight", "ninet")


def _qdec(q: str | None, dec: str) -> str:
    return f"{q.lower()} {dec}" if q else dec


def _decade(d: str) -> str:
    """'90s is the 1990s and '10s the 2010s; '20s reads as the 1920s, as "the twenties" does."""
    return f"20{d}0s" if d in "01" else f"19{d}0s"


def _qual(mk: Masker, pos: int) -> str:
    # a number word rewritten in place is right-justified ("five" -> "   5"): collapse the gap
    m = QUAL_RE.search(re.sub(r"\s{1,40}$", " ", mk.s[max(0, pos - 40):pos]))
    return QUAL[m.group(1).lower()] if m else ""


def _range(s: str) -> str:
    a, b = re.split(r"\s{0,2}(?:-|–|to)\s{0,2}", s, maxsplit=1)
    return f"{_numstr(_f(a))}..{_numstr(_f(b))}"


def _plain_num(m) -> str:
    raw = m.group(0)
    sc = re.search(r"(k|K|M|bn|million|billion|thousand)$", raw)
    num = re.match(r"[-+]?[\d,]{1,30}(?:\.\d{1,6})?", raw.strip()).group(0)
    v = _f(num) * (SCALE.get(sc.group(1).lower(), 1) if sc else 1)
    return _numstr(v)


NUMWORD_RX = re.compile(
    r"\b(?:(a|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|"
    r"seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)(?:-(one|two|three|four|"
    r"five|six|seven|eight|nine))?)(?: (hundred|thousand|dozen))?\b", re.I)


UNIT_WORD_RX = re.compile(r"\b(?:(one)|(half)(?: an?)?) (?=(?:" + _UNIT_ALT + r")\b)", re.I)
# "a"/"an" counts as 1 only before a plain time or distance unit ("an hour", "a year"; not "a second
# opinion"), and not after a quantity: "$5 a month" and "twice a week" are rates (R-humanize-verify 1)
A_UNIT_RX = re.compile(r"\b(an?) (?=(?:hours?|days?|weeks?|months?|years?|minutes?|miles?)\b)", re.I)
RATE_BEFORE_RX = re.compile(
    r"(?:\d[\d,.]{0,20}\s{0,2}%?|[$\u20ac\u00a3\u00a5]\S{0,20}|\b(?:once|twice|thrice|times|per|each|every|"
    r"one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|twenty|thirty|forty|fifty|hundred|"
    r"thousand|million|billion|dozen))\s{1,4}$", re.I)


def _number_words(mk: Masker) -> None:
    # "one year", "half a day": the count before a unit word is a number
    for m in list(_finditer_chunked(UNIT_WORD_RX, mk.s)):
        word = m.group(0).rstrip()
        mk.replace_same(m.start(), m.start() + len(word), "0.5" if m.group(2) else "1")
    for m in list(_finditer_chunked(A_UNIT_RX, mk.s)):
        if RATE_BEFORE_RX.search(mk.s[max(0, m.start() - 30):m.start()]):
            continue
        mk.replace_same(m.start(), m.end(1), "1")
        mk.soft.add(m.end(1) - 1)       # an idiom ("plan a day out") is no count to lose
    for m in list(_finditer_chunked(NUMWORD_RX, mk.s)):
        head, tail, mult = m.group(1).lower(), (m.group(2) or "").lower(), (m.group(3) or "").lower()
        if head in ("a", "one") and not mult:
            continue
        if head == "a" and mult not in ("hundred", "thousand", "dozen"):
            continue
        v = 1 if head in ("a", "one") else NUM_WORDS.get(head, 0) + UNITS_ONLY.get(tail, 0)
        if head == "ten":
            v = 10
        v *= {"hundred": 100, "thousand": 1000, "dozen": 12}.get(mult, 1)
        mk.replace_same(m.start(), m.end(), str(v))


NAME_RX = re.compile(r"(?<![\w'-])[A-Z][\w'-]{0,40}(?:(?: {1,2}(?:of|de|von|van|der|la|the|du|da|di|le|del))?(?: {1,2}[A-Z][\w'-]{0,40})){0,6}")


def _initial(s: str, pos: int) -> bool:
    k = pos - 1
    # Skip every mark back to the last word or sentence end: an emoji or arrow bullet
    # ("✅ Consistency beats talent.") opens a sentence like "-" does (CP19 G2)
    while k >= 0 and s[k] != "\n" and s[k] not in ".!?:;" and not s[k].isalnum():
        k -= 1
    if k < 0 or s[k] == "\n":
        return True
    if s[k] in ".!?:;":
        return True
    line_start = s.rfind("\n", 0, pos) + 1
    head = s[line_start:pos]
    return bool(re.match(r"^\s{0,8}(?:[-*+•]|\d{1,3}[.)]|#{1,6}|>)\s{0,6}[*_]{0,3}$", head))


def name_tokens(mk, heading_lines: set, starts: list) -> tuple:
    """(runs, noninitial words): each run is (start, tokens, initial, in_heading)."""
    runs = []
    nonini: set = set()
    for m in _finditer_chunked(NAME_RX, mk.s):
        toks = [t for t in re.split(r" {1,2}", m.group(0)) if t]
        ini = _initial(mk.base, m.start())
        line = line_of(starts, mk.orig(m.start()))
        head = line in heading_lines
        runs.append((m.start(), toks, ini, head))
        caps = [t for t in toks if t[:1].isupper()]
        for k, t in enumerate(caps):
            if not head and (k > 0 or not ini):
                nonini.add(re.sub(r"'s$", "", t))
    return runs, nonini


def _names(doc: Doc, seg: Seg, mk: Masker, known: set) -> list:
    heading_lines = {h[3] for h in seg.headings}
    runs, nonini = name_tokens(mk, heading_lines, seg.line_starts)
    ok_single = nonini | known
    out = []
    for pos, toks, ini, head in runs:
        toks = [re.sub(r"(?:'s|')$", "", t) for t in toks]
        if "I" in toks:                                   # "Should I", "Then I": the pronoun ends a run
            i = toks.index("I")
            toks = toks[:i] or toks[i + 1:]
        caps = [t for t in toks if t[:1].isupper()]
        # M4: a sentence-initial word starts a name only if the text also capitalizes it elsewhere
        # a multi-word run keeps its first word unless that word is a common capital ("Moreover")
        if ini and caps and toks[0] == caps[0] and (caps[0].lower() in COMMON_CAPS or (
                len(caps) < 2 and not _single_ok(caps[0], ok_single, True))):
            toks = toks[1:]
            while toks and not toks[0][:1].isupper():
                toks = toks[1:]
            caps = [t for t in toks if t[:1].isupper()]
        if not caps:
            continue
        if len(caps) >= 2 and not head:
            name = " ".join(toks)
        else:
            if len(caps) >= 2 and head:
                for t in caps:
                    if _single_ok(t, ok_single, True):
                        o = mk.orig(pos)
                        out.append(Fact("name", t, t, o, line_of(seg.line_starts, o)))
                continue
            t = caps[0]
            if not _single_ok(t, ok_single, ini or head):
                continue
            name = t
        if name.lower() in MONTHS or name.lower() in WEEKDAYS or name in ("I", "I'm", "I'd", "I'll", "I've"):
            continue
        o = mk.orig(pos)
        out.append(Fact("name", name, name, o, line_of(seg.line_starts, o)))
    return out


def _single_ok(t: str, ok: set, initial: bool) -> bool:
    if t in ("I",) or t.lower() in MONTHS or t.lower() in WEEKDAYS:
        return False
    if re.fullmatch(r"[A-Z]{2,12}\d{0,3}s?", t):
        return t.rstrip("s") not in CAPS_COMMON and t not in CAPS_COMMON
    if re.search(r"[a-z][A-Z]|\d|[A-Z]-[A-Z]", t):
        return True
    if not initial and t.lower() not in COMMON_CAPS:
        return True
    return t in ok and t.lower() not in COMMON_CAPS


SOFT = {
    "negation": r"\b(?:not|no|never|none|nor|without|cannot)\b|n't\b",
    "hedge": r"\b(?:may|might|could|possibly|likely|perhaps|approximately|appears?|suggests?|seems?)\b",
    "ranking": r"\b(?:first|only|largest|smallest|most|least|best|worst|top|leading|biggest|fastest|sole)\b|#1\b",
    "simultaneity": r"\b(?:while|whereas|simultaneously|at the same time|meanwhile|during)\b",
    "modality": r"\b(?:must|should|may|will|can|shall)\b",
    "direction": r"\b(?:increase[sd]?|decrease[sd]?|rose|fell|grew|shrank|more|less|before|after|above|below|higher|lower|up|down)\b",
}
RFC_WORDS_RE = re.compile(r"\b(?:MUST NOT|MUST|SHOULD NOT|SHOULD|SHALL NOT|SHALL|MAY|REQUIRED|RECOMMENDED|OPTIONAL)\b")


@dataclasses.dataclass
class FactsDiff:
    kept: int
    lost: list
    added: list
    reduced: list
    soft: list
    by_class: dict
    warns: list
    strength: list = dataclasses.field(default_factory=list)   # claim-strength FAIL lines (1.11.1)


def _ms(facts: list, cls_skip=("name",)) -> dict:
    d: dict = {}
    for f in facts:
        d.setdefault((f.cls, f.norm), []).append(f)
    return d


def _value(norm: str) -> float | None:
    m = re.search(r"-?\d{1,15}(?:\.\d{1,6})?", norm)
    return float(m.group(0)) if m else None


NUMERIC = ("money", "percent", "unit", "number", "date")


def _word_in(word: str, text: str | None) -> bool:
    return bool(text) and re.search(r"(?<![\w])" + re.escape(word) + r"(?![\w])", text) is not None


def code_inner(span: str) -> str:
    """An inline code span's text without its backticks, spaces collapsed."""
    return " ".join(span.strip().strip("`").split())


def bare_spans(inner: str, text: str | None) -> list:
    """Where a code span's text stands bare (no backticks round it) in `text`. `foo()` also matches a
    bare foo: the call marks name the same thing (HC-8)."""
    if not inner or not text:
        return []
    out = []
    for t in {inner, inner[:-2] if inner.endswith("()") else inner}:
        if t:
            rx = r"(?<![\w`])" + r"\s+".join(re.escape(w) for w in t.split()) + r"(?![\w`])"
            out += [(m.start(), m.end()) for m in re.finditer(rx, text)]
    return out


def _num_like(f) -> bool:
    return f.cls in NUMERIC or (f.cls == "citation" and re.fullmatch(r"#\d{1,7}", f.norm) is not None)


def diff_facts(fa: list, fb: list, res_spans: list | None = None, ta: str | None = None,
               tb: str | None = None) -> FactsDiff:
    A, B = _ms(fa), _ms(fb)
    lost, added, reduced, warns = [], [], [], []
    # HC-8: a code span on one side whose text stands bare on the other is the same fact, and so is
    # every fact inside that bare text (the `1` of `len(rows) - 1`)
    moved, cover_a, cover_b = 0, [], []
    for key in B:
        if key[0] == "code" and key not in A:
            cover_a += bare_spans(code_inner(key[1]), ta)
    for key in A:
        if key[0] == "code" and key not in B:
            cover_b += bare_spans(code_inner(key[1]), tb)

    def covered(lst: list, spans: list) -> bool:
        return bool(spans) and all(any(s <= g.start < e for s, e in spans) for g in lst)
    names_b = [f.norm for f in fb if f.cls == "name"]
    names_a = [f.norm for f in fa if f.cls == "name"]

    def subsumed(n: str, pool: list) -> bool:
        rx = re.compile(r"(?<![\w])" + re.escape(n) + r"(?![\w])")
        return any(rx.search(x) or re.search(r"(?<![\w])" + re.escape(x) + r"(?![\w])", n) for x in pool if x != n)

    for key, lst in A.items():
        nb = len(B.get(key, []))
        if nb == 0:
            hard = [g for g in lst if not g.soft]
            if not hard:
                continue                # only "a day"-style soft facts: they may match, never go missing
            lst = hard
            f = lst[0]
            if f.cls == "name" and (subsumed(f.norm, names_b) or _word_in(f.norm, tb)):
                continue                # still there, only no longer read as a name (a moved word)
            if (f.cls == "code" and bare_spans(code_inner(f.norm), tb)) or covered(lst, cover_a):
                moved += len(lst)       # HC-8: still there, with or without its backticks
                continue
            if res_spans and all(any(s <= g.start < e for s, e, _ in res_spans) for g in lst):
                rid = next(i for s, e, i in res_spans if s <= lst[0].start < e)
                warns.append(f"dropped with {rid}: {f.cls} \"{f.shown}\"")
                continue
            lost.append(f)
        elif nb < len(lst):
            reduced.append({"class": key[0], "norm": key[1], "from": len(lst), "to": nb})
    for key, lst in B.items():
        if key not in A:
            hard = [g for g in lst if not g.soft]
            if not hard:
                continue
            f = hard[0]
            if f.cls == "name" and (subsumed(f.norm, names_a) or _word_in(f.norm, ta)):
                continue
            if (f.cls == "code" and bare_spans(code_inner(f.norm), ta)) or covered(hard, cover_b):
                continue
            added.append(f)
    # a numeric fact that moved class (same value) is a WARN, not a LOST plus an ADDED; an issue-style
    # `#7731` counts as numeric here (`batch #7731` is `batch 7731`)
    for f in list(lost):
        if _num_like(f):
            v = _value(f.norm)
            twin = next((g for g in added if _num_like(g) and g.cls != f.cls and v is not None and _value(g.norm) == v), None)
            if twin:
                lost.remove(f)
                added.remove(twin)
                warns.append(f"reclassified {f.cls} \"{f.shown}\" as {twin.cls} \"{twin.shown}\"")
    # "the '20s" is the 1920s or the 2020s, whichever the other side names (R-hz2 D2)
    def century_twin(f, pool):
        m = re.fullmatch(r"((?:early|mid|late) )?(19|20)(\d0s)", f.norm)
        if f.cls != "date" or not m:
            return None
        other = f"{m[1] or ''}{'20' if m[2] == '19' else '19'}{m[3]}"
        return next((g for g in pool if g.cls == "date" and g.norm == other and
                     (re.search(r"['’]\d0s", f.shown) or re.search(r"['’]\d0s", g.shown))), None)
    for f in list(lost):
        twin = century_twin(f, added)
        if twin:
            lost.remove(f)
            added.remove(twin)
    # a quote whose words survive without the marks
    by_class: dict = {}
    for (c, n), lst in A.items():
        by_class.setdefault(c, [0, 0])[0] += len(lst)
    for (c, n), lst in B.items():
        by_class.setdefault(c, [0, 0])[1] += len(lst)
    kept = sum(min(len(lst), len(B.get(k, []))) for k, lst in A.items()) + moved
    return FactsDiff(kept, lost, added, reduced, [], by_class, warns)


SIM_MAX_TOKENS = 200


def _sim(a: list, b: list, floor: float) -> float:
    """Token similarity, bounded: difflib is quadratic, so a pair over SIM_MAX_TOKENS gets a set
    Jaccard score, and quick_ratio() (an upper bound) settles a pair that cannot reach `floor`."""
    if len(a) > SIM_MAX_TOKENS or len(b) > SIM_MAX_TOKENS:
        sa, sb = set(a), set(b)
        return len(sa & sb) / len(sa | sb) if sa | sb else 1.0
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    q = sm.quick_ratio()
    return q if q < floor else sm.ratio()


class _Late(Exception):
    """check ran past its time budget."""


def _on_time(deadline: float | None) -> None:
    if deadline is not None and time.perf_counter() > deadline:
        raise _Late


def soft_checks(ta: str, tb: str, sa: list, sb: list, stg_sents: set, register: str,
                deadline: float | None = None) -> list:
    """Soft classes: WARN, never FAIL. sa/sb are sentence texts."""
    out = []
    if register == "technical":
        ra, rb = sorted(RFC_WORDS_RE.findall(ta)), sorted(RFC_WORDS_RE.findall(tb))
        if ra != rb:
            out.append(("FAIL", f"RFC 2119 words changed: {', '.join(ra) or 'none'} -> {', '.join(rb) or 'none'}"))
    neg = re.compile(SOFT["negation"], re.I)
    pairs = []
    tok_b = [x.lower().split() for x in sb]
    for i, s in enumerate(sa):
        _on_time(deadline)
        best, bj = 0.0, -1
        a = s.lower().split()
        for j in range(max(0, i - 3), min(len(sb), i + 4)):
            r = _sim(a, tok_b[j], 0.5)
            if r > best:
                best, bj = r, j
        if bj >= 0 and best >= 0.5:
            pairs.append((i, bj))
    for i, j in pairs:
        if i in stg_sents:
            continue
        if len(neg.findall(sa[i])) != len(neg.findall(sb[j])):
            out.append(("WARN", f"negation changed: check meaning (\"{_clip(sa[i], 50)}\")"))
            break
    for cls in ("hedge", "modality", "direction"):
        rx = re.compile(SOFT[cls], re.I)
        na, nb = len(rx.findall(ta)), len(rx.findall(tb))
        if cls == "hedge" and na >= 2 and nb < na / 2:
            out.append(("WARN", "uncertainty may now be overstated (hedges down by more than half)"))
        if cls in ("modality", "direction") and na >= 2 and nb < na / 2:
            out.append(("WARN", f"{cls} words down by more than half: check meaning"))
    rk = re.compile(SOFT["ranking"], re.I)
    la = {w.lower() for w in rk.findall(ta)}
    lb = {w.lower() for w in rk.findall(tb)}
    if la - lb:
        out.append(("WARN", f"ranking word lost: {', '.join(sorted(la - lb))}"))
    return out


# Claim strength (1.11.1): how many, how often, how far, how sure and how binding a claim is. A word's
# level is its strength on its scale; words of one level are synonyms ("often" = "frequently").
STRENGTH_SCALES = {
    # how many and how far share one scale: "all of it is done" is "it is completely done"
    "degree": {"all": 6, "every": 6, "each": 6, "everyone": 6, "everybody": 6, "completely": 6,
               "fully": 6, "entirely": 6, "wholly": 6, "most": 5, "majority": 5, "largely": 5, "mostly": 5,
               "mainly": 5, "many": 4, "several": 3, "partly": 3, "partially": 3, "some": 2, "a few": 2,
               "somewhat": 2, "few": 1, "slightly": 1, "barely": 1, "none": 0, "nobody": 0, "no one": 0},
    "consensus": {"unanimously": 5, "unanimous": 5, "overwhelmingly": 4, "narrowly": 1, "narrow margin": 1},
    "frequency": {"always": 6, "usually": 5, "normally": 5, "typically": 5, "often": 4, "frequently": 4,
                  "sometimes": 3, "occasionally": 2, "rarely": 1, "seldom": 1, "never": 0},
    "hedge": dict.fromkeys(("may", "might", "could", "possibly", "perhaps", "probably", "likely", "unlikely",
                            "apparently", "presumably", "arguably", "seems", "seem", "appears", "appear",
                            "suggests", "suggest"), 1),
    # "will" and "can" are left out: dropping them changes tense or ability ("we will open" -> "we
    # open"), not strength, and a swap to another modal or a hedge is still caught by that word
    "modal": {"must": 6, "shall": 5, "should": 3, "would": 2},
}
_STRENGTH_WORD = {w: (cls, lvl) for cls, d in STRENGTH_SCALES.items() for w, lvl in d.items()}
STRENGTH_RX = re.compile(r"(?<![\w'-])(" + "|".join(sorted((re.escape(w).replace(r"\ ", r"\s{1,3}") for w in _STRENGTH_WORD),
                                                         key=len, reverse=True)) + r")(?![\w'-])", re.I)
_CONTRACTED = ((re.compile(r"\b(must|should|would|could|might)n't\b", re.I), r"\1 not"),
               (re.compile(r"\bshan't\b", re.I), "shall not"))
# fixed phrases that hold a scale word but state no amount (R-h M1), masked before matching, and only
# where no noun follows (R-h-2 N2): "after all, ..." is an idiom, "after all tests pass" a quantity
_CLAUSE_END = r"(?=\s{0,3}(?:[,.;:!?)]|$))"
_IDIOM_RX = re.compile(
    r"\b(?:(?:after\s{1,3}all|all\s{1,3}in\s{1,3}all|all\s{1,3}the\s{1,3}same)" + _CLAUSE_END +
    r"|at\s{1,3}all\b(?!\s{1,3}(?:times|costs|hours|levels|stages|points|of|the|these|those|its|our|their|your|my)\b)"
    r"|(?:each\s{1,3}other|one\s{1,3}another)(?:" + _CLAUSE_END + r"|(?=\s{1,3}(?:over|about|and|or|in|on|at|to|"
    r"with|for|from|by|as|but|so|that|when|while|than|again|directly|through|via|across|before|after|if)\b)))", re.I)
# the month, not the modal (R-h-2 N1): before a day or a year ("may 4"), or after a preposition at a
# clause end ("in may.", "in may this year"); "This may break" and "late may be dropped" are modals
_MONTH_BEFORE = re.compile(r"\b(?:in|of|since|until|till|early|mid|late)\s{1,3}$", re.I)
_MONTH_AFTER = re.compile(r"\s{1,3}(?:[12]?\d|3[01])(?:st|nd|rd|th)?\b(?![.:]\d)|\s{1,3}\d{4}\b")
_MONTH_END = re.compile(_CLAUSE_END + r"|\s{1,3}(?:next|last|this)\s{1,3}year\b", re.I)
# a lone one of these added or cut is vague filler ("give some context"): WARN, not FAIL
STRENGTH_FILLER = frozenset({"some", "a few", "somewhat", "slightly"})


def strength_words(sent: str) -> dict:
    """{scale: sorted [(level, word)]} of one sentence. "May" with a capital, or after "in" or before a
    day, is the month; "could not" is past ability, not doubt; "most" is a quantity only before a
    word ("most members", "most of"), never in "the most", "at most" (a number's bound) or "matters
    most" (a superlative); "after all", "at all" and "each other" are idioms."""
    t = sent.replace("’", "'")
    for rx, rep in _CONTRACTED:
        t = rx.sub(rep, t)
    t = _IDIOM_RX.sub(lambda m: "_" * len(m.group(0)), t)
    out: dict = {}
    for m in STRENGTH_RX.finditer(t):
        w = " ".join(m.group(1).lower().split())
        before, after = t[:m.start()], t[m.end():]
        if w == "may" and (m.group(1) == "May" or _MONTH_AFTER.match(after)
                           or (_MONTH_BEFORE.search(before) and _MONTH_END.match(after))):
            continue
        if w == "could" and re.match(r"\s{1,3}not\b", after, re.I):
            continue
        if w == "most" and (re.search(r"\b(?:the|at)\s{1,3}$", before, re.I) or not re.match(r"\s{1,3}[A-Za-z]", after)):
            continue
        cls, lvl = _STRENGTH_WORD[w]
        out.setdefault(cls, []).append((lvl, w))
    return {k: sorted(v) for k, v in out.items()}


def link_groups(sa: list, sb: list, deadline: float | None = None) -> list:
    """Sentences are linked when they share content words (a split or a merge links one to two).
    Returns the linked groups, each a sorted list of ("a", i) and ("b", j). A sentence with no
    partner was cut or is new: the facts check judges that, not the per-claim checks."""
    def stems(s: str) -> set:
        # a negation prefix does not unlink a sentence ("is unencrypted" / "is encrypted"), and a
        # direction verb or a listed opposite is one shared word, so "Sales fell 5%." / "Sales rose 5%."
        # link (R-hz2-3)
        ws = set()
        for w in content_words(s):
            if w in _UP or w in _DOWN:
                ws.add("<dir>")
                continue
            if w in _IN_OPPOSITES:
                w = w[3:] if w.startswith("dis") else w[2:]
            ws.add(_OPPOSITE_KEY.get(_lemma(w), re.sub(r"^(?:un|non|dis)(?=[a-z]{5})", "", w)))
        return {w[:-1] if w.endswith("s") and len(w) > 3 else w for w in ws}
    ca, cb = [stems(s) for s in sa], [stems(s) for s in sb]
    parent = {("a", i): ("a", i) for i in range(len(sa))} | {("b", j): ("b", j) for j in range(len(sb))}

    def root(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    linked = set()
    for i, a in enumerate(ca):
        _on_time(deadline)
        mid = round(i * len(sb) / max(1, len(sa)))
        for j in range(max(0, mid - 8), min(len(sb), mid + 9)):
            n = len(a & cb[j])
            # two shared words, or one short sentence said again ("It would cost more." / "It costs more.");
            # one shared word alone would chain headings and table cells into one group
            if (n >= 2 and n >= 0.5 * min(len(a), len(cb[j]))) or (a and a == cb[j]):
                parent[root(("a", i))] = root(("b", j))
                linked |= {("a", i), ("b", j)}
    groups: dict = {}
    for node in linked:
        groups.setdefault(root(node), []).append(node)
    return sorted(sorted(g) for g in groups.values())


def strength_changes(sa: list, sb: list, deadline: float | None = None, skip: set = frozenset(),
                     heads: tuple = (frozenset(), frozenset()), groups: list | None = None) -> list:
    """Each linked group (link_groups) must keep the same strength words, level for level. A group
    holding an original sentence in `skip` (a not-X-but-Y frame, whose fix rewrites its degree words)
    is left out. A heading (indexes in `heads`, A then B) is a label for its degree words ("## All
    settings"), but its frequency words, hedges and modals are claims ("## Never commit secrets").
    Returns (level, line): a lone filler word ("some", "slightly") cut or added is a WARN; a swap, a
    word of level 4 or more cut or added, and any hedge or modal change are a FAIL."""
    out = []
    for nodes in (link_groups(sa, sb, deadline) if groups is None else groups):
        if any(side == "a" and k in skip for side, k in nodes):
            continue
        wa, wb = {}, {}
        for side, k in sorted(nodes):
            for cls, ws in strength_words((sa if side == "a" else sb)[k]).items():
                if cls == "degree" and k in heads[side == "b"]:
                    continue
                (wa if side == "a" else wb).setdefault(cls, []).extend(ws)
        first = min(k for side, k in nodes if side == "a")
        for cls in STRENGTH_SCALES:
            x, y = sorted(wa.get(cls, [])), sorted(wb.get(cls, []))
            # hedges by count (each carries its own doubt); a scale by the levels it uses, so a second
            # "every" or an "all" beside it is no change
            same = len(x) == len(y) if cls == "hedge" else {l for l, _ in x} == {l for l, _ in y}
            if not same and cls == "frequency" and {w for _, w in x} ^ {w for _, w in y} == {"never"}:
                # "Do not commit secrets" -> "Never commit secrets": the same rule (R-hz2)
                side = [sa[k] for sd, k in nodes if sd == "a"] if "never" in {w for _, w in y} else \
                    [sb[k] for sd, k in nodes if sd == "b"]
                same = any(re.search(r"\b(?:do|does|did)\s{1,3}not\b|\b(?:don|doesn|didn)['’]t\b", t, re.I) for t in side)
            if not same and cls == "modal":
                # "You must never do this." is the imperative "Never do this.": same order, either way
                ta_ = " ".join(sa[k] for side, k in nodes if side == "a")
                tb_ = " ".join(sb[k] for side, k in nodes if side == "b")
                you = [re.search(r"\byou (?:must|should)\b", t, re.I) is not None for t in (ta_, tb_)]
                bare = [re.search(r"\byou\b", t, re.I) is None for t in (ta_, tb_)]
                same = (you[0] and bare[1]) or (you[1] and bare[0])
            if not same:
                was = ", ".join(f'"{w}"' for _, w in x) or "none"
                now = ", ".join(f'"{w}"' for _, w in y) or "none"
                # the change is filler alone when the words left beside it match ("all ... some
                # output" -> "all ... output")
                filler = cls != "hedge" and ({l for l, w in x if w not in STRENGTH_FILLER} ==
                                             {l for l, w in y if w not in STRENGTH_FILLER})
                out.append(("WARN" if filler else "FAIL",
                            f"claim strength changed: {cls} {was} -> {now} (\"{_clip(sa[first], 50)}\")"))
    return out


# Causal links (1.12.0): "X, which is why Y" says more than "X, and Y" (CP20's known-good PR reply), and
# "linked to" says less than "causes". A firm connective states a cause. An ambiguous one ("as",
# "since", "given that", ", for", "so ... that", "lead to", "be due to", "thanks to", a "why"
# question) may be time, path or thanks as well (R-hz2): it is never a link alone, but it stands in for
# a firm one ("as the token expired" -> "because the token expired"), and one that replaces "and" or
# "after" adds a link. "so" counts only when a clause follows it ("so the call was slow"), never "so
# sorry" or "and so is the API".
# the verbs that report a claim ("the study found"); attribution frames and "as you pointed out" use them
REPORT_VERBS = (r"says?|said|tells?|told|notes?|noted|reports?|reported|argues?|argued|claims?|claimed|writes?|wrote|"
                r"finds?|found|shows?|showed|shown|concludes?|concluded|estimates?|estimated|states?|stated|warns?|"
                r"warned|suggests?|suggested|believes?|believed|thinks?|thought|insists?|insisted|explains?|"
                r"explained|observes?|observed|confirms?|confirmed|announces?|announced|predicts?|predicted|"
                r"recommends?|recommended|indicates?|indicated|agrees?|agreed|points?\s{1,3}out|pointed\s{1,3}out|"
                r"mentions?|mentioned|reveals?|revealed|records?|recorded|lists?|listed|describes?|described|put\s{1,3}it")
CAUSAL_RX = re.compile(
    r"\b(?:because|therefore|thus|hence|consequently|as\s{1,3}a\s{1,3}(?:result|consequence)"
    r"|(?:which|that|this)(?:\s{1,3}is|'s)\s{1,3}why|(?:which|this|that|it|should|will|would|could|may|might|can|to)\s{1,3}(?:means|mean|meant)"
    r"|owing\s{1,3}to|on\s{1,3}account\s{1,3}of|due\s{1,3}to(?!\s{1,3}(?:be|start|arrive|begin|open|close|launch|"
    r"end|finish|expire|ship|land|leave|return|retire|report|meet|go|take|run|appear|speak|vote|sign|resume)\b)"
    r"|led\s{1,3}to|leading\s{1,3}to|result(?:s|ed|ing)?\s{1,3}in|caus(?:es|ed|ing)|cause\s{1,3}of"
    r"|cause(?=\s{1,3}(?:the|a|an|it|them|this|that|more|less|problems?|errors?|issues?|delays?)\b)"
    r"|(?:the|a)\s{1,3}reason(?:\s{1,3}(?:why|is|was|that))?|for\s{1,3}(?:this|that|the\s{1,3}same)\s{1,3}reason"
    r"|(?:given|seeing)\s{1,3}that)\b", re.I)
_CLAUSE_START = r"(?:the|a|an|we|i|you|he|she|it|they|this|that|these|those|our|my|your|their|its|his|her|there)\b"
_SO_RX = re.compile(r"\b(?i:so)\s{1,3}(?!(?i:that)\b)(?:(?i:" + _CLAUSE_START + r")|[A-Z][\w'-]{0,30}\b)")
AMBIG_RX = re.compile(
    r"(?:^|[,;:—–]\s{0,3})as\s{1,3}(?:" + _CLAUSE_START + r"|(?-i:[A-Z]))(?!\s{0,3}(?:a\s{1,3}(?:result|consequence)|well)\b)"
    r"|\bnow\s{1,3}that\b|\bin\s{1,3}that\b(?=\s{1,3}" + _CLAUSE_START + r")"
    r"|,\s{0,3}for\s{1,3}" + _CLAUSE_START + r"|\bso\s{1,3}that\b|\bso\s{1,3}[a-z]{2,20}\s{1,3}that\b"
    r"|\blead(?:s)?\s{1,3}to\b|\bthanks\s{1,3}to\b|\bsince\b|\bwhy\b", re.I)
_SINCE_TIME = re.compile(
    r"\s{1,3}(?:\d|then\b|last\b|early\b|late\b|mid\b|yesterday\b|today\b|tonight\b|childhood\b|birth\b|"
    r"(?:the|its|our|their|his|her|my)\s{1,3}(?:\d{4}\s{1,3})?(?:start|beginning|end|launch|release|dawn|age|days?|week|month|year|"
    r"summer|winter|spring|autumn|fall|morning|afternoon|evening|outage|incident|update|upgrade|migration|move|"
    r"merger|war|founding|opening|rewrite|redesign|change|switch|fix|deploy|cutover)\b|(?:" + "|".join(MONTHS + WEEKDAYS) + r")\b)", re.I)
# a causative verb carries a link too ("A timeout made the job fail" = "The job failed due to a timeout"):
# a connective that turns into one of these, or back, is the same claim
CAUSATIVE_RX = re.compile(
    r"\b(?:make|makes|made|making|let|lets|letting|cut|cuts|cutting|drive|drives|drove|driven|driving|forced?|"
    r"forces|forcing|allow(?:s|ed|ing)?|enabled?|enables|enabling|prevent(?:s|ed|ing)?|trigger(?:s|ed|ing)?|"
    r"breaks?|broke|broken|fix(?:es|ed|ing)?|reduced?|reduces|reducing|raised?|raises|raising|lower(?:s|ed|ing)?|"
    r"boost(?:s|ed|ing)?|improved?|improves|improving|kept|keeps?|spur(?:s|red)?|prompt(?:s|ed)|produced?|"
    r"produces|yield(?:s|ed)?|brought|brings?|explains?|explained|accounts?\s{1,3}for)\b"
    # an -ing tail states a result too ("fell to 95, freeing the team" = "fell to 95, so the team...")
    r"|,\s{1,3}(?:thereby\s{1,3})?(?!(?:including|according|during|regarding|concerning|considering|following|"
    r"excluding|nothing|something|anything|everything|morning|evening|spring|thing|string|being|having)\b)[a-z]{2,30}ing\b",
    re.I)
# the causatives that state a cause when they replace "and" or "after" ("came after the deploy" ->
# "the deploy triggered"; "and the timetable changed" -> "which the timetable change explains")
CAUSE_VERB_RX = re.compile(r"\b(?:trigger(?:s|ed)?|prompt(?:s|ed)|spurred|forced|drove|explains?|explained|"
                           r"accounts?\s{1,3}for)\b", re.I)
# what a dropped link turns into when the claim is weakened, not just split ("failed because the token
# expired" -> "failed and the token expired", "causes" -> "is linked to", "due to" -> "came after")
WEAK_JOIN_RX = re.compile(r"\b(?:and|but|while|whereas|after|before|when|then|later|alongside|linked|associated|"
                          r"correlat\w{0,6}|tied|related|connected|coincid\w{0,6}|follow(?:s|ed|ing)?|preced\w{0,6})\b", re.I)
_GRATITUDE = re.compile(r"\b(?:big|many|huge|special|massive|warm|heartfelt|sincere)\s{1,3}$", re.I)
# "so" after a comma before a verb ("moved, so delete the old folder") is a conjunction too, unless an
# intensifier follows ("Hi Dana, so sorry")
_SO_COMMA_RX = re.compile(r"[,;]\s{0,3}(?i:so)\s{1,3}(?!(?i:that|far|much|many|long|few|little|on|forth|too|to|as|"
                          r"called|yeah|anyway|basically|um|uh|well|what|why|how|now|if|sorry|glad|happy|sad|good|great|"
                          r"bad|nice|kind|true|cool|excited|grateful|thankful|lucky|pleased|proud|tired|busy|close|"
                          r"easy|hard|quick|fast|slow|big|small|very|really|is|are|was|were|do|does|did)\b)"
                          r"(?!" + _CLAUSE_START.replace(r"\b", "") + r"\b)[a-z]{2,30}\b")
_BE_DUE = re.compile(r"\b(?:is|are|was|were|be|been|being|'s|'re)\s{1,3}$", re.I)
_TIME_AHEAD = re.compile(r"[^.;!?]{0,40}?\b(?:on\s{1,3}(?:" + "|".join(MONTHS + WEEKDAYS) + r"|the\s{1,3}\d)|by\s{1,3}(?:" +
                         "|".join(MONTHS + WEEKDAYS) + r"|\d|noon|tomorrow|tonight|the\s{1,3}end|end|next)|next\s{1,3}"
                         r"(?:week|month|year|quarter)|tomorrow|today|tonight|at\s{1,3}\d|this\s{1,3}(?:week|month|year|"
                         r"quarter|" + "|".join(WEEKDAYS) + r"))\b", re.I)
# "as you pointed out", "as we discussed": a frame, not a cause
_AS_FRAME = re.compile(r"as\s{1,3}(?:[\w'-]{1,30}\s{1,3}){1,3}?(?:already\s{1,3}|just\s{1,3})?(?:" + REPORT_VERBS +
                       r"|know|knew|discussed|expected|planned|requested|asked|see|saw|can\s{1,3}see)\b", re.I)


def _deadline_due(t: str, m) -> bool:
    """"is due to the board on Friday": a deadline, not a cause."""
    return bool(_BE_DUE.search(t[max(0, m.start() - 8):m.start()]) and _TIME_AHEAD.match(t, m.end(), m.end() + 60))


@functools.lru_cache(maxsize=8192)
def causal_words(sent: str) -> tuple:
    """The firm causal connectives of one sentence, lowercased, in order of kind (not of place). Each
    look around a match is a bounded window, so a long sentence costs linear time (R-hz2 S1)."""
    t = sent.replace("’", "'")
    out = [" ".join(m.group(0).lower().split()) for m in CAUSAL_RX.finditer(t)
           if not (m.group(0).lower().startswith("due") and _deadline_due(t, m))]
    out += ["so"] * (len(_SO_RX.findall(t)) + len(_SO_COMMA_RX.findall(t)))
    return tuple(out)


@functools.lru_cache(maxsize=8192)
def ambiguous_words(sent: str) -> tuple:
    """The ambiguous connectives of one sentence ("as", "since", "given that", ...), lowercased; a
    "why" question counts as one. "since" with a time after it, "ever since" and thanks ("big thanks
    to", "thanks to X for", a closing "thanks to the team!") are left out."""
    t = sent.replace("’", "'")
    out = ["due to" for m in re.finditer(r"\bdue\s{1,3}to\b", t, re.I) if _deadline_due(t, m)]
    for m in AMBIG_RX.finditer(t):
        w = " ".join(m.group(0).lower().strip(",;:—– ").split())
        if w == "why":
            if re.search(r"(?:\bis|'s)\s{1,3}$", t[max(0, m.start() - 6):m.start()], re.I):
                continue                # "that's why" is a firm link
        elif w == "since":
            if re.search(r"\bever\s{1,3}$", t[max(0, m.start() - 12):m.start()], re.I) or _SINCE_TIME.match(t[m.end():m.end() + 60]):
                continue
        elif w == "thanks to":
            after = t[m.end():m.end() + 80]
            if _GRATITUDE.search(t[max(0, m.start() - 12):m.start()]) or re.search(r"\bfor\b", after, re.I):
                continue
        elif w.startswith("as "):
            if _AS_FRAME.match(t, m.start() + m.group(0).lower().index("as"), m.end() + 60):
                continue
            w = "as"
        elif w.startswith("for "):
            w = "for"
        elif w.startswith("so ") and w != "so that":
            w = "so ... that"
        out.append(w)
    return tuple(out)


def _group_texts(sa: list, sb: list, nodes: list) -> tuple:
    return ([sa[k] for side, k in nodes if side == "a"], [sb[k] for side, k in nodes if side == "b"])


def _join_questions(sa: list, groups: list) -> list:
    """An input question links to the group of the sentence after it ("Why did it break? The cache
    was stale." -> "It broke because the cache was stale."): the answer is its other half (R-hz2 C4)."""
    where = {k: n for n, nodes in enumerate(groups) for side, k in nodes if side == "a"}
    merged = [list(g) for g in groups]
    for i, s in enumerate(sa[:-1]):
        if s.rstrip().endswith("?") and i + 1 in where:
            src, dst = where.get(i), where[i + 1]
            if src is None:
                merged[dst].append(("a", i))
            elif src != dst:
                merged[dst] += merged[src]
                merged[src] = []
                where.update({k: dst for side, k in merged[dst] if side == "a"})
    return [sorted(g) for g in merged if g]


def causal_changes(sa: list, sb: list, groups: list, skip: set = frozenset(), deadline: float | None = None) -> list:
    """Each linked group keeps its number of causal links. A firm link added where the input only joins
    facts is a FAIL; so is an ambiguous connective or a cause verb ("triggered") that replaces "and" or
    "after"; and so is a firm link the input states that the rewrite weakens into "and", "but", "after"
    or "linked to". A link dropped where the two facts now stand side by side ("X, so Y" -> "X. Y.") is
    a WARN: the reader still infers it. An ambiguous connective, a causative verb or an -ing tail on the
    other side takes a firm link's place, and an ambiguous one lost alone is nothing. When one group
    gains what another loses, the link moved to another pair of facts: a WARN. A group in `skip` (a
    not-X-but-Y frame) is left out."""
    deltas, added_amb, lost_amb = [], [], []
    for nodes in _join_questions(sa, groups):
        _on_time(deadline)
        if any(side == "a" and k in skip for side, k in nodes):
            continue
        ta, tb = _group_texts(sa, sb, nodes)
        if ta == tb:
            continue                    # an unchanged group keeps every claim
        wa, wb = [w for s in ta for w in causal_words(s)], [w for s in tb for w in causal_words(s)]
        ma, mb = (sum(len(ambiguous_words(s)) for s in x) for x in (ta, tb))
        va, vb = (sum(len(CAUSATIVE_RX.findall(s)) for s in x) for x in (ta, tb))
        d = len(wb) - len(wa)
        if d > 0:
            d = max(0, d - max(0, ma - mb) - max(0, va - vb))
        elif d < 0:
            d = min(0, d + max(0, mb - ma) + max(0, vb - va))
        if d:
            deltas.append((d, nodes, wa, wb))
        elif not wa and not wb:
            ja, jb = (sum(len(WEAK_JOIN_RX.findall(s)) for s in x) for x in (ta, tb))
            ca, cb = (sum(len(CAUSE_VERB_RX.findall(s)) for s in x) for x in (ta, tb))
            if (mb - ma) + (cb - ca) > 0 and jb < ja:
                gained = [w for s in tb for w in ambiguous_words(s)] + [m.group(0).lower() for s in tb for m in CAUSE_VERB_RX.finditer(s)]
                added_amb.append((nodes, gained))
            elif ma > mb and jb > ja and vb <= va:
                # "Since the vendor dropped support, we moved" -> "The vendor dropped support, and we
                # moved": "since" may have been time, so the reader decides
                lost_amb.append(nodes)
    pos, neg = sum(d for d, *_ in deltas if d > 0), -sum(d for d, *_ in deltas if d < 0)
    out = []
    for nodes, gained in added_amb:
        q = _clip(sa[min(k for side, k in nodes if side == "a")], 50)
        out.append(("FAIL", f"causal link added: \"and\" -> \"{gained[0]}\" (\"{q}\")"))
    for nodes in lost_amb:
        q = _clip(sa[min(k for side, k in nodes if side == "a")], 50)
        out.append(("WARN", f"causal link may be dropped (an ambiguous \"as\" or \"since\" made \"and\"): check meaning (\"{q}\")"))
    for d, nodes, wa, wb in deltas:
        q = _clip(sa[min(k for side, k in nodes if side == "a")], 50)
        was = ", ".join(f'"{w}"' for w in wa) or "none"
        now = ", ".join(f'"{w}"' for w in wb) or "none"
        if d > 0 and pos > neg:
            out.append(("FAIL", f"causal link added: {was} -> {now} (\"{q}\")"))
        elif d < 0 and neg > pos:
            ta, tb = _group_texts(sa, sb, nodes)
            weak = sum(len(WEAK_JOIN_RX.findall(s)) for s in tb) > sum(len(WEAK_JOIN_RX.findall(s)) for s in ta)
            out.append(("FAIL", f"causal link dropped: {was} -> {now} (\"{q}\")") if weak else
                       ("WARN", f"causal link dropped, the facts side by side: check meaning (\"{q}\")"))
        else:
            out.append(("WARN", f"causal link moved: check meaning (\"{q}\")"))
    return out


# Attribution (1.12.0): who a claim comes from. "According to the report, X" is the report's claim;
# "X" alone is the writer's. A frame is a reporting verb after a source ("the study found", "Smith
# said"), "according to", "per", "as X noted", "in her view", or a hearsay adverb ("reportedly"). A
# frame is specific when it names its source (a name, or "the"/"our"/"its" before the noun); "studies
# show" and "experts agree" are vague (ATT-01, whose fix is to cut them).
SOURCE_NOUNS = (r"stud(?:y|ies)|reports?|surveys?|papers?|reviews?|audits?|analys[ie]s|data|docs|documentation|"
                r"manual|specs?|specification|logs?|screenshots?|traces?|benchmarks?|research(?:ers)?|authors?|"
                r"scientists|experts|analysts|critics|officials|spokes(?:person|woman|man)|police|witnesses|polls?|"
                r"census|records|minutes|memo|articles?|filings?|statement|changelog|readme|tickets?|dashboards?|"
                r"charts?|graphs?|figures|numbers|results|tests?|team|board|council|committee|court|judge|users|"
                r"customers|staff|scholars|observers|people|sources|locals|residents|engineers?|managers?|doctors?|"
                r"lawyers?|cli|vendor|compan(?:y|ies)|governments?|ministry|ministries|agenc(?:y|ies)|departments?|"
                r"firms?|banks?|regulators?|ministers?|president|ceo|unions?|universit(?:y|ies)|institutes?|"
                r"spokesperson|mayor|governor|senator|secretary|commission|watchdog|inquiry")
_DEF = r"the|this|that|these|those|our|their|his|her|its|your|my"
_ATTR_FRAMES = (
    ("as", re.compile(r"\b(?i:as|like)\s{1,3}(?P<src>(?i:you|he|she|they)|[A-Z][\w'’-]{1,30}|(?i:" + _DEF +
                      r")\s{1,3}(?:[A-Za-z][\w'’-]{1,20}\s{1,3})?[A-Za-z][\w'’-]{1,30})\s{1,3}(?:(?i:already|rightly|"
                      r"correctly|just|also)\s{1,3})?(?i:" + REPORT_VERBS + r")(?![\w'-])")),
    ("according", re.compile(r"\b(?i:according)\s{1,3}(?i:to)\s{1,3}(?P<src>[^,.;:!?()\n]{1,60})")),
    ("per", re.compile(r"\b(?i:per)\s{1,3}(?P<src>(?i:" + _DEF + r")\s{1,3}[A-Za-z][\w'’-]{1,30}|[A-Z][\w'’-]{1,30})")),
    ("view", re.compile(r"\b(?i:in)\s{1,3}(?P<src>(?i:his|her|their)|(?:(?i:the)\s{1,3})?[A-Za-z][\w-]{1,30}['’]s)\s{1,3}"
                        r"(?i:view|words|opinion|account|estimate|telling)\b")),
    ("you", re.compile(r"\b(?P<src>(?i:you))\s{1,3}(?:(?i:already|rightly|correctly|also)\s{1,3})?(?i:pointed\s{1,3}out|"
                       r"noted|mentioned|flagged|reported|said|found|suggested|spotted|caught)\b")),
    ("pron", re.compile(r"\b(?P<src>(?i:he|she|they))\s{1,3}(?:(?i:also)\s{1,3})?(?i:says?|said|tells?|told|noted|argues?|"
                        r"argued|claims?|claimed|writes?|wrote|warns?|warned|believes?|believed|thinks?|thought|"
                        r"insists?|insisted|explains?|explained|added|adds|agrees?|agreed|predicts?|predicted)\b")),
    ("subj", re.compile(r"(?<![\w'’-])(?P<src>(?:(?P<det>(?i:" + _DEF + r"|a|an|one|new|recent)|[A-Za-z][\w-]{0,30}['’]s)"
                        r"\s{1,3})?(?P<mods>(?:[A-Za-z][\w'’-]{1,20}\s{1,3}){0,2}?)(?:(?P<noun>(?i:" + SOURCE_NOUNS +
                        r"))|(?P<name>[A-Z][\w'’-]{1,30}(?:\s{1,3}et\s{1,3}al\.?)?))(?:\s{1,3}\(\d{4}\))?)\s{1,3}"
                        r"(?:(?i:also|recently|later|first|then|again)\s{1,3})?(?i:" + REPORT_VERBS + r")(?![\w'’-])")),
    ("hearsay", re.compile(r"\b(?P<src>(?i:reportedly|allegedly|reputedly|purportedly|supposedly))\b")),
)
_OPINION_RX = re.compile(r"\b(?:argues?|argued|claims?|claimed|believes?|believed|insists?|insisted|contends?|"
                         r"contended|fears?|feared|warns?|warned|predicts?|predicted|thinks?|thought)\b", re.I)
_NOT_A_NAME = frozenset("it this that these those there here what which who he she they we i you everyone nobody "
                        "someone somebody something nothing everything one each all both it's".split())
_PRONOUNS = frozenset("he she they him her them his their".split())
_HEARSAY = frozenset("reportedly allegedly reputedly purportedly supposedly report reported".split())
_VAGUE_SRC = frozenset("various several many multiple some most others experts studies sources reports researchers "
                       "analysts critics people observers scholars scientists".split())


def _norm_words(text: str) -> set:
    out = set()
    for w in WORD_RE.findall(text):
        w = re.sub(r"['’]s$", "", w.lower())
        out.add(w[:-1] if w.endswith("s") and len(w) > 3 else w)
    return out


_ATTR_HINT = re.compile(r"\b(?:according|per|view|words|opinion|account|estimate|telling|reportedly|allegedly|"
                        r"reputedly|purportedly|supposedly|" + REPORT_VERBS + r")\b", re.I)


@functools.lru_cache(maxsize=8192)
def attribution_frames(sent: str) -> tuple:
    """(kind, heads, specific, shown) for each source frame in one sentence. `heads` are the words
    that keep the source when they stay anywhere in the matched sentences ("the report" in "the
    report says"); `specific` is True for a named source, False for a vague one."""
    out, taken = [], []
    if not _ATTR_HINT.search(sent):         # most sentences hold no frame: one scan, not seven
        return tuple(out)
    for kind, rx in _ATTR_FRAMES:
        for m in rx.finditer(sent):
            if any(a < m.end() and m.start() < b for a, b in taken):
                continue
            src = m.group("src").strip()
            words = src.split()
            if kind == "subj":
                name = (m.group("name") or "").lower()
                if name in _NOT_A_NAME:
                    continue
                det = (m.group("det") or "").lower()
                spec = (bool(name) and name not in _VAGUE_SRC) or bool(re.fullmatch(_DEF, det)) or det.endswith(("'s", "’s")) or \
                    any(w[:1].isupper() for w in (m.group("mods") or "").split()[(0 if det else 1):])
            elif kind in ("you", "pron", "hearsay"):
                spec = True
            elif kind == "according":
                words = words[:5]
                first = words[0].lower() if words else ""
                spec = first not in _VAGUE_SRC and (bool(re.fullmatch(_DEF, first)) or any(w[:1].isupper() for w in words))
            else:
                spec = True
            if kind == "you":
                heads = {"you", "your"}
            elif kind == "pron" or (kind in ("view", "as") and src.lower() in _PRONOUNS | {"you"}):
                heads = {"you", "your"} if src.lower() == "you" else set(_PRONOUNS)
                kind = "you" if src.lower() == "you" else "pron"
            elif kind == "hearsay":
                heads = set(_HEARSAY)
            else:
                heads = {w for w in _norm_words(" ".join(words)) if w not in STOP and len(w) > 1}
            if heads:
                taken.append((m.start(), m.end()))
                out.append((kind, frozenset(heads), spec, " ".join(m.group(0).split())))
    return tuple(out)


def attribution_changes(sa: list, sb: list, groups: list, deadline: float | None = None) -> list:
    """Each linked group keeps its sources. A named source whose words are gone from the rewrite's
    sentences, where the rewrite also has fewer named frames, was cut (FAIL); one replaced by a source
    the input never names was changed (FAIL); a named source the input never names was added (FAIL),
    a vague one ("studies show", "reportedly") a WARN. A hearsay word cut is a FAIL, added a WARN."""
    out = []
    thanks_b = any(re.search(r"\bthank", s, re.I) for s in sb)
    for nodes in groups:
        _on_time(deadline)
        ta, tb = _group_texts(sa, sb, nodes)
        if ta == tb:
            continue                    # an unchanged group keeps every claim
        fa, fb = [f for s in ta for f in attribution_frames(s)], [f for s in tb for f in attribution_frames(s)]
        if not fa and not fb:
            continue
        wa, wb = _norm_words(" ".join(ta)), _norm_words(" ".join(tb))
        na = sum(1 for _, _, spec, _ in fa if spec)
        nb = sum(1 for _, _, spec, _ in fb if spec)
        missing = [f for f in fa if f[2] and not (f[1] & wb)]
        # "As you pointed out" is credit to the reader, not the source of a claim: hz-pr's tells list
        # cuts it, and CP20's rule moves the credit into the closing thanks (R-hz2 A1)
        credit = [f for f in missing if f[0] == "you"]
        missing = [f for f in missing if f[0] != "you"]
        # a vague frame on an opinion ("Critics argue") cut makes the opinion the writer's; a vague frame
        # on evidence ("Studies show") is ATT-01, whose fix is the cut
        opinion = [f for f in fa if not f[2] and _OPINION_RX.search(f[3]) and not (f[1] & wb)]
        new = [f for f in fb if not (f[1] & wa)]
        new_spec = [f for f in new if f[2] and f[0] != "hearsay"]
        q = _clip(ta[0], 50)
        if credit and not missing and not new_spec and not thanks_b:
            out.append(("WARN", f"credit to the reader cut with no thanks left: \"{credit[0][3]}\" (\"{q}\")"))
        if opinion and not missing:
            out.append(("FAIL", f"attribution dropped: \"{opinion[0][3]}\" (an opinion now reads as fact) (\"{q}\")"))
        elif missing and new_spec:
            out.append(("FAIL", f"attribution changed: \"{missing[0][3]}\" -> \"{new_spec[0][3]}\" (\"{q}\")"))
        elif missing and nb < na:
            out.append(("FAIL", f"attribution dropped: \"{missing[0][3]}\" (\"{q}\")"))
        elif new_spec:
            out.append(("FAIL", f"attribution added: \"{new_spec[0][3]}\" (\"{q}\")"))
        elif new:
            out.append(("WARN", f"attribution added, no source named: \"{new[0][3]}\" (\"{q}\")"))
    return out


# Polarity (1.12.0, R-h L1): "could not rule out" -> "ruled out" turns a claim round. A strict negator
# ("not", "never", "without", "no longer", "unable to", "fail to", "waiting to") scopes the first content
# word after it plus the next one, inside its clause; a scope pair negated on one side and plain on the
# other flipped. A determiner negator ("no user", "nobody", "no one", "neither ... nor") negates its
# whole clause, so it counts only when the group's number of negators changes ("No user lost data" =
# "Users lost no data"; "Neither ... nor" -> "Both" flips). "only" leaves its clause neither plain nor
# negated ("Users who lack rights cannot see it" = "Only admins can see it"). An antonym by prefix or
# suffix ("disabled"/"enabled", "harmless"/"harmful") with no negation change flips too (R-hz2).
_POLAR_IDIOM_RX = re.compile(
    r"\b(?:do\s{1,3}not\s{1,3}(?:hesitate|forget)|not\s{1,3}(?:only|just|to\s{1,3}mention|least|bad)|no\s{1,3}(?:doubt|"
    r"matter|wonder|problem|worries|way)|nothing\s{1,3}but|can\s{1,3}not\s{1,3}help|(?:whether|if)\s{1,3}or\s{1,3}not|"
    r"if\s{1,3}not|or\s{1,3}not)\b|^\s{0,3}no\s{0,2}[,.!]|\bno\.\s{0,2}(?=\d)", re.I)
_UN_WORDS = frozenset("unsure unclear unknown unable unlikely unaware unavailable unsafe unsupported untested "
                      "unresolved unchanged unfinished incomplete incorrect invalid impossible inaccurate "
                      "unnecessary unhappy uncommon unusual unfair unstable unreliable".split())
# a double negative made bare: a hedged positive ("not uncommon" -> "fairly common") keeps the claim;
# a bare one loses the understatement, a WARN for a normality word and a FAIL for a word of knowledge
_NORMALITY = frozenset("common usual typical normal".split())
_HEDGED_RX = re.compile(r"\b(?:fairly|quite|somewhat|reasonably|relatively|pretty|rather|moderately|may|might|could)\b", re.I)
_POLAR_SKIP = STOP | frozenset("am being yet always really actually quite entirely fully even ever necessarily "
                               "exactly currently still get got because since though although unless".split())
_TOKEN_RX = re.compile(r"[a-z][a-z'-]{0,40}|[,;:()—–.!?]")
_PARTICLES = frozenset("out up down off back away over".split())
_SOFT_NEG = frozenset("no nobody none neither nor".split())
# prefix pairs that are not opposites
# "un" and "non" make an opposite of any word; "in", "im", "il", "ir" and "dis" only of these (R-hz2-2
# N1: "invaluable" is INF-09's tell and "very valuable" its fix, and "intense" is no opposite of "tense")
_IN_OPPOSITES = frozenset(
    "inactive incomplete incorrect invalid inaccurate insecure inconsistent incapable inadequate inappropriate "
    "ineffective inefficient insufficient inaccessible incompatible inconclusive indirect informal "
    "improper impossible impractical impatient imperfect immature illegal illogical irregular irrelevant "
    "irresponsible irreversible disabled dishonest disagree disagrees disagreed disallow disallowed disconnected "
    "disapprove disapproved dissatisfied distrust disloyal disorganised disorganized".split())
# opposite verbs and adjectives, by lemma (_lemma), each pair either way
_ANTONYM_BASES = (("admit", "deny"), ("confirm", "deny"), ("enable", "disable"), ("include", "exclude"),
                  ("increase", "decrease"), ("accept", "reject"), ("accept", "decline"), ("approve", "reject"),
                  ("allow", "forbid"), ("win", "lose"))
_IRREGULAR = {"won": "win", "wins": "win", "winning": "win", "lost": "lose", "loses": "lose", "losing": "lose",
              "lose": "lose", "forbade": "forbid", "forbidden": "forbid", "forbids": "forbid", "forbid": "forbid"}


_NEG_HINT = re.compile(r"\b(?:not|no|never|nobody|none|neither|nor|without|unable|cannot|lack(?:s|ed|ing)?|"
                       r"fail(?:s|ed|ing)?|wait(?:s|ed|ing)?|pending|yet)\b|n['’]t\b|\b(?:" +
                       "|".join(sorted(_UN_WORDS)) + r")\b", re.I)


def _pstem(w: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            w = w[:-len(suf)]
            if suf in ("ing", "ed") and len(w) > 3 and w[-1] == w[-2] and w[-1] not in "aeiouslfz":
                w = w[:-1]              # "admitted" -> "admit", as "admits" -> "admit" (R-hz2-2 N2)
            break
    return w[:-1] if w.endswith("e") and len(w) > 3 else w


@functools.lru_cache(maxsize=16384)
def _lemma(w: str) -> str:
    """A word's form for the antonym list: irregular forms by table ("won" -> "win"), then _pstem with a
    final "y" as "i" ("deny" and "denied" -> "deni")."""
    w = w.lower()
    if w in _IRREGULAR:
        return _IRREGULAR[w]
    w = _pstem(w)
    return w[:-1] + "i" if w.endswith("y") and len(w) > 3 else w


_ANTONYM_LEMMAS = frozenset(frozenset((_lemma(a), _lemma(b))) for a, b in _ANTONYM_BASES)


def _opposite_keys() -> dict:
    key: dict = {}
    for a, b in _ANTONYM_BASES:
        a, b = _lemma(a), _lemma(b)
        ka, kb = key.get(a, "<opp:" + a + ">"), key.get(b, "<opp:" + b + ">")
        for w, k in list(key.items()):
            if k == kb:
                key[w] = ka
        key[a] = key[b] = ka
    return key


_OPPOSITE_KEY = _opposite_keys()
_ANTONYM_HINT = re.compile(r"\b(?:(?:un|non)[a-z-]{4,40}|[a-z]{3,30}less|" + "|".join(sorted(_IN_OPPOSITES)) +
                           r"|admit\w{0,5}|den(?:y|ies|ied|ying)|confirm\w{0,4}|enabl\w{0,3}|disabl\w{0,3}|includ\w{0,3}|"
                           r"exclud\w{0,3}|increas\w{0,3}|decreas\w{0,3}|accept\w{0,4}|reject\w{0,4}|declin\w{0,3}|"
                           r"approv\w{0,3}|allow\w{0,4}|forb\w{0,5}|w[io]n\w{0,4}|los[a-z]{0,4}|lost)\b", re.I)

# rise and fall (R-hz2-2): a direction verb counts only with a number after it ("rose 18%", "fell to 95",
# "was down 4%"), never "fell asleep", "Rose" the name or "a rose"
_UP = frozenset("rose rise rises risen rising increased increases increase increasing climbed climbs climb "
                "climbing grew grows grow grown growing gained gains gain gaining jumped jumps jump jumping "
                "soared soars soar soaring surged surges surge surging rallied rallies rally rallying".split())
_DOWN = frozenset("fell fall falls fallen falling decreased decreases decrease decreasing dropped drops drop "
                  "dropping declined declines decline declining shrank shrinks shrunk shrinking slumped slumps "
                  "slumping plunged plunges plunge plunging sank sink sinks sunk sinking slid slide slides "
                  "sliding tumbled tumbles tumble tumbling".split())
_DIR_RX = re.compile(r"(?<![\w'-])(?:(?P<be>(?i:is|was|are|were|been))\s{1,3}(?P<ud>(?i:up|down))|"
                     r"(?P<go>(?i:went|go|goes|going|gone))\s{1,3}(?P<gud>(?i:up|down))|(?P<verb>[A-Za-z]{3,12}))")
_DIR_NOT = re.compile(r"\s{1,3}(?:asleep|ill|sick|silent|quiet|apart|behind|short|through|victim|prey|in\s{1,3}love|"
                      r"out|over|for|into|in\s{1,3}line)\b", re.I)
_DIR_NUM = re.compile(r"\s{1,3}(?:(?:by|to|from|about|around|almost|nearly|some|over|more\s{1,3}than)\s{1,3})?"
                      r"(?:\$|£|€)?\d", re.I)


@functools.lru_cache(maxsize=8192)
def direction_words(sent: str) -> tuple:
    """(mark, word) for each up or down verb with a number after it, in order."""
    if not re.search(r"\d", sent):
        return ()
    out = []
    for m in _DIR_RX.finditer(sent):
        if m.group("ud") or m.group("gud"):
            word = m.group(0)
            ud = (m.group("ud") or m.group("gud")).lower()
            if _DIR_NUM.match(sent, m.end()):
                out.append((ud, " ".join(word.split()).lower()))
            continue
        w = m.group("verb")
        lw = w.lower()
        if lw not in _UP and lw not in _DOWN:
            continue
        if w[0].isupper() and sent[:m.start()].strip():
            continue                    # "Rose" the name, mid-sentence
        if re.search(r"\b(?:a|an|the|each|every|one|this|that|red|white|wild)\s{1,3}$", sent[max(0, m.start() - 8):m.start()], re.I):
            continue                    # "a rose", "the fall": a noun
        if _DIR_NOT.match(sent, m.end()) or not _DIR_NUM.match(sent, m.end()):
            continue
        out.append(("up" if lw in _UP else "down", lw))
    return tuple(out)


def direction_marks(sent: str) -> tuple:
    return tuple(m for m, _ in direction_words(sent))


def _un_base(w: str) -> str:
    return w[2:]                    # every _UN_WORDS entry starts with "un", "in" or "im"


def polarity_pairs(sent: str) -> dict:
    """One sentence's polarity: `negated`, `doubled` (a negated un-word, "not unlikely"), `plain` and
    `soft` (in a determiner negator's clause) sets of (scope word, next word) stems; `strict` and
    `nsoft`, the number of each kind of negator; `elided`, a "not" with no content word after it in its
    clause ("the API does not."); `words`, its plain content stems; and `shown`, each stem's word."""
    t = sent.replace("’", "'").lower()
    t = re.sub(r"\bcan't\b|\bcannot\b", "can not", t)
    t = re.sub(r"\bwon't\b", "will not", t)
    t = re.sub(r"n't\b", " not", t)
    t = re.sub(r"\bno\s{1,3}one\b", "nobody", t)
    t = _POLAR_IDIOM_RX.sub(lambda m: " " * len(m.group(0)), t)
    toks = _TOKEN_RX.findall(t)
    n = len(toks)
    shown: dict = {}

    def content_after(i: int, limit: int = 6) -> list:
        """Positions of the next two content words after i, inside the clause."""
        out = []
        for j in range(i + 1, min(n, i + 1 + limit)):
            if not toks[j][0].isalpha():
                break
            if toks[j] not in _POLAR_SKIP and len(toks[j]) > 2:
                out.append(j)
                if len(out) == 2:
                    break
        return out

    def pair(pos: list, base: str | None = None) -> tuple:
        word = base if base is not None else toks[pos[0]]
        head = _pstem(word)
        shown[head] = word
        k = pos[0] + 1
        if base is None and k < n and toks[k] in _PARTICLES:
            # a phrasal verb keeps its sense whatever follows ("rule out that part" = "ruled out a rise")
            shown[head + " " + toks[k]] = word + " " + toks[k]
            return head + " " + toks[k], "*"
        return head, (_pstem(toks[pos[1]]) if len(pos) > 1 else None)

    def clause(i: int) -> range:
        a = i
        while a > 0 and toks[a - 1][0].isalpha():
            a -= 1
        b = i
        while b + 1 < n and toks[b + 1][0].isalpha():
            b += 1
        return range(a, b + 1)

    r = {"negated": set(), "doubled": set(), "plain": set(), "soft": set(), "strict": 0, "nsoft": 0,
         "elided": False, "words": set(), "shown": shown}
    used, soft_pos, neutral = set(), set(), set()
    for i, tok in enumerate(toks):
        if tok in _SOFT_NEG and not (tok == "no" and i + 1 < n and toks[i + 1] == "longer"):
            r["nsoft"] += 1
            soft_pos.update(clause(i))
            continue
        if tok == "only":
            neutral.update(clause(i))
            continue
        start = None
        if tok in ("not", "never", "without"):
            start = i
        elif tok == "no":                                  # "no longer"
            start = i + 1
        elif tok in ("unable", "lack", "lacks", "lacked", "lacking", "pending"):
            start = i + 1 if tok == "unable" else i
        elif tok in ("fail", "fails", "failed", "failing", "wait", "waits", "waited", "waiting", "yet") and \
                i + 1 < n and toks[i + 1] == "to":
            start = i + 1
        if start is None:
            continue
        r["strict"] += 1
        pos = content_after(start)
        if not pos:
            if tok == "not":
                r["elided"] = True
            continue
        first = toks[pos[0]]
        used.update(pos)
        if first in _UN_WORDS and first != "unable":
            r["doubled"].add(pair(pos, _un_base(first)))
        else:
            r["negated"].add(pair(pos))
    for i, tok in enumerate(toks):
        if not tok[0].isalpha() or tok in _POLAR_SKIP or len(tok) <= 2 or tok in _SOFT_NEG:
            continue
        pos = [i] + content_after(i, 6)[:1]
        if i in soft_pos:
            r["soft"].add(pair(pos))
            continue
        if tok in _UN_WORDS and tok != "unable":
            if i not in used:
                r["negated"].add(pair(pos, _un_base(tok)))
            continue
        if i not in used and i not in neutral:
            r["plain"].add(pair(pos))
            r["words"].add(tok)
    return r


def _antonym(x: str, y: str) -> bool:
    """x and y (words) are opposites: "un" or "non" before the other word, a listed "in"/"im"/"il"/
    "ir"/"dis" word, -less and -ful, or a listed pair in any form."""
    if frozenset((_lemma(x), _lemma(y))) in _ANTONYM_LEMMAS:
        return True
    for a, b in ((x, y), (y, x)):
        if len(b) < 4:
            continue
        if a in ("un" + b, "non" + b, "non-" + b):
            return True
        if a in _IN_OPPOSITES and any(a == p + b for p in ("in", "im", "il", "ir", "dis")):
            return True
        if a.endswith("less") and b.endswith("ful") and a[:-4] == b[:-3]:
            return True
    return False


def polarity_changes(sa: list, sb: list, groups: list, skip: set = frozenset(), deadline: float | None = None) -> list:
    """A scope pair negated in the input and plain in the rewrite (or the reverse) is a FAIL; a pair
    negated and plain on one side moved its negation, and is left out ("did not set up a cron job; the
    team set up a webhook" = "set up a webhook, not a cron job"). A determiner negator's clause counts
    only when the number of negators changes. A "not" elided at a clause's end makes a flip a WARN. A
    double negative made bare is a WARN for "common" and "usual", a FAIL for the rest, and nothing when
    the rewrite hedges ("fairly common"). An antonym with no change in negators is a FAIL. A count that
    changes with no pair flipped ("doesn't work" -> "is broken") is left to the soft WARN."""
    out = []
    for nodes in groups:
        _on_time(deadline)
        if any(side == "a" and k in skip for side, k in nodes):
            continue
        ta, tb = _group_texts(sa, sb, nodes)
        if ta == tb:
            continue                    # an unchanged group keeps every claim
        if not any(_NEG_HINT.search(s) or _ANTONYM_HINT.search(s) or direction_words(s) for s in ta + tb):
            continue
        pa, pb = [polarity_pairs(s) for s in ta], [polarity_pairs(s) for s in tb]

        def union(ps: list, k: str) -> set:
            return set().union(*(p[k] for p in ps))
        na, da, la, sfa = (union(pa, k) for k in ("negated", "doubled", "plain", "soft"))
        nb, db, lb, sfb = (union(pb, k) for k in ("negated", "doubled", "plain", "soft"))
        if sum(len(re.findall(r"\bnever\b", s, re.I)) for s in ta) != sum(len(re.findall(r"\bnever\b", s, re.I)) for s in tb) \
                and not any(re.search(r"\bnot\b|n['’]t\b", s, re.I) for s in ta + tb):
            continue                    # "never" cut or added alone: the frequency scale has it
        cnt_a = sum(p["strict"] + p["nsoft"] for p in pa)
        cnt_b = sum(p["strict"] + p["nsoft"] for p in pb)
        if cnt_a != cnt_b:
            na, nb = na | sfa, nb | sfb
        moved = {h for h in na if h in la} | {h for h in nb if h in lb}
        q = _clip(ta[0], 50)
        shown = {k: v for p in pb + pa for k, v in p["shown"].items()}     # the input's word wins
        flips = [(h, "negated", "plain") for h in sorted(na - nb, key=str) if h in lb and h not in moved] + \
                [(h, "plain", "negated") for h in sorted(nb - na, key=str) if h in la and h not in moved]
        level = "WARN" if any(p["elided"] for p in pa + pb) else "FAIL"
        if flips:
            (head, _), was, now = flips[0]
            out.append((level, f"polarity changed: \"{shown.get(head, head)}\" {was} -> {now} (\"{q}\")"))
            continue
        bare = [h for h in sorted(da - db, key=str) if h in lb] + [h for h in sorted(db - da, key=str) if h in la]
        if bare:
            head = bare[0][0]
            hedged = any(_HEDGED_RX.search(s) for s in (tb if bare[0] in lb else ta))
            if not hedged:
                lvl = "WARN" if head in _NORMALITY or level == "WARN" else "FAIL"
                was, now = ("doubly negated", "plain") if bare[0] in lb else ("plain", "doubly negated")
                out.append((lvl, f"polarity changed: \"{shown.get(head, head)}\" {was} -> {now} (\"{q}\")"))
            continue
        if cnt_a == cnt_b:
            wa, wb = union(pa, "words"), union(pb, "words")
            pair_ = next(((x, y) for x in sorted(wa - wb) for y in sorted(wb - wa) if _antonym(x, y)), None)
            if pair_:
                out.append(("FAIL", f"polarity changed: \"{shown.get(pair_[0], pair_[0])}\" -> "
                                    f"\"{shown.get(pair_[1], pair_[1])}\" (\"{q}\")"))
                continue
            xa = [d for s in ta for d in direction_words(s)]
            xb = [d for s in tb for d in direction_words(s)]
            if len({m for m, _ in xa}) == 1 and len({m for m, _ in xb}) == 1 and xa[0][0] != xb[0][0]:
                out.append(("FAIL", f"polarity changed: \"{xa[0][1]}\" -> \"{xb[0][1]}\" (\"{q}\")"))
    return out


def decade_changes(fa: list, fb: list, sents_a: list, sents_b: list, groups: list, fd) -> list:
    """A decade in the input made a year inside it in the matched rewrite sentences ("founded in the
    1990s" -> "founded in 1995"). The counts miss it when that year is elsewhere in the text already
    ("... moved in 1995" -> "... moved in the 1990s"); a pair the facts diff already shows (lost
    decade, added year) is not said twice."""
    def by_sent(facts: list, sents: list) -> dict:
        out: dict = {}
        for f in facts:
            if f.cls == "date":
                k = next((i for i, (s, e) in enumerate(sents) if s <= f.start < e), None)
                if k is not None:
                    out.setdefault(k, set()).add(f.norm)
        return out
    da, db = by_sent(fa, sents_a), by_sent(fb, sents_b)
    lost = {f.norm for f in fd.lost if f.cls == "date"}
    added = {f.norm for f in fd.added if f.cls == "date"}
    out = []
    for nodes in groups:
        a = set().union(*(da.get(k, set()) for side, k in nodes if side == "a"))
        b = set().union(*(db.get(k, set()) for side, k in nodes if side == "b"))
        for dec in sorted(x for x in a - b if re.fullmatch(r"(?:(?:early|mid|late) )?\d{4}s", x)):
            digits = dec.split()[-1]
            years = sorted(y for y in b - a if re.fullmatch(r"\d{4}", y) and y[:3] == digits[:3])
            if years and not (dec in lost and years[0] in added):
                out.append(("FAIL", f"decade made a year: \"{dec}\" -> \"{years[0]}\""))
    return out


def _lead_in_end(text: str, end: int) -> int:
    """A residue hit covers the wrapper words ("Certainly! Here is"); when the rest of its line is a
    lead-in to the answer (the line ends with a colon), the line is residue too (R-humanize-build
    SHOULD-8). A line that states something keeps its facts."""
    nl = text.find("\n", end)
    stop = len(text) if nl < 0 else nl
    return stop if text[end:stop].rstrip().endswith(":") else end


CLAUSE_RX = re.compile(r"[,;:]\s{1,4}|\s{1,4}(?:and|but|while|whereas|then)\s{1,4}|\s{1,4}[-–—]\s{1,4}|[()]")


def _date_pairs(facts: list, text: str, sents: list) -> set:
    """(date, class, value) for each number in a clause that holds exactly one date."""
    out = set()
    for s, e in sents:
        cuts = [s] + [m.end() for m in CLAUSE_RX.finditer(text, s, e)] + [e]
        for a, b in zip(cuts, cuts[1:]):
            inside = [f for f in facts if a <= f.start < b]
            dates = [f for f in inside if f.cls == "date"]
            if len(dates) != 1:
                continue
            for f in inside:
                if f.cls in ("percent", "money", "number", "unit"):
                    out.add((dates[0].norm, f.cls, f.norm))
    return out


def date_pairing_changes(fa: list, fb: list, ta: str, tb: str, ta_sents: list, tb_sents: list) -> list:
    """R-humanize-build SHOULD-9: a value that moved to another date that is still there
    ("10% in 2023 and 5% in 2024" -> "5% in 2023 and 10% in 2024")."""
    pa, pb = _date_pairs(fa, ta, ta_sents), _date_pairs(fb, tb, tb_sents)
    dates_b = {f.norm for f in fb if f.cls == "date"}
    out = []
    for d, c, v in sorted(pa - pb):
        moved = sorted(x[0] for x in pb if x[1] == c and x[2] == v and x[0] != d)
        if d in dates_b and moved:
            out.append(f"pairing changed: {c} \"{v}\" went with \"{d}\", now with \"{moved[0]}\"")
    return out[:3]


def pairing_changes(fa: list, fb: list, ta_sents: list, tb_sents: list) -> list:
    """SHOULD 2: a fact paired with a different name in its sentence (swapped years or percentages)."""
    def pairs(facts: list, sents: list) -> set:
        out = set()
        for s, e in sents:
            inside = [f for f in facts if s <= f.start < e]
            names = [f for f in inside if f.cls == "name"]
            for f in inside:
                if f.cls in ("percent", "money", "number", "date", "unit"):
                    prev = [n for n in names if n.start < f.start]
                    if prev:
                        out.add((prev[-1].norm, f.cls, f.norm))
        return out
    pa, pb = pairs(fa, ta_sents), pairs(fb, tb_sents)
    names_b = {f.norm for f in fb if f.cls == "name"}
    vals_b = {(f.cls, f.norm) for f in fb}
    out = []
    for n, c, v in sorted(pa - pb):
        if n in names_b and (c, v) in vals_b and any(x[1] == c and x[2] == v and x[0] != n for x in pb):
            out.append(f"pairing changed: {c} \"{v}\" is no longer next to \"{n}\"")
    return out[:3]


# ------------------------------------------------------------------------------- protected and check
def slug(text: str) -> str:
    s = text.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-")


def protected_diff(sa: Seg, sb: Seg) -> list:
    out = []

    def items(seg: Seg) -> dict:
        d: dict = {}
        for k, s, e in seg.protected:
            if k in ("code_block", "front_matter", "comment", "code", "url", "refdef"):
                d.setdefault(k, []).append(seg.text[s:e].replace("\r\n", "\n"))
        return d
    ia, ib = items(sa), items(sb)
    if "code" in ib:
        # backticks round words the original has bare change no protected span (HC-8); unmarking
        # the original's own code span still does
        ib["code"] = [x for x in ib["code"] if x in ia.get("code", []) or not bare_spans(code_inner(x), sa.text)]
        if not ib["code"]:
            del ib["code"]
    for k in sorted(set(ia) | set(ib)):
        a, b = sorted(ia.get(k, [])), sorted(ib.get(k, []))
        if a != b:
            gone = [x for x in a if x not in b]
            new = [x for x in b if x not in a]
            what = f"\"{_clip(' '.join((gone or new)[0].split()), 50)}\"" if (gone or new) else ""
            out.append(("FAIL", f"protected {k.replace('_', ' ')} changed {what}".rstrip()))
    if sa.table_rows != sb.table_rows and sa.table_rows:
        out.append(("WARN", f"table pipe counts changed ({len(sa.table_rows)} rows -> {len(sb.table_rows)})"))
    ha = [slug(h[1]) for h in sa.headings]
    hb = {slug(h[1]) for h in sb.headings}
    for s in ha:
        if s and s not in hb:
            out.append(("WARN", f"heading anchor changed: may break links to #{s}"))
    for w in sb.warnings:
        out.append(("WARN", w))
    return out


FILLER_RX = {
    "honestly": r"\bhonestly\b", "frankly": r"\bfrankly\b", "basically": r"\bbasically\b", "literally": r"\bliterally\b",
    "kinda": r"\bkinda\b", "sorta": r"\bsorta\b", "gonna": r"\bgonna\b", "wanna": r"\bwanna\b", "stuff": r"\bstuff\b",
    "totally": r"\btotally\b", "ngl": r"\bngl\b", "tbh": r"\btbh\b", "lol": r"\blol\b", "low-key": r"\blow-?key\b",
    "vibe": r"\bvibes?\b", "wild": r"\b(?:pretty |so |kinda )?wild\b", "crazy": r"\bcrazy\b", "insane": r"\binsane\b",
    "super": r"\bsuper (?:easy|fast|simple|cool|useful|quick|helpful|nice|clean|handy|smooth)\b",
    "pretty": r"\bpretty (?:much|good|cool|fast|easy|simple|great|bad|neat|slick)\b",
    "you know?": r"\byou know\?", "i mean": r"\bi mean\b", "classic": r"(?:^|[.!?] {1,3})classic\.",
    "ellipsis": r"\w(?:\.\.\.|…) {0,2}\w",
}
PASSIVE_RX = re.compile(r"\b(?:is|are|was|were|be|been|being)\s{1,3}(?:[a-z]{2,20}ly\s{1,3})?(?:[a-z]{2,25}(?:ed|en)|built|made|done|sent|kept|held|found|paid|sold|told|taught|bought|brought|thought|caught|set|put|run|shown|known|given|taken|seen|written|chosen|left|lost|met|read|split|cut|shut)\b", re.I)
CONNECT_RX = re.compile(r"\b(?:because|so|but|although|though|while|since|however|therefore|yet|unless|whereas)\b", re.I)


def count_rx(rx: str, t: str) -> int:
    return len(re.findall(rx, t, re.I | re.M))


@dataclasses.dataclass
class CheckResult:
    ra: ScanResult
    rb: ScanResult
    facts: FactsDiff
    findings: list       # (level, text)
    swap: bool
    introduced: list
    monotone: list
    result: str
    style: dict
    kept_ids: list
    voice: list = dataclasses.field(default_factory=list)      # voice_bands, with --voice (1.11.1)


def _sent_texts(ctx: Ctx) -> list:
    return [ctx.sentence_text(s) for s in ctx.seg.sentences]


def _heading_sents(ctx: Ctx) -> set:
    """Indexes (those of _sent_texts) of the sentences that are headings."""
    return {i for i, s in enumerate(ctx.seg.sentences) if ctx.seg.blocks[s[2]].kind == "heading"}


def check(orig: Doc, new: Doc, register: str | None = None, voice: Doc | None = None, keep: tuple = (),
          want_read: bool = False, budget: float | None = None) -> CheckResult:
    deadline = time.perf_counter() + (HP.THRESHOLDS["time_budget_s"] if budget is None else budget)
    ra = scan(orig, register, voice, want_read, budget=deadline - time.perf_counter(), limit=True)
    reg = ra.register["name"]
    rb = scan(new, reg, voice, want_read, budget=deadline - time.perf_counter(), limit=True)
    ca, cb = Ctx(orig, ra.seg, reg), Ctx(new, rb.seg, reg)
    findings: list = []
    res_spans = [(h.start, _lead_in_end(orig.text, h.end), h.id) for h in ra.hits
                 if h.id.startswith("RES-") and h.strength == "strong"]
    fa = extract_facts(orig, ra.seg)
    known = {t for f in fa if f.cls == "name" for t in f.norm.split()}
    fb = extract_facts(new, rb.seg, known)
    fd = diff_facts(fa, fb, res_spans, orig.text, new.text)
    for f in fd.lost:
        findings.append(("FAIL", f"lost {f.cls} \"{f.shown}\" (L{f.line} orig)"))
    for f in fd.added:
        findings.append(("FAIL", f"added {f.cls} \"{f.shown}\" (L{f.line} new)"))
    for r in fd.reduced:
        if r["class"] != "name":            # a rewrite names a thing once where the original repeated it
            findings.append(("WARN", f"reduced {r['class']} \"{r['norm']}\": {r['from']} -> {r['to']}"))
    for w in fd.warns:
        findings.append(("WARN", w))
    findings += protected_diff(ra.seg, rb.seg)
    sents_a = [(s[0], s[1]) for s in ra.seg.sentences]
    sents_b = [(s[0], s[1]) for s in rb.seg.sentences]
    for w in date_pairing_changes(fa, fb, orig.text, new.text, sents_a, sents_b):
        findings.append(("FAIL", w))
    for w in pairing_changes(fa, fb, sents_a, sents_b):
        findings.append(("WARN", w))
    stg = {i for i, s in enumerate(ra.seg.sentences)
           if any(h.id in ("STG-01", "STG-02", "STG-03") and s[0] <= h.start < s[1] for h in ra.hits)}
    ta, tb = prose_text(ca), prose_text(cb)
    late = False
    try:
        sta, stb = _sent_texts(ca), _sent_texts(cb)
        findings += soft_checks(ta, tb, sta, stb, stg, reg, deadline)
        groups = link_groups(sta, stb, deadline)
        # claim strength and the 1.12.0 claim checks: fd.strength carries every FAIL, so hz-facts sees it
        strength = strength_changes(sta, stb, deadline, stg, (_heading_sents(ca), _heading_sents(cb)), groups)
        strength += causal_changes(sta, stb, groups, stg, deadline)
        strength += attribution_changes(sta, stb, groups, deadline)
        polar = polarity_changes(sta, stb, groups, stg, deadline)
        if polar:                   # one fault, one line: the FAIL names what the soft WARN only counts
            findings = [f for f in findings if not f[1].startswith("negation changed")]
        strength += polar
        strength += decade_changes(fa, fb, sents_a, sents_b, groups, fd)
        fd.strength = [t for lvl, t in strength if lvl == "FAIL"]
        findings += strength
    except _Late:
        late = True
    # tells
    keep = tuple(k.upper() for k in keep)
    ids_a = {h.id for h in ra.hits}
    surv = sorted({h.id for h in rb.hits if h.strength == "strong" and not h.voice and h.id not in keep})
    for pid in surv:
        h = next(x for x in rb.hits if x.id == pid)
        findings.append(("FAIL", f"strong tell remains: {pid} {HP.BY_ID[pid].name.lower()} (L{line_of(rb.seg.line_starts, h.start)} new)"))
    introduced = sorted({h.id for h in rb.hits if h.id not in ids_a and not h.voice and h.id not in keep
                         and h.strength in ("strong", "medium", "weak")})
    for pid in introduced:
        st = max((h.strength for h in rb.hits if h.id == pid), key=lambda s: RANK[s])
        if st in ("strong", "medium") and pid not in surv:
            findings.append(("FAIL", f"introduced {pid} {HP.BY_ID[pid].name.lower()}"))
        elif st == "weak":
            findings.append(("WARN", f"introduced weak {pid} {HP.BY_ID[pid].name.lower()}"))
    if rb.weak_per_1k > ra.weak_per_1k and rb.weak_per_1k > 0:
        findings.append(("WARN", f"weak density up ({ra.weak_per_1k} -> {rb.weak_per_1k} per 1,000)"))
    # monotone
    mono = monotone(ca, cb, ra, rb, voice)
    findings += mono
    bands = voice_bands(make_ctx(voice, reg)[0], cb) if voice is not None else []
    findings += [("FAIL", t) for t in voice_gap_lines(bands)]
    findings += [("WARN", t) for t in voice_gap_lines(bands, inform=True)]
    try:
        swap = False if late else swap_only(ca, cb, ra, rb, deadline)
    except _Late:
        swap, late = False, True
    if late:
        findings.append(("WARN", "partial check: the time budget ran out; soft and swap checks were cut short"))
    if swap:
        findings.append(("FAIL", "synonym swap: structure unchanged, tells remain"))
    if keep:
        findings.append(("INFO", f"kept by guard: {', '.join(keep)}"))
    result = "FAIL" if any(l == "FAIL" for l, _ in findings) else "PASS"
    style = {"cv": (round(cv(sentence_lengths(ca)), 2), round(cv(sentence_lengths(cb)), 2)),
             "dash_per_1k": (round(_rate(len(DASH_RE.findall(ta)), ca.prose_words), 1), round(_rate(len(DASH_RE.findall(tb)), cb.prose_words), 1)),
             "passive": (len(PASSIVE_RX.findall(ta)), len(PASSIVE_RX.findall(tb))),
             "filler": sum(count_rx(r, tb) for r in FILLER_RX.values()) - sum(count_rx(r, ta) for r in FILLER_RX.values())}
    return CheckResult(ra, rb, fd, findings, swap, introduced, mono, result, style, list(keep), bands)


def monotone(ca: Ctx, cb: Ctx, ra: ScanResult, rb: ScanResult, voice: Doc | None) -> list:
    out = []
    ta, tb = prose_text(ca), prose_text(cb)
    tv = voice.text if voice else ""
    injected = []
    for name, rx in FILLER_RX.items():
        n = count_rx(rx, tb) - count_rx(rx, ta) - count_rx(rx, tv)
        if n > 0:
            injected += [name] * n
    if len(injected) >= 2:
        out.append(("FAIL", f"casual filler added: {', '.join(sorted(set(injected)))}"))
    elif injected:
        out.append(("WARN", f"casual filler added: {injected[0]}"))
    la, lb = sentence_lengths(ca), sentence_lengths(cb)
    if len(lb) >= 8 and cv(lb) < 0.30 and cv(lb) < 0.7 * cv(la):
        out.append(("WARN", f"sentence lengths evened out (CV {cv(la):.2f} -> {cv(lb):.2f})"))
    pa = len(re.findall(r"[;:—(?]", ta))
    if ca.prose_words and pa * 200 / ca.prose_words >= 1 and not re.search(r"[;:—(?]", tb):
        out.append(("WARN", "punctuation collapsed: the rewrite has only commas and full stops"))
    if len(PASSIVE_RX.findall(ta)) >= 3 and not PASSIVE_RX.findall(tb):
        out.append(("WARN", "every passive was removed: passive voice is not a tell"))
    norms = HP.REGISTER_NORMS.get(ca.register, HP.REGISTER_NORMS["technical"])
    vrate = None
    if voice is not None:
        vctx, _ = make_ctx(voice, ca.register)
        vrate = _rate(len(DASH_RE.findall(prose_text(vctx))), vctx.prose_words)
    da, db = _rate(len(DASH_RE.findall(ta)), ca.prose_words), _rate(len(DASH_RE.findall(tb)), cb.prose_words)
    if vrate is not None and vrate > 1 and db == 0:
        out.append(("WARN", f"dashes wiped although the voice sample uses them ({vrate:.1f} per 1,000)"))
    base = vrate if vrate is not None else da
    if len(DASH_RE.findall(tb)) >= 2 and db > max(1.5 * base, norms["dash"]):
        out.append(("WARN", f"dash rate overshot ({db:.1f} per 1,000)"))
    for mark, key, label in ((":", "colon", "colon"), (";", "semicolon", "semicolon"), ("(", "paren", "parenthesis")):
        a, b = ta.count(mark), tb.count(mark)
        rb_ = _rate(b, cb.prose_words)
        if b >= 2 and rb_ > max(1.5 * _rate(a, ca.prose_words), norms[key]):
            out.append(("WARN", f"{label} rate overshot ({_rate(a, ca.prose_words):.1f} -> {rb_:.1f} per 1,000)"))
    na, nb = len(CONNECT_RX.findall(ta)), len(CONNECT_RX.findall(tb))
    if na >= 4 and nb < 0.5 * na:
        out.append(("WARN", f"logic flattened: causal and contrast words {na} -> {nb}"))
    res = sum(1 for h in ra.hits if h.id.startswith("RES-"))
    if ca.prose_words >= 60 and cb.prose_words < 0.6 * ca.prose_words and res <= 1:
        out.append(("WARN", f"over-compressed: {ca.prose_words} -> {cb.prose_words} prose words"))
    return out


def swap_only(ca: Ctx, cb: Ctx, ra: ScanResult, rb: ScanResult, deadline: float | None = None) -> bool:
    sa = [[w.lower() for w in WORD_RE.findall(t)] for t in _sent_texts(ca)]
    sb = [[w.lower() for w in WORD_RE.findall(t)] for t in _sent_texts(cb)]
    if not sa or not sb:
        return False
    aligned, changed = 0, 0
    for i, a in enumerate(sa):
        _on_time(deadline)
        best, bj = 0.0, None
        for j in range(max(0, i - 2), min(len(sb), i + 3)):
            r = _sim(a, sb[j], 0.55)
            if r > best:
                best, bj = r, j
        if bj is not None and best >= 0.55 and abs(len(a) - len(sb[bj])) <= 3:
            aligned += 1
            if best < 1.0:
                changed += 1
    if aligned < 0.8 * len(sa) or not changed:
        return False
    before = [h for h in ra.hits if h.strength in ("strong", "medium")]
    if not before:
        return False
    after = [h for h in rb.hits if h.strength in ("strong", "medium")]
    return len(after) >= 0.7 * len(before)


def render_check(c: CheckResult, diff_text: str = "") -> str:
    ra, rb = c.ra, c.rb
    fd = c.facts
    total = sum(v[0] for v in fd.by_class.values())
    red = "; ".join(f"{r['class']} \"{r['norm']}\": {r['from']} -> {r['to']}" for r in fd.reduced[:3])
    pc = protected_counts(ra.seg)
    prot_bad = [t for l, t in c.findings if t.startswith("protected ")]
    anchors_bad = any(t.startswith("heading anchor") for l, t in c.findings)
    ca_, cb_ = counts_line(ra.hits), counts_line(rb.hits)
    med_left = sorted({h.id for h in rb.hits if h.strength == "medium" and not h.voice})
    lines = [f"humanize check · {ra.words_prose} -> {rb.words_prose} prose words · register {ra.register['name']}",
             f"facts  kept {fd.kept}/{total} · lost {len(fd.lost)} · added {len(fd.added)} · reduced {len(fd.reduced)}"
             + (f" ({red})" if red else ""),
             "safety protected spans " + ("same" if not prot_bad else "CHANGED")
             + (f" ({protected_summary(pc).replace(' · ', ', ')})" if protected_summary(pc) else "")
             + " · heading anchors " + ("changed" if anchors_bad else "same"),
             f"tells  strong {ca_['strong']} -> {cb_['strong']} · medium {ca_['medium']} -> {cb_['medium']}"
             + (f" ({', '.join(med_left[:3])})" if med_left else "")
             + f" · weak/1k {ra.weak_per_1k} -> {rb.weak_per_1k} · introduced {len([i for i in c.introduced])}",
             f"style  sentence CV {c.style['cv'][0]} -> {c.style['cv'][1]} · dashes/1k {c.style['dash_per_1k'][0]} -> "
             f"{c.style['dash_per_1k'][1]} · casual filler {c.style['filler']:+d} · passive {c.style['passive'][0]} -> "
             f"{c.style['passive'][1]} · swap {'yes' if c.swap else 'no'}"]
    if c.voice:
        lines.append("voice  " + " · ".join(f"{b['feature']} {b['value']} ({b['lo']}-{b['hi']})" for b in c.voice))
    if ra.readability and rb.readability:
        a, b = ra.readability, rb.readability
        lines.append(f"read FRE {a['fre']:.0f} -> {b['fre']:.0f} · FK grade {a['fk_grade']} -> {b['fk_grade']} · "
                     f"words/sentence {a['words_per_sentence']:.0f} -> {b['words_per_sentence']:.0f}")
    warns = sum(1 for l, _ in c.findings if l == "WARN")
    fails = sum(1 for l, _ in c.findings if l == "FAIL")
    tail = f" ({fails} fail{'s' if fails != 1 else ''})" if fails else (f" ({warns} warning{'s' if warns != 1 else ''})" if warns else "")
    lines.append(f"RESULT {c.result}{tail}")
    shown = [f for f in c.findings if f[0] == "FAIL"] + [f for f in c.findings if f[0] != "FAIL"]
    for lvl, text in shown[:25]:
        lines.append(f"{lvl} {text}")
    if len(shown) > 25:
        lines.append(f"... {len(shown) - 25} more (use --json)")
    out = "\n".join(lines) + "\n"
    if diff_text:
        out += diff_text
    return out


def unified(orig: Doc, new: Doc, path_hint: str) -> str:
    d = list(difflib.unified_diff(orig.text.splitlines(), new.text.splitlines(), f"a/{orig.name}", f"b/{new.name}",
                                  n=1, lineterm=""))
    if len(d) > 400:
        more = len(d) - 400
        d = d[:400] + [f"diff truncated: {more} more lines; full rewrite at {path_hint}"]
    return ("\n".join(d) + "\n") if d else "no differences\n"


def check_json(c: CheckResult) -> dict:
    fd = c.facts
    ca_, cb_ = counts_line(c.ra.hits), counts_line(c.rb.hits)
    prot_bad = [t for l, t in c.findings if t.startswith("protected ")]
    return {"tool": "humanize_scan", "version": VERSION, "catalog": HP.CATALOG_DATE, "mode": "check",
            "register": c.ra.register, "words": {"total": c.ra.words_total, "prose": c.ra.words_prose,
                                                 "new_total": c.rb.words_total, "new_prose": c.rb.words_prose},
            "protected": {"same": not prot_bad, "counts": protected_counts(c.ra.seg), "changed": prot_bad},
            "facts": {"kept": fd.kept,
                      "lost": [{"class": f.cls, "norm": f.norm, "text": f.shown, "line": f.line} for f in fd.lost],
                      "added": [{"class": f.cls, "norm": f.norm, "text": f.shown, "line": f.line} for f in fd.added],
                      "reduced": fd.reduced, "soft": [t for l, t in c.findings if l == "WARN"],
                      "strength": fd.strength,
                      "by_class": fd.by_class},
            "hits": {"orig": hits_json(c.ra.seg, c.ra.hits), "new": hits_json(c.rb.seg, c.rb.hits)},
            "density": {"orig": {"strong": ca_["strong"], "medium": ca_["medium"], "weak_per_1k": c.ra.weak_per_1k},
                        "new": {"strong": cb_["strong"], "medium": cb_["medium"], "weak_per_1k": c.rb.weak_per_1k}},
            "clusters": c.ra.clusters, "monotone": [{"level": l, "text": t} for l, t in c.monotone],
            "swap_only": c.swap, "introduced": c.introduced, "keep": c.kept_ids,
            "voice": c.ra.voice, "readability": ({"orig": c.ra.readability, "new": c.rb.readability} if c.ra.readability else None),
            "result": c.result, "findings": [{"level": l, "text": t} for l, t in c.findings]}


# --------------------------------------------------------------------------------- where, clean, verify
def scratch_dir() -> Path:
    return doctor().genprompt_home() / "tmp" / "humanize"


def where() -> list:
    sd = scratch_dir()
    try:
        sd.mkdir(parents=True, exist_ok=True)
        if os.name != "nt":
            os.chmod(sd, 0o700)
    except OSError as exc:
        return [f"scratch (unavailable: cannot create {sd.as_posix()}: {exc.strerror or exc})",
                f"python {'.'.join(map(str, sys.version_info[:3]))}"]
    now = time.time()
    try:
        with os.scandir(sd) as it:
            for e in it:
                if RUN_FILE_RE.match(e.name) and e.is_file(follow_symlinks=False) and \
                        now - e.stat(follow_symlinks=False).st_mtime > PRUNE_AGE_S:
                    try:
                        os.unlink(e.path)
                    except OSError:
                        pass
    except OSError:
        pass
    run = time.strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(2)
    return [f"scratch {sd.as_posix()}", f"run {run}", f"python {'.'.join(map(str, sys.version_info[:3]))}"]


def clean(run: str) -> int:
    if not RUN_RE.match(run):
        raise ValueError(f"bad run id {run!r}: expected YYYYMMDD-HHMMSS-xxxx")
    sd = scratch_dir()
    n = 0
    if sd.is_dir():
        with os.scandir(sd) as it:
            for e in it:
                m = RUN_FILE_RE.match(e.name)
                if m and m.group(1) == run and e.is_file(follow_symlinks=False):
                    os.unlink(e.path)
                    n += 1
    return n


def verify(target: Doc, expected: Doc) -> tuple:
    a = target.text.rstrip("\n")
    b = expected.text.rstrip("\n")
    notes = []
    if target.bom != expected.bom:
        notes.append(f"WARN BOM differs (target {'has' if target.bom else 'has none'}, expected {'has' if expected.bom else 'has none'})")
    if a == b:
        return True, ["verify same"] + notes
    la, lb = a.split("\n"), b.split("\n")
    n = next((i for i, (x, y) in enumerate(zip(la, lb)) if x != y), min(len(la), len(lb)))
    return False, [f"verify differs: first difference at line {n + 1}"] + notes


def explain(ids: list) -> tuple:
    out, bad = [], []
    for i in ids:
        p = HP.BY_ID.get(i.upper())
        if p is None:
            bad.append(i)
            out.append(f"unknown id {i}")
        else:
            out += HP.entry_lines(p) + [""]
    return out, bad


# ------------------------------------------------------------------------------------------- main
class _Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        sys.stderr.write(f"humanize_scan: usage: {message}\n")
        sys.exit(EXIT_USAGE)


def _parser() -> argparse.ArgumentParser:
    ap = _Parser(prog="humanize_scan.py", description="The scanner behind /genprompt:humanize.")
    sub = ap.add_subparsers(dest="cmd")
    for name in ("scan", "check"):
        s = sub.add_parser(name)
        s.add_argument("files", nargs=1 if name == "scan" else 2)
        s.add_argument("--register", choices=HP.REGISTERS)
        s.add_argument("--voice")
        s.add_argument("--format", choices=("md", "plain"))
        s.add_argument("--json", action="store_true")
        s.add_argument("--readability", action="store_true")
        if name == "check":
            s.add_argument("--keep", action="append", default=[], metavar="ID")
            s.add_argument("--diff", action="store_true")
    v = sub.add_parser("verify")
    v.add_argument("files", nargs=2)
    e = sub.add_parser("explain")
    e.add_argument("ids", nargs="+")
    c = sub.add_parser("clean")
    c.add_argument("run")
    for p in sub.choices.values():
        p.error = ap.error
    return ap


def _out(s: str) -> None:
    sys.stdout.write(s if s.endswith("\n") else s + "\n")


def main(argv: list | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        rc = getattr(stream, "reconfigure", None)
        if callable(rc):
            try:
                rc(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        if argv == ["--where"]:
            _out("\n".join(where()))
            return EXIT_OK
        a = _parser().parse_args(argv)
        if a.cmd is None:
            _parser().print_usage(sys.stderr)
            return EXIT_USAGE
        if a.cmd == "explain":
            lines, bad = explain(a.ids)
            _out("\n".join(lines).rstrip("\n"))
            return EXIT_USAGE if bad else EXIT_OK
        if a.cmd == "clean":
            try:
                n = clean(a.run)
            except ValueError as exc:
                sys.stderr.write(f"humanize_scan: usage: {exc}\n")
                return EXIT_USAGE
            _out(f"cleaned {n}")
            return EXIT_OK
        if a.cmd == "verify":
            ok, lines = verify(load_text(a.files[0]), load_text(a.files[1]))
            _out("\n".join(lines))
            return EXIT_OK if ok else EXIT_FAIL
        unknown = [k for k in getattr(a, "keep", []) if k.upper() not in HP.BY_ID]
        if unknown:
            sys.stderr.write(f"humanize_scan: usage: unknown id {unknown[0]} for --keep\n")
            return EXIT_USAGE
        voice = None
        notes = []
        if a.voice:
            try:
                voice = load_text(a.voice)
            except InputError as exc:
                notes.append(f"voice sample not used: {exc}")
        if a.cmd == "scan":
            r = scan(load_text(a.files[0], a.format), a.register, voice, a.readability, limit=True)
            r.notes = notes + r.notes
            _out(json.dumps(scan_json(r), ensure_ascii=False) if a.json else render_scan(r))
            return EXIT_OK
        orig, new = load_text(a.files[0], a.format), load_text(a.files[1], a.format)
        c = check(orig, new, a.register, voice, tuple(a.keep), a.readability)
        c.ra.notes = notes + c.ra.notes
        if a.json:
            _out(json.dumps(check_json(c), ensure_ascii=False))
        else:
            _out(render_check(c, unified(orig, new, a.files[1]) if a.diff else ""))
        return EXIT_FAIL if c.result == "FAIL" else EXIT_OK
    except InputError as exc:
        sys.stderr.write(f"humanize_scan: input error: {exc}\n")
        return EXIT_INPUT
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001 - one line, then the manual path
        if os.environ.get("GENPROMPT_DEBUG") == "1":
            import traceback
            traceback.print_exc()
        sys.stderr.write(f"humanize_scan: internal error: {type(exc).__name__}: {exc}\n")
        return EXIT_INTERNAL


if __name__ == "__main__":
    sys.exit(main())
