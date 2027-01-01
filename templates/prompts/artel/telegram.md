---
name: artel/telegram
description: Format of every message the user reads in Telegram (a report, an answer in a live session through the bridge, a task, a review, an escalation). What the bridge renders, the skeleton of a message, the rules and the check before sending. For all agents and harnesses.
---

# Messages to the user in Telegram

The check is one: without reading the whole message, in ten seconds on a phone, the user sees (1) what the message
is about, (2) the main result, (3) what is required from them. A wall of text that has to be read to the end to
learn whether an answer is expected fails it.

## What the bridge renders (`artel tg`, `bin/artel-tg`)
- `**bold**`, `*italic*`, `` `code` ``, links `[text](https://…)`.
- A line `# Heading` becomes a bold line. A line `- item` becomes `• item`. A numbered list is plain lines `1. …`.
- A fenced block is monospace: for code and commands only. It wraps badly on a phone, so no tables, diagrams or
  alignment with spaces in it. A Markdown table is sent as such a block: avoid tables.
- No block quotes, no HTML (it is escaped and shown as text).
- One message holds 4096 characters; a longer one is split at paragraphs into several messages. The footer
  (`— session #N · role · model · effort`) is added by the bridge: do not write your own signature.

## Skeleton (keep the order of the blocks)
```
‼️ **The urgent task in three to five words.** What exactly to do, by when, and what is lost otherwise.

🧭 **Title: what this message is**

**In short:** the main result in one to three lines.

❓ **From you**
1. ⚠️ **The question or task in three to five words.** What exactly to answer or do, and how many minutes it takes.
2. ⚠️ …

✅ **Done**
- **Label:** a fact in one or two lines.

📅 **Next**
- **When:** what will happen.
```
A block with nothing to say is left out, the ‼️ line and "From you" included. The title and "In short" are always
there, except in an answer of one to three lines.

## Rules
1. **Questions and tasks for the user live only in the "From you" block or in a message of their own.** Nowhere
   else in the text is there a request, a question or "write if…". The block follows "In short"; its items are
   numbered, and each says what to answer or send and how long it takes.
   Remarks the user has to act on (fix this, add that) belong there too, as items next to the task. "Done" holds
   only what requires no action: what was accepted, what was checked, what the team fixed itself. A word such as
   "error", "missing" or "not enough" under "Done" means the item is in the wrong block.
2. **⚠️ and ‼️ mean "this is yours to do" and nothing else.** Every item that holds one or more tasks or questions
   for the user starts with ⚠️. A task that is both urgent and very important (money, access or data is lost, or
   the team stands still, unless the user acts within hours) starts with ‼️ instead and stands at the very start of
   the message, above the title; ‼️ is rare, and a message with three of them has none. Neither sign appears
   anywhere else: not in a title, not on a problem the team handles itself, not for emphasis.
3. **When nothing is needed from the user, the message does not say so.** No "From you" block, no "nothing is
   needed from you", no "no action required", no "just for your information": the absence of ⚠️ and ‼️ is the
   statement.
4. **The result first, the details after.** The first line after the title answers the user's question or names the
   main event. The course of the work, the checks and the internal reasons go below or nowhere.
5. **One block is one topic.** A block title is one emoji and a bold name, with an empty line before and after. At
   most five blocks and five items per block; an item is at most two lines on a phone (about 160 characters).
6. **An item starts with a bold label:** `- **Resume:** variant B chosen`. The labels are what a reader skims.
7. **Emoji are anchors of block titles, not decoration:** one per block title, none inside items except ⚠️ and ‼️
   of rule 2. The vocabulary is fixed: 🧭 overview title, 📝 task, ❓ questions and actions of the user, ✅ done or
   accepted, ⏳ in progress, 🚧 problem or risk the team is handling, 📅 next and dates, 💰 money, 📊 figures and
   spend, 🔧 changes in the team.
8. **Length.** An answer in a dialogue up to about 1500 characters, a daily report up to about 2500, a task as long
   as its statement requires. What does not fit goes into a file or a Telegraph article
   (`artel tg send --article "Title" -`), and the message keeps the result and the link. One message, unless the
   user asked otherwise.
9. **A paragraph is at most three lines.** An enumeration of four or more elements separated by commas is a list.
10. **Language.** The user's language (`goal.md` and their own messages show it), full sentences, no internal words
   of the team (agent names nobody introduced, step IDs, container paths, hashes), no abbreviations or telegraphic
   style. Numbers with units. Instead of "session #34" write the date and the subject.
11. **No preamble and no repetition.** Do not retell the user's message, do not praise the question, do not repeat
   what the previous message said. Admitting a mistake is one line: what was wrong and what has been changed.

## Check before sending
- Read only the titles and the bold labels: is everything important clear from them?
- Is there a question, a request or "fix this" outside "From you"? Move it.
- Is there an item in "Done" the user has to act on? Move it under "From you".
- Does every item with a task for the user start with ⚠️, and the urgent one with ‼️ at the very start? Is there a
  ⚠️ or ‼️ on anything that is not a task for the user? Remove it.
- Does the message say that nothing is needed from the user, in any words? Delete that sentence.
- Is a paragraph longer than three lines or an item longer than two? Split or shorten it.
- Is there a word the user does not know (an internal name, an ID, a path)? Replace it.
- Does it fit the length? If not, what goes into a file?

## Sending
- An answer of a responder (a live session through the bridge) is the process's final text: the bridge sends it, and
  a second delivery through `artel notify` or `artel tg send` would duplicate it.
- A scheduled agent reports with `artel notify` and asks with `artel ask` (module `artel/channel`); with the bridge
  running both arrive in Telegram as a new session the user can reply to.
- `artel tg send` is for what those two cannot do: a photo or a document (`--photo`, `--doc`, `--caption`), an
  article (`--article`), a message into an existing session (`--session N`, `--reply-to ID`).
