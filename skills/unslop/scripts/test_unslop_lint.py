#!/usr/bin/env python3
"""Regression tests for unslop_lint.py.

Run after changing any rule:

    python3 test_unslop_lint.py

HIT cases must produce the named rule on text containing the given fragment.
CLEAN cases must produce no hit for the named rule (or none at all for "*").
Add a case whenever a false positive or a miss is fixed, so it stays fixed.
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import unslop_lint as U  # noqa: E402

RULES = U.compile_rules()

HIT = [
    # (text, rule, fragment of the matched text)
    ("The station has six platforms, reflecting its continued relevance.", "C2", "reflecting"),
    ("The institute stands as a pivotal force in statistics.", "C1", "stands as"),
    ("The institute stands as a pivotal force in statistics.", "L1", "pivotal"),
    ("It is not just a data provider, but a partner.", "L3", "not just"),
    ("The engine is not what is new about it. What is new is the gearbox.", "L3", "not what is"),
    ("The site is crowded - but this is the point.", "L7", "-"),
    ("The site is crowded — and that is the point.", "L7", "—"),
    ("We found no effect of dose.", "L9", "found no"),
    ("The first is cost. The second is noise. Ward reviews ways to cut it down in 2007.", "L10", "The second is noise."),
    ("The survey also shows where the difference lies. The traffic doubled by 2026.", "L10", "where the difference lies"),
    ("Nothing on the sign says that the lane ends. The driver has to be told.", "L10", "The driver has to be told."),
    ("Experts argue that the method works.", "C4", "Experts argue"),
    ("In conclusion, the method works.", "C8", "In conclusion"),
    ("The policy aligns with the plan.", "L1", "aligns with"),
    ("I hope this helps!", "M1", "I hope this helps"),
    # added from the December 2026 revision of the Wikipedia page
    ("He was widely associated with the reform movement.", "C3", "associated with"),
    ("The firm is profiled by trade publications and regional outlets.", "C5", "trade publications"),
    ("Company filings identify her as a director.", "C5", "filings identify"),
    ("The band maintains an active social media presence.", "C5", "social media presence"),
    ("The figure should be treated as an estimate rather than a measurement.", "C6", "should be treated as"),
    ("Details are not widely documented.", "C6", "not widely documented"),
    ("The work has shaped conversations about urban design.", "C1", "shaped conversations about"),
    ("Mekong bridges is the chronological list of crossings.", "C10", "chronological list of"),
    ("The clinic operates as a referral centre.", "L2", "operates as"),
    ("Is there anything else you need?", "M1", "Is there anything else"),
    ("I have carefully reviewed the draft and apologize for any inconvenience.", "M3", "carefully reviewed"),
    ("Streamlined the lead and ensured the text adheres to the style guide.", "M4", "Streamlined"),
    ("Addressed reviewer feedback.", "M4", "reviewer feedback"),
    ("Contact [Your Email Address] by 2025-XX-XX.", "F7", "[Your Email Address]"),
    ("See https://example.com/source1 for details.", "F7", "example.com/"),
    ("See INSERT_SOURCE_URL_01 for details.", "F7", "INSERT_SOURCE_URL_01"),
    ("The report ([source](https://bbc.co.uk/x?utm_source=chatgpt.com)) says so.", "R4", "utm_source=chatgpt.com"),
    ("The bridge opened in 1994.contentReference[oaicite:1]", "F7", "contentReference"),
    ("Source text ↩", "R4", "↩"),
]

CLEAN = [
    # (text, rule or "*")
    ("The chart was drawn with a pen and compared with the original.", "L1"),   # "with" alone is not a tell
    ("The lanes align on the left edge.", "L1"),                                # "align" without "with"
    ("The bridge has 29 piers.", "L10"),                                        # short but carries a number
    ("The seven rules come from Ward.", "L10"),                                # short but names someone
    ("A well-known compound such as cost-effective is fine.", "L7"),            # hyphen inside a word
    ("The range was 12-14 and the report ran to pages 3–7.", "L7"),             # numeric ranges
    ('She wrote that "it is not just a tool, but a partner for everyone".', "L3"),  # quoted wording
    ("We did not find an effect of dose.", "L9"),
    ("- Drainage.\n- A second lane.\n- Lighting.", "L10"),                   # list items are not signposts
    ("Call `db.insert_row()` to add a record.", "F7"),                         # code identifier, not a placeholder
    ("The risk factors associated with smoking are well known.", "C3"),       # technical use of "associated with"
    ("The results were cited in the 2019 review.", "C5"),                     # plain citation
]


class Cases(unittest.TestCase):
    def test_hits(self):
        for text, rule, frag in HIT:
            hits, _ = U.lint_text(text, RULES)
            found = [h for h in hits if h[1] == rule and frag in h[2]]
            self.assertTrue(found, f"expected {rule} on {frag!r} in {text!r}; got {hits}")

    def test_clean(self):
        for text, rule in CLEAN:
            hits, _ = U.lint_text(text, RULES)
            bad = [h for h in hits if rule == "*" or h[1] == rule]
            self.assertFalse(bad, f"unexpected {rule} in {text!r}: {bad}")

    def test_tex_markup_is_ignored(self):
        tex = ("\\documentclass{article}\n\\usepackage{robust}\n\\begin{document}\n"
               "\\section{Pivotal Landscape}\n% a robust comment\n"
               "The bridge has 29 piers \\parencite[7]{ward2024}.\n"
               "\\begin{enumerate}\n\\item \\textbf{Drainage.} Water runs off both sides.\n\\end{enumerate}\n"
               "\\end{document}\n")
        hits, _ = U.lint_text(tex, RULES, tex=True)
        self.assertEqual(hits, [], hits)

    def test_line_numbers_survive_stripping(self):
        tex = "\\begin{document}\n\n% comment\n\nThe institute stands as a model.\n\\end{document}\n"
        hits, _ = U.lint_text(tex, RULES, tex=True)
        self.assertEqual(hits[0][0], 5)

    def test_markdown_line_numbers_survive_stripping(self):
        # Headings, table rows, and list items after a blank line must not
        # swallow the newline before them.
        md = "Intro line.\n\n# Heading\n\n| a | b |\n\n- item\n\nThe institute stands as a model."
        hits, _ = U.lint_text(md, RULES)
        self.assertEqual({h[0] for h in hits}, {9}, hits)
        # A sentence right under a heading belongs to its own line, not the heading's.
        hits, _ = U.lint_text("# Heading\nThe first is cost. The second is noise.", RULES)
        self.assertEqual({h[0] for h in hits}, {2}, hits)

    def test_stats(self):
        text = " ".join(["This one is short."] * 6 + ["This sentence is a good deal longer than the others in the sample text here."] * 2)
        _, st = U.lint_text(text, RULES)
        self.assertEqual(st["sentences"], 8)
        self.assertEqual(st["longest_short_run"], 6)
        self.assertAlmostEqual(st["short_share"], 0.75)


if __name__ == "__main__":
    unittest.main()
