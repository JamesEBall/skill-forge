#!/usr/bin/env python3
"""Read a draft as a list of text lines for the ADB style scripts.

Plain text and Markdown are returned line by line. A .docx file is flattened
with the standard library only:

- one line per paragraph, in document order ("line" numbers are therefore
  block numbers, not page lines);
- heading styles become Markdown headings ("## Economic Benefits");
- italic runs are wrapped in asterisks, so publication titles can be masked;
- each table row becomes a pipe row ("| Item | Amount |");
- footnotes are appended at the end as "[^3]: text";
- tracked changes are read as if accepted: insertions kept, deletions dropped;
- tables of contents, field codes, text boxes, headers, footers, endnotes, and
  comments are skipped.

This is for checking only. Never rebuild a .docx from this text.
"""

import re
import sys
import zipfile
import xml.etree.ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
SKIP = {W + "del", W + "moveFrom", MC + "Fallback", W + "pPr"}


def _on(el):
    return el is not None and el.get(W + "val", "true") not in {"0", "false", "off", "none"}


def _runs(el):
    """Yield runs in order, skipping deleted text and nested drawing content."""
    for child in el:
        if child.tag == W + "r":
            yield child
        elif child.tag not in SKIP:
            yield from _runs(child)


def _para(p):
    """Return (text, style id) for a paragraph."""
    style = ""
    ppr = p.find(W + "pPr")
    if ppr is not None and ppr.find(W + "pStyle") is not None:
        style = ppr.find(W + "pStyle").get(W + "val", "")
    pieces = []  # [text, italic]
    for r in _runs(p):
        rpr = r.find(W + "rPr")
        italic = rpr is not None and _on(rpr.find(W + "i"))
        text = ""
        for node in r:
            if node.tag == W + "t":
                text += node.text or ""
            elif node.tag in {W + "tab", W + "br", W + "cr"}:
                text += " "
            elif node.tag == W + "noBreakHyphen":
                text += "-"
            elif node.tag == W + "footnoteReference":
                text += "[^%s]" % node.get(W + "id", "")
        if not text:
            continue
        if pieces and pieces[-1][1] == italic:
            pieces[-1][0] += text
        else:
            pieces.append([text, italic])
    out = ""
    for text, italic in pieces:
        core = text.strip()
        if italic and core:
            lead = text[: len(text) - len(text.lstrip())]
            tail = text[len(text.rstrip()):]
            out += f"{lead}*{core}*{tail}"
        else:
            out += text
    return out.strip(), style


def _blocks(el, lines):
    for child in el:
        if child.tag == W + "p":
            text, style = _para(child)
            if style.upper().startswith("TOC"):
                continue
            m = re.match(r"heading\s*(\d)", style, re.I)
            if m and text:
                text = "#" * int(m.group(1)) + " " + text.replace("*", "")
            lines.append(text)
        elif child.tag == W + "tbl":
            for row in child.iter(W + "tr"):
                cells = []
                for cell in row.findall(W + "tc"):
                    paras = [_para(p)[0] for p in cell.iter(W + "p")]
                    cells.append(" ".join(t for t in paras if t))
                lines.append("| " + " | ".join(cells) + " |")
            lines.append("")
        elif child.tag in {W + "sdt", W + "sdtContent", W + "ins", W + "moveTo"}:
            _blocks(child, lines)


def read_docx(path):
    lines = []
    with zipfile.ZipFile(path) as z:
        body = ET.fromstring(z.read("word/document.xml")).find(W + "body")
        _blocks(body, lines)
        if "word/footnotes.xml" in z.namelist():
            notes = ET.fromstring(z.read("word/footnotes.xml"))
            lines.append("")
            for note in notes.findall(W + "footnote"):
                if note.get(W + "type") in {"separator", "continuationSeparator", "continuationNotice"}:
                    continue
                text = " ".join(t for t in (_para(p)[0] for p in note.iter(W + "p")) if t)
                if text:
                    lines.append("[^%s]: %s" % (note.get(W + "id", ""), text))
    return lines


def read_lines(path):
    """Return (display name, lines, unit) where unit is "line" or "block"."""
    if path == "-":
        return "<stdin>", sys.stdin.read().splitlines(), "line"
    if path.lower().endswith((".docx", ".docm", ".dotx")):
        return path, read_docx(path), "block"
    with open(path, encoding="utf-8") as f:
        return path, f.read().splitlines(), "line"


if __name__ == "__main__":
    # Dump the flattened text, numbered, to see what the checkers see.
    for arg in sys.argv[1:]:
        _, text_lines, _ = read_lines(arg)
        for n, line in enumerate(text_lines, 1):
            print(f"{n}\t{line}")
