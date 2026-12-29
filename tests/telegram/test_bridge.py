"""Offline tests of bin/artel-tg. No test contacts Telegram or starts claude, codex or agy: the Bot API is a fake
object and the responder process is a mock. Run through tests/telegram-smoke.sh."""
import contextlib
from datetime import datetime
from html.parser import HTMLParser
import importlib.util
from importlib.machinery import SourceFileLoader
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch

sys.dont_write_bytecode = True

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "bin/artel-tg"
loader = SourceFileLoader("artel_tg", str(SCRIPT))
tg = importlib.util.module_from_spec(importlib.util.spec_from_loader("artel_tg", loader))
loader.exec_module(tg)


class FakeTelegram:
    chat = "123"
    fetch_fail = False

    def __init__(self):
        self.calls = []
        self.counter = 1000
        self.fail_parse = False

    def call(self, method, data=None, **kwargs):
        self.calls.append((method, dict(data or {}), kwargs))
        if method == "getFile":
            return {"file_id": data["file_id"], "file_path": f"documents/{data['file_id']}.jpg"}
        if self.fail_parse and data and data.get("parse_mode"):
            self.fail_parse = False
            raise tg.ApiError(400, "Bad Request: can't parse entities")
        self.counter += 1
        return {"message_id": self.counter}

    def fetch(self, file_path, target, timeout=120):
        if self.fetch_fail:
            raise tg.ApiError(400, "Bad Request: file is too big")
        Path(target).parent.mkdir(parents=True, exist_ok=True)
        Path(target).write_bytes(b"x" * 2048)
        return Path(target)


class BalancedHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []

    def handle_starttag(self, tag, attrs):
        self.stack.append(tag)

    def handle_endtag(self, tag):
        assert self.stack.pop() == tag


def update(uid, mid, text="hello", reply=None, chat=123, quote=None, reply_text=None):
    message = {"message_id": mid, "chat": {"id": chat}, "text": text}
    if reply is not None:
        message["reply_to_message"] = {"message_id": reply}
        if reply_text is not None:
            message["reply_to_message"]["text"] = reply_text
    if quote is not None:
        message["quote"] = {"text": quote, "position": 0, "is_manual": True}
    return {"update_id": uid, "message": message}


class ProjectTest(unittest.TestCase):
    """A temporary project, an isolated environment and a module configured for them."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve() / "demo"
        self.ad = self.root / "agents"
        self.ad.mkdir(parents=True)
        # The tests may run inside an agent's environment: nothing of it may leak into the assertions.
        environment = patch.dict(os.environ, {"HOME": str(self.root.parent / "home")})
        environment.start()
        self.addCleanup(environment.stop)
        for key in list(os.environ):
            if key.startswith("ARTEL_") or key in ("CLAUDECODE", "CLAUDE_CODE_OAUTH_TOKEN", "CLAUDE_CODE_ENTRYPOINT",
                                                   "ENABLE_CLAUDEAI_MCP_SERVERS"):
                del os.environ[key]
        self.write_project_file("skills/super/SKILL.md")
        self.configure()
        log = patch.object(tg, "log")
        log.start()
        self.addCleanup(log.stop)

    def configure(self, bridge=None, agents=None):
        tg.configure(ad=self.ad, config={"artel": {"project": "demo",
                                                   "channel": {"telegram": {"bridge": bridge or {}}}},
                                         "agents": agents or {}})

    def write_project_file(self, relative):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("identity\n", encoding="utf-8")


class BridgeTest(ProjectTest):
    def setUp(self):
        super().setUp()
        self.store = tg.Store()
        self.api = FakeTelegram()
        self.reply = Mock()
        self.bridge = tg.Bridge(self.store, self.api, self.ad, self.reply)
        self.send = self.bridge.messenger.send

    def footer(self, number):
        return tg.say("footer", number=number)

    def test_markdown(self):
        result = tg.render(tg.markdown_runs("# Heading\n**bold** __strong__ *italic* _em_ `a<&>`\n- item\n* next\n```py\n<&>\n```\n| a | b |\n|---|---|\n[t](https://example.com/?a=1&b=2)\n<&> lonely_ a_b_c *open"))
        for fragment in ("<b>Heading</b>", "<b>bold</b>", "<b>strong</b>", "<i>italic</i>",
                         "<i>em</i>", "<code>a&lt;&amp;&gt;</code>", "• item", "• next",
                         "<pre>&lt;&amp;&gt;</pre>", "<pre>| a | b |", 'href="https://example.com/?a=1&amp;b=2"',
                         "&lt;&amp;&gt; lonely_ a_b_c *open"):
            self.assertIn(fragment, result)

    def test_long_messages_balanced_limit_footer_reply_chain(self):
        text = "**" + "🚀<&>" * 2500 + "**\n\n```\n" + "x" * 9000 + "\n```"
        number, last = self.send(text, agent="tgdev")
        calls = self.api.calls
        self.assertGreater(len(calls), 3)
        for _, params, _ in calls:
            self.assertLessEqual(tg.units(params["text"]), 4096)
            parser = BalancedHTML()
            parser.feed(params["text"])
            self.assertFalse(parser.stack)
        self.assertEqual(sum("— session" in c[1]["text"] for c in calls), 1)
        self.assertTrue(calls[-1][1]["text"].endswith("— session #1 · tgdev"))
        for call in calls[1:]:
            self.assertEqual(json.loads(call[1]["reply_parameters"])["message_id"], 1001)
        self.assertEqual(number, 1)
        self.assertEqual(last, self.store.sessions()["sessions"]["1"]["last_message_id"])

    def test_pre_keeps_multiline_block_after_chunking(self):
        self.send("```python\nfirst\n  second\n```\n\n| a | b |\n| 1 | 2 |")
        text = self.api.calls[-1][1]["text"]
        self.assertIn("<pre>first\n  second</pre>", text)
        self.assertIn("<pre>| a | b |\n| 1 | 2 |</pre>", text)

    def test_long_link_preserves_url_within_caption_limit(self):
        url = "https://example.com/?" + "a&" * 800
        self.send(f"[Link]({url})", photo=Path("fake.png"))
        for _, data, _ in self.api.calls:
            self.assertLessEqual(tg.units(data.get("caption", data.get("text", ""))), 1024)
        records = self.store.messages()
        reconstructed = "".join(record["text"] for record in records)
        self.assertIn(url, reconstructed)

    def test_replies_session_and_explicit_target(self):
        number, root = self.send("start", agent="analyst")
        _, second = self.send("continuation", session=number)
        self.assertEqual(json.loads(self.api.calls[-1][1]["reply_parameters"])["message_id"], root)
        self.send("answer", session=number, reply_to=root)
        self.assertEqual(json.loads(self.api.calls[-1][1]["reply_parameters"])["message_id"], root)
        self.send("reply infer", reply_to=second)
        self.assertEqual(self.store.sessions()["counter"], 1)

    def test_parse_error_plain_retry(self):
        self.api.fail_parse = True
        self.send("**Important** <&>")
        self.assertEqual(len(self.api.calls), 2)
        params = self.api.calls[-1][1]
        self.assertNotIn("parse_mode", params)
        self.assertIn("Important <&>", params["text"])
        self.assertNotIn("<b>", params["text"])

    def test_non_parse_error_not_retried(self):
        self.api.call = Mock(side_effect=tg.ApiError(400, "chat not found"))
        with self.assertRaises(tg.ApiError):
            self.send("test")
        self.assertEqual(self.api.call.call_count, 1)

    def test_photo_doc_caption_limit(self):
        self.send("**" + "photo " * 700 + "**", photo=Path("fake.png"))
        self.assertEqual(self.api.calls[0][0], "sendPhoto")
        self.assertLessEqual(tg.units(self.api.calls[0][1]["caption"]), 1024)
        self.assertEqual(self.api.calls[-1][0], "sendMessage")
        self.send("Document", doc=Path("fake.pdf"))
        self.assertEqual(self.api.calls[-1][0], "sendDocument")
        self.assertIn(self.footer(2), self.api.calls[-1][1]["caption"])

    def test_new_and_reply_routes(self):
        self.bridge.handle_update(update(1, 10))
        self.assertIn("1", self.bridge.queue)
        self.send("answer", session=1, reply_to=10)
        self.bridge.queue.clear()
        self.bridge.handle_update(update(2, 11, reply=1001))
        self.assertIn("1", self.bridge.queue)
        self.bridge.handle_update(update(3, 12, "new one"))
        self.assertIn("2", self.bridge.queue)
        self.assertEqual(len(self.store.messages()), 4)

    def test_album_without_reply_stays_in_one_session(self):
        def photo(update_id, message_id, caption=None):
            message = {"message_id": message_id, "chat": {"id": 123}, "media_group_id": "G1",
                       "photo": [{"file_id": f"P{message_id}", "file_size": 500}]}
            if caption:
                message["caption"] = caption
            return {"update_id": update_id, "message": message}
        self.bridge.handle_update(photo(1, 10, "three remarks"))
        self.bridge.handle_update(photo(2, 11))
        self.bridge.handle_update(photo(3, 12))
        self.assertEqual(list(self.bridge.queue), ["1"])
        job = self.bridge.queue["1"]
        self.assertEqual(job["ids"], [10, 11, 12])
        self.assertTrue(job["texts"][0].startswith("three remarks\n[File: "))
        self.assertEqual({m["session"] for m in self.store.messages()}, {1})
        # The responder waits for the rest of the album, then takes the whole job at once.
        self.bridge.start_responder()
        self.assertIn("1", self.bridge.queue)
        self.assertFalse(self.bridge.active)
        # A later photo outside the album still opens a new session.
        self.bridge.handle_update({"update_id": 4, "message": {"message_id": 13, "chat": {"id": 123},
                                   "photo": [{"file_id": "X", "file_size": 5}]}})
        self.assertIn("2", self.bridge.queue)

    def test_incoming_files_saved_and_named_in_text(self):
        message = {"message_id": 10, "chat": {"id": 123}, "caption": "screenshot",
                   "document": {"file_id": "AAA", "file_name": "shot one.png", "file_size": 2048}}
        self.bridge.handle_update({"update_id": 1, "message": message})
        target = self.store.path / "files" / "10-shot_one.png"
        self.assertTrue(target.exists())
        text = self.bridge.queue["1"]["texts"][0]
        self.assertTrue(text.startswith("screenshot\n[File: " + str(target)), text)
        self.assertIn("document · 2 KB", text)
        self.assertEqual(self.store.messages()[0]["files"], [str(target)])
        self.assertEqual([c[0] for c in self.api.calls], ["getFile"])
        # Photo without caption: largest size, extension from getFile, no name; still routed.
        photo = {"message_id": 11, "chat": {"id": 123}, "reply_to_message": {"message_id": 10},
                 "photo": [{"file_id": "S", "file_size": 10}, {"file_id": "L", "file_size": 500}]}
        self.bridge.handle_update({"update_id": 2, "message": photo})
        self.assertEqual(self.api.calls[-1][1]["file_id"], "L")
        self.assertTrue((self.store.path / "files" / "11-photo.jpg").exists())
        self.assertIn("replies to their own message (no. 10", self.bridge.queue["1"]["texts"][1])
        self.assertIn("]\n[File: ", self.bridge.queue["1"]["texts"][1])
        # Download failure degrades to text and the update is still acknowledged.
        self.api.fetch_fail = True
        self.bridge.process_batch([{"update_id": 3, "message": {"message_id": 12, "chat": {"id": 123}, "text": "more",
                                    "reply_to_message": {"message_id": 10},
                                    "document": {"file_id": "B", "file_name": "a.pdf", "file_size": 5}}}])
        self.assertEqual((self.store.path / "offset").read_text().strip(), "4")
        self.assertIn("was not downloaded: API 400", self.bridge.queue["1"]["texts"][2])
        self.assertNotIn("files", self.store.messages()[2])
        # Reprocessing a recorded update reuses the transcript text and does not download again.
        receipts = self.store.read("received.json", {})
        receipts["1"]["routed"] = False
        self.store.write("received.json", receipts)
        calls = len(self.api.calls)
        self.bridge.handle_update({"update_id": 1, "message": message})
        self.assertEqual(len(self.api.calls), calls)
        self.assertEqual(self.bridge.queue["1"]["texts"][0], text)

    def test_duplicate_update_is_idempotent(self):
        self.bridge.handle_update(update(1, 10))
        self.bridge.handle_update(update(1, 10))
        self.assertEqual(len(self.store.messages()), 1)
        self.assertEqual(self.store.sessions()["counter"], 1)
        self.assertEqual(self.bridge.queue["1"]["ids"], [10])

    def test_commands_skip_responder(self):
        self.bridge.handle_update(update(1, 10, "/help"))
        self.bridge.handle_update(update(2, 11, "/sessions"))
        self.assertFalse(self.bridge.queue)
        self.assertEqual(len(self.api.calls), 2)
        self.assertIn("#1", self.api.calls[-1][1]["text"])
        self.assertIn('"#N text"', self.api.calls[0][1]["text"])
        self.assertTrue(self.api.calls[0][1]["text"].endswith(self.footer(1) + " · bridge"))

    def request_file(self, rid="req-1", kind="request"):
        """A file-channel entry written by the same functions `artel ask` and `artel notify` use."""
        artel = tg.artel_cli()
        deadline = datetime(2020, 1, 1) if kind == "request" else None
        body = artel.compose_body("demo", "analyst", "Question", "Text of the question",
                                  "yes | no" if deadline else None, deadline, "no" if deadline else None)
        meta = {"id": rid, "type": kind, "agent": "analyst", "title": "Question",
                "options": "yes | no", "default": "no", "deadline": "2020-01-01T00:00:00+00:00"}
        path = self.ad / "channel/inbox" / f"{rid}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(artel.render_front(meta, artel.strip_html(body)), encoding="utf-8")
        return path

    def test_channel_delivery_pending_answer_outbox(self):
        self.request_file()
        self.bridge.deliver_channel()
        self.bridge.deliver_channel()
        self.assertEqual(len(self.api.calls), 1)
        text = self.api.calls[0][1]["text"]
        self.assertTrue(text.startswith("<b>Question</b>\n\nText of the question"), text)
        self.assertEqual(text.count("Options: yes | no"), 1)
        self.assertEqual(text.count("If there is no reply: no"), 1)
        self.assertNotIn("project demo", text)
        self.assertEqual(self.store.sessions()["sessions"]["1"]["pending_request_id"], "req-1")

        def reply(rid, status, text):
            path = self.ad / "channel/outbox" / f"{rid}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"---\nstatus: {status}\n---\n{text}")
        self.reply.side_effect = reply
        self.bridge.handle_update(update(1, 20, "yes", reply=1001))
        self.reply.assert_called_once_with("req-1", "answered", "yes")
        self.assertIn("yes", (self.ad / "channel/outbox/req-1.md").read_text())
        self.assertIsNone(self.store.sessions()["sessions"]["1"]["pending_request_id"])
        self.assertFalse(self.bridge.queue)

    def test_channel_notify_delivered_once_even_reply_retries(self):
        self.request_file(kind="message")
        self.reply.side_effect = [RuntimeError("transient"), None]
        self.bridge.deliver_channel()
        self.bridge.deliver_channel()
        self.assertEqual(len(self.api.calls), 1)
        self.assertEqual(self.reply.call_count, 2)
        self.reply.assert_called_with("req-1", "delivered")

    def test_existing_outbox_skipped(self):
        self.request_file()
        out = self.ad / "channel/outbox/req-1.md"
        out.parent.mkdir(parents=True)
        out.write_text("answered")
        self.bridge.deliver_channel()
        self.assertFalse(self.api.calls)

    def test_other_chat_barrier_never_acknowledged_or_stored(self):
        self.bridge.process_batch([update(10, 20), update(11, 21, "private", chat=999), update(12, 22)])
        self.assertEqual((self.store.path / "offset").read_text().strip(), "11")
        self.assertEqual(len(self.store.messages()), 2)
        self.assertNotIn("private", (self.store.path / "messages.jsonl").read_text())
        self.bridge.process_batch([update(11, 21, "private", chat=999), update(12, 22)])
        self.assertEqual((self.store.path / "offset").read_text().strip(), "11")
        self.assertEqual(len(self.store.messages()), 2)

    def test_route_failure_holds_offset(self):
        with patch.object(self.bridge, "handle_update", side_effect=[True, RuntimeError(), True]):
            self.bridge.process_batch([update(10, 20), update(11, 21), update(12, 22)])
        self.assertEqual((self.store.path / "offset").read_text().strip(), "11")

    def test_coalesce_and_recover_queue(self):
        self.bridge.handle_update(update(1, 10, "one"))
        self.bridge.handle_update(update(2, 11, "two", reply=10))
        texts = self.bridge.queue["1"]["texts"]
        self.assertEqual(texts[0], "one")
        self.assertTrue(texts[1].endswith("]\ntwo"))
        fresh = tg.Bridge(self.store, self.api, self.ad, self.reply)
        fresh.recover_queue()
        self.assertEqual(fresh.queue["1"]["ids"], [10, 11])
        self.assertEqual(fresh.queue["1"]["texts"], texts)

    def test_reply_context_names_author_and_text(self):
        self.send("Context of the analyst", agent="analyst")
        self.bridge.handle_update(update(1, 10, "answer", reply=1001))
        turn = self.bridge.queue["1"]["texts"][0]
        self.assertIn("replies to a message of agent analyst (no. 1001", turn)
        self.assertIn("Its text:\nContext of the analyst", turn)
        self.assertTrue(turn.endswith("]\nanswer"))
        self.assertEqual(self.store.messages()[-1]["text"], "answer")

    def test_quote_reaches_responder_and_survives_restart(self):
        self.send("First point.\nSecond point about the price.", agent="super")
        self.bridge.handle_update(update(1, 10, "why so expensive?", reply=1001,
                                         quote="Second point about the price."))
        turn = self.bridge.queue["1"]["texts"][0]
        self.assertIn('selected a quote the reply refers to: "Second point about the price."', turn)
        self.assertLess(turn.index("First point."), turn.index("selected a quote"))
        self.assertEqual(self.store.messages()[-1]["quote"], "Second point about the price.")
        fresh = tg.Bridge(self.store, self.api, self.ad, self.reply)
        fresh.recover_queue()
        self.assertEqual(fresh.queue["1"]["texts"], [turn])

    def test_reply_to_unknown_message_keeps_its_text(self):
        self.bridge.handle_update(update(1, 10, "and what is this?", reply=5, reply_text="Old message", quote="Old"))
        turn = self.bridge.queue["1"]["texts"][0]
        self.assertIn("no. 5, which is not in the bridge's sessions. Its text:\nOld message]", turn)
        self.assertIn('"Old"', turn)
        self.assertEqual(self.store.messages()[0]["reply_text"], "Old message")
        self.bridge.handle_update(update(2, 11, "and this?", reply=6))
        self.assertIn("no. 6; the bridge does not have its text", self.bridge.queue["2"]["texts"][0])

    def test_reply_to_own_responder_answer_is_only_identified(self):
        self.bridge.handle_update(update(1, 10, "question"))
        self.fake_responder({"result": "Start. " + "z" * 3000, "is_error": False}).poll.return_value = 0
        self.bridge.start_responder()
        self.bridge.check_responder()
        answer = self.store.messages()[-1]
        self.assertEqual((answer["via"], answer["model"], answer["effort"], answer["agent"]),
                         ("responder", "opus", "high", "super"))
        self.bridge.handle_update(update(2, 11, "clarify", reply=answer["message_id"]))
        turn = self.bridge.queue["1"]["texts"][0]
        self.assertIn("It is your answer in this session; its beginning:\nStart.", turn)
        self.assertIn("(in full: artel tg show 1)", turn)
        self.assertLess(len(turn), 900)

    def test_footer_shows_model_and_effort(self):
        self.send("without configuration", agent="analyst")
        self.assertTrue(self.api.calls[-1][1]["text"].endswith("— session #1 · analyst"))
        self.configure(agents={"analyst": {"model": "sonnet", "effort": "high"}, "bare": {}})
        self.send("from configuration", agent="analyst")
        self.assertTrue(self.api.calls[-1][1]["text"].endswith("— session #2 · analyst · sonnet · high"))
        self.assertEqual(self.store.messages()[-1]["model"], "sonnet")
        self.send("explicit", agent="analyst", model="opus", effort="low")
        self.assertTrue(self.api.calls[-1][1]["text"].endswith("— session #3 · analyst · opus · low"))
        self.send("model only", agent="analyst", model="opus")
        self.assertTrue(self.api.calls[-1][1]["text"].endswith("— session #4 · analyst · opus · high"))
        self.send("not in the configuration", agent="bare")
        self.assertTrue(self.api.calls[-1][1]["text"].endswith("— session #5 · bare"))
        self.bridge.handle_update(update(1, 10, "question"))
        self.fake_responder().poll.return_value = 0
        self.bridge.start_responder()
        self.bridge.check_responder()
        self.assertTrue(self.api.calls[-1][1]["text"].endswith("— session #6 · super · opus · high"))

    def test_direct_address_routes_to_session(self):
        self.bridge.handle_update(update(1, 10, "first"))
        self.bridge.handle_update(update(2, 11, "second"))
        self.bridge.queue.clear()
        self.bridge.handle_update(update(3, 12, "#1 continuing the first"))
        self.assertEqual(self.bridge.queue["1"]["texts"], ["continuing the first"])
        self.assertEqual(self.store.sessions()["counter"], 2)
        record = self.store.messages()[-1]
        self.assertEqual((record["session"], record["text"], record["direct"]), (1, "#1 continuing the first", True))
        for uid, text in ((4, "#2: with a colon"), (5, "#02\nfrom a new line"), (6, "  #2, comma")):
            self.bridge.handle_update(update(uid, 10 + uid, text))
        self.assertEqual(self.bridge.queue["2"]["texts"], ["with a colon", "from a new line", "comma"])
        # Not an address: no separator, or the number is not at the start.
        self.bridge.handle_update(update(7, 20, "#1abc not an address"))
        self.bridge.handle_update(update(8, 21, "look at #1 there"))
        self.assertEqual(self.store.sessions()["counter"], 4)
        self.assertEqual(self.bridge.queue["3"]["texts"], ["#1abc not an address"])
        # A reply wins over the prefix, which then stays part of the text.
        self.bridge.handle_update(update(9, 22, "#2 but this is a reply", reply=10))
        self.assertTrue(self.bridge.queue["1"]["texts"][-1].endswith("]\n#2 but this is a reply"))
        fresh = tg.Bridge(self.store, self.api, self.ad, self.reply)
        fresh.recover_queue()
        self.assertEqual(fresh.queue["2"]["texts"], ["second", "with a colon", "from a new line", "comma"])

    def test_direct_address_unknown_session_gets_hint_without_model(self):
        self.bridge.handle_update(update(1, 10, "#1 to myself"))
        self.bridge.handle_update(update(2, 11, "#77 hello"))
        self.assertFalse(self.bridge.queue)
        for call in self.api.calls:
            self.assertIn("the message was not passed to an agent", call[1]["text"])
            self.assertTrue(call[1]["text"].endswith("· bridge"))
        self.assertIn("There is no session #77", self.api.calls[-1][1]["text"])
        self.assertEqual(self.store.read("received.json", {})["2"]["kind"], "answered")
        fresh = tg.Bridge(self.store, self.api, self.ad, self.reply)
        fresh.recover_queue()
        self.assertFalse(fresh.queue)

    def test_direct_address_answers_pending_request(self):
        self.request_file()
        self.bridge.deliver_channel()
        self.bridge.handle_update(update(1, 20, "#1 yes"))
        self.reply.assert_called_once_with("req-1", "answered", "yes")
        self.assertFalse(self.bridge.queue)

    def test_bare_direct_address_answers_pending_request_with_a_placeholder(self):
        # an empty answer is refused by `artel channel reply`, and a refused update is redelivered forever
        self.request_file()
        self.bridge.deliver_channel()
        self.bridge.handle_update(update(1, 20, "#1"))
        self.reply.assert_called_once_with("req-1", "answered", tg.NO_TEXT)

    def test_new_model_session_on_agent_opened_session_gets_transcript_hint(self):
        self.send("Report for the day", agent="super")
        self.bridge.handle_update(update(1, 10, "#1 and in more detail?"))
        self.fake_responder()
        self.bridge.start_responder()
        self.assertIn("--session-id", self.launched_args)
        self.assertIn("The user's message: and in more detail?", self.launched_prompt)
        self.assertIn("The whole exchange: artel tg show 1", self.launched_prompt)
        self.bridge.finish_responder()
        self.bridge.handle_update(update(2, 11, "new topic"))
        self.bridge.start_responder()
        self.assertNotIn("The whole exchange", self.launched_prompt)
        self.bridge.finish_responder()

    def test_heartbeat(self):
        self.bridge.heartbeat()
        self.assertTrue((self.ad / "channel/bridge.alive").exists())

    def test_channel_reply_uses_stdin(self):
        with patch.object(tg.subprocess, "run") as run:
            tg.channel_reply("req-1", "answered", "$(secret) `literal`")
        args, kwargs = run.call_args
        self.assertEqual(kwargs["input"], "$(secret) `literal`")
        self.assertEqual(args[0][-2:], ["--text", "-"])
        self.assertEqual(args[0][:5], [sys.executable, str(tg.ARTEL), "channel", "reply", "req-1"])
        self.assertEqual(kwargs["env"]["ARTEL_AD"], str(self.ad))

    def test_channel_reply_deduplicates_archived_answer(self):
        path = self.ad / "channel/archive/req-1/outbox.md"
        path.parent.mkdir(parents=True)
        path.write_text("---\nstatus: answered\n---\nyes")
        with patch.object(tg.subprocess, "run") as run:
            tg.channel_reply("req-1", "answered", "yes")
        run.assert_not_called()

    def test_channel_reply_and_journal_through_the_real_artel_command(self):
        (self.ad / "config.yaml").write_text(json.dumps({"artel": {"project": "demo"}}))
        self.request_file("req-1")
        self.request_file("note-1", kind="message")
        # The stand-in reads the JSON config with or without PyYAML, and HOME is temporary here.
        with patch.dict(os.environ, {"PYTHONPATH": str(REPO / "tests/lib-no-pyyaml"), "PYTHONDONTWRITEBYTECODE": "1"}):
            tg.channel_reply("req-1", "answered", "$(secret) `literal`")
            tg.channel_reply("note-1", "delivered")
            self.bridge.journal("Responder session=1: harness error")
        answer = (self.ad / "channel/archive/req-1/outbox.md", self.ad / "channel/outbox/req-1.md")
        text = next(path for path in answer if path.exists()).read_text()
        self.assertIn("status: answered", text)
        self.assertIn("by: user", text)
        self.assertIn("$(secret) `literal`", text)
        delivered = (self.ad / "channel/archive/note-1/outbox.md").read_text()
        self.assertIn("status: delivered", delivered)
        self.assertIn("by: telegram", delivered)
        self.assertIn("· telegram · problem\nResponder session=1: harness error", (self.ad / "journal.md").read_text())

    def test_independent_heartbeat(self):
        with patch.object(tg, "ALIVE_INTERVAL", .01):
            thread = threading.Thread(target=self.bridge.keep_alive)
            thread.start()
            deadline = time.monotonic() + 1
            path = self.ad / "channel/bridge.alive"
            while not path.exists() and time.monotonic() < deadline:
                time.sleep(.01)
            self.bridge.stopping.set()
            thread.join(timeout=1)
            self.assertTrue(path.exists())
            self.assertFalse(thread.is_alive())

    def test_env_no_shell_execution(self):
        path = self.ad / "vars.env"
        path.write_text("export KEY='$(never-execute)'\nOTHER=example # comment\n")
        result = tg.read_env(path, {"OTHER": "existing"})
        self.assertEqual(result["KEY"], "$(never-execute)")
        self.assertEqual(result["OTHER"], "existing")

    def test_token_not_in_api_error(self):
        error = tg.ApiError(400, "failed https://api.telegram.org/bot123456:secret/method 123456:secret")
        self.assertNotIn("secret", tg.safe_error(error))

    def test_single_instance(self):
        with (self.store.path / "bridge.lock").open("a") as lock:
            tg.fcntl.flock(lock, tg.fcntl.LOCK_EX | tg.fcntl.LOCK_NB)
            with contextlib.redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(self.bridge.run(), 1)
        self.assertIn("already running", errors.getvalue())
        self.assertFalse((self.store.path / "bridge.pid").exists())

    def fake_responder(self, payload=None, returncode=0, raw=None, stderr=""):
        process = Mock()
        process.returncode = returncode
        process.poll.return_value = None
        process.pid = 987654

        def launch(args, **kwargs):
            self.launched_args = args
            self.launched_env = kwargs.get("env")
            self.launched_prompt = kwargs["stdin"].read().decode()
            body = raw if raw is not None else json.dumps(payload or {"result": "Answer", "is_error": False})
            kwargs["stdout"].write(body.encode())
            kwargs["stderr"].write(stderr.encode())
            return process
        mocked = patch.object(tg.subprocess, "Popen", side_effect=launch)
        mocked.start()
        self.addCleanup(mocked.stop)
        return process

    def run_turn(self, **fake):
        process = self.fake_responder(**fake)
        self.bridge.start_responder()
        process.poll.return_value = 0
        with patch.object(tg.subprocess, "run"):
            self.bridge.check_responder()
        return self.api.calls[-1][1]["text"]

    def session(self, number="1"):
        return self.store.sessions()["sessions"][number]

    def test_custom_role_prompt_and_reply_profile(self):
        identity = "skills/code-review/SKILL.md"
        self.configure(bridge={"roles": {"reviewer": {"identity": identity, "who": "the reviewer of the project"}}})
        for harness, model, payload in (
                ("agy", "gemini-4-hydrogen", {"status": "SUCCESS", "response": "Review", "conversation_id": "review-1"}),
                ("claude", "sonnet", {"result": "Review", "is_error": False})):
            profile = dict(harness=harness, model=model, effort="medium", role="reviewer")
            self.assertIn(identity, tg.new_prompt(profile))
            self.assertIn("you are the reviewer of the project", tg.new_prompt(profile))
            number, mid = self.send("Code review", agent="reviewer", new=True)
            with self.store.locked():
                data = self.store.sessions()
                data["sessions"][str(number)]["responder"] = profile
                data["sessions"][str(number)]["extra_field"] = "/review.json"
                self.store.write("sessions.json", data)
            self.bridge.handle_update(update(number, 10 + number, "1.1 answer", reply=mid))
            sent = self.run_turn(payload=payload)
            self.assertEqual(self.launched_args[0], harness)
            slug = model + "-medium" if harness == "agy" else model
            self.assertEqual(self.launched_args[self.launched_args.index("--model") + 1], slug)
            prompt = self.launched_args[1] if harness == "agy" else self.launched_prompt
            self.assertIn(identity, prompt)
            self.assertIn(f"session #{number}", prompt)
            self.assertEqual(self.launched_env["ARTEL_AGENT"], "reviewer")
            self.assertIn(f"reviewer · {model} · medium", sent)
            self.assertEqual(self.session(str(number))["extra_field"], "/review.json")

    def test_parse_directive(self):
        def parsed(text):
            profile, rest = tg.parse_directive(text)
            return profile and (profile["harness"], profile["model"], profile["effort"]), rest
        self.assertEqual(parsed("hello, how are you"), (None, "hello, how are you"))
        self.assertEqual(parsed("gpt write a review"), (("codex", "gpt-6.1-sol", "high"), "write a review"))
        self.assertEqual(parsed("/gemini xhigh: check"), (("agy", "gemini-4-hydrogen", "xhigh"), "check"))
        self.assertEqual(parsed("Gemini max\ntext"), (("agy", "gemini-4-hydrogen", "xhigh"), "text"))
        self.assertEqual(parsed("fable max — text"), (("claude", "fable", "max"), "text"))
        self.assertEqual(parsed("xhigh text"), (("claude", "opus", "xhigh"), "text"))
        self.assertEqual(parsed("low sonnet, text"), (("claude", "sonnet", "low"), "text"))
        self.assertEqual(parsed("opus ultra"), (("claude", "opus", "max"), ""))
        self.assertEqual(parsed("luna ultra x"), (("codex", "gpt-6-luna", "max"), "x"))
        self.assertEqual(parsed("gpt-6-astra ultra x"), (("codex", "gpt-6-astra", "ultra"), "x"))
        self.assertEqual(parsed("gemini-4-hydrogen-low x"), (("agy", "gemini-4-hydrogen", "low"), "x"))
        self.assertEqual(parsed("claude-opus-5-5 x"), (("claude", "claude-opus-5-5", "high"), "x"))
        # product names and ordinary words are not a choice of model (including a non-ASCII letter glued to a word)
        for text in ("Claude Code does not start", "codex prints an error", "gpté", "highlight this",
                     "gpt4free works?", "opusé"):
            self.assertEqual(parsed(text), (None, text))
        self.assertEqual(tg.default_profile(), {"harness": "claude", "model": "opus", "effort": "high", "role": "super"})

    def test_first_message_selects_codex_and_later_messages_resume(self):
        os.environ["CLAUDE_CODE_OAUTH_TOKEN"] = "secret"
        events = "\n".join(json.dumps(e) for e in (
            {"type": "thread.started", "thread_id": "thread-1"},
            {"type": "item.completed", "item": {"type": "agent_message", "text": "draft"}},
            {"type": "item.completed", "item": {"type": "command_execution", "text": "ls"}},
            {"type": "item.completed", "item": {"type": "agent_message", "text": "Answer of GPT"}},
            {"type": "turn.completed", "usage": {}}))
        self.bridge.handle_update(update(1, 10, "gpt xhigh write a review"))
        self.assertEqual(self.session()["responder"],
                         {"harness": "codex", "model": "gpt-6.1-sol", "effort": "xhigh", "role": "super"})
        sent = self.run_turn(raw=events)
        self.assertEqual(self.launched_args[:2], ["codex", "exec"])
        self.assertNotIn("resume", self.launched_args)
        self.assertEqual(self.launched_args[self.launched_args.index("-m") + 1], "gpt-6.1-sol")
        self.assertIn('model_reasoning_effort="xhigh"', self.launched_args)
        self.assertEqual(self.launched_args[-1], "-")
        self.assertIn("skills/super/SKILL.md", self.launched_prompt)
        self.assertIn("harness codex on model gpt-6.1-sol", self.launched_prompt)
        self.assertTrue(self.launched_prompt.endswith("The user's message: write a review"))
        self.assertEqual(self.launched_env["ARTEL_AGENT"], "super")
        self.assertNotIn("CLAUDE_CODE_OAUTH_TOKEN", self.launched_env)
        self.assertTrue(sent.startswith("Answer of GPT"))
        self.assertTrue(sent.endswith("— session #1 · super · gpt-6.1-sol · xhigh"))
        self.assertEqual(self.session()["model_session_id"], "thread-1")
        # the model of a started session cannot be changed: the words stay text
        self.bridge.handle_update(update(2, 11, "gemini thinks the same?", reply=10))
        self.run_turn(raw=events)
        self.assertEqual(self.launched_args[:4], ["codex", "exec", "resume", "thread-1"])
        self.assertNotIn("-C", self.launched_args)
        self.assertIn("gemini thinks the same?", self.launched_prompt)
        self.assertEqual(self.session()["responder"]["harness"], "codex")

    def test_first_message_selects_gemini(self):
        done = json.dumps({"conversation_id": "conv-1", "status": "SUCCESS", "response": "Answer of Gemini\n"})
        self.bridge.handle_update(update(1, 10, "/gemini max\ncheck"))
        sent = self.run_turn(raw="noise\n" + done + "\n")
        self.assertEqual(self.launched_args[0], "agy")
        self.assertTrue(self.launched_args[1].startswith("-p=This is a live session"))
        self.assertTrue(self.launched_args[1].endswith("The user's message: check"))
        self.assertIn(f"{tg.ROOT}/AGENTS.md", self.launched_args[1])
        self.assertEqual(self.launched_args[self.launched_args.index("--model") + 1], "gemini-4-hydrogen-xhigh")
        self.assertEqual(self.launched_args[self.launched_args.index("--add-dir") + 1], str(tg.ROOT))
        self.assertEqual(self.launched_prompt, "")
        self.assertTrue(sent.endswith("— session #1 · super · gemini-4-hydrogen · xhigh"))
        self.bridge.handle_update(update(2, 11, "go on", reply=10))
        self.run_turn(raw=done)
        self.assertEqual(self.launched_args[self.launched_args.index("--conversation") + 1], "conv-1")
        marker = "[The user replies to their own message"
        self.assertEqual(self.launched_args[1], "-p=The user's message (session #1): " + marker
                         + self.launched_args[1].split(marker, 1)[1])

    def test_agy_empty_success_and_error_are_failures(self):
        for raw in (json.dumps({"status": "SUCCESS", "response": ""}), json.dumps({"status": "ERROR", "error": "boom"}),
                    "garbage"):
            self.assertIsNone(tg.harness_result("agy", 0, raw)[0])
        answer, session, reason, detail = tg.harness_result(
            "agy", 1, json.dumps({"status": "ERROR", "error": "RESOURCE_EXHAUSTED: quota"}), "stderr tail")
        self.assertEqual((answer, reason), (None, "harness error"))
        self.assertTrue(tg.LIMIT.search(detail))
        # the refusal agy really gives on an exhausted weekly quota (exit code 3)
        real = json.dumps({"conversation_id": "c-7", "status": "ERROR", "response": "", "error":
                           "Individual quota reached. Please upgrade your subscription to increase your limits. Resets in 90h0m27s."})
        self.bridge.handle_update(update(1, 10, "gemini question"))
        sent = self.run_turn(raw=real, returncode=3)
        self.assertIn("Limit reached: gemini-4-hydrogen (Gemini)", sent)
        self.assertIn("<b>Service answer:</b> Individual quota reached.", sent)
        self.assertIn("Resets in 90h0m27s.", sent)
        self.assertEqual(self.session()["model_session_id"], "c-7")

    def test_choice_without_text_is_confirmed_without_model(self):
        self.bridge.handle_update(update(1, 10, "/gpt"))
        self.assertFalse(self.bridge.queue)
        confirmation = self.api.calls[-1][1]["text"]
        self.assertIn("Session #1 is open: super · gpt-6.1-sol · high", confirmation)
        self.assertTrue(confirmation.endswith("— session #1 · bridge"))
        self.assertEqual(self.store.read("received.json", {})["1"]["kind"], "answered")
        self.bridge.handle_update(update(2, 11, "sonnet is better?", reply=self.store.messages()[-1]["message_id"]))
        self.fake_responder(raw=json.dumps({"type": "thread.started", "thread_id": "t"}))
        self.bridge.start_responder()
        self.assertEqual(self.launched_args[:2], ["codex", "exec"])
        self.assertIn("sonnet is better?", self.launched_prompt)
        self.assertNotIn("The whole exchange", self.launched_prompt)
        with patch.object(tg.subprocess, "run"):
            self.bridge.finish_responder()

    def test_directive_survives_restart_and_duplicate_update(self):
        self.bridge.handle_update(update(1, 10, "gpt high question"))
        self.bridge.handle_update(update(1, 10, "gpt high question"))
        self.assertEqual(self.bridge.queue["1"]["texts"], ["question"])
        restarted = tg.Bridge(self.store, self.api, self.ad, self.reply)
        restarted.recover_queue()
        self.assertEqual(restarted.queue["1"]["texts"], ["question"])
        self.assertEqual(self.store.messages()[0]["text"], "gpt high question")

    def test_directive_not_parsed_in_answer_to_pending_request_or_commands(self):
        self.send("Question of an agent", agent="scout", pending_request="req-1")
        self.bridge.handle_update(update(1, 10, "gpt is better", reply=1001))
        self.reply.assert_called_with("req-1", "answered", "gpt is better")
        self.assertNotIn("responder", self.session())
        self.bridge.handle_update(update(2, 11, "/help"))
        self.assertNotIn("responder", self.session("2"))
        self.assertIn("gemini xhigh", self.api.calls[-1][1]["text"])
        self.bridge.handle_update(update(3, 12, "gemini hello", reply=11))
        self.assertEqual(self.session("2")["responder"]["harness"], "agy")

    def test_claude_limit_sends_notice_and_keeps_the_turn(self):
        (self.ad / "state").mkdir()
        (self.ad / "state/quota.json").write_text(json.dumps({
            "observed_now": "2026-12-04T14:00:25+01:00",
            "claude": {"windows": [{"name": "Current session (5 h)", "used_percent": 100, "resets": "2026-12-04 16:20"}]},
            "codex": {"live": {"rate_limits": {"primary": {"used_percent": 9, "window_minutes": 300, "resets_at": 1796397938},
                                               "secondary": {"used_percent": 3, "window_minutes": 10080, "resets_at": 1796898633}}}},
            "agy": {"quota": {"groups": [{"name": "Gemini Models", "buckets": [
                {"window": "weekly", "remaining_fraction": 0.0027, "reset_time": "2026-12-08T07:15:39Z"}]}]}}}))
        self.bridge.handle_update(update(1, 10, "important question"))
        sent = self.run_turn(payload={"is_error": True, "session_id": "x",
                                      "result": "You've hit your session limit · resets 4pm (Europe/London)"}, returncode=1)
        self.assertIn("Limit reached: opus (Claude)", sent)
        self.assertIn("<b>Service answer:</b> You've hit your session limit · resets 4pm", sent)
        self.assertIn("Current session (5 h): 100%, resets 12-04 16:20", sent)
        self.assertIn("<b>ChatGPT:</b> 5 h: 9%", sent)
        self.assertIn("<b>Gemini:</b> week: 100%", sent)
        self.assertIn("<code>gpt</code> or <code>gemini</code>", sent)
        self.assertNotIn("The responder failed", sent)
        self.assertTrue(sent.endswith("— session #1 · bridge"))
        self.assertEqual(self.store.read("received.json", {})["1"]["kind"], "answered")
        item = self.session()
        self.assertEqual((item["model_session_id"], item["unanswered"]), (None, ["important question"]))
        # after the reset a reply continues the session; the unanswered turn is handed over again
        self.bridge.handle_update(update(2, 11, "go on", reply=self.store.messages()[-1]["message_id"]))
        sent = self.run_turn()
        self.assertIn("--session-id", self.launched_args)
        self.assertIn("skills/super/SKILL.md", self.launched_prompt)
        self.assertIn("left without an answer", self.launched_prompt)
        self.assertIn("important question]", self.launched_prompt)
        self.assertIn("]\ngo on", self.launched_prompt)
        self.assertTrue(sent.endswith("— session #1 · super · opus · high"))
        self.assertNotIn("unanswered", self.session())
        self.assertTrue(self.session()["responder"]["started"])

    def test_limit_detected_for_codex_and_for_short_plain_answer(self):
        failed = "\n".join(json.dumps(e) for e in (
            {"type": "thread.started", "thread_id": "thread-9"},
            {"type": "error", "message": "You've hit your usage limit. Upgrade to Pro or try again at 3:45 PM."},
            {"type": "turn.failed", "error": {"message": "You've hit your usage limit."}}))
        self.bridge.handle_update(update(1, 10, "gpt question"))
        sent = self.run_turn(raw=failed, returncode=1)
        self.assertIn("Limit reached: gpt-6.1-sol (ChatGPT)", sent)
        self.assertIn("try again at 3:45 PM", sent)
        self.assertIn("<code>opus</code> or <code>gemini</code>", sent)
        self.assertEqual(self.session()["model_session_id"], "thread-9")
        self.bridge.handle_update(update(2, 11, "question"))
        sent = self.run_turn(payload={"is_error": False, "result": "You've hit your weekly limit · resets Dec 9"})
        self.assertIn("Limit reached: opus (Claude)", sent)
        self.assertIsNone(self.session("2")["model_session_id"])
        # an ordinary failure and an ordinary answer mentioning limits are not a limit notice
        self.bridge.handle_update(update(3, 12, "question"))
        self.assertIn("The responder failed",
                      self.run_turn(payload={"is_error": True, "result": "Context limit reached"}, returncode=1))
        self.bridge.handle_update(update(4, 13, "question"))
        self.assertTrue(self.run_turn(payload={"is_error": False, "result": "Gemini quota 100%, rate limit is near. " * 20})
                        .startswith("Gemini quota"))

    def test_unsent_answer_keeps_its_author(self):
        self.bridge.handle_update(update(1, 10, "gpt question"))
        self.fake_responder(raw=json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": "Answer"}}))
        self.bridge.start_responder()
        original = self.api.call
        self.api.call = Mock(side_effect=tg.ApiError(500, "temporary"))
        self.bridge.finish_responder()
        self.api.call = original
        self.bridge.retry_unsent()
        self.assertTrue(self.api.calls[-1][1]["text"].endswith("— session #1 · super · gpt-6.1-sol · high"))

    def test_quota_lines_tolerate_missing_cache(self):
        self.assertEqual(tg.quota_lines(self.ad), ({}, ""))
        self.assertIn("Limit reached", tg.limit_message("5", tg.default_profile(), "rate limit", self.ad))

    def test_responder_env_keeps_token_for_claude_only(self):
        auth = Path.home() / ".config/artel/auth.env"
        auth.parent.mkdir(parents=True)
        auth.write_text("export DEMO_PROVIDER_KEY='example'\n")
        os.environ.update({"CLAUDE_CODE_OAUTH_TOKEN": "secret", "CLAUDE_CODE_ENTRYPOINT": "x", "CLAUDECODE": "1"})
        self.configure(bridge={"env": {"DEMO_FLAG": 1}})
        with patch.object(tg, "CLI", tg.artel_cli()):
            env = tg.responder_env("super")
            other = tg.responder_env("super", "codex")
        self.assertEqual((env["CLAUDE_CODE_OAUTH_TOKEN"], env["ENABLE_CLAUDEAI_MCP_SERVERS"], env["ARTEL_AGENT"], env["CI"]),
                         ("secret", "false", "super", "1"))
        self.assertEqual((env["ARTEL_AD"], env["ARTEL_PROJECT"], env["DEMO_FLAG"], env["DEMO_PROVIDER_KEY"]),
                         (str(self.ad), "demo", "1", "example"))
        self.assertNotIn("CLAUDE_CODE_ENTRYPOINT", env)
        self.assertNotIn("CLAUDECODE", env)
        self.assertNotIn("CLAUDE_CODE_OAUTH_TOKEN", other)
        self.assertEqual(other["ARTEL_AGENT"], "super")

    def test_responder_claude_argv_mcp_config_and_extra_args(self):
        self.bridge.handle_update(update(1, 10, "one"))
        self.fake_responder()
        self.bridge.start_responder()
        self.assertEqual(self.launched_args[:2], ["claude", "-p"])
        self.assertIn("--strict-mcp-config", self.launched_args)
        self.assertNotIn("--mcp-config", self.launched_args)
        self.assertNotIn("--chrome", self.launched_args)
        self.bridge.finish_responder()
        self.configure(bridge={"mcp_config": "agents/mcp.json", "claude_args": ["--max-turns", 9]})
        args, piped = tg.harness_command(tg.default_profile(), "sid", False, "prompt")
        self.assertTrue(piped)
        self.assertIn("--strict-mcp-config", args)
        self.assertEqual(args[args.index("--mcp-config") + 1:][:2], ["agents/mcp.json", "--effort"])
        self.assertEqual(args[args.index("--max-turns") + 1], "9")
        self.assertEqual(args[-2:], ["--session-id", "sid"])

    def test_responder_new_resume_coalescing_and_quote(self):
        self.send("Source", agent="analyst")
        self.bridge.handle_update(update(1, 10, "one", reply=1001))
        self.bridge.handle_update(update(2, 11, "two", reply=10))
        process = self.fake_responder()
        self.bridge.start_responder()
        self.assertIn("--session-id", self.launched_args)
        self.assertIn("skills/super/SKILL.md", self.launched_prompt)
        self.assertEqual(self.launched_args[self.launched_args.index("--model") + 1], "opus")
        self.assertIn("a message of agent analyst (no. 1001", self.launched_prompt)
        self.assertIn("Source", self.launched_prompt)
        self.assertRegex(self.launched_prompt, r"(?s)\]\none\n\n\[The user replies to their own message.*\]\ntwo")
        self.bridge.start_responder()
        process.poll.return_value = 0
        self.bridge.check_responder()
        self.assertIsNone(self.bridge.active)
        self.assertEqual(json.loads(self.api.calls[-1][1]["reply_parameters"])["message_id"], 11)
        self.bridge.handle_update(update(3, 12, "more", reply=1001))
        process.poll.return_value = None
        self.bridge.start_responder()
        self.assertIn("--resume", self.launched_args)
        self.bridge.finish_responder()

    def test_responder_timeout_term_then_kill_and_error_reply(self):
        self.bridge.handle_update(update(1, 10))
        process = self.fake_responder()
        with patch.object(tg.os, "killpg") as kill, patch.object(tg.subprocess, "run") as run:
            self.bridge.start_responder()
            self.bridge.active["started"] -= tg.RESPONDER_TIMEOUT + 1
            self.bridge.check_responder()
            kill.assert_called_with(process.pid, tg.signal.SIGTERM)
            self.bridge.active["terminated"] -= tg.RESPONDER_KILL_GRACE + 1
            self.bridge.check_responder()
            kill.assert_called_with(process.pid, tg.signal.SIGKILL)
            process.poll.return_value = -9
            self.bridge.check_responder()
            self.assertIn("The responder failed", self.api.calls[-1][1]["text"])
            self.assertIn("timeout 20 min", self.api.calls[-1][1]["text"])
            self.assertTrue(run.called)

    def test_typing_while_responder_runs(self):
        self.bridge.handle_update(update(1, 10))
        self.fake_responder()
        self.bridge.start_responder()
        self.bridge.check_responder()
        self.assertEqual(self.api.calls[-1][0], "sendChatAction")
        self.bridge.finish_responder()

    def test_failed_result_and_empty_result(self):
        for index, result in enumerate(({"result": "", "is_error": False}, {"result": "sensitive detail", "is_error": True})):
            self.bridge.handle_update(update(index + 1, index + 10))
            self.fake_responder(result)
            with patch.object(tg.subprocess, "run"):
                self.bridge.start_responder()
                self.bridge.finish_responder()
            self.assertIn("The responder failed", self.api.calls[-1][1]["text"])
            self.assertNotIn("sensitive detail", self.api.calls[-1][1]["text"])
            self.assertTrue(self.api.calls[-1][1]["text"].endswith("· bridge"))

    def test_unsent_retry_preserves_later_turns(self):
        self.bridge.handle_update(update(1, 10, "first"))
        self.fake_responder()
        self.bridge.start_responder()
        self.bridge.handle_update(update(2, 11, "later", reply=10))
        original = self.api.call
        self.api.call = Mock(side_effect=tg.ApiError(500, "temporary"))
        self.bridge.finish_responder()
        self.assertIsNotNone(self.store.read("unsent.json", None))
        self.api.call = original
        self.bridge.retry_unsent()
        self.assertEqual(self.bridge.queue["1"]["ids"], [11])
        self.assertIsNone(self.store.read("unsent.json", None))

    def test_channel_recovers_delivery_checkpoint(self):
        self.request_file()
        self.bridge.deliver_channel()
        with self.store.locked():
            self.store.write("delivered.json", {})
        self.bridge.deliver_channel()
        self.assertEqual(len(self.api.calls), 1)

    def test_write_ahead_transaction_recovery(self):
        with self.store.locked():
            self.store.write("transaction.json", {"sessions": {"counter": 99, "sessions": {}}, "messages": ""})
        with self.store.locked():
            self.assertEqual(self.store.sessions()["counter"], 99)
            self.assertIsNone(self.store.read("transaction.json", None))

    def test_reject_cross_session_reply(self):
        self.send("one")
        self.send("two")
        with self.assertRaises(ValueError):
            self.send("crossed", session=1, reply_to=1002)

    def test_api_multipart_and_http_error(self):
        with patch.object(tg, "CREDENTIALS", ("fake", "123")):
            api = tg.Telegram()
        media = self.ad / "image.png"
        media.write_bytes(b"PNG data")
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.return_value = b'{"ok":true,"result":{"message_id":1}}'
        with patch.object(tg.urllib.request, "urlopen", return_value=response) as urlopen:
            self.assertEqual(api.call("sendPhoto", {"chat_id": "123"}, upload=("photo", media))["message_id"], 1)
        request = urlopen.call_args.args[0]
        self.assertIn(b'filename="image.png"', request.data)
        self.assertIn(b"PNG data", request.data)
        self.assertIn("multipart/form-data", request.headers["Content-type"])

    def test_real_process_single_instance_and_graceful_signal(self):
        # configure() with an explicit config reads no credentials, so a Telegram() that escaped the fake cannot exist.
        program = '''
import importlib.util, sys, time
from importlib.machinery import SourceFileLoader
loader = SourceFileLoader("artel_tg", sys.argv[1])
module = importlib.util.module_from_spec(importlib.util.spec_from_loader("artel_tg", loader))
loader.exec_module(module)
module.configure(ad=sys.argv[2], config={"artel": {"project": "demo"}})
class Fake:
    chat = "123"
    def call(self, method, data=None, **kwargs):
        if method not in ("getUpdates", "setMyCommands"):
            raise AssertionError("unexpected network action")
        time.sleep(.02)
        return []
module.Telegram = Fake
raise SystemExit(module.run_bridge())
'''
        args = [sys.executable, "-B", "-c", program, str(SCRIPT), str(self.ad)]
        process = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            deadline = time.monotonic() + 10
            alive = self.ad / "channel/bridge.alive"
            pid = self.ad / "channel/tg/bridge.pid"
            while not alive.exists() and time.monotonic() < deadline:
                time.sleep(.02)
            self.assertTrue(alive.exists())
            self.assertEqual(int(pid.read_text()), process.pid)
            second = subprocess.run(args, capture_output=True, timeout=10)
            self.assertEqual(second.returncode, 1)
            self.assertIn(b"already running", second.stderr)
            self.assertTrue(alive.exists())
            self.assertEqual(int(pid.read_text()), process.pid)
            process.send_signal(tg.signal.SIGHUP)
            self.assertEqual(process.wait(timeout=10), 0)
            self.assertFalse(alive.exists())
            self.assertFalse(pid.exists())
            self.assertIn("bridge-stop", (self.ad / "state/logs/telegram-bridge.log").read_text())
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()

    def test_article_nodes_and_images(self):
        nodes = tg.article_nodes("# Big\n## Small\n\n**bold** [link](https://example.com) <&>\n- one\n- two\n```py\nprint('<&>')\n```\n![image](https://example.com/image.png)\n![local](file.png)")
        self.assertEqual(nodes[0]["tag"], "h3")
        self.assertEqual(nodes[1]["tag"], "h4")
        self.assertEqual(nodes[3]["tag"], "ul")
        self.assertEqual(nodes[4], {"tag": "pre", "children": ["print('<&>')"]})
        encoded = json.dumps(nodes)
        self.assertIn('"tag": "b"', encoded)
        self.assertIn('"tag": "a"', encoded)
        self.assertIn('"tag": "img"', encoded)
        self.assertNotIn("file.png", encoded)

    def test_article_send_only_title_link_footer(self):
        with patch.object(tg.Telegraph, "publish", return_value="https://telegra.ph/test-01") as publish:
            self.send("Private body", article="Title")
        publish.assert_called_once_with("Title", "Private body")
        text = self.api.calls[0][1]["text"]
        self.assertIn("Title", text)
        self.assertIn("https://telegra.ph/test-01", text)
        self.assertIn("— session #1 · super", text)
        self.assertNotIn("Private body", text)

    def test_article_api_failure_does_not_send_telegram(self):
        with patch.object(tg.Telegraph, "publish", side_effect=tg.ApiError(400, "rejected")):
            with self.assertRaises(tg.ApiError):
                self.send("body", article="title")
        self.assertFalse(self.api.calls)

    def test_article_account_token_saved_outside_store(self):
        token_path = self.ad / "private/account.env"
        with patch.object(tg, "telegraph_env", return_value=token_path), patch.object(tg, "read_env", return_value={}), \
                patch.object(tg.Telegraph, "call", side_effect=[{"access_token": "fake-token"}, {"url": "https://telegra.ph/test-01"}]) as call:
            self.assertEqual(tg.Telegraph().publish("Title", "Body"), "https://telegra.ph/test-01")
        self.assertEqual(token_path.stat().st_mode & 0o777, 0o600)
        self.assertIn("ARTEL_TELEGRAPH_TOKEN=fake-token", token_path.read_text())
        self.assertEqual(call.call_args_list[1].args[0], "createPage")
        self.assertFalse((self.store.path / "account.env").exists())

    def test_article_size_and_title_validation(self):
        for title, body in (("", "body"), ("x" * 257, "body"), ("title", ""), ("title", "x" * 70000)):
            with self.assertRaises(ValueError):
                tg.Telegraph().publish(title, body)


class ProjectSettingsTest(ProjectTest):
    """What a project changes in artel.channel.telegram.bridge, and the English texts built from it."""

    def test_configure_responder_override(self):
        self.configure(bridge={"responder": {"harness": "codex", "model": "gpt-6-luna", "role": "partner",
                                             "unknown": "x"}})
        self.assertEqual(tg.default_profile(), {"harness": "codex", "model": "gpt-6-luna", "effort": "high",
                                                "role": "partner"})
        profile, rest = tg.parse_directive("low text")
        self.assertEqual((profile["harness"], profile["model"], profile["effort"], profile["role"], rest),
                         ("codex", "gpt-6-luna", "low", "partner", "text"))
        self.configure()
        self.assertEqual(tg.default_profile(), {"harness": "claude", "model": "opus", "effort": "high", "role": "super"})

    def test_configure_models_adds_and_removes_words(self):
        self.configure(bridge={"models": {"Quick": "claude/haiku", "sonnet": None}})
        profile, rest = tg.parse_directive("quick text")
        self.assertEqual((profile["harness"], profile["model"], rest), ("claude", "haiku", "text"))
        self.assertEqual(tg.parse_directive("sonnet text"), (None, "sonnet text"))
        self.assertIn("quick", tg.help_text())
        self.configure()
        self.assertEqual(tg.MODEL_WORDS, tg.DEFAULT_MODEL_WORDS)
        self.assertIn("sonnet", tg.MODEL_WORDS)
        self.assertNotIn("quick", tg.MODEL_WORDS)

    def test_configure_strings_override(self):
        self.configure(bridge={"strings": {"no_sessions": "Nothing here", "not_a_key": "ignored"}})
        self.assertEqual(tg.say("no_sessions"), "Nothing here")
        self.assertEqual(tg.session_list(tg.Store()), "Nothing here")
        self.assertNotIn("not_a_key", tg.STRINGS)
        self.configure(bridge={"strings": {"unknown_session": "No session {nummer}"}})
        self.assertEqual(tg.say("unknown_session", number=7), tg.DEFAULT_STRINGS["unknown_session"].format(number=7))
        self.configure()
        self.assertEqual(tg.say("no_sessions"), tg.DEFAULT_STRINGS["no_sessions"])

    def test_configure_timeout(self):
        self.assertEqual(tg.RESPONDER_TIMEOUT, 20 * 60)
        self.configure(bridge={"timeout": "5m"})
        self.assertEqual(tg.RESPONDER_TIMEOUT, 300)
        args, _ = tg.harness_command(dict(tg.default_profile(), harness="agy"), None, False, "prompt")
        self.assertEqual(args[args.index("--print-timeout") + 1], "300s")

    def test_identity_resolution_order(self):
        role = dict(tg.default_profile(), role="reviewer")
        who = "agent reviewer of project demo"
        self.assertEqual(tg.identity("reviewer"), (who, None))
        self.assertIn(f"you are {who}: ", tg.new_prompt(role))
        self.assertNotIn("act as in a live session of that identity", tg.new_prompt(role))
        self.write_project_file("agents/agent-reviewer.md")
        self.assertEqual(tg.identity("reviewer"), (who, "agents/agent-reviewer.md"))
        self.assertIn("read agents/agent-reviewer.md and act as", tg.new_prompt(role))
        self.write_project_file("skills/reviewer/SKILL.md")
        self.assertEqual(tg.identity("reviewer"), (who, "skills/reviewer/SKILL.md"))
        self.assertIn("read skills/reviewer/SKILL.md and act as", tg.new_prompt(role))
        self.write_project_file("agents/workers/reviewer/SKILL.md")
        self.assertEqual(tg.identity("reviewer"), ("worker reviewer of project demo", "agents/workers/reviewer/SKILL.md"))
        self.assertIn("read agents/workers/reviewer/SKILL.md and act as", tg.new_prompt(role))
        self.configure(bridge={"roles": {"reviewer": {"identity": "docs/reviewer.md", "who": "the reviewer"}}})
        self.assertEqual(tg.identity("reviewer"), ("the reviewer", "docs/reviewer.md"))
        self.assertIn("you are the reviewer: read docs/reviewer.md and act as", tg.new_prompt(role))

    def test_default_responder_is_the_manager_of_the_layout(self):
        self.assertEqual(tg.RESPONDER["role"], "super")   # setUp laid out skills/super: a project before workers
        self.write_project_file("agents/workers/artel/SKILL.md")
        self.configure()
        self.assertEqual(tg.RESPONDER["role"], "artel")
        self.assertEqual(tg.identity("artel"), ("worker artel of project demo", "agents/workers/artel/SKILL.md"))
        self.write_project_file("agents/workers/partner/SKILL.md")   # the user's own worker answers where it exists
        self.configure()
        self.assertEqual(tg.RESPONDER["role"], "partner")
        self.assertIn("read agents/workers/partner/SKILL.md and act as", tg.new_prompt())
        self.configure(bridge={"responder": {"role": "artel"}})
        self.assertEqual(tg.RESPONDER["role"], "artel")

    def test_channel_text_drops_title_and_project_lines(self):
        body = "Build is red\nproject demo · agent builder\n\nTwo tests fail.\nproject demo · agent builder"
        self.assertEqual(tg.channel_text({"title": "Build is red"}, body),
                         "**Build is red**\n\nTwo tests fail.\nproject demo · agent builder")
        self.assertEqual(tg.channel_text({"title": "Note"}, "\nOnly the body.\n"), "**Note**\n\nOnly the body.")
        self.assertEqual(tg.channel_text({}, "Body"), "**Message**\n\nBody")

    def test_bot_commands_menu_and_override(self):
        self.assertEqual([c["command"] for c in tg.bot_commands()],
                         ["opus", "fable", "sonnet", "gpt", "gemini", "sessions", "help"])
        self.assertEqual(tg.bot_commands()[0]["description"], tg.say("command_new", model="opus", provider="Claude"))
        self.configure(bridge={"models": {"fable": None}})
        self.assertNotIn("fable", [c["command"] for c in tg.bot_commands()])
        self.configure(bridge={"commands": ["Haiku", "missing", "terra"]})
        self.assertEqual([c["command"] for c in tg.bot_commands()], ["haiku", "terra", "sessions", "help"])

    def test_stamp_and_quota_keep_the_harness_wording(self):
        self.assertEqual(tg.stamp("Dec 30, 10am"), "Dec 30, 10am")
        self.assertEqual(tg.stamp("2026-12-04 16:20"), "12-04 16:20")
        (self.ad / "state").mkdir()
        (self.ad / "state/quota.json").write_text(json.dumps({
            "claude": {"windows": [{"name": "Current week", "used_percent": 40, "resets": "Dec 30, 10am"}]}}))
        self.assertEqual(tg.quota_lines(), ({"claude": "Current week: 40%, resets Dec 30, 10am"}, ""))

    def test_alternatives_and_limit_message(self):
        self.assertEqual(tg.alternatives("claude"), "`gpt` or `gemini`")
        self.assertEqual(tg.alternatives("codex"), "`opus` or `gemini`")
        self.assertEqual(tg.alternatives("agy"), "`opus` or `gpt`")
        text = tg.limit_message("7", tg.default_profile(), "noise\nusage limit reached, try later\n")
        for fragment in ("Limit reached: opus (Claude)", "Claude refused the request because of the subscription limit",
                         "kept in session #7", "continues the session on opus", "starts with `gpt` or `gemini`",
                         "- **Service answer:** usage limit reached, try later"):
            self.assertIn(fragment, text)
        self.assertNotIn("noise", text)


if __name__ == "__main__":
    unittest.main()
