---
name: artel/channel
description: How artel agents communicate with the user: when it is allowed, the two request types (message and question with waiting), format, the artel notify and artel ask commands, who delivers them (the concierge session, the Telegram bridge, or Telegram directly), handling rejection and no answer, and quiet hours.
---

# User channel

The user's time is the system's most expensive resource. A request is justified when the question cannot be resolved
from `goal.md`, `planning/`, `environment.md`, the journal, and common sense, and when the answer changes the work.

## The partner first
The user's own tasks, notes and what is known about them are kept by the **partner** worker
(`agents/workers/partner/user/`). Something the user should do, a question that does not block the run, a fact
about the user: `artel worker send partner "<what, why, by when>"`. The partner checks it, decides by the user's
limits and tells the user what is theirs to do now, so the user gets one considered message and not one from
every worker. `artel notify` remains for reports the project's rules ask for, and `artel ask` for a question
without which the current run cannot continue. A project without the partner uses only those two.

## Who delivers a request
`artel notify` and `artel ask` are the same commands in every project; what stands behind them is the project's choice.
- **File channel `agents/channel/`.** The agent's request goes into the inbox and the answer comes back in the
  outbox. One of two readers serves it:
  - the **Claude concierge session**: it reviews the request, shows it to the user, writes the answer, and may
    reject an unclear request;
  - the **Telegram bridge** (`artel tg bridge`, a service): it sends the request to the user's chat as a new
    session and writes the user's reply (a Telegram reply to that message, or `#N text`) into the outbox. While
    the bridge runs, it alone reads the bot, so everything, `--via telegram` included, goes through it.
- **Telegram directly**, when neither reader runs: the message is sent to the chat by the command itself. A
  question then needs a bot dedicated to artel (`channel.telegram.dedicated_bot: true`); the user answers with a
  reply to the question or a message marked `#qXXXX`, and `--any-reply` accepts any message after the question.

Without `--via`, the script takes the file channel when a reader is alive, otherwise Telegram; with no channel for
a question the exit code is 2 (configuration error). Explicitly: `--via claude|telegram`.

With the bridge the user can also write first: a message that is not a reply opens a session with a responder, a
harness process with an agent identity (by default the artel worker's), so the user's words do not wait for a
timer run. What the user decided there is in the journal and in that agent's files; the exchange itself is read
with `artel tg sessions` and `artel tg show N`. The format of anything the user reads in Telegram: module
`artel/telegram`.

## Two request types
1. **Message** — no waiting. A report, warning, or fact. Work can finish after sending it.
   ```
   artel notify --title "Daily report" - <<'TXT'
   Done: S-012, S-013 (commits a1b2c3, d4e5f6). Stuck: S-014, no access to API X.
   Spend: Claude week 41%, Codex week 19%.
   TXT
   ```
2. **Question** — wait for an answer for several minutes (`--timeout`, 5 minutes by default; the agent identity sets
   the limit).
   ```
   artel ask --title "Library choice for S-020" --timeout 5m \
     --options "A: sqlite | B: postgres" --default "I'll use A" - <<'TXT'
   Step S-020 needs storage. A is simpler and already in the project; B is needed if multi-user access is planned
   (the goal does not say that).
   TXT
   ```
   Exit codes: `0` answer on stdout · `3` concierge rejected it (reason on stdout: fix and retry once) · `124` no
   answer · `125` quiet hours (question not asked) · `2` configuration error. `--urgent` bypasses quiet hours and
   marks the request urgent. `--default` is required by the charter (the script does not require it): what you will
   do without an answer. If there is no answer, do exactly that and record it in your STATE/SUMMARY and the journal.

## Format of a good request
- Title: 3–7 words, stating the subject.
- Context: 2–3 sentences without internal jargon. Which plan step, and what is already known.
- Core: one question or one message. Two questions mean two requests, or one numbered request if inseparable.
- Answer options, if any, and your recommendation.
- What happens without an answer (for a question).
Length: short enough to read on a phone in 20 seconds. Put details in your SUMMARY entry and link to it.

## Who may do what
- Workers: `notify` is always allowed, but do not spam (at most one report per run, usually none). `ask` is
  allowed only if the agent identity permits it, the question blocks work right now, and the run cannot finish with a
  status mark.
- Artel worker: reports according to the mode in `goal.md`, questions in batches.
- Concierge session: responsible for delivery and format; it does not ask agents questions itself.

## What not to do
- Do not ask what is already stated in `goal.md`. Do not ask permission for routine work.
- Do not ask a question and leave silently: `ask` waits itself and exits with a code.
- Do not repeat the same question more than once a day. If there is no answer, that is also an answer: act according
  to `--default` and leave the question for the artel worker in your `STATE.md`.
- During quiet hours, `ask` without `--urgent` is not made (code 125), while `notify` is delivered quietly (Telegram
  without sound, directly or through the bridge; to the concierge's inbox). Do not ask during quiet hours without `--urgent` unless it is urgent by
  the criteria in `goal.md`.
