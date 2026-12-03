#!/usr/bin/env python3
"""Flag candidate AI-writing tells from the unslop Naughty List.

Usage:
    python3 unslop_lint.py FILE [FILE ...]     # .md, .txt, or .tex
    cat draft.md | python3 unslop_lint.py -
    python3 unslop_lint.py --only L10,L3 FILE
    python3 unslop_lint.py --skip L1 FILE
    python3 unslop_lint.py --no-stats FILE

Prints one line per hit, in document order:

    file:line  [rule]  "matched text"  ->  advice

then sentence statistics for the prose: count, median length, the share of
sentences of 10 words or fewer, the share between 8 and 20 words, and the
longest run of short sentences.

Every hit is a candidate, not a verdict. The checks are regular expressions
and a sentence splitter. Quotations of four words or more are skipped, because
quoted material keeps its wording. LaTeX commands, comments, figures, and
citation commands are removed before checking. A clean run does not mean the
text is good: emptiness, invented facts, and anything that needs judgment are
not checked here.

Standard library only. Exit status is 0 whether or not there are hits.
Run test_unslop_lint.py after changing any rule.
"""

import re
import statistics
import sys

SHORT = 10  # a sentence of this many words or fewer is a signpost candidate

L1_OLD = [
    "additionally", r"align(?:s|ed|ing)?\s+with", "boasts?", "bolstered", "crucial", r"deep\s+dive",
    "delv(?:e|es|ing)", "emphasi[sz]ing", "enduring", "enhanc(?:e|es|ed|ing)", "foster(?:s|ed|ing)?",
    "garner(?:s|ed)?", "interplay", "intricac(?:y|ies)", "intricate", "landscape", "meticulous(?:ly)?", "pivotal", "robust",
    "showcas(?:e|es|ing)", "tapestry", "testament", "underscor(?:e|es|ed|ing)", "vibrant",
]
L1_NEW = ["leverag(?:e|es|ed|ing)", "multifaceted", "prioriti[sz](?:e|es|ed|ing)", "quietly"]

# (rule, pattern, advice). Patterns are case-insensitive.
RULES = [
    ("C1", r"\b(?:stands? as|serves? as a reminder|a testament to|pivotal (?:role|moment)|"
           r"crucial (?:role|moment)|key (?:role|moment)|setting the stage for|marks? a shift|"
           r"(?:vital|significant) (?:role|moment)|key turning point|focal point|forms? part of the wider|"
           r"evolving landscape|indelible mark|deeply rooted|lasting legacy|enduring legacy|"
           r"has sparked debate|raises questions about|"
           r"(?:has|have) shaped (?:the )?(?:conversations?|discussions?|debates?) (?:about|around|on))\b",
     "say what happened; drop the claim of importance"),
    ("C2", r",\s+(?:highlighting|underscoring|emphasi[sz]ing|reflecting|symboli[sz]ing|showcasing|"
           r"ensuring|fostering|cultivating|encompassing|enhancing|contributing to|demonstrating|illustrating)\b",
     "analysis tail: end the sentence at the fact"),
    ("C3", r"\b(?:(?:is|are|was|were|became|been) (?:(?:particularly|widely|closely|also) )?associated with|"
           r"in association with|in connection (?:with|to))\b",
     "vague link: say what the relationship was (ran it, funded it, taught there)"),
    ("C4", r"\b(?:experts (?:argue|say|believe)|observers (?:note|have (?:noted|cited))|"
           r"(?:some )?critics (?:say|argue)|several (?:sources|publications)|"
           r"is widely regarded|industry reports suggest|studies (?:show|suggest)|"
           r"it has been argued)\b",
     "name the source or drop the claim"),
    ("C5", r"\b(?:independent coverage|(?:local|regional|national|international) media outlets|"
           r"trade publications|(?:music|business|tech|industry) outlets|"
           r"(?:databases?|records|listings|filings|materials) (?:identify|list|describe)|"
           r"was identified by|professional profile (?:lists|identifies)|"
           r"(?:active|strong) (?:digital|online|social media) presence|social media presence)\b",
     "narrating the sources: state the fact and cite it"),
    ("C6", r"\b(?:it(?:'s| is) (?:important|worth|crucial) (?:to note|noting|remembering|to distinguish)|"
           r"while specific details are (?:limited|scarce)|based on available information|"
           r"not widely (?:available|documented|disclosed)|in the (?:provided|available) (?:sources|search results)|"
           r"maintains a low profile|keeps personal details private|I've inferred|"
           r"does not by itself establish|should be distinguished from|"
           r"should be (?:treated|presented) as\b[^.]{0,60}\brather than)\b",
     "cut the disclaimer or nudge"),
    ("C8", r"(?:^|(?<=[.!?]\s))(?:In summary|In conclusion|Overall|Ultimately|To sum up)\b,?",
     "no summary opener: end on the last piece of information"),
    ("C9", r"\b(?:nestled|in the heart of|breathtaking|renowned|groundbreaking|seamless(?:ly)?|"
           r"diverse array|rich (?:heritage|history|tapestry)|profound|exemplif(?:y|ies)|natural beauty)\b",
     "brochure prose: state the fact"),
    ("C10", r"\b(?:is the chronological list of|is a curated (?:compilation|list|collection) of)\b",
     "list or title treated as a thing: open with the content"),
    ("L1", r"\b(?:" + "|".join(L1_OLD + L1_NEW) + r")\b",
     "AI vocabulary: find the plain thing you meant (literal uses are fine)"),
    ("L2", r"\b(?:serves? as|functions? as|operates? as|holds the distinction of being)\b",
     "use 'is' or 'has'"),
    ("L3", r"\b(?:not just\b[^.]{0,80}\bbut|not only\b[^.]{0,80}\bbut(?: also)?|"
           r"(?:doesn't|does not|isn't|is not) just\b|it(?:'s| is) not\b[^.]{0,60}[,;] it(?:'s| is)\b|"
           r"rather than)\b",
     "negative parallelism: state Y; keep the contrast only if someone asserted X"),
    ("L3", r"\b(?:is|are|was|were) not what (?:is|was|makes?)\b[^.]{0,80}\.\s+What (?:is|was|makes?)\b",
     "two-sentence 'not X. What is X is Y': say Y in one sentence"),
    ("L6", r"\b(?:utili[sz](?:e|es|ed|ing)|authored|passed away)\b", "plain verb"),
    ("L7", r"\s—\s", "spaced em dash: comma, colon, parentheses, or join with a conjunction"),
    ("L7", r"(?<=\w)\s[-–]\s(?=[A-Za-z])",
     "hyphen or en dash used as a dash: join the clauses with a word that states the relation"),
    ("L9", r"\bfound no\b", "negate the verb: 'did not find'"),
    ("L10", r"(?:^|(?<=[.!?]\s))The (?:first|second|third|other|latter|former) is [^.]{1,40}\.",
     "enumeration signpost: open with what the source or evidence says about it"),
    ("L10", r"(?:^|(?<=[.!?]\s))(?:This|That|It) (?:matters|is the point|is the key|changes everything)\.",
     "punchline sentence: fold it into the sentence that carries the fact, or cut"),
    ("M1", r"(?:\bCertainly!|\bOf course!|\bGreat question|\bYou're absolutely right|\bI hope this helps|"
           r"\bLet me know if|\bWould you like me to|\b[Ii]s there anything else|\ba more detailed breakdown|"
           r"\bWikipedia-style article)", "chat residue"),
    ("M2", r"\b(?:In this (?:section|essay|article|post),? (?:we|I) will (?:discuss|explore|look at)|"
           r"This (?:paper|report) is organi[sz]ed as follows)\b",
     "announcing: say the thing (keep a roadmap only where the genre or brief requires one)"),
    ("M3", r"\b(?:I have carefully reviewed|apologi[sz]e for any inconvenience|"
           r"please point (?:them|these|it) out|unsubstantiated speculation)\b",
     "customer-service voice: say what you did or what you think"),
    ("M4", r"\b(?:streamlined|enriched|encyclopedic tone|neutral tone|ensur(?:ed|ing) (?:that )?[^.]{0,40}adheres? to|"
           r"in compliance with|added (?:sourced|verified)|improved attribution|"
           r"(?:addressed|addressing|per) reviewer feedback)\b",
     "change summary: name the change, not its virtues (M4)"),
    ("M5", r"\b(?:As an AI|as a large language model|as of my last (?:update|knowledge)|"
           r"my last training update|I cannot (?:offer|provide|give) (?:medical|legal|financial) advice)\b",
     "model self-reference"),
    # F7 and R4 run on the raw text (see RAW), so they see URLs, comments, and code.
    ("F7", r"\[(?:Your [A-Z][a-z]+(?: [A-Z][a-z]+)*|Year|link here|Describe[^\]]*|Article Title \d*)\]|"
           r"\((?i:add (?:your )?[^)]*URL[^)]*|if available)\)|<!--\s*(?i:add if available)|"
           r"\b(?:PASTE|INSERT)_[A-Z0-9_]+|SOURCE_PUBLISHER|contentReference|oaicite|turn\d+search|"
           r"\b20\d\d-[Xx]{2}-[Xx]{2}|\bexample\.com/",
     "leftover scaffolding"),
    ("R4", r"[?&](?:utm_source=[\w.]+|referrer=grok\.com)|↩",
     "chatbot or broken reference debris: strip it, then check the reference (R1 to R3)"),
]


RAW = {"F7", "R4"}  # checked on the unstripped text, case-sensitively


def compile_rules(rules=RULES, only=None, skip=None):
    out = []
    for name, pat, advice in rules:
        if only and name not in only:
            continue
        if skip and name in skip:
            continue
        out.append((name, re.compile(pat, 0 if name in RAW else re.I), advice))
    return out


_FIG = re.compile(r"\\begin\{(figure|table|tikzpicture|lstlisting|verbatim)\*?\}.*?\\end\{\1\*?\}", re.S)


def _keep_lines(m):
    return "\n" * m.group(0).count("\n")


def strip_markup(text, tex=False):
    """Return text with markup blanked. Line count is preserved."""
    if tex:
        start = text.find(r"\begin{document}")
        if start >= 0:
            text = "\n" * text[:start].count("\n") + text[start:]
        text = _FIG.sub(_keep_lines, text)
        text = re.sub(r"(?m)(?<!\\)%.*$", "", text)
        text = re.sub(r"\\(?:parencite|textcite|cite[a-z]*|ref|label|url|includegraphics)"
                      r"(?:\[[^\]]*\])*\{[^}]*\}", "CITE", text)
        text = re.sub(r"\\(?:section|subsection|subsubsection|paragraph)\*?\{[^}]*\}", "", text)
        text = re.sub(r"\\(?:emph|textbf|textit|texttt|underline)\{([^}]*)\}", r"\1", text)
        text = re.sub(r"\\item\b", "", text)
        text = text.replace("``", '"').replace("''", '"').replace("---", "—").replace("--", "–")
        text = text.replace(r"\ ", " ").replace("~", " ")
        text = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])*(?:\{[^}]*\})*", "", text)
        text = re.sub(r"[{}]", "", text)
    else:
        text = re.sub(r"```.*?```", _keep_lines, text, flags=re.S)
        text = re.sub(r"`[^`\n]*`", "CODE", text)
        text = re.sub(r"(?m)^[ \t]{0,3}#{1,6}[ \t].*$", "", text)
        text = re.sub(r"(?m)^[ \t]*\|.*\|[ \t]*$", "", text)
        text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
        text = re.sub(r"(?m)^[ \t]*(?:[-*+]|\d+[.)])[ \t]+", "", text)
        text = re.sub(r"[*_]{1,3}([^*_\n]+)[*_]{1,3}", r"\1", text)
    return text


_LIST = re.compile(r"\\begin\{(enumerate|itemize|description)\*?\}.*?\\end\{\1\*?\}", re.S)


def strip_lists(text, tex=False):
    """Markup-free text without list items, for the sentence checks.

    List items are often fragments or run-in heads; a short one is not a signpost.
    """
    if tex:
        text = _LIST.sub(_keep_lines, text)
    else:
        text = re.sub(r"(?m)^[ \t]*(?:[-*+]|\d+[.)])[ \t]+.*$", "", text)
    return strip_markup(text, tex=tex)


def mask_quotes(line):
    """Blank quotations of four words or more; quoted wording is not ours to judge."""
    def blank(m):
        return m.group(0) if len(m.group(1).split()) < 4 else '"' + " " * len(m.group(1)) + '"'
    return re.sub(r'["“]([^"“”]*)["”]', blank, line)


_ABBR = re.compile(r"\b(?:e\.g|i\.e|et al|cf|vs|Fig|Figs|No|pp?|para|sec|Dr|Mr|Mrs|Ms|Prof|St|approx|ca)\.$", re.I)


def _first(flat, start):
    """Index of the first non-space character at or after start (the sentence's real line)."""
    return start + len(flat[start:]) - len(flat[start:].lstrip())


def sentences(text):
    """Split prose into (line_number, sentence) pairs. Paragraph breaks end a sentence."""
    out = []
    line_no = 1
    for para in re.split(r"(\n\s*\n)", text):
        if not para.strip():
            line_no += para.count("\n")
            continue
        flat = para.replace("\n", " ")
        start = 0
        offset_line = line_no
        for m in re.finditer(r'[.!?]["”)]?\s+(?=["“(]?[A-Z0-9])', flat):
            chunk = flat[start:m.end()].strip()
            if _ABBR.search(flat[start:m.start() + 1].strip()):
                continue
            if chunk:
                out.append((offset_line + para[:_first(flat, start)].count("\n"), chunk))
            start = m.end()
        tail = flat[start:].strip()
        if tail:
            out.append((offset_line + para[:_first(flat, start)].count("\n"), tail))
        line_no += para.count("\n")
    return out


def _words(s):
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9'’\-]*", s)


def short_sentence_hits(sents):
    """L10 candidates: short sentences that carry no number, name, or citation."""
    hits = []
    for line, s in sents:
        n = len(_words(s))
        if not 3 < n <= SHORT:
            continue
        if not re.search(r"[.!?][\"”)]?$", s):
            continue  # heading, list fragment, or caption
        body = re.sub(r"^\W*\w+", "", s)  # ignore the capital that opens the sentence
        if re.search(r"\d|CITE|CODE", s) or re.search(r"\b[A-Z][a-z]+", body):
            continue  # has a specific: probably carries a fact
        hits.append((line, "L10", s, f"{n}-word sentence with no specific: does it only announce or "
                                     f"punch? Merge it into the sentence that carries the fact"))
    return hits


def stats(sents):
    lens = [len(_words(s)) for _, s in sents if len(_words(s)) > 0 and re.search(r"[.!?][\"”)]?$", s)]
    if len(lens) < 5:
        return None
    run = best = 0
    for n in lens:
        run = run + 1 if n <= SHORT else 0
        best = max(best, run)
    return {
        "sentences": len(lens),
        "median": statistics.median(lens),
        "short_share": sum(n <= SHORT for n in lens) / len(lens),
        "mid_share": sum(8 <= n <= 20 for n in lens) / len(lens),
        "longest_short_run": best,
    }


def lint_text(text, rules, tex=False):
    clean = strip_markup(text, tex=tex)
    hits = []
    for i, line in enumerate(clean.split("\n"), 1):
        masked = mask_quotes(line)
        for name, rx, advice in rules:
            if name in RAW:
                continue
            for m in rx.finditer(masked):
                hits.append((i, name, m.group(0).strip(), advice))
    for i, line in enumerate(text.split("\n"), 1):
        for name, rx, advice in rules:
            if name not in RAW:
                continue
            for m in rx.finditer(line):
                hits.append((i, name, m.group(0).strip(), advice))
    sents = sentences("\n".join(mask_quotes(l) for l in strip_lists(text, tex=tex).split("\n")))
    if any(name == "L10" for name, _, _ in rules):
        hits.extend(short_sentence_hits(sents))
    hits.sort(key=lambda h: (h[0], h[1]))
    return hits, stats(sents)


def main(argv):
    only = skip = None
    show_stats = True
    files = []
    it = iter(argv)
    for a in it:
        if a == "--only":
            only = set(next(it).split(","))
        elif a == "--skip":
            skip = set(next(it).split(","))
        elif a == "--no-stats":
            show_stats = False
        elif a in ("-h", "--help"):
            print(__doc__)
            return 0
        else:
            files.append(a)
    if not files:
        print(__doc__)
        return 0
    rules = compile_rules(RULES, only, skip)
    for f in files:
        text = sys.stdin.read() if f == "-" else open(f, encoding="utf-8").read()
        hits, st = lint_text(text, rules, tex=f.endswith(".tex"))
        for line, name, matched, advice in hits:
            print(f'{f}:{line}  [{name}]  "{matched}"  ->  {advice}')
        counts = {}
        for _, name, _, _ in hits:
            counts[name] = counts.get(name, 0) + 1
        print(f"{f}: {len(hits)} candidate(s)" + (": " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())) if hits else ""))
        if show_stats and st:
            print(f"{f}: {st['sentences']} sentences, median {st['median']:.0f} words, "
                  f"{st['short_share']:.0%} of {SHORT} words or fewer, "
                  f"{st['mid_share']:.0%} between 8 and 20, longest run of short sentences {st['longest_short_run']}")
            if st["short_share"] > 0.20:
                print(f"{f}: more than one sentence in five is short. Check each for L10 and merge.")
            if st["mid_share"] > 0.85:
                print(f"{f}: nearly every sentence is 8 to 20 words. Vary the length (L7).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
