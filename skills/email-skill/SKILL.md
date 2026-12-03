---
name: email-skill
description: Draft work email for the user in Outlook - new emails, replies, and onward drafts that a colleague will send in their own name (a manager, director, or peer forwarding the user's text to someone they know). Covers drafts-only rules, recipients, attachments, house style, matching another sender's voice from their past email, and safe editing in Outlook on the web. Use when asked to write, redraft, or tidy an email, to prepare a note "for X to send", to turn a draft into something a colleague forwards, or to find or review pending drafts.
---

# Email skill

A meta skill for work email. It sets the rules every email follows and points to a playbook for each kind of job. Load the playbook that matches the request before drafting.

| Job | Playbook |
| --- | --- |
| The user sends it (new email or reply) | This file only |
| A colleague will send it in their own name (an onward or "ghost" draft) | `references/onward-drafts.md` |
| Editing drafts in Outlook on the web (browser automation) | `references/outlook-web.md` |
| "What emails do I need to review?" | "Review queue" below |

## Rules for every email

1. **Drafts only.** Never press Send on an email unless the user says to send that specific email in this conversation. Save it as a draft and tell the user where it is. An invite counts as an email.
2. **The user's words win.** If the user dictates wording, a recipient, or a tone ("short", "not pushy", "don't be explicit"), follow it over any default here.
3. **House style.** If the user's organization has a style skill (for example `adb-style`), run its checker on the text before it goes into Outlook, and fix what it flags: spelling, abbreviations spelled out at first use, serial commas, dashes, numbers and currency. Keep a sender's personal voice; fix only the mechanics.
4. **Plain prose.** Run the `unslop` checker (or the house checker, if it bundles one) and remove the tells: announcing sentences, rule-of-three padding, puffery, hedging.
5. **Facts in, nothing invented.** Every figure, date, name, and claim comes from the user, a file they pointed to, or an email in their mailbox. If something is missing, leave a bracketed gap such as [date] and say so, or ask.
6. **One clear ask.** Each email says what you want from the reader, and by when if it matters, in its own sentence near the end.
7. **Attachments and links.**
   - Attach or link the current final file, not an older copy. Check its modified date and title.
   - Prefer a link to the shared file when every recipient already has access to it. Attach a copy when they don't.
   - When you link to a public web page, check that the URL loads and is the right page before you put it in.
8. **Recipients.**
   - Put the people who must act in To, and the people kept informed in Cc.
   - Check each address in the address book's autocomplete; don't guess one.
   - Never move a draft's audience, for example from the colleague to the end reader, without saying so.
9. **Sensitivity labels.** If the mail client offers to raise the label because an attachment carries a higher one, leave the decision to the user and mention it.
10. **Report what you did.** End by giving each draft's subject, To and Cc, attachments, and anything the user must check. Say plainly that it is unsent.

## Review queue

When the user asks what they need to review:

1. List the drafts folder, newest first. For each draft give its subject, recipients, and when it was last saved, and say in one line what it is for.
2. Flag empty or stray drafts (no recipients and no body, or a lone signature). Offer to discard them; don't delete without a yes.
3. Add any draft text that exists only in the conversation and not in Outlook.
4. Name anything that blocks sending: a missing attachment, a placeholder, a label prompt, or an out-of-office reply from a recipient.

## Editing an existing draft

- Read the whole draft first, including the signature and the quoted thread.
- Change only what was asked, plus house-style fixes. Keep the user's signature block intact; if an edit removes it, put it back.
- After editing, read the draft back from the page and check that it was saved.
