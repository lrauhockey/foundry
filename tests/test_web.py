"""Browser tests for `foundry web`.

    python3 tests/test_web.py              run them
    SHOTS=/some/folder python3 tests/test_web.py     also save screenshots

Needs Playwright (see tests/requirements.txt). Everything happens in a temporary
folder: a stand-in for GitHub, a clone of it as "your foundry" and one project.
Your own project list and repos are never touched.
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    from playwright.sync_api import expect, sync_playwright
except ImportError:
    raise SystemExit("Playwright is missing: pip install -r tests/requirements.txt && playwright install chromium")

HERE = Path(__file__).resolve().parent.parent
ROLE = "factory/roles/reviewer-ui.md"
CONFLICT_NOTE = "Each choice covers the whole file."
SHOTS = os.environ.get("SHOTS")


def git(repo, *args):
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t", *args],
                   check=True, capture_output=True)


def commit(repo, message):
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", message)


def put_first(path, line):
    path.write_text(line + "\n" + path.read_text())


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class FakeClaude(BaseHTTPRequestHandler):
    """Stands in for the Claude API: rates the question, reads a file, then answers."""

    def log_message(self, *args):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.seen.append(body)
        message = {"id": "msg_1", "type": "message", "role": "assistant", "model": body["model"],
                   "content": [], "stop_reason": None, "stop_sequence": None,
                   "usage": {"input_tokens": 100, "output_tokens": 1}}
        if not body.get("stream"):  # the router
            message.update(stop_reason="end_turn", content=[{"type": "text", "text": '{"tier": "deep"}'}])
            return self.send("application/json", json.dumps(message))
        last = body["messages"][-1]["content"]
        if isinstance(last, str):  # a new question: ask to read a file first
            block = {"type": "tool_use", "id": "toolu_1", "name": "read_file", "input": {}}
            arguments = {"project": "my-app", "path": ROLE, "offset": 0}
            delta, stop = {"type": "input_json_delta", "partial_json": json.dumps(arguments)}, "tool_use"
        else:
            time.sleep(self.server.thinking)  # a model that is slow to start talking
            block = {"type": "text", "text": ""}
            delta, stop = {"type": "text_delta", "text": "One rule is <b>waiting</b>."}, "end_turn"
        events = [
            ("message_start", {"message": message}),
            ("content_block_start", {"index": 0, "content_block": block}),
            ("content_block_delta", {"index": 0, "delta": delta}),
            ("content_block_stop", {"index": 0}),
            ("message_delta", {"delta": {"stop_reason": stop, "stop_sequence": None}, "usage": {"output_tokens": 7}}),
            ("message_stop", {}),
        ]
        self.send("text/event-stream", "".join(
            f"event: {name}\ndata: {json.dumps({'type': name, **data})}\n\n" for name, data in events))

    def send(self, kind, text):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(text.encode())))
        self.end_headers()
        self.wfile.write(text.encode())


class WebTest(unittest.TestCase):
    key = "test-key"

    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()
        self.claude = ThreadingHTTPServer(("127.0.0.1", 0), FakeClaude)
        self.claude.seen = []
        self.claude.thinking = 0
        threading.Thread(target=self.claude.serve_forever, daemon=True).start()
        self.addCleanup(self.claude.server_close)
        self.addCleanup(self.claude.shutdown)
        # A made-up key and a local address: no real API calls.
        env = {**os.environ, "FOUNDRY_HOME": str(self.tmp / "home"), "CLAUDE_API_KEY": self.key,
               "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{self.claude.server_port}"}
        env.pop("ANTHROPIC_AUTH_TOKEN", None)
        env.update(FOUNDRY_WEB_HOST="mac.example.ts.net:8444", FOUNDRY_WEB_USER="me@example.com")

        # "GitHub", and your clone of it.
        self.github = self.tmp / "github"
        ignore = shutil.ignore_patterns("__pycache__", ".DS_Store")
        for name in ("bin", "web", "kit"):
            shutil.copytree(HERE / name, self.github / name, ignore=ignore)
        for name in ("install.sh", "VERSION", "repo-state.txt", ".gitignore"):
            shutil.copy(HERE / name, self.github / name)
        git(self.github, "init", "-q", "-b", "main")
        commit(self.github, "v1")
        self.foundry = self.tmp / "foundry"
        subprocess.run(["git", "clone", "-q", str(self.github), str(self.foundry)], check=True)

        self.app = self.tmp / "my-app"
        self.app.mkdir()
        git(self.app, "init", "-q", "-b", "main")
        subprocess.run([str(self.foundry / "install.sh"), str(self.app)], check=True, capture_output=True, env=env)
        commit(self.app, "factory")
        # Start each test with an empty list, so adding is tested too.
        (self.tmp / "home" / "projects.json").unlink()

        port = free_port()
        server = subprocess.Popen([sys.executable, str(self.foundry / "bin" / "foundry"), "web", "--port", str(port)],
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
        self.addCleanup(server.communicate)
        self.addCleanup(server.terminate)
        self.assertIn("foundry web:", server.stdout.readline())
        self.url = f"http://127.0.0.1:{port}"

        self.page = self.browser.new_page(viewport={"width": 1280, "height": 900})
        self.addCleanup(self.page.close)
        self.problems = []
        # Script errors and anything the page's security policy blocks.
        self.page.on("pageerror", lambda error: self.problems.append(str(error)))
        self.page.on("console", lambda m: m.type == "error" and self.problems.append(m.text))
        self.addCleanup(lambda: self.assertEqual(self.problems, []))

    # --- helpers -------------------------------------------------------------

    def release(self, change):
        change(self.github / "kit")
        commit(self.github, "release")

    def open_page(self):
        self.page.goto(self.url)
        expect(self.page.locator("#foundry")).to_contain_text((HERE / "VERSION").read_text().strip())

    def add_project(self):
        self.page.fill("#path", str(self.app))
        self.page.click("#add")
        expect(self.row()).to_be_visible()

    def row(self):
        return self.page.locator("#projects tr", has_text="my-app")

    def shot(self, name):
        if SHOTS:
            Path(SHOTS).mkdir(parents=True, exist_ok=True)
            self.page.screenshot(path=str(Path(SHOTS) / f"{name}.png"), full_page=True)

    def make_conflict(self):
        put_first(self.app / ROLE, "- my own rule")
        commit(self.app, "local rule")
        self.release(lambda kit: put_first(kit / ROLE, "- the kit's rule"))

    def review(self):
        self.open_page()
        self.add_project()
        self.row().get_by_role("button", name="Review update").click()
        expect(self.page.locator("#review")).to_be_visible()

    # --- notes ---------------------------------------------------------------

    def test_conflict_note_explains_both_choices(self):
        self.make_conflict()
        self.review()
        note = self.page.locator("#reviewWarnings")
        expect(note).to_contain_text(CONFLICT_NOTE)
        expect(note).to_contain_text("Keep mine drops all the kit's changes to it")
        expect(note).to_contain_text("you won't be asked about them again")
        expect(note).to_contain_text("Take the kit's drops all your changes to it")
        expect(self.page.get_by_text(CONFLICT_NOTE)).to_be_visible()
        expect(self.row()).to_contain_text("1 conflict")
        expect(self.page.locator("#read")).to_be_disabled()
        expect(self.page.locator("#apply")).to_be_disabled()
        self.shot("conflict-note")

    def test_keep_mine_clears_the_note_and_keeps_the_file(self):
        self.make_conflict()
        self.review()
        before = (self.app / ROLE).read_text()
        self.page.get_by_role("button", name="Keep mine").click()
        expect(self.page.locator("#reviewWarnings")).not_to_contain_text(CONFLICT_NOTE)
        expect(self.page.locator("#changes")).to_contain_text(f"keep     {ROLE}  (your version, as asked)")
        self.page.check("#read")
        self.page.click("#apply")
        expect(self.page.locator("#message")).to_contain_text("Updated my-app")
        self.assertEqual((self.app / ROLE).read_text(), before)

    def test_take_the_kits_replaces_the_whole_file(self):
        self.make_conflict()
        self.review()
        self.page.get_by_role("button", name="Take the kit's").click()
        expect(self.page.locator("#reviewWarnings")).not_to_contain_text(CONFLICT_NOTE)
        self.page.check("#read")
        self.page.click("#apply")
        expect(self.page.locator("#message")).to_contain_text("Updated my-app")
        self.assertEqual((self.app / ROLE).read_text(), (self.github / "kit" / ROLE).read_text())

    def test_no_conflict_no_note_and_apply_needs_the_tick(self):
        self.release(lambda kit: put_first(kit / ROLE, "- the kit's rule"))
        self.review()
        expect(self.page.locator("#reviewWarnings")).not_to_contain_text(CONFLICT_NOTE)
        expect(self.page.locator("#diff")).to_contain_text("+- the kit's rule")
        expect(self.page.locator("#apply")).to_be_disabled()
        self.page.check("#read")
        expect(self.page.locator("#apply")).to_be_enabled()
        self.page.click("#apply")
        message = self.page.locator("#message")
        expect(message).to_contain_text("review with git diff")
        expect(message).to_contain_text("Start a new agent session")
        expect(self.row()).to_contain_text("Up to date")
        expect(self.row()).to_contain_text("uncommitted factory files")
        self.assertIn("- the kit's rule", (self.app / ROLE).read_text())
        self.shot("updated")

    def test_rule_on_trial_is_noted(self):
        record = self.app / "factory" / "improvements" / "001-a-rule.md"
        record.write_text("status: applied\ntarget: factory/roles/builder.md\n")
        commit(self.app, "rule on trial")
        self.release(lambda kit: put_first(kit / ROLE, "- the kit's rule"))
        self.review()
        expect(self.page.locator("#reviewWarnings")).to_contain_text("001-a-rule is still on trial")

    # --- managing ------------------------------------------------------------

    def test_add_adopt_and_remove(self):
        shutil.rmtree(self.app / "factory" / ".foundry")
        commit(self.app, "as installed before the record existed")
        self.open_page()
        expect(self.page.locator("#projects")).to_contain_text("No projects yet")
        self.add_project()
        expect(self.row()).to_contain_text("Not adopted")
        self.row().get_by_role("button", name="Adopt").click()
        expect(self.page.locator("#message")).to_contain_text("Commit factory/.foundry/")
        self.assertTrue((self.app / "factory" / ".foundry" / "lock.json").is_file())
        self.row().get_by_role("button", name="Remove").click()
        expect(self.page.locator("#projects")).to_contain_text("No projects yet")

    def test_adding_a_folder_without_a_factory_says_why(self):
        self.open_page()
        self.page.fill("#path", str(self.tmp))
        self.page.click("#add")
        expect(self.page.locator("#message")).to_contain_text("has no factory")

    def test_pull_from_github(self):
        self.release(lambda kit: put_first(kit / ROLE, "- the kit's rule"))
        self.open_page()  # loading the page fetches
        expect(self.page.locator("#sync")).to_contain_text("1 commits behind GitHub")
        self.page.click("#pull")
        expect(self.page.locator("#message")).to_contain_text("Pulled from GitHub")
        expect(self.page.locator("#sync")).to_contain_text("up to date with GitHub")
        expect(self.page.locator("#pull")).to_be_disabled()
        self.assertIn("- the kit's rule", (self.foundry / "kit" / ROLE).read_text())

    def test_on_a_phone_everything_stays_on_screen(self):
        self.make_conflict()
        self.page.set_viewport_size({"width": 390, "height": 844})
        self.open_page()
        self.add_project()
        for name in ("Review update", "Remove"):
            box = self.row().get_by_role("button", name=name).bounding_box()
            self.assertLessEqual(box["x"] + box["width"], 390, name)
        self.shot("phone")

    # --- jobs: which tool is doing what ------------------------------------------

    def make_job(self, name, state, events):
        folder = self.app / "factory" / "jobs" / name
        folder.mkdir(parents=True)
        (folder / "job.json").write_text(json.dumps(state))
        (folder / "activity.jsonl").write_text(
            "".join(json.dumps({"ts": f"2026-12-09T10:0{i}:00Z", "role": r, "tool": t, "event": e, "note": n}) + "\n"
                    for i, (r, t, e, n) in enumerate(events)))

    def test_jobs_tab_shows_which_tool_is_doing_what(self):
        self.make_job("002-footer", {
            "feature": "Add a footer", "runtime": "claude-code", "stage": "review", "round": 1,
            "reviews": {"security": "PASS", "code": "pending", "code@antigravity": "CHANGES"},
            "reviewer_tools": {"security": "claude-code", "code": "claude-code", "code@antigravity": "antigravity:gemini-4-neon-high"},
            "review_fallbacks": []},
            [("builder", "claude-code", "start", ""), ("builder", "claude-code", "end", "READY"),
             ("reviewer-security", "claude-code", "start", ""), ("reviewer-security", "claude-code", "end", "PASS"),
             ("reviewer-code", "antigravity", "start", "round 1, from another tool")])
        self.make_job("001-header", {
            "feature": "<img src=x onerror=alert(1)>", "runtime": "claude-code", "stage": "merged", "round": 1,
            "reviews": {"code": "PASS"}, "reviewer_tools": {"code": "claude-code"}, "review_fallbacks": ["code"]},
            [("reviewer-code", "antigravity", "start", ""), ("reviewer-code", "antigravity", "fail", "agy is not installed"),
             ("reviewer-code", "claude-code", "fallback", "agy is not installed")])
        self.open_page()
        self.add_project()
        self.page.click("#tabJobs")
        jobs = self.page.locator("#jobs")
        running = jobs.locator(".job", has_text="002-footer")
        expect(running.locator(".doing")).to_contain_text("reviewer-code")
        expect(running.locator(".doing")).to_contain_text("in antigravity")
        expect(running).to_contain_text("code: pending · claude-code")
        expect(running).to_contain_text("code@antigravity: CHANGES · antigravity:gemini-4-neon-high")  # a panel member
        expect(running).to_contain_text("security: PASS · claude-code")
        expect(self.page.locator("#tabJobs")).to_have_text("Jobs (1 running)")
        done = jobs.locator(".job", has_text="001-header")
        expect(done.locator(".doing")).to_have_count(0)
        expect(done).to_contain_text("(fell back)")
        expect(done).to_contain_text("fail")
        expect(done).to_contain_text("agy is not installed")
        expect(jobs).to_contain_text("<img src=x onerror=alert(1)>")  # shown as text
        self.assertEqual(jobs.locator("img").count(), 0)
        self.shot("jobs")

    def test_jobs_tab_follows_a_job_without_reloading(self):
        self.open_page()
        self.add_project()
        self.page.click("#tabJobs")
        expect(self.page.locator("#jobs")).to_contain_text("No jobs yet")
        self.make_job("003-new", {"stage": "build", "runtime": "codex"}, [("builder", "codex", "start", "")])
        expect(self.page.locator("#jobs")).to_contain_text("003-new", timeout=10000)
        expect(self.page.locator("#jobs .doing")).to_contain_text("in codex")

    # --- reaching it ---------------------------------------------------------

    def status(self, **headers):
        request = urllib.request.Request(self.url, headers={k.replace("_", "-"): v for k, v in headers.items()})
        try:
            with urllib.request.urlopen(request) as reply:
                return reply.status
        except urllib.error.HTTPError as refused:
            return refused.code

    def test_over_tailscale_only_the_named_sign_in(self):
        me = {"Host": "mac.example.ts.net:8444", "X_Forwarded_For": "100.1.1.1",
              "Tailscale_User_Login": "me@example.com"}
        self.assertEqual(self.status(), 200)
        self.assertEqual(self.status(**me), 200)
        self.assertEqual(self.status(**{**me, "Tailscale_User_Login": "someone@example.com"}), 403)
        self.assertEqual(self.status(Host=me["Host"], X_Forwarded_For="100.1.1.1"), 403)
        # Claiming to be local through the proxy doesn't skip the sign-in.
        self.assertEqual(self.status(Host=self.url[7:], X_Forwarded_For="100.1.1.1"), 403)
        self.assertEqual(self.status(Host="evil.example.com"), 403)

    # --- chat ----------------------------------------------------------------

    def ask(self, question):
        self.page.fill("#question", question)
        self.page.press("#question", "Enter")
        expect(self.page.locator("#ask")).to_be_enabled()

    def test_chat_reads_the_project_and_answers(self):
        self.open_page()
        self.add_project()
        self.page.get_by_role("tab", name="Chat").click()
        expect(self.page.locator("#projects")).to_be_hidden()
        self.ask("What is waiting?")
        log = self.page.locator("#log")
        expect(log).to_contain_text("claude-opus-5-5  ·  deep question")
        expect(log).to_contain_text(f"read: read_file my-app {ROLE}")
        expect(log).to_contain_text("One rule is <b>waiting</b>.")  # shown as text, not HTML
        expect(log).to_contain_text("tokens in")
        self.shot("chat")
        result = self.claude.seen[2]["messages"][-1]["content"][0]
        self.assertFalse(result["is_error"])
        self.assertEqual(result["content"], (self.app / ROLE).read_text())
        used = (self.tmp / "home" / "chat-usage.jsonl").read_text().splitlines()
        self.assertEqual([json.loads(u)["model"] for u in used],
                         ["claude-haiku-5-5", "claude-opus-5-5", "claude-opus-5-5"])

        self.ask("And then?")  # the earlier turns go with it
        self.assertEqual([m["role"] for m in self.claude.seen[4]["messages"]], ["user", "assistant", "user"])
        self.page.click("#clear")
        expect(log).to_be_empty()

    def test_an_answer_survives_a_dropped_connection(self):
        self.claude.thinking = 3
        self.open_page()
        self.add_project()
        self.page.get_by_role("tab", name="Chat").click()
        self.page.fill("#question", "What is waiting?")
        self.page.press("#question", "Enter")
        log = self.page.locator("#log")
        expect(log).to_contain_text("read: read_file")
        self.page.context.set_offline(True)  # the phone loses signal
        expect(log).to_contain_text("reconnecting")
        self.page.wait_for_timeout(4000)  # the answer is finished meanwhile
        self.page.context.set_offline(False)
        expect(log).to_contain_text("One rule is <b>waiting</b>.")
        expect(log).to_contain_text("tokens in")
        expect(log).not_to_contain_text("reconnecting")
        # The browser itself reports the requests that failed while offline.
        self.problems[:] = [p for p in self.problems if "ERR_INTERNET_DISCONNECTED" not in p]


class ChatWithoutKeyTest(WebTest):
    key = ""

    def test_says_how_to_add_the_key(self):
        self.open_page()
        self.page.get_by_role("tab", name="Chat").click()
        self.page.fill("#question", "Anything?")
        self.page.click("#ask")
        expect(self.page.locator("#log")).to_contain_text("Add CLAUDE_API_KEY")
        expect(self.page.locator("#question")).to_have_value("Anything?")  # kept to retry
        self.assertEqual(self.claude.seen, [])


# Only its own test; the others have already run with a key.
for name in [n for n in vars(WebTest) if n.startswith("test_")]:
    setattr(ChatWithoutKeyTest, name, None)


class ChatReadsOnlyTest(unittest.TestCase):
    """What the model's tools can reach."""

    def test_nothing_outside_the_factory_folders(self):
        sys.path.insert(0, str(HERE / "web"))
        import chat

        class Stop(Exception):
            pass

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve() / "app"
            (repo / "factory").mkdir(parents=True)
            (repo / "factory" / "notes.md").write_text("fine")
            (repo / "factory" / ".env").write_text("SECRET=1")
            (repo / ".env").write_text("SECRET=2")
            (repo / "app.py").write_text("SECRET = 3")
            (Path(tmp) / "outside").write_text("SECRET=4")
            (repo / "factory" / "link.md").symlink_to(Path(tmp) / "outside")
            foundry = type("F", (), {"HOME": repo / "none", "Stop": Stop, "Path": Path,
                                     "projects": staticmethod(lambda: [str(repo)])})
            data = chat.Data(foundry, True, threading.Lock())
            self.assertEqual(data.list_files("app"), "factory/notes.md")
            self.assertEqual(data.search("app", "SECRET"), "no matches")
            for path in (".env", "factory/.env", "app.py", "factory/link.md", "factory/../app.py",
                         "../outside", str(Path(tmp) / "outside")):
                with self.assertRaises(Stop, msg=path):
                    data.read_file("app", path, 0)
            with self.assertRaises(Stop):
                data.read_file("elsewhere", "factory/notes.md", 0)
            records = repo / "factory" / "improvements"
            records.mkdir()
            for name, status in (("001-a", "proposed"), ("002-b", "applied"), ("003-c", "proposed")):
                (records / f"{name}.md").write_text(f"status: {status}\n")
            self.assertEqual(data.improvements(str(repo))["proposed"],
                             {"count": 2, "records": ["001-a", "003-c"]})


if __name__ == "__main__":
    unittest.main(verbosity=2)
