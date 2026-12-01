---
name: unslop
description: Rewrite text so it stops reading like AI output. Applies a "Naughty List" of rules distilled from Wikipedia's "Signs of AI writing" field guide (puffery, -ing tails, "not just X but Y", rule of three, AI vocabulary, short signpost sentences, chatbot chatter, hedging disclaimers, markdown tics). Includes a checker script that flags candidates and reports sentence-length statistics. Use when asked to un-slop, de-slop, humanize, or "make this sound less like AI", and as a self-check before delivering prose the user will publish or send under their own name (emails, reports, posts, docs, READMEs, commit and PR text).
---

# Unslop

Source: Wikipedia, "Wikipedia:Signs of AI writing" (WikiProject AI Cleanup), read November 2026. That page is a field guide for spotting AI text. This skill turns it around and uses it as an editing checklist.

## The one idea behind every rule

Language models drift toward the statistically average sentence. Specific, odd, checkable facts get replaced by generic, positive, important-sounding ones. The subject ends up louder and blurrier at once: "invented the first train coupling" becomes "a revolutionary titan of industry".

So the fix is almost never a word swap. The fix is to put the specific fact back, or delete the sentence if there was no fact under it. The Wikipedia page warns about this directly: scrubbing the surface signs without fixing the emptiness underneath only hides the problem.

## Procedure

1. Read the whole text. Write down, in one line, what it is supposed to tell the reader. If you can't, the problem is the content, and you should say so before polishing.
2. Pick the edit depth from "Edit depth" below. Standard is the default.
3. Run the checker: `python3 scripts/unslop_lint.py FILE` (reads .md, .txt, and .tex; save pasted text to a temporary file first). It prints candidate hits in document order, then sentence statistics. Treat each hit as a question. The checker cannot judge emptiness, so a clean run is not a pass.
4. Pass 1, content (rules C1 to C9). For each flagged sentence ask: what is the concrete claim? Keep the claim, drop the wrapper. If no claim survives, cut the sentence.
5. Pass 2, sentences (rules L1 to L11).
6. Pass 3, formatting and chatter (rules F1 to F7, M1 to M5).
7. Check for overcorrection (section "Do not overcorrect").
8. Re-read against the original. Every fact, number, name, and caveat that mattered must still be there. Do not add facts you can't support. If the text states its own length (a word count line, "a 500-word summary"), update it.
9. Run the checker again on the result. Editing creates tells as well as removing them: splitting a sentence to remove a dash leaves a short sentence behind (L10, L11). Compare the two sets of statistics; the share of short sentences should not have gone up.
10. Deliver in the format under "Output".

When the input is a file, edit the file and keep its structure and markup. When asked only to review, stop after step 3, add what the checker cannot see, and report findings with a proposed fix for each.

## Edit depth

How much to change depends on what was asked. Name the depth on the first line of the change note.

| Depth | Use when | What changes |
| --- | --- | --- |
| Light | "check", "proofread", "tidy"; the author wrote or rewrote the text themselves; the text is approved or about to be submitted | Fix the tells at phrase level. No sentence is cut. Sentences are joined only where one of them is a signpost (L10). |
| Standard (default) | "unslop", "de-slop", "humanize", or nothing more specific | Light, plus rewriting sentences around their facts and cutting sentences with no claim under them. |
| Heavy | "rewrite", "tighten", "cut", or a word limit is given | Standard, plus restructuring paragraphs and removing repetition across the piece. |

If someone drafted with a model and then edited the draft by hand, their edits are the part to protect. Compare with the earlier version when there is one, use light depth on what they changed, and fix errors there without restoring the model's wording.

## Do not change

- Quoted material, titles of cited works, and official names.
- Numbers, dates, and data.
- Terms of art, and wording a brief, rubric, or template requires (section names, a required roadmap paragraph, a declaration).
- The author's own recent edits, beyond fixing errors in them.
- Dialect and spelling convention. Do not move British text to American spelling or the reverse.

## Flag, do not guess

Put these in queries for the author instead of inventing an answer:

- A sentence that needs a specific you do not have (a date, a name, a number, a source).
- A claim about the thing being described that you inferred and did not check. A flag in a config file or an old screenshot is not evidence of what the finished thing does.
- A source cited from memory or through another document's summary of it.
- A cut that would remove substance, not padding.
- A statement in the author's name about how the text was produced. That is theirs to write.

## The Naughty List

### Content

**C1. No significance inflation.** Don't say a thing is important, pivotal, a turning point, a testament, part of a broader movement, or that it left a mark. State what happened and let the reader judge.
Watch: stands as, serves as a reminder, a testament to, pivotal/crucial/key role or moment, underscores its importance, reflects broader, enduring/lasting legacy, setting the stage for, marks a shift, evolving landscape, indelible mark, deeply rooted, "this distinction matters because".
Also cut: "has sparked debate", "raises questions about", "prompted broader reflection", and the move where you concede something is minor and then explain its importance anyway.

**C2. No analysis tail.** Don't end a sentence with a comma and an -ing phrase that interprets the fact you just gave.
Bad: "The station has six platforms, reflecting its continued relevance to regional transport."
Good: "The station has six platforms."
Watch: highlighting, underscoring, emphasizing, reflecting, symbolizing, showcasing, ensuring, fostering, contributing to, demonstrating, illustrating, "valuable insights", "resonates with", "aligns with".

**C3. Say the relationship.** "Was associated with", "in connection with", "connected to", "linked to" hide what actually happened. Write "was the CEO", "taught violin there", "funded it".

**C4. Name who said it.** No "experts argue", "observers note", "industry reports suggest", "critics say", "is widely regarded", "described in scholarship as". Name the source or drop the claim. Don't turn one source into "several". Don't write "such as" before a list that is in fact complete.

**C5. Don't narrate the sources.** Give what the source says, not the fact that sources exist. Cut "featured in X, Y, and other outlets", "documented across national and regional media", "independent coverage", "his official profile identifies him as", "records list". Write the fact and cite it.

**C6. No hedging disclaimers.** Cut "while specific details are limited", "not widely documented", "based on available information", "in the provided sources", "maintains a low profile". If you don't know, either say so once, plainly, or say nothing. Never follow a gap with "likely" speculation.
Also cut the corrective framings: "should be treated as X rather than Y", "this does not by itself establish", "not to be confused with", unless the reader was really at risk of that mistake.
Also cut didactic nudges: "it's important to note", "it is worth remembering", "it is crucial to distinguish".

**C7. No challenges-and-future formula.** Don't close with "Despite its [strengths], X faces challenges..." followed by "Despite these challenges, X continues to..." or speculation about future potential. If there is a real problem, state it with its specifics where it belongs.

**C8. No summary endings.** No "In summary", "In conclusion", "Overall", "Ultimately", and no last sentence that restates the paragraph. End on the last piece of information.

**C9. No brochure prose.** Cut nestled, in the heart of, boasts, vibrant, rich (heritage, history, tapestry), breathtaking, renowned, groundbreaking, seamless, diverse array, commitment to, "maintains an active presence on social media".

### Language

**L1. AI vocabulary.** These words are measurably overused by models and tend to arrive in clusters. One is nothing; several in a paragraph is the strongest single tell. For each, find the plain thing you meant.
- Older set: additionally (opening a sentence), align with, boasts, bolstered, crucial, deep dive, delve, emphasizing, enduring, enhance, fostering, garner, highlight (verb), interplay, intricate, key (adjective), landscape (abstract), meticulous, pivotal, robust, showcase, tapestry (abstract), testament, underscore (verb), valuable, vibrant.
- 2026 set: challenge, clearer, dependable, echoed, foster, leverage, matters, multifaceted, practical, prioritize, quietly, steady, universally.
Take this list literally. A synonym of a listed word is not suspect, and swapping "crucial" for "vital" fixes nothing. Literal uses are fine (an underscore character, a physical landscape).

**L2. Use "is" and "has".** Models avoid plain copulas. Prefer "is" to serves as, stands as, functions as, represents, marks, holds the distinction of being, refers to. Prefer "has" to boasts, features, offers. Prefer "was a candidate" to "ventured into politics as a candidate".

**L3. No negative parallelism.** Don't define a thing by a claim nobody made.
- "not just X, but Y" / "not only X but also Y" / "doesn't just X; it Y"
- "it's not X, it's Y" / "not X, but Y" / "no X, no Y, just Z"
- "Y rather than X" / "Rather than X, it Y" (the form current models favor)
- Across two sentences: "The engine is not what is new. What is new is the gearbox."
State Y. Keep the contrast only when someone actually asserted X.

**L4. No reflexive triples.** Don't reach for three adjectives or three short phrases to sound complete ("clarity, flow, and readability"). List what is actually there: one item, two, or five. Same for "X, Y, and other Z".

**L5. Don't rotate synonyms.** If it's "the artists" the first time, it's "the artists" the next time, not "these creators" and then "the non-conformist painters". Repeating a noun is fine.

**L6. Plain verbs.** wrote, not authored. Used, not utilized. Moved, not relocated. Tried, not attempted. Died, not passed away.

**L7. Punctuation tics.** No em dash with spaces around it used to punch up a clause, and no spaced hyphen or en dash standing in for one ("the site is crowded - but that is the point"). Use a comma, a colon, parentheses, or a conjunction, whichever fits; see L11 before reaching for a full stop. But vary: text made only of commas and full stops, with every sentence 8 to 20 words long, is the newest tell.

**L8. Allow the human constructions.** Models underuse these, so they are fine and often better: "there is", "it has", flat superlatives when true ("the first", "the only"), intensifiers and qualifiers ("very", "perhaps", "tends to"), and the occasional wordy phrase ("in order to", "the fact that").

**L9. Negate the verb in null results.** Don't write "we found no X". Write "we did not find X", and join several items with "or": "we did not find X or Y", not "we found no X and no Y".
Bad: "We found no effect of dose on response and no interaction with age."
Good: "We did not find an effect of dose on response or an interaction with age."
Same for "found no evidence of/that" ("did not find evidence of/that"). Keep the tense, the subject, and any qualifier or statistic attached to the result. Leave quotations and other authors' reported wording alone.

**L10. No signpost sentences.** A short sentence that only announces what the next sentence will say, or restates the last one as a punchline, carries nothing. Fold it into the sentence that has the fact, or cut it.
- Announcers: "The survey also shows where the difference lies." "The second is cost." "There are smaller problems as well." "Engineers face the reverse problem." "Two further factors limit this approach."
- Punchlines: "The driver has to be told." "Ours would be no different." "That is the point."
Bad: "The survey also shows where the difference lies. The bridges themselves are not what changed. What changed is the traffic on them: heavier lorries, more of them, and at night."
Good: "The survey also shows that what changed is the traffic on the bridges: heavier lorries, more of them, and at night."
The test: delete the short sentence and read on. If nothing is lost, it was a signpost. A short sentence that carries a fact ("The bridge has 29 piers.") is fine, and so is an opening line that states the thesis. The checker flags every sentence of 10 words or fewer that has no number, name, or citation, and reports the share of short sentences; more than about one in five is worth a second look.

**L11. Join, don't chop.** When a rule removes a dash, a semicolon, or a filler connective, do not leave two short declaratives behind. Join the clauses with the word that states how they relate: because, so, although, whereas, which. A colon works when the second clause is the content of the first.
Bad: "The design also meets the second requirement. The deck drains to both sides."
Good: "The design also meets the second requirement, because the deck drains to both sides."
Clear-writing guides say to prefer short sentences. Applied to model prose, that advice produces L10. Aim for sentences of mixed length, with each sentence long enough to carry its own reason.

### Formatting

**F1.** Headings in sentence case. No "X and Y" headings by habit ("Awards and recognition", "Challenges and future outlook"). No heading on a short piece that doesn't need one.
**F2.** Bold only what a reader must not miss. No bolded phrases scattered through prose.
**F3.** No inline-header bullets (`- **Label**: one sentence`) where a paragraph or a table would carry the content. No bulleting of connected reasoning.
**F4.** No emoji as bullets or heading decoration.
**F5.** Straight quotes and apostrophes, unless the destination's house style says otherwise.
**F6.** No `---` rules between sections, and no markdown at all in a destination that won't render it (email, plain-text fields, commit messages, wikitext).
**F7.** No leftover scaffolding: `[Your Name]`, `[link here]`, `(add URL)`, `2026-XX-XX`, `example.com/source1`, `PASTE_URL_HERE`, citation debris such as `oaicite` or `utm_source=`, "to be supplied".

### Chatter and meta

**M1. No chat residue in the deliverable.** Certainly!, Of course!, Great question, You're absolutely right, Here is a..., I hope this helps, Let me know if..., Would you like me to..., "be sure to verify before publishing".
**M2. No announcing.** Cut "In this section we will discuss". Say the thing. Exception: keep a roadmap where the genre or the brief requires one (the plan paragraph of an academic essay, the summary of a report), and write it as plain claims about what each part shows.
**M3. No customer-service voice.** "I have carefully reviewed", "I apologize for any inconvenience", "please point out any specific issues and I will address them", "let's work together". Say what you did or what you think.
**M4. Change summaries say what changed.** For commit messages, PR descriptions, edit notes, and changelogs:
- Name the actual change ("added the 2024 results table"), not virtues ("improved clarity, flow, and neutrality").
- Don't claim compliance with guidelines or standards in general terms. Cite the specific rule or say nothing.
- Don't list what you left alone ("while preserving the original meaning", "retained existing structure").
- Don't stress that additions are sourced, verified, or reliable.
- Don't say you are "addressing reviewer feedback" as a virtue; say what you fixed.
**M5. No model self-reference.** "As an AI", knowledge-cutoff notes, "as of my last update".

## Do not overcorrect

- These are tells of emptiness, and each also appears in good human writing. A real contrast, a list that really has three items, one em dash, the word "key" for a key: leave them. Density and reflex are the problem.
- Don't trade a listed word for its nearest synonym. Rewrite the sentence around the fact.
- Don't strip every dash and semicolon. Flat, uniform punctuation is its own tell.
- Don't add fake humanity: no invented anecdotes, typos, slang, or forced informality.
- These are not signs of AI and need no fixing: correct grammar, formal or academic register, a mix of casual and technical tone, an isolated transition word, plain or "bland" prose.
- Technical precision outranks style. Never loosen a number, a caveat that changes what the reader should do, or a term of art to satisfy a rule here.
- Don't merge every short sentence. One that carries a fact, opens the piece, or lands a real conclusion can stay. The aim is mixed length, with no run of three or four short ones.
- Don't fix a tell with its neighbour. Replacing a dash with a full stop trades L7 for L10. Replacing "not X but Y" with "Y rather than X" trades one form of L3 for another.
- Apply a house style guide only as far as it fits the text. Take its clear-writing and consistency rules; leave its institution-specific ones (spelling convention, person, naming) unless the text is for that institution.
- Passing this list does not make text good. It still has to be accurate and say something.

## Output

Unless the user asks for something else:

- The revised text in the format it arrived in. For a file, edit the file and give its path.
- A change note only if the user asked for one or you cut something they may want back. First line: the depth. Then what changed, grouped by rule, with one before-and-after example per group. Say what changed in substance (M4).
- Queries for the author: everything from "Flag, do not guess", each with its location.

If the text lives where someone else is editing it (a shared document, a synced project), fetch the current version immediately before you write, and stop if it differs from the one you edited. Keep a copy of the version you replaced.

## Scripts

- `scripts/unslop_lint.py`: the checker. Regex rules for C1, C2, C4, C6, C8, C9, L1, L2, L3, L6, L7, L9, L10, M1, M2, M5, and F7, a short-sentence check for L10, and sentence statistics. Options: `--only RULES`, `--skip RULES`, `--no-stats`. It skips quotations of four words or more, and in .tex files it skips the preamble, comments, figures, citations, and list items.
- `scripts/test_unslop_lint.py`: regression tests. Run after changing any rule, and add a case for every false positive or miss that gets fixed.

## Quick example

Before:
> Founded in 1989, the institute stands as a pivotal force in regional statistics, marking a significant shift toward data-driven governance. It is not just a data provider, but a trusted partner for policymakers, researchers, and citizens alike — underscoring its enduring commitment to transparency.

After:
> The institute was founded in 1989. It publishes the region's census, labour, and price statistics, and since 2011 has released them as open data.

The second version needed facts the first one never had. If you don't have them, ask.
