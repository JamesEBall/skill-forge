#!/usr/bin/env python3
"""Count abbreviations in each part of a draft and flag likely rule breaks.

Usage:
    python3 adb_abbr.py FILE [FILE ...]      # .md, .txt, or .docx
    cat draft.md | python3 adb_abbr.py -

The ADB Handbook of Style and Usage (2024) treats the main text, each appendix
or annex, and each table as separate parts: an abbreviation is spelled out
afresh in each one, and in running text it is introduced only if the term has
at least three words and appears at least three times in that part.

For every part this prints each abbreviation with its number of uses, where it
is defined, and the expansion found, then a list of flags:

    abbr-undefined   used in the part but never spelled out there
    abbr-late        used before the place where it is defined
    abbr-first       the term appears spelled out before the definition
    abbr-redefined   defined more than once in the same part
    abbr-few         the term appears fewer than three times in the part
    abbr-two-letter  two-letter abbreviation outside the allowed set
    abbr-short       the spelled-out term has fewer than three words
    abbr-wording     expansion differs from references/abbreviations.md
    abbr-case        expansion is capitalized differently from the handbook
    abbr-respelled   the term is spelled out again after it was defined
    abbr-heading     abbreviation in a heading or a table, figure, or box title
    abbr-list        mismatch between the abbreviations list and the text

Parts are found from the text alone: a heading that starts with "Appendix" or
"Annex" opens a new part; pipe-table rows (and every table in a .docx) form a
table part together with the notes directly below; footnotes are pooled and
counted toward the main text. Front matter, figures, and boxes cannot be told
apart from the text around them, so check those by eye. Page distance (the
"five pages without use" advice) is not checked.

Every flag is a candidate. Standard library only. Exit status is always 0.
"""

import difflib
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from adb_text import read_lines  # noqa: E402

ALLOWED_TWO = {"AI", "AO", "EU", "FY", "OP", "TA", "UK", "UN", "US"}
# Better known than the words they stand for, or treated as names.
NEVER_DEFINE = {
    "AIDS", "ATM", "CCTV", "COVID", "FAQ", "HIV", "HTML", "ISBN", "IT", "LED",
    "PDF", "PIN", "SMS", "URL", "USB", "HSBC", "WWF", "DC", "OK",
}
UNITS = {"MW", "MVA", "GB", "MB", "KB", "VA", "TEU"}
# ISO currency codes are not abbreviations to define; adb_lint.py flags them.
ISO_CODES = {
    "USD", "EUR", "GBP", "JPY", "AUD", "NZD", "CAD", "CHF", "CNY", "INR", "PHP",
    "IDR", "VND", "PKR", "BDT", "NPR", "LKR", "THB", "MYR", "SGD", "KRW", "HKD",
}
BETTER_KNOWN = {"ASEAN", "OPEC", "UNAIDS", "UNESCO", "UNICEF"}
HEADING_OK = {"ADB", "ADF"}
PLURAL_ONLY = {"SME", "MSME", "IRR"}

MIXED = "AfDB|IsDB|VaR|DEfR|MfDR"
TOKEN = rf"(?:[A-Z]{{2,}}|[A-Z]+&[A-Z]+|{MIXED})"
CAND = re.compile(
    rf"(?<![A-Za-z0-9&])(?:(FY)(?=\d{{4}}(?!\d))|({TOKEN})s?(?![A-Za-z0-9&]))"
)
DEF = re.compile(rf"\(\s*(?:the |or )?(?:[A-Z][a-z]+ )?({TOKEN})s?\s*\)")
EQDEF = re.compile(rf"(?<![A-Za-z0-9&])({TOKEN})s? = (?=\S)")
LIST_PLAIN = re.compile(rf"^\s*({TOKEN})(s?)\s+[–—-]\s+(?P<exp>[A-Za-z].*?)\s*$")
LIST_ROW = re.compile(
    rf"^\s*\|\s*({TOKEN})(s?)\s*\|\s*(?:[–—-]\s*\|)?\s*(?P<exp>[A-Za-z][^|]*?)\s*\|\s*$"
)
URL = re.compile(r"https?://\S+|www\.\S+|\S+@\S+\.\S+")
MD_HEAD = re.compile(r"^\s{0,3}#{1,6}\s")
TITLE = re.compile(r"^\W*(?:Table|Figure|Box|Map)(?:\s+[A-Z]?\d[\d.]*)?\s*:\s*\S")
APPENDIX = re.compile(
    r"^\s{0,3}(?P<md>#{1,6}\s*)?\**\s*(?P<kind>APPENDIX|Appendix|ANNEX|Annex)\b\s*(?P<num>\d+|[A-Z]\b)?(?P<rest>.*)$"
)
FOOTNOTE = re.compile(r"^\s*\[\^[^\]]+\]:")
TABLE_NOTE = re.compile(
    rf"^\s*(?:{TOKEN}s? = |\( \) = |\.\.\. = |Notes?:|Sources?:|\^?[a-z]\^?\s+[A-Z])"
)
ROMAN = re.compile(r"^[IVX]+$")
WORD = re.compile(r"[A-Za-z][A-Za-z'’]*")


def letters(key):
    return [c.lower() for c in key if c.isupper()]


def load_handbook():
    """Parse references/abbreviations.md into {KEY: [expansion, ...]}."""
    path = Path(__file__).resolve().parent.parent / "references" / "abbreviations.md"
    known = defaultdict(list)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return known
    section = text.split("## Common abbreviations", 1)[-1].split("\n## ", 1)[0]
    for line in section.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 2 or set(cells[0]) <= {"-", " "} or cells[0] == "Abbreviation":
            continue
        for name in re.findall(rf"{TOKEN}s?(?![A-Za-z0-9+])", cells[0]):
            key = name[:-1] if name.endswith("s") else name
            for exp in re.split(r"\s*\*or\*\s*", cells[1]):
                if exp and exp not in known[key]:
                    known[key].append(exp)
            break  # first name only: "IDB (or IADB)" is listed under IDB
    return known


def norm(text):
    """Lowercase, straighten quotes, and drop a plural ending for comparison."""
    t = re.sub(r"\s+", " ", text.replace("’", "'").strip().lower())
    if t.endswith("ies"):
        return t[:-3] + "y"
    return t[:-1] if t.endswith("s") and not t.endswith("ss") else t


def expansion_before(before, key, known):
    """Find the spelled-out form that ends just before a "(ABC)" definition."""
    before = before.rstrip()
    low = before.replace("’", "'").lower()
    for exp in known.get(key, []):
        e = exp.replace("’", "'").lower()
        for variant in (e, e + "s", e[:-1] + "ies" if e.endswith("y") else e + "es"):
            if low.endswith(variant) and (len(low) == len(variant) or not low[-len(variant) - 1].isalnum()):
                return before[len(before) - len(variant):]
    want = letters(key)
    words = list(WORD.finditer(before))[-(2 * len(want) + 4):]
    # Do not reach back across a sentence break or an earlier parenthesis.
    for k in range(1, len(words) + 1):
        chunk = before[words[-k].start():]
        if re.search(r"[.;:!?()]\s", chunk):
            break
        # WORD stops at a hyphen, so "state-owned" gives the initials s, o.
        initials = [w.group()[0].lower() for w in words[-k:]]
        if initials[0] == want[0]:
            it = iter(initials)
            if all(ch in it for ch in want):
                return chunk
    return ""


def case_differs(found, handbook):
    """True if the two differ in capitalization after the first character."""
    for x, y in list(zip(found, handbook))[1:]:
        if x.lower() != y.lower():
            return False
        if x != y:
            return True
    return False


def is_allcaps(line):
    alpha = [c for c in line if c.isalpha()]
    if not alpha or not all(c.isupper() for c in alpha):
        return False
    return len(alpha) >= 6 and (" " in line.strip() or len(alpha) >= 9) or line.strip().upper() in {"ANNEX", "SUMMARY", "CONTENTS"}


def appendix_heading(line):
    m = APPENDIX.match(line)
    if not m:
        return None
    rest = m.group("rest").strip(" *")
    if m.group("md") or not rest or rest[0] in ":.–—-" or is_allcaps(line):
        return (m.group("kind").capitalize() + " " + (m.group("num") or "")).strip()
    return None


class Part:
    def __init__(self, name, kind):
        self.name, self.kind = name, kind
        self.lines = []      # indices of lines counted in this part
        self.entries = {}    # abbreviations list: key -> (line index, plural?, expansion)


def split_parts(lines):
    """Return (parts, heading line indices)."""
    main = Part("Main text", "text")
    notes = Part("Footnotes", "footnotes")
    parts, headings, current = [main], [], main
    n, i, last_title = len(lines), 0, None

    def entry(idx):
        if idx >= n:
            return None
        return LIST_PLAIN.match(lines[idx]) or LIST_ROW.match(lines[idx])

    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        is_row = line.lstrip().startswith("|")
        if is_row or entry(i):
            j = i
            while j < n:
                if not lines[j].strip():
                    if not is_row and entry(j + 1):
                        j += 1
                        continue
                    break
                if lines[j].lstrip().startswith("|") != is_row or (not is_row and not entry(j)):
                    break
                j += 1
            block = [k for k in range(i, j) if lines[k].strip()]
            hits = [k for k in block if entry(k)]
            if len(hits) >= 2 and len(hits) >= 0.6 * len(block):
                part = Part("Abbreviations list", "list")
                for k in hits:
                    m = entry(k)
                    part.entries[m.group(1)] = (k, bool(m.group(2)), m.group("exp"))
                parts.append(part)
                i = j
                continue
            if is_row:
                name = lines[last_title].strip(" *#") if last_title is not None and i - last_title <= 3 else f"Table at line {i + 1}"
                part = Part(name[:60], "table")
                part.lines = block
                k, blanks = j, 0
                while k < n:
                    if not lines[k].strip():
                        blanks += 1
                        if blanks > 1:
                            break
                    elif TABLE_NOTE.match(lines[k]):
                        part.lines.append(k)
                        blanks, j = 0, k + 1
                    else:
                        break
                    k += 1
                parts.append(part)
                i = j
                continue
        if FOOTNOTE.match(line):
            notes.lines.append(i)
        elif appendix_heading(line):
            current = Part(appendix_heading(line), "text")
            parts.append(current)
            headings.append(i)
        elif MD_HEAD.match(line) or TITLE.match(line):
            headings.append(i)
            if TITLE.match(line):
                last_title = i
        elif not is_allcaps(line):
            current.lines.append(i)
        i += 1
    if notes.lines:
        parts.append(notes)
    return parts, headings


def occurrences(lines, indices):
    """Return [(line index, col, key, kind, before)], kind in use/def/eqdef."""
    out = []
    for idx in indices:
        line = URL.sub(lambda m: " " * len(m.group()), lines[idx])
        defs = {m.start(1): m.start() for m in DEF.finditer(line)}
        eqs = {m.start(1) for m in EQDEF.finditer(line)}
        for m in CAND.finditer(line):
            key = m.group(1) or m.group(2)
            start = m.start(1) if m.group(1) else m.start(2)
            if ROMAN.match(key) or key in UNITS or key in ISO_CODES or re.search(r"\d[-–]$", line[:start]):
                continue
            if start in defs:
                out.append((idx, start, key, "def", line[:defs[start]]))
            elif start in eqs:
                out.append((idx, start, key, "eqdef", ""))
            else:
                out.append((idx, start, key, "use", ""))
    return out


def term_hits(lines, indices, expansion):
    """Positions where the spelled-out term appears, plural-tolerant."""
    core = re.escape(norm(expansion)).replace(r"\ ", r"\s+").replace("'", "['’]")
    pat = re.compile(rf"(?<![A-Za-z]){core}(?:s|es|ies)?(?![A-Za-z])", re.I)
    if norm(expansion).endswith("y"):
        pat = re.compile(rf"(?<![A-Za-z]){core[:-1]}(?:y|ies)(?![A-Za-z])", re.I)
    return [(idx, m.start(), m.end()) for idx in indices for m in pat.finditer(lines[idx])]


def analyze(lines):
    known = load_handbook()
    parts, headings = split_parts(lines)
    flags, tables = [], []

    def flag(idx, col, rule, key, msg):
        flags.append((idx, col, rule, key, msg))

    main = parts[0]
    notes = next((p for p in parts if p.kind == "footnotes"), None)
    note_occ = occurrences(lines, notes.lines) if notes else []
    main_defined = set()
    used_anywhere = defaultdict(int)

    for part in parts:
        if part.kind in {"list", "footnotes"}:
            continue
        occ = occurrences(lines, part.lines)
        by_key = defaultdict(list)
        for o in occ:
            by_key[o[2]].append(o)
        rows = []
        for key in sorted(by_key):
            items = sorted(by_key[key])
            defs = [o for o in items if o[3] != "use"]
            first = items[0]
            expansion, term_count, extra = "", len(items), 0
            if part is main:
                extra = sum(1 for o in note_occ if o[2] == key)
            if defs and defs[0][3] == "def":
                expansion = expansion_before(defs[0][4], key, known).strip()
            if part.kind == "table":
                if not defs and key not in NEVER_DEFINE:
                    flag(first[0], first[1], "abbr-undefined", key,
                         f'not defined in "{part.name}"; add "{key} = ..." below the table or spell it out at first use inside it')
                elif defs and len(items) == len(defs):
                    flag(first[0], first[1], "abbr-list", key,
                         f'defined below "{part.name}" but not used in it')
                rows.append((key, len(items), "", defs[0][0] if defs else None, expansion))
                continue
            used_anywhere[key] += len(items)
            if defs:
                if part is main:
                    main_defined.add(key)
                d = defs[0]
                if (first[0], first[1]) < (d[0], d[1]):
                    flag(first[0], first[1], "abbr-late", key,
                         f"used before it is defined (line {d[0] + 1}); move the spelled-out form to the first appearance")
                for extra_def in defs[1:]:
                    flag(extra_def[0], extra_def[1], "abbr-redefined", key,
                         f"defined again in {part.name}; define once per part")
                if expansion:
                    hits = term_hits(lines, part.lines, expansion)
                    paren = len(d[4])
                    own = [h for h in hits if h[0] == d[0] and 0 <= paren - h[2] <= 3]
                    earlier = [h for h in hits if (h[0], h[1]) < (d[0], d[1]) and h not in own]
                    later = [h for h in hits if (h[0], h[1]) > (d[0], d[1])]
                    term_count = len(items) - len(defs) + len(hits)
                    if earlier:
                        flag(earlier[0][0], earlier[0][1], "abbr-first", key,
                             f'"{expansion}" appears here before the abbreviation is introduced (line {d[0] + 1}); introduce it at the first appearance')
                    if later:
                        flag(later[0][0], later[0][1], "abbr-respelled", key,
                             f'"{expansion}" spelled out {len(later)} more time(s) after the definition; use the abbreviation')
                    words = len(re.findall(r"[A-Za-z0-9&'’]+", expansion))
                    if words < 3 and key not in known and key not in ALLOWED_TWO:
                        flag(d[0], d[1], "abbr-short", key,
                             f'"{expansion}" has fewer than three words; spell it out each time')
                    exps = known.get(key, [])
                    if exps and norm(expansion) not in [norm(e) for e in exps]:
                        best = max(exps, key=lambda e: difflib.SequenceMatcher(None, norm(e), norm(expansion)).ratio())
                        if difflib.SequenceMatcher(None, norm(best), norm(expansion)).ratio() >= 0.6:
                            flag(d[0], d[1], "abbr-wording", key,
                                 f'handbook expansion is "{best}"; the draft has "{expansion}"')
                    elif exps:
                        best = next(e for e in exps if norm(e) == norm(expansion))
                        if case_differs(expansion, best) and not expansion.isupper():
                            flag(d[0], d[1], "abbr-case", key,
                                 f'handbook form is "{best}"; the draft has "{expansion}"')
                if term_count + extra < 3 and key not in BETTER_KNOWN:
                    flag(d[0], d[1], "abbr-few", key,
                         f"the term appears {term_count + extra} time(s) in {part.name}; spell it out instead unless the abbreviation is better known than the full form")
            elif key not in NEVER_DEFINE:
                flag(first[0], first[1], "abbr-undefined", key,
                     f"used {len(items)} time(s) in {part.name} but never spelled out there")
            if len(letters(key)) == 2 and key not in ALLOWED_TWO and key not in NEVER_DEFINE:
                flag(first[0], first[1], "abbr-two-letter", key,
                     'avoid two-letter abbreviations; spell out or use a short form ("the plan")')
            rows.append((key, len(items), term_count + extra, defs[0][0] if defs else None, expansion))
        tables.append((part, rows))

    # Footnotes: fine if defined in the main text or in a footnote.
    if notes:
        note_defs = {o[2] for o in note_occ if o[3] != "use"}
        seen = set()
        for o in sorted(note_occ):
            key = o[2]
            if key in seen or key in NEVER_DEFINE or key in main_defined or key in note_defs:
                continue
            seen.add(key)
            flag(o[0], o[1], "abbr-undefined", key, "used in a footnote but not defined in the text or an earlier footnote")

    # Headings and titles.
    for idx in headings:
        line = URL.sub(lambda m: " " * len(m.group()), lines[idx])
        if is_allcaps(line):
            continue
        for m in CAND.finditer(line):
            key = m.group(1) or m.group(2)
            start = m.start(1) if m.group(1) else m.start(2)
            if key in HEADING_OK or key in NEVER_DEFINE or ROMAN.match(key) or re.search(r"\d[-–]$", line[:start]):
                continue
            flag(idx, start, "abbr-heading", key, "spell out abbreviations in headings and titles (except ADB and ADF), and do not add them in parentheses")

    # Abbreviations list against the main text.
    for part in parts:
        if part.kind != "list":
            continue
        for key, (idx, plural, _) in sorted(part.entries.items()):
            if not used_anywhere.get(key):
                flag(idx, 0, "abbr-list", key, "in the abbreviations list but not used in the text")
            if plural and key not in PLURAL_ONLY:
                flag(idx, 0, "abbr-list", key, "list the singular form")
        if part.entries:
            first_idx = min(v[0] for v in part.entries.values())
            for key in sorted(main_defined - set(part.entries) - NEVER_DEFINE):
                flag(first_idx, 0, "abbr-list", key, "defined in the main text but missing from the abbreviations list")

    return tables, sorted(flags)


def report(name, lines, unit="line"):
    tables, flags = analyze(lines)
    out = [f"== Abbreviations: {name} =="]
    if not any(rows for _, rows in tables):
        out.append("No abbreviations found.")
    for part, rows in tables:
        if not rows:
            continue
        out.append(f"[{part.name}]")
        width = max(len(r[0]) for r in rows)
        for key, uses, term, def_idx, expansion in rows:
            where = f"defined {unit} {def_idx + 1}" if def_idx is not None else "not defined"
            count = f"uses {uses:<3}" + (f" term {term:<3}" if term != "" else "")
            out.append(f"  {key:<{width}}  {count}  {where}" + (f"  {expansion}" if expansion else ""))
    if flags:
        out.append(f"Flags ({len(flags)}):")
        for idx, col, rule, key, msg in flags:
            out.append(f"  {unit} {idx + 1}:{col + 1}  [{rule}]  {key}  ->  {msg}")
    return "\n".join(out), len(flags)


def main(argv):
    args = argv[1:]
    if not args or args[0] in {"-h", "--help"}:
        print(__doc__)
        return 0
    for path in args:
        name, lines, unit = read_lines(path)
        text, _ = report(name, lines, unit)
        print(text)
        print('"uses" counts the abbreviation; "term" adds spelled-out mentions and footnote uses. '
              "Every flag is a candidate.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
