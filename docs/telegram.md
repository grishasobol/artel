# Telegram bridge

`bin/artel-tg` (command `artel tg`) is the part of artel that makes a Telegram bot a two-way channel. Without it
`artel notify` can send a message and `artel ask` can wait a few minutes for an answer, but nothing reads what the
user writes at any other time. The bridge is one long-running process that alone reads the bot and does three
things:

- answers the user: a message starts a **responder**, a harness process with an agent identity, and its final text
  is sent back;
- keeps **sessions**: a session is a chain of Telegram replies, and each has its own model session that is resumed;
- delivers the **file channel**: requests of `artel notify` and `artel ask` go to the chat, the user's replies go
  back to the waiting agent ([channel.md](channel.md)).

Python 3, standard library only; the configuration is read through the `artel` command (PyYAML). Nothing here is
required: a project without Telegram, or with the concierge session only, never starts it.

## Enabling
1. The bot: created by the user in @BotFather; the user presses Start in it. One bot serves one project.
2. `~/.config/artel/<project>.telegram.env` (mode 600): `ARTEL_TG_TOKEN=…`, `ARTEL_TG_CHAT_ID=…`. The file is
   parsed as assignments and never executed; do not print it or add it to git.
3. `agents/config.yaml`: `artel.channel.telegram.dedicated_bot: true`, `agents.telegram.enabled: true` (the service
   `cmd: "artel tg bridge"`, `stop_timeout: 75s`), then `artel register --apply`. The unit is
   `artel-<project>-telegram.service`; the process runs in tmux (`tmux -L artel-<project>-telegram attach`).
4. Check: `tail agents/state/logs/telegram-bridge.log` shows `bridge-start` and `poll-result updates=0`; a message
   sent to the bot gets an answer.

While the bridge runs it is the only reader of `getUpdates`: `artel ask` and `artel notify` go through it whatever
`--via` says (the command sees `agents/channel/bridge.alive`), and a manual `getUpdates` or a second bridge on the
same bot steals messages. A second bridge of the same project exits with code 1 (`channel/tg/bridge.lock`).

## Sessions
- A user message that is not a reply opens a new session; a reply continues the session of the message replied to.
  Every outgoing message ends with a footer `— session #N · role · model · effort`.
- `#N text` without a reply goes to session N (`#63 text`, `#63: text`, `#63` and the text on the next line). A
  reply wins over the prefix. An unknown number gets a hint from the bridge and reaches no agent.
- Reply context: before the user's text the responder gets what the user replied to (author, message number, date,
  session, the text; a message this model session already read is given by its beginning) and the fragment the
  user selected as a quote. A reply to a message the bridge never recorded opens a new session and keeps that
  message's text.
- A session opened by an agent (a report, a question): the first responder in it is pointed to
  `artel tg show N` for the messages it has not seen.
- `/sessions` and `/help` are answered by the bridge without a model.
- Attachments (document, photo, video, audio, voice, sticker) are downloaded to `agents/channel/tg/files/` as
  `<message id>-<name>` and named in the text the responder gets (`[File: <path> · kind · N KB]`); the Bot API
  limit is 20 MB, and a failed download becomes a line of text, not a lost message. An album sent without a reply
  stays in one session.
- One responder runs at a time; messages that arrive in one session meanwhile are joined into one turn. The queue
  is rebuilt from disk after a restart; a finished answer that could not be sent is kept and sent again without a
  new model run.

## Responder
The default profile is `bridge.responder` (`harness: claude`, `model: opus`, `effort: high`, and the role: the
partner where the project has that worker, otherwise the artel worker). The
role is a worker of the project: the responder is told to read its identity (`bridge.roles.<role>.identity`,
otherwise `agents/workers/<role>/SKILL.md`, otherwise `skills/<role>/SKILL.md` or `agents/agent-<role>.md` of
the earlier layout) and to format the answer by the prompt
module `artel/telegram`. It runs in the project root with the environment `artel run` gives an agent
(`ARTEL_AGENT=<role>`, `ARTEL_LIVE=telegram`), with full permissions inside the container, for at most
`bridge.timeout` (20 minutes). Its final text is the answer; it must not send it again with `artel notify`.

The user chooses the model and the effort with the first one or two words of the first message of a session, in
any order, optionally with `/` or a colon: `gpt text`, `/gemini xhigh: text`, `fable max text`, `xhigh text`.
Default words: `opus`, `fable`, `sonnet`, `haiku` (claude); `gpt`, `sol`, `astra`, `luna`, `terra` (codex);
`gemini` (agy); a full model name (`gpt-…`, `gemini-…`, `claude-…`) works too. `bridge.models` adds or removes
words (`word: harness/model`, `word: null`). Product names (`claude`, `codex`) are not words on purpose: an ordinary
message may start with one. A message that is only a choice (`/gpt`, a command from the bot menu) starts no model:
the bridge confirms the session and the user writes the text as a reply. A started session keeps its profile; the
same words later are text. An effort above the harness's ceiling becomes its maximum. opencode is not a responder
harness yet.

Harness commands: `claude -p --output-format json --dangerously-skip-permissions --strict-mcp-config --effort …
--model … --session-id|--resume <uuid>` with the prompt on stdin (`bridge.claude_args`, `bridge.mcp_config` add
flags and MCP servers); `codex exec [resume <thread>] --json … -` with the prompt on stdin; `agy -p=<prompt>
--output-format json … --model <model>-<effort> [--conversation <id>]`.

**Subscription limit.** When the harness refuses because of a limit (its error text, or a short "answer" that is
the refusal), the user gets a message from the bridge: which model and provider, the service's own words, the
quota windows from the cache of `artel quota`, and how to open a session on another provider. The bridge never
switches models itself. The unanswered text is kept in the session and given to the responder with the next
message; the log has `responder-limit` and the journal a `problem` entry.

**Other failures** (crash, timeout, empty or broken output) are reported in the same session as a message of the
bridge, with the log path, and recorded in the journal.

## Commands
```
artel tg send --agent scout 'New message'                  # opens a session; prints session=N message_id=M
artel tg send --session 3 'Continuation'                    # replies to the last message of session 3
artel tg send --reply-to 123 'Answer to that message'
printf '%s\n' '**Title**' 'Text' | artel tg send --new -
artel tg send --photo chart.png --caption 'The chart'       # or --doc report.pdf
artel tg send --article 'Title' - < article.md              # Telegraph page; Telegram gets the title and the link
artel tg sessions --last 20
artel tg show 3                                             # transcript of a session
artel tg inbox                                              # user messages without an answer
systemd-run --user --collect artel tg restart               # restart the service when no responder is running
```
The author in the footer is `--agent`, then `$ARTEL_AGENT`, then the responder role; the model and effort are
`--model`/`--effort`, otherwise the agent's entry in `config.yaml`. `--silent` sends without a sound.

Input is plain Markdown: bold, italic, inline and fenced code, headings, lists, links, tables as a monospace block.
HTML is escaped. A long message is split at paragraphs (then lines, then characters) with the footer in the last
part; a caption is limited to 1024 characters and continues as text. When Telegram rejects the markup, the message
is sent again as plain text.

A Telegraph article is public for anyone with the link: the sender answers for the right to publish its content.
The account token is created on the first article and stored in `~/.config/artel/<project>.telegraph.env`. Local
images are not uploaded; an image needs a public URL.

## Settings (`artel.channel.telegram.bridge`, all optional)
| key | meaning |
|---|---|
| `responder` | `harness`, `model`, `effort`, `role` of a new session |
| `timeout` | limit of one responder run (`20m`) |
| `models` | words that choose a model: `word: harness/model`, `word: null` removes a default |
| `commands` | model words shown in the bot menu (default `opus`, `fable`, `sonnet`, `gpt`, `gemini`) |
| `roles` | `<role>: {identity: <path>, who: <description>}` for a role whose identity is elsewhere |
| `strings` | texts the user reads, by key (`DEFAULT_STRINGS` in `bin/artel-tg`): help, notices, footer, menu |
| `claude_args`, `mcp_config`, `env` | extra flags, MCP servers and environment of the responder |
| `service` | name of the bridge's agent entry, when it is not `telegram` (for `artel tg restart`) |

## State and diagnostics
`agents/channel/tg/` (private, with its own `.gitignore`): `sessions.json`, `messages.jsonl` (the transcript),
`offset`, `received.json` (deduplication and the queue), `delivered.json`, `unsent.json`, `transaction.json`
(recovery of the two-file write), `bridge.lock`, `bridge.pid`, `files/`. Every write is a temporary file, fsync and
rename under one lock. Deleting the state loses the link between replies and sessions.

The log `agents/state/logs/telegram-bridge.log` holds events, ids and short reasons, never tokens or message
texts; `poll-result updates=0` confirms a successful exchange with Telegram.

- Telegram acknowledges every update up to the offset, so an update from another chat is never acknowledged, never
  stored and blocks the offset behind it (`foreign-update-barrier` in the log); the project's own updates after it
  are still processed once. A bot that strangers write to will eventually fill the first hundred updates: keep the
  bot private. Do not fix it with a negative offset or `drop_pending_updates`.
- After a request that Telegram accepted but whose answer was lost, a duplicate message is possible: the Bot API
  has no idempotency key for `sendMessage`.
- Stopping (SIGTERM, SIGINT, SIGHUP) terminates the responder with its process group, waits for the current long
  poll (up to 35 s) and removes `bridge.alive`; hence `stop_timeout: 75s`.
- After `artel update` moved `artel/`, the running bridge still has the old code: `artel tg restart` (outside the
  bridge's own process tree) restarts it when it is idle and reports the result to the user.

## Origin
Ported from a bridge that ran in one user project for two months; the session model, the limit notice and the
recovery rules come from failures observed there. Not ported: a responder login through a claude.ai session with
account connectors and a browser extension (a project can add flags and environment through `claude_args`, `env`
and `mcp_config`), and per-role tutors of that project (use `roles`).
