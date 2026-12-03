#!/usr/bin/env python3
"""Regression tests for adb_lint.py, adb_abbr.py, and adb_text.py.

Run after changing any rule:

    python3 test_adb_lint.py

Each case is one line of text. HIT cases must produce the named rule on text
containing the given fragment; CLEAN cases must produce no hit for the named
rule (or no hit at all when the rule is "*"). Add a case here whenever a false
positive or a miss is fixed, so it stays fixed.
"""

import contextlib
import io
import os
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adb_abbr  # noqa: E402
import adb_lint  # noqa: E402
import adb_text  # noqa: E402

RULES = adb_lint.compile_rules(adb_lint.RULES + adb_lint.BOARD_RULES)

HIT = [
    # (text, rule, fragment of the matched text)
    ("The ADB approved the loan.", "adb-name", "The ADB"),
    ("Staff of the Bank met the minister.", "adb-name", "the Bank"),
    ("Growth in China and India slowed.", "members", "China"),
    ("Exports to South Korea rose.", "members", "South Korea"),
    ("Exports to Korea rose.", "members", "Korea"),
    ("The mission visited Laos and Vietnam.", "members", "Laos"),
    ("The mission visited Laos and Vietnam.", "members", "Vietnam"),
    ("Investors in Hong Kong were cautious.", "members", "Hong Kong"),
    ("ADB works in Taipei, China.", "members", "Taipei, China"),
    ("Nauru joined in 1991.", "members", "Nauru"),
    ("The Asia-Pacific region is large.", "members", "Asia-Pacific"),
    ("ADB signed the agreement with the Government.", "caps", "the Government"),
    ("The work falls under Output 2 of the project.", "caps", "Output 2"),
    ("ADB opened the Resident Mission in 1982.", "caps", "Resident Mission"),
    ("Mr. Santos chaired the meeting.", "caps", "Mr."),
    ("A TA was approved in 2023.", "abbr", "A TA"),
    ("ADB approved four TAs.", "abbr", "TAs"),
    ("The Asian Development Bank's (ADB's) goal is clear.", "abbr", "(ADB's)"),
    ("The MoF signed the MoU.", "abbr", "MoF"),
    ("Water & sanitation services improved.", "abbr", "&"),
    ("The organisation will prioritise reform.", "spelling", "organisation"),
    ("The programme supports the labour market.", "spelling", "programme"),
    ("The agricultural sector grew.", "spelling", "agricultural sector"),
    ("ADB will support the sub-project.", "spelling", "sub-project"),
    ("The team met in order to agree the plan.", "wordy", "in order to"),
    ("The fishermen need manpower.", "gender", "fishermen"),
    ("The costs are in the annex (see Table 3).", "xref", "(see"),
    ("15 villages will benefit.", "numbers", "15"),
    ("The work is done. 20% of households gained.", "numbers", "20%"),
    ("Growth was 5 per cent.", "numbers", "per cent"),
    ("The rate rose from 5% to 7%, a 2% increase.", "numbers", "2% increase"),
    ("The share was .5 of the total.", "numbers", ".5"),
    ("The cost was Rs. 5 crore.", "currency", "Rs. 5"),
    ("The loan is USD 150 million.", "currency", "USD 1"),
    ("ADB approved it on January 26, 2022.", "dates", "January 26, 2022"),
    ("Costs fell in FY23.", "dates", "FY23"),
    ("Growth slowed last year.", "dates", "last year"),
    ("The plan covers 2023-2026.", "ranges", "2023-2026"),
    ("Costs were $8-9 million.", "ranges", "$8-9"),
    ("The 11kV line is complete.", "units", "11kV"),
    ("The road is 5 kms long.", "units", "5 kms"),
    ("The policy and/or law covers transport/energy projects.", "punct", "transport/energy"),
    ("We reviewed the design.", "person", "We"),
]

CLEAN = [
    # (text, rule or "*")
    ("The Bank of Korea raised rates.", "*"),
    ("The Bank for International Settlements published the data.", "*"),
    ("The China Development Bank and the Bank of China agreed.", "*"),
    ("The Korea Development Institute hosted the forum.", "*"),
    ("The Hong Kong Monetary Authority and the Hongkong and Shanghai Banking Corporation agreed.", "*"),
    ("Hong Kong, China and Taipei,China are ADB members.", "*"),
    ("Trade across the South China Sea grew.", "*"),
    ("The People's Republic of China and the Republic of Korea cofinanced it.", "*"),
    ("The single table in the appendix is Table A.1.", "*"),
    ("ADB approved the loan (Loan 3456-PRC) and the TA (TA 9499-LAO).", "*"),
    ("The Bangladesh Resident Mission led the review.", "caps"),
    ("Output 2 covers roads.", "caps"),
    ("The Foreign, Commonwealth & Development Office cofinanced the work.", "*"),
    ("S&P Global Ratings rated the bonds BBB–, and the M&E and O&M plans are ready.", "*"),
    ("The AML/CFT rules apply.", "*"),
    ("The International Labour Organization and the United Nations Development Programme advised.", "*"),
    ("World Bank. 2023. *Vietnam Development Report 2023: Organisation and Labour.* p. 18.", "*"),
    ('The minister said, "We will work with China and the Bank on the programme," and left.', "members"),
    ('The minister said, "We will work with China and the Bank on the programme," and left.', "spelling"),
    ("ADB. 2023. *Annual Report 2022.*", "numbers"),
    ("The data are on p. 18 of the report.", "numbers"),
    ("1. Flood Control", "numbers"),
    ("| Roads | 45.0 |", "numbers"),
    ("ADB – Asian Development Bank", "*"),
    ("45.0", "numbers"),
    ("A TA project was approved, and four TA projects are planned.", "abbr"),
    ("ADB approved $150 million on 26 January 2022 for 27 villages, 11 towns, and 4 cities.", "*"),
    ("The 220 kV line is 15 km long and serves 12%–14% of households.", "*"),
    ("The exchange rate was $1.00 = D15,944.50 and costs were PRs10 million.", "*"),
    ("Growth slowed to –6.9% during the COVID-19 pandemic.", "*"),
    ("See https://www.adb.org/programme/centre-sub-project for the page.", "spelling"),
]


def hits(text, rule=None):
    out = adb_lint.lint_lines([text], RULES)
    return [h for h in out if rule in (None, "*") or h[2] == rule]


class LintRules(unittest.TestCase):
    def test_hits(self):
        for text, rule, fragment in HIT:
            with self.subTest(text=text, rule=rule):
                found = [h[3] for h in hits(text, rule)]
                self.assertTrue(any(fragment in f or f in fragment for f in found),
                                f"expected [{rule}] on {fragment!r}, got {found}")

    def test_clean(self):
        for text, rule in CLEAN:
            with self.subTest(text=text, rule=rule):
                self.assertEqual(hits(text, rule), [])

    def test_sorted_by_position(self):
        out = adb_lint.lint_lines(["Laos and Vietnam.", "The ADB."], RULES)
        self.assertEqual(out, sorted(out))


DRAFT = """# Proposed Loan for the PPP Project

ADB – Asian Development Bank
EAs – executing agencies
XYZ – unused entry

The Asian Development Bank (ADB) approved the loan. ADB will work with the Ministry of Finance (MOF). ADB and the MOF agreed. The RP covers 343 people.

Gross Domestic Product (GDP) grew 5%. GDP per capita rose. GDP is forecast to grow.[^1] Small and medium enterprises (SMEs) benefit; SMEs get loans and SMEs repay.

The project uses a public–private partnership. The public–private partnership (PPP) model is new. The public–private partnership works. PPP use is growing.

The loan (Loan 3456-PRC) supports the 50 MW plant. The technical assistance (TA) is small. The TA team and TA budget are set. Phase II follows.

Table 1: Financing Plan

| Source | Amount |
| --- | --- |
| ADB | 90.0 |
| JFPR | 45.0 |

ADB = Asian Development Bank, OCR = ordinary capital resources.
Source: ADB estimates.

## Appendix 1: Economic Analysis

The EIRR is 12%. The economic internal rate of return (EIRR) was computed. ADB reviewed it.

[^1]: The GDP figure is from the IMF.
"""


class Abbreviations(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables, flags = adb_abbr.analyze(DRAFT.splitlines())
        cls.flags = {(rule, key) for _, _, rule, key, _ in flags}
        cls.rows = {part.name: {r[0]: r for r in rows} for part, rows in cls.tables}

    def test_parts(self):
        self.assertEqual(list(self.rows), ["Main text", "Table 1: Financing Plan", "Appendix 1"])

    def test_counts(self):
        main = self.rows["Main text"]
        self.assertEqual(main["ADB"][1], 3)
        self.assertEqual(main["MOF"][2], 2)
        self.assertEqual(main["GDP"][2], 4)  # three in the text and one in a footnote
        self.assertNotIn("PRC", main)        # member code inside a loan number
        self.assertNotIn("MW", main)         # unit
        self.assertNotIn("II", main)         # Roman numeral

    def test_flags(self):
        expected = {
            ("abbr-heading", "PPP"), ("abbr-few", "MOF"), ("abbr-two-letter", "RP"),
            ("abbr-undefined", "RP"), ("abbr-case", "GDP"), ("abbr-wording", "SME"),
            ("abbr-first", "PPP"), ("abbr-respelled", "PPP"), ("abbr-undefined", "JFPR"),
            ("abbr-list", "OCR"), ("abbr-list", "XYZ"), ("abbr-list", "EA"),
            ("abbr-late", "EIRR"), ("abbr-few", "EIRR"), ("abbr-undefined", "ADB"),
            ("abbr-undefined", "IMF"), ("abbr-list", "MOF"),
        }
        self.assertEqual(expected - self.flags, set())

    def test_no_noise(self):
        for bad in [("abbr-two-letter", "TA"), ("abbr-short", "TA"), ("abbr-few", "ADB"),
                    ("abbr-undefined", "GDP"), ("abbr-few", "SME")]:
            self.assertNotIn(bad, self.flags)

    def test_compliant_text_is_clean(self):
        text = ("The Asian Development Bank (ADB) and the International Monetary Fund (IMF) met. "
                "ADB and the IMF agreed. ADB will report to the IMF. HIV prevalence fell.")
        _, flags = adb_abbr.analyze([text])
        self.assertEqual(flags, [])


W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
DOCUMENT = f"""<?xml version="1.0" encoding="UTF-8"?>
<w:document xmlns:w="{W}"><w:body>
<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Economic Benefits</w:t></w:r></w:p>
<w:p><w:r><w:t xml:space="preserve">The project in </w:t></w:r>
<w:del w:id="1" w:author="x"><w:r><w:delText>Laos</w:delText></w:r></w:del>
<w:ins w:id="2" w:author="x"><w:r><w:t>the Lao PDR</w:t></w:r></w:ins>
<w:r><w:t xml:space="preserve"> follows </w:t></w:r>
<w:r><w:rPr><w:i/></w:rPr><w:t>Strategy 2030</w:t></w:r>
<w:r><w:t>.</w:t></w:r><w:r><w:footnoteReference w:id="2"/></w:r></w:p>
<w:tbl><w:tr><w:tc><w:p><w:r><w:t>Item</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r><w:t>Amount</w:t></w:r></w:p></w:tc></w:tr></w:tbl>
</w:body></w:document>"""
FOOTNOTES = f"""<?xml version="1.0" encoding="UTF-8"?>
<w:footnotes xmlns:w="{W}">
<w:footnote w:type="separator" w:id="0"><w:p><w:r><w:t>sep</w:t></w:r></w:p></w:footnote>
<w:footnote w:id="2"><w:p><w:r><w:t>ADB. 2018. Strategy 2030.</w:t></w:r></w:p></w:footnote>
</w:footnotes>"""


class DocxReader(unittest.TestCase):
    def test_read_docx(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "t.docx")
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("word/document.xml", DOCUMENT)
                z.writestr("word/footnotes.xml", FOOTNOTES)
            _, lines, unit = adb_text.read_lines(path)
        self.assertEqual(unit, "block")
        self.assertEqual(lines[0], "# Economic Benefits")
        self.assertEqual(lines[1], "The project in the Lao PDR follows *Strategy 2030*.[^2]")
        self.assertEqual(lines[2], "| Item | Amount |")
        self.assertEqual(lines[-1], "[^2]: ADB. 2018. Strategy 2030.")


class UnslopPass(unittest.TestCase):
    """The unslop pass inside adb_lint: prefix, line numbers, footnote masking."""

    LINES = [
        "# Background",                                                  # 1
        "The institute stands as a model for the region.",               # 2
        "| Item | Amount |",                                             # 3
        "",                                                              # 4
        "ADB approved the loan in 2023 for 27 villages and 11 towns.",   # 5
        "The first is cost. The second is noise.",                       # 6
        "",                                                              # 7
        "[^1]: ADB. 2023. Annual Report.",                               # 8
        "[^2]: Ibid. Short note here.",                                  # 9
        "[^3]: The data are from the survey.",                           # 10
    ]

    def test_prefix_and_line_numbers(self):
        for unit in ("line", "block"):
            with self.subTest(unit=unit):
                hits, _ = adb_lint.unslop_pass(self.LINES, unit)
                found = {(h[0], h[1]) for h in hits}
                self.assertIn((2, "unslop:C1"), found)
                self.assertIn((6, "unslop:L10"), found)
                self.assertTrue(all(h[1].startswith("unslop:") for h in hits))

    def test_docx_blocks_are_paragraphs(self):
        # In a .docx each block is a paragraph: a heading without a period
        # must not run into the next block and hide its short sentence.
        lines = ["Spillovers", "The second is noise."]
        hits, _ = adb_lint.unslop_pass(lines, "block")
        self.assertIn((2, "unslop:L10"), {(h[0], h[1]) for h in hits})

    def test_footnotes_and_tables_are_blanked(self):
        hits, _ = adb_lint.unslop_pass(self.LINES, "line")
        self.assertEqual([h for h in hits if h[0] in (3, 8, 9, 10)], [])
        body = ["The project builds a road that links 27 villages to the port."] * 5
        notes = ["[^%d]: Ibid. See p. 4." % i for i in range(1, 11)]
        _, with_notes = adb_lint.unslop_pass(body + notes, "line")
        _, without = adb_lint.unslop_pass(body, "line")
        self.assertEqual(with_notes, without)
        self.assertEqual(with_notes["short_share"], 0)

    def test_flag_turns_it_off(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "t.md")
            Path(path).write_text("\n".join(self.LINES) + "\n", encoding="utf-8")
            on, off = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(on):
                adb_lint.main(["adb_lint.py", "--no-abbr", path])
            with contextlib.redirect_stdout(off):
                adb_lint.main(["adb_lint.py", "--no-abbr", "--no-unslop", path])
        self.assertIn("[unslop:C1]", on.getvalue())
        self.assertIn("[unslop:L10]", on.getvalue())
        self.assertRegex(on.getvalue(), r"t\.md:6  \[unslop:L10\]")
        self.assertNotIn("unslop", off.getvalue())

    def test_bundled_copy_matches_unslop_skill(self):
        # adb-style bundles unslop_lint.py so it works when synced alone.
        # When the unslop skill sits beside it, the two copies must agree.
        here = Path(__file__).resolve().parent
        sibling = here.parent.parent / "unslop" / "scripts" / "unslop_lint.py"
        if not sibling.exists():
            self.skipTest("unslop skill not installed beside adb-style")
        self.assertEqual((here / "unslop_lint.py").read_bytes(), sibling.read_bytes(),
                         "copy skills/unslop/scripts/unslop_lint.py into adb-style/scripts")


if __name__ == "__main__":
    unittest.main()
