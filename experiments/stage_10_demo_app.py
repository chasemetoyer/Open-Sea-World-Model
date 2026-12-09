"""Stage 10: the password-protected browser demonstration, deployed as its own Modal app (`open-sea-stage-10-demo`).

It serves, read only, what experiments/stage_10_demo.py built on the Volume `open-sea-stage-10` under /data/demo: the
sequences chosen by the protocol's pre-stated rule, and the confirmatory headline numbers. Every request needs HTTP
Basic credentials matching the Modal Secret `open-sea-stage-10-demo` (keys DEMO_USER and DEMO_PASSWORD), which the user
creates; if either value is missing, every request is refused. At most one container, scaled to zero when idle. The
page itself has no third-party code or requests. The URL is printed by `modal deploy`, and it is never written into the
repository.

  modal deploy experiments/stage_10_demo_app.py       (after `modal run experiments/stage_10_modal.py::demo`)
  modal app stop open-sea-stage-10-demo               (takes it down)
"""
import asyncio
import base64
import collections
import gzip
import hmac
import os
from pathlib import Path
import re
import time

try:
    import modal
except ImportError:                  # the unit tests import Site and the helpers without Modal
    modal = None

NAME = "open-sea-stage-10-demo"
SECRET = "open-sea-stage-10-demo"
SITE_LOCAL = Path(__file__).resolve().parent / "stage_10_demo_site"
SITE = Path("/root/site")
DEMO = Path("/data/demo")
LABELS = ("camera_to_sonar", "sonar_to_camera_exploratory", "failure_camera_to_sonar")
ROUTE = re.compile(r"^/(?:(?P<page>index\.html|app\.js|style\.css)?|(?P<summary>summary\.json)|"
                   r"seq/(?P<label>" + "|".join(LABELS) + r")/(?P<file>data\.json|[cs]_\d{5}\.(?:jpg|png)))$")
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8", ".json": "application/json", ".jpg": "image/jpeg", ".png": "image/png"}
SECURITY = [(b"x-content-type-options", b"nosniff"), (b"referrer-policy", b"no-referrer"),
            (b"x-robots-tag", b"noindex, nofollow"), (b"x-frame-options", b"DENY"),
            (b"content-security-policy", b"default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; "
                                         b"connect-src 'self'; base-uri 'none'; form-action 'none'; "
                                         b"frame-ancestors 'none'")]
REALM = b'Basic realm="Open-Sea Stage 10 demo", charset="UTF-8"'
FAILURE_WINDOW_S = 60.0
FAILURE_LIMIT = 20                   # one lockout for the whole site (not per client): disclosed in the report


def authorized(header, user, password):
    """HTTP Basic check in constant time; refuses everything when the secret's values are missing."""
    if not user or not password or not header:
        return False
    scheme, _, value = header.partition(" ")
    if scheme.lower() != "basic":
        return False
    try:
        given = base64.b64decode(value.strip(), validate=True).decode("utf-8")
    except Exception:                                  # malformed credentials
        return False
    name, sep, secret = given.partition(":")
    ok_user = hmac.compare_digest(name.encode(), user.encode())
    ok_password = hmac.compare_digest(secret.encode(), password.encode())
    return bool(sep) and ok_user and ok_password


def resolve(path, site=SITE, demo=DEMO):
    """The file a request path names, or None (only the fixed routes exist; the whole path must match)."""
    match = ROUTE.fullmatch(path)
    if match is None:
        return None
    if match.group("summary"):
        return demo / "summary.json"
    if match.group("label"):
        return demo / match.group("label") / match.group("file")
    return site / (match.group("page") or "index.html")


class Site:
    """A minimal ASGI application (no framework): GET and HEAD of the fixed routes, behind HTTP Basic auth."""

    def __init__(self, site=SITE, demo=DEMO, user=None, password=None):
        self.site, self.demo = site, demo
        self.user = os.environ.get("DEMO_USER", "") if user is None else user
        self.password = os.environ.get("DEMO_PASSWORD", "") if password is None else password
        self.failures = collections.deque()
        self.compressed = {}

    async def __call__(self, scope, receive, send):
        if scope["type"] == "lifespan":
            while True:
                message = await receive()
                if message["type"] == "lifespan.startup":
                    await send({"type": "lifespan.startup.complete"})
                elif message["type"] == "lifespan.shutdown":
                    await send({"type": "lifespan.shutdown.complete"})
                    return
        if scope["type"] != "http":
            return
        headers = {k.lower(): v for k, v in scope.get("headers", [])}
        now = time.monotonic()
        while self.failures and now - self.failures[0] > FAILURE_WINDOW_S:
            self.failures.popleft()
        if len(self.failures) >= FAILURE_LIMIT:
            return await self._respond(send, 429, b"Too many failed sign-ins; try again in a minute.\n",
                                       [(b"retry-after", b"60")])
        if not authorized(headers.get(b"authorization", b"").decode("latin-1"), self.user, self.password):
            self.failures.append(now)
            await asyncio.sleep(0.5)
            return await self._respond(send, 401, b"Sign-in required.\n", [(b"www-authenticate", REALM)])
        if scope["method"] not in ("GET", "HEAD"):
            return await self._respond(send, 405, b"Method not allowed.\n", [(b"allow", b"GET, HEAD")])
        target = resolve(scope["path"], self.site, self.demo)
        if target is None or not target.is_file():
            return await self._respond(send, 404, b"Not found.\n")
        body = target.read_bytes()
        extra = [(b"content-type", TYPES[target.suffix].encode())]
        if target.suffix in (".jpg", ".png", ".json"):
            extra.append((b"cache-control", b"private, max-age=600"))
        else:
            extra.append((b"cache-control", b"no-store"))
        if target.suffix in (".json", ".js", ".css", ".html") and b"gzip" in headers.get(b"accept-encoding", b""):
            key = (str(target), target.stat().st_mtime_ns)
            if key not in self.compressed:
                self.compressed[key] = gzip.compress(body, 6)
            body = self.compressed[key]
            extra += [(b"content-encoding", b"gzip"), (b"vary", b"accept-encoding")]
        return await self._respond(send, 200, body, extra, head=scope["method"] == "HEAD")

    async def _respond(self, send, status, body, extra=(), head=False):
        headers = [(b"content-length", str(len(body)).encode())] + list(extra) + SECURITY
        if not any(k == b"content-type" for k, _ in headers):
            headers.append((b"content-type", b"text/plain; charset=utf-8"))
        await send({"type": "http.response.start", "status": status, "headers": headers})
        await send({"type": "http.response.body", "body": b"" if head else body})


if modal is not None:
    image = modal.Image.debian_slim(python_version="3.12").add_local_dir(SITE_LOCAL, str(SITE))
    app = modal.App(NAME)
    volume = modal.Volume.from_name("open-sea-stage-10")

    @app.function(image=image, volumes={"/data": volume.read_only()}, secrets=[modal.Secret.from_name(SECRET)],
                  cpu=0.25, memory=512, max_containers=1, min_containers=0, scaledown_window=120, timeout=600)
    @modal.concurrent(max_inputs=16)
    @modal.asgi_app()
    def web():
        return Site()
