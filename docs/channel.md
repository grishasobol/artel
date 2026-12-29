# File channel

Protocol between the `artel` script (agent side) and whoever reads the channel for the user: the Claude concierge
session, or the Telegram bridge (`artel tg bridge`, [telegram.md](telegram.md)).

```
channel/
  inbox/<id>.md        agent request: frontmatter + body
  outbox/<id>.md       response: frontmatter (status) + text
  archive/<id>/        closed inbox.md + outbox.md pair
  concierge.alive      concierge heartbeat (mtime), updated by `artel channel watch`
  bridge.alive         Telegram bridge heartbeat (mtime), touched every 30 s while it runs
  tg/                  the bridge's private state: sessions, transcript, files (outside git)
```

Inbox frontmatter: `id`, `type` (`message` | `request`), `agent`, `project`, `created`, `deadline` (for request,
ISO), `urgent` (true|false), `title`, `options`, `default`. Outbox frontmatter: `id`, `status` (`answered` |
`rejected` | `delivered`), `at`, `by` (the protocol allows `user` or `concierge`; the script does not validate the value).

Request lifecycle: the agent writes to inbox and waits for outbox until `deadline` → the concierge replies
(`artel channel reply`) → the agent reads it and moves the pair to archive. If the agent does not wait that long,
the inbox remains; the concierge's late reply goes to archive and to `journal.md` (`channel-answered`), the agent
does not see it, and the artel worker will read it in the journal.
Messages (`message`) are closed by the concierge with status `delivered`; the pair immediately goes to archive.

The bridge follows the same protocol with `by: user` for an answer and `by: telegram` for a delivered message. It
does not reject requests. A request is one Telegram message that opens a session; the user's reply to it (or
`#N text`) becomes the outbox answer, a late one included.

All entries are atomic (temporary file and rename), so incomplete files must not be read.
