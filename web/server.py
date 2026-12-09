"""HTTP layer for `foundry web`. All the work is done by bin/foundry.

This page can rewrite the instructions your agents run, so it listens on this
machine only, answers only to its own host name (no DNS rebinding), and takes
API calls only with the token written into the page it served. Through
`tailscale serve` it answers only the one sign-in named in .env.
"""
import json
import secrets
import sys
import threading
from contextlib import nullcontext
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

PAGE = Path(__file__).with_name("index.html")
sys.path.insert(0, str(PAGE.parent))
import chat  # noqa: E402
import config  # noqa: E402


def serve(foundry, port):
    token = secrets.token_urlsafe(24)
    busy = threading.Lock()  # one git operation at a time
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    remote = config.tailnet()

    def allowed(headers):
        host = headers.get("Host", "").lower()
        # A proxy adds X-Forwarded-For. Judge those by sign-in, whatever Host they claim:
        # Tailscale sets Tailscale-User-Login itself and drops any the caller sent.
        if headers.get("X-Forwarded-For") is None:
            return host in hosts
        return remote is not None and (host, headers.get("Tailscale-User-Login", "").lower()) == remote

    # Answers are worked out here and collected by the page in short requests, so a
    # phone that locks or loses signal picks up where it left off.
    answers = {}

    def ask(body):
        job = {"events": [], "done": False, "stop": False}
        number = secrets.token_urlsafe(8)
        answers[number] = job
        for old in list(answers)[:-20]:
            answers.pop(old)["stop"] = True

        def work():
            events = chat.answer(foundry, busy, body)
            try:
                for event in events:
                    job["events"].append(event)
                    if job["stop"]:
                        break
            except Exception as why:
                job["events"].append({"type": "error", "text": f"{type(why).__name__}: {why}"})
            finally:
                events.close()
                job["done"] = True

        threading.Thread(target=work, daemon=True).start()
        return {"id": number}

    def job_for(body):
        if body.get("id") not in answers:
            raise foundry.Stop("that answer is gone (was the server restarted?). Ask again.")
        return answers[body["id"]]

    def collect(body):
        job = job_for(body)
        done = job["done"]  # read first, so a last event can't be missed
        return {"events": job["events"][int(body.get("from", 0)):], "done": done}

    chat_posts = {
        "/api/chat": ask,
        "/api/chat/events": collect,
        "/api/chat/stop": lambda body: job_for(body).update(stop=True),
    }

    def listed(path):
        if path not in foundry.projects():
            raise foundry.Stop("that project isn't on your list")
        return foundry.find_repo(path)

    def source(body, fetch=False):
        return foundry.open_source(local=body.get("source") == "local", fetch=fetch)

    def state(query):
        data = {"source": query.get("source", "github"), "error": None}
        try:
            current = source(data, fetch=query.get("fetch") == "1")
        except foundry.Stop as why:
            current, data["error"] = None, str(why)
        data["foundry"] = foundry.foundry_status()
        data["projects"] = [foundry.project_status(p, current) for p in foundry.projects()]
        return data

    def jobs(query):
        return [{"path": p, "name": Path(p).name, "jobs": foundry.project_jobs(p)} for p in foundry.projects()]

    def preview(body):
        repo = listed(body["path"])
        info = foundry.preview(repo, source(body), body.get("keep", []), body.get("take", []))
        writes = info.pop("writes")
        return {**info, "diff": foundry.diff_text(repo, writes), "trial": foundry.on_trial(repo)}

    def apply(body):
        repo = listed(body["path"])
        current = source(body)
        info = foundry.preview(repo, current, body.get("keep", []), body.get("take", []))
        if info["conflicts"]:
            raise foundry.Stop("settle every conflict first")
        if info["digest"] != body.get("digest"):
            raise foundry.Stop("something changed since you reviewed it. Review it again.")
        foundry.apply_update(repo, current, info["writes"])
        return {"changed": len(info["writes"])}

    def adopt(body):
        repo = listed(body["path"])
        if foundry.load_lock(repo):
            raise foundry.Stop(f"{repo.name} is already adopted")
        version, commit, unsure = foundry.adopt(repo)
        return {"version": version, "commit": commit[:7], "local": unsure}

    def add(body):
        path = body.get("path", "").strip()
        if not path:
            raise foundry.Stop("give the project's folder")
        return {"path": str(foundry.add_project(Path(path).expanduser()))}

    posts = {
        "/api/preview": preview,
        "/api/apply": apply,
        "/api/adopt": adopt,
        "/api/add": add,
        "/api/remove": lambda body: foundry.remove_project(body["path"]),
        "/api/pull": lambda body: foundry.pull_foundry(),
    }

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, status, kind, body, extra=()):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            for name, value in extra:
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(body)

        def reply(self, status, data=None, error=None):
            body = {"success": error is None, "data": data, "error": error}
            self.send(status, "application/json", json.dumps(body).encode())

        def api(self, work, argument, lock=busy):
            if not secrets.compare_digest(self.headers.get("X-Foundry-Token", ""), token):
                return self.reply(403, error="reload the page")
            try:
                with lock:
                    data = work(argument)
            except foundry.Stop as why:
                return self.reply(200, error=str(why))
            except Exception as why:  # a broken project must not kill the page
                return self.reply(500, error=f"{type(why).__name__}: {why}")
            self.reply(200, data)

        def do_GET(self):
            if not allowed(self.headers):
                return self.reply(403, error="not allowed from here")
            url = urlparse(self.path)
            if url.path == "/":
                nonce = secrets.token_urlsafe(12)
                page = PAGE.read_text().replace("__TOKEN__", token).replace("__NONCE__", nonce)
                policy = (f"default-src 'none'; script-src 'nonce-{nonce}'; style-src 'unsafe-inline'; "
                          "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
                return self.send(200, "text/html; charset=utf-8", page.encode(),
                                 [("Content-Security-Policy", policy)])
            if url.path == "/api/jobs":
                return self.api(jobs, {}, nullcontext())
            if url.path == "/api/state":
                query = {k: v[0] for k, v in parse_qs(url.query).items()}
                return self.api(state, query)
            self.reply(404, error="not found")

        def do_POST(self):
            if not allowed(self.headers):
                return self.reply(403, error="not allowed from here")
            work = chat_posts.get(self.path) or posts.get(self.path)
            if not work:
                return self.reply(404, error="not found")
            try:
                length = int(self.headers.get("Content-Length", 0))
                body = json.loads(self.rfile.read(min(length, 500_000)) or b"{}")
            except ValueError:
                return self.reply(400, error="bad request")
            # Chat takes the lock only inside the lookups that need it.
            self.api(work, body, nullcontext() if self.path in chat_posts else busy)

    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    except OSError as why:
        raise foundry.Stop(f"can't use port {port} ({why.strerror}). Try --port {port + 1}.")
    print(f"foundry web: http://127.0.0.1:{port}  (ctrl-c to stop)", flush=True)
    if remote:
        print(f"over tailscale serve: https://{remote[0]}  for {remote[1]}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print()
    finally:
        server.server_close()
