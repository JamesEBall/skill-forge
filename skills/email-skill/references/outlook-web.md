# Editing drafts in Outlook on the web

These are practical rules for driving Outlook on the web through browser tools. They come from mistakes that are easy to repeat.

## Stray keystrokes create drafts

Outlook has single-key shortcuts: N opens a new message and R opens a reply. If focus isn't in a text field when you type, the letters trigger these shortcuts. One mistyped batch can leave blank drafts and empty "Re:" compose tabs.

- Put focus in a field by script before typing: `input.focus(); input.select()` for To, Cc, and Subject, and a DOM `Range` on the body's `contenteditable` for the body.
- Don't click by coordinates after anything above the form changes. Banners such as auto-replies, sensitivity prompts, and "original message can't be shown" notices appear and disappear, and they move every field below them.
- After any batch, list the drafts folder and the compose tabs at the bottom of the window. Discard blank drafts and empty compose tabs you created (Discard, then OK). Leave the user's own drafts alone.

## Replacing body text

- Select the exact text with a `Range` over its text nodes, then type the replacement. Typing over a selection keeps the surrounding formatting and the signature.
- When the selection reaches the signature, retype the user's signature or reinsert it, and say so.
- To make a hyperlink, select the link text, press Cmd/Ctrl+K, type the URL, and press OK. Bare URLs typed into the body autolink.
- To change one character inside a link (a hyphen to an en dash, say), select only that character so the link stays intact.

## Recipients

- To add someone, type the full address followed by `;`. Then check the chip that appears.
- To remove someone, use the chip's ✕. Removing a recipient can hide a banner (such as their auto-reply), so take a fresh screenshot before the next click.
- Read the recipients back from the page before you report them.

## Attachments

- Upload through the hidden file input for general files. The first file input is often image-only, so check each input's `accept` attribute.
- After uploading, remove the old attachment from its menu (Remove attachment). Check that one attachment remains and has the right name.
- An attachment's name is the file name, so copy the file to a scratch folder under the title the reader should see. Don't rename the shared original.

## Invites

- The calendar shows times in the mailbox's time zone. Check it against the attendees' local times in the scheduler, and check the user's own working hours too.
- An unsaved invite blocks navigation in its tab with a "Leave site?" prompt. Open other work in a new tab.
- Sending an invite sends email, so do it only when the user says to send.

## Reading results

- Read text with page-text or DOM queries rather than screenshots.
- Some tool output filters strip query strings, so cut `?…` from URLs before printing them.
