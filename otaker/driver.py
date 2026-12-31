from __future__ import annotations

from .deps import Any, Dict, List, Optional, Path, base64, fcntl, json, os, select, shutil, signal, sys, tempfile, time
from .constants import BROWSERS, MAX_PAGE_HEIGHT, MAX_PAGE_WIDTH, PAGE_LOAD_TIMEOUT, SCREEN_WAIT, SCROLL_WAIT, UA

# ══════════════════════════════════════════════════════════════════
#   HEADLESS BROWSER  (Chrome DevTools Protocol over a pipe)
# ══════════════════════════════════════════════════════════════════

class BrowserError(Exception):
    """The browser is missing, has died, or refused a command."""


class PageError(BrowserError):
    """The browser works, but this page cannot be opened."""


def find_browser(wanted: str = "") -> Optional[str]:
    for name in ([wanted] if wanted else BROWSERS):
        path = shutil.which(name)
        if path:
            return path
    return None


def _child_environment() -> Dict[str, str]:
    """A packaged program changes LD_LIBRARY_PATH; the browser needs the original."""
    env = dict(os.environ)
    original = env.pop("LD_LIBRARY_PATH_ORIG", None)
    if original is not None:
        env["LD_LIBRARY_PATH"] = original
    elif getattr(sys, "frozen", False):
        env.pop("LD_LIBRARY_PATH", None)
    return env


class Browser:
    """One headless Chromium. Every page gets a context of its own, so that no
    cookie or storage passes from one host to the next."""

    def __init__(self, path: str):
        self.number  = 0
        self.buffer  = b""
        self.events: List[Dict] = []
        self.profile = tempfile.mkdtemp(prefix="otaker-")
        args = [
            path, "--headless=new", "--remote-debugging-pipe", f"--user-data-dir={self.profile}",
            "--window-size=1920,1080", "--hide-scrollbars", "--ignore-certificate-errors",
            "--disable-gpu", "--disable-dev-shm-usage", "--disable-extensions", "--disable-notifications",
            "--disable-background-networking", "--disable-sync", "--no-first-run", "--no-default-browser-check",
            "--mute-audio", "--password-store=basic", f"--user-agent={UA}",
        ]
        if os.geteuid() == 0:
            args.append("--no-sandbox")         # Chromium does not start as root otherwise
        args.append("about:blank")
        # the browser reads commands from descriptor 3 and answers on 4
        pipes = [fcntl.fcntl(fd, fcntl.F_DUPFD_CLOEXEC, 10) for pair in (os.pipe(), os.pipe()) for fd in self._moved(pair)]
        child_in, self.write_fd, self.read_fd, child_out = pipes
        try:
            self.pid = os.posix_spawn(path, args, _child_environment(), setpgroup=0, file_actions=[
                (os.POSIX_SPAWN_OPEN, 0, os.devnull, os.O_RDONLY, 0),
                (os.POSIX_SPAWN_OPEN, 1, os.devnull, os.O_WRONLY, 0),
                (os.POSIX_SPAWN_OPEN, 2, os.devnull, os.O_WRONLY, 0),
                (os.POSIX_SPAWN_DUP2, child_in, 3), (os.POSIX_SPAWN_DUP2, child_out, 4)])
        except OSError as e:
            self.pid = 0
            self.close()
            raise BrowserError(f"cannot start {path}: {e.strerror}") from e
        finally:
            os.close(child_in)
            os.close(child_out)
        try:
            self.command("Browser.setDownloadBehavior", {"behavior": "deny"})
        except BrowserError:
            self.close()
            raise

    @staticmethod
    def _moved(pair):
        """Yield both ends of a pipe and close the low numbers afterwards."""
        for fd in pair:
            yield fd
            os.close(fd)

    # ── Protocol ──────────────────────────────────────────────

    def _receive(self, deadline: float) -> Dict:
        while b"\0" not in self.buffer:
            left = deadline - time.monotonic()
            if left <= 0 or not select.select([self.read_fd], [], [], left)[0]:
                raise BrowserError("the browser does not answer")
            data = os.read(self.read_fd, 1 << 20)
            if not data:
                raise BrowserError("the browser has ended")
            self.buffer += data
        message, _, self.buffer = self.buffer.partition(b"\0")
        return json.loads(message)

    def command(self, method: str, params: Optional[Dict] = None, session: str = "", timeout: float = 30) -> Dict:
        self.number += 1
        number = self.number
        message: Dict[str, Any] = {"id": number, "method": method, "params": params or {}}
        if session:
            message["sessionId"] = session
        try:
            os.write(self.write_fd, json.dumps(message).encode() + b"\0")
        except OSError as e:
            raise BrowserError("the browser has ended") from e
        deadline = time.monotonic() + timeout
        while True:
            answer = self._receive(deadline)
            if answer.get("id") == number:
                if "error" in answer:
                    raise BrowserError(f"{method}: {answer['error'].get('message', 'refused')}")
                return answer.get("result", {})
            self._event(answer)

    def _event(self, message: Dict) -> None:
        if message.get("method") == "Page.javascriptDialogOpening":
            # an alert() would block the page for ever
            self.number += 1
            os.write(self.write_fd, json.dumps({
                "id": self.number, "method": "Page.handleJavaScriptDialog", "params": {"accept": False},
                "sessionId": message.get("sessionId")}).encode() + b"\0")
        elif "method" in message:
            self.events.append(message)

    def _wait_event(self, method: str, session: str, timeout: float) -> bool:
        deadline = time.monotonic() + timeout
        while True:
            for i, e in enumerate(self.events):
                if e["method"] == method and e.get("sessionId") == session:
                    del self.events[:i + 1]
                    return True
            if time.monotonic() >= deadline:
                return False
            try:
                self._event(self._receive(deadline))
            except BrowserError as e:
                if "not answer" in str(e):
                    return False
                raise

    # ── One page ──────────────────────────────────────────────

    def capture(self, url: str, png_path: str) -> str:
        """Save a picture of the whole page and return its title."""
        self.events.clear()
        context = self.command("Target.createBrowserContext")["browserContextId"]
        try:
            target = self.command("Target.createTarget", {"url": "about:blank", "browserContextId": context})["targetId"]
            session = self.command("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]

            def run(method, params=None, timeout=30):
                return self.command(method, params, session, timeout)

            def script(text):
                return run("Runtime.evaluate", {"expression": text, "returnByValue": True}).get("result", {}).get("value")

            run("Page.enable")
            problem = run("Page.navigate", {"url": url}, PAGE_LOAD_TIMEOUT).get("errorText")
            # an error answer without a text still has the page of the browser itself
            if problem and problem != "net::ERR_HTTP_RESPONSE_CODE_FAILURE":
                raise PageError(problem)
            if not self._wait_event("Page.loadEventFired", session, PAGE_LOAD_TIMEOUT):
                run("Page.stopLoading")         # picture of what has arrived
            time.sleep(SCREEN_WAIT)
            title = str(script("document.title") or "").strip()
            # scrolling loads pictures that wait until they are visible
            script("window.scrollTo(0, document.body ? document.body.scrollHeight : 0)")
            time.sleep(SCROLL_WAIT)
            script("window.scrollTo(0, 0)")
            size = run("Page.getLayoutMetrics")
            size = size.get("cssContentSize") or size["contentSize"]
            width  = min(max(int(size["width"]), 800), MAX_PAGE_WIDTH)
            height = min(max(int(size["height"]), 600), MAX_PAGE_HEIGHT)
            run("Emulation.setDeviceMetricsOverride",
                {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False})
            time.sleep(0.2)
            picture = run("Page.captureScreenshot", {"format": "png"}, 60)["data"]
            with open(png_path, "wb") as f:
                f.write(base64.b64decode(picture))
            return "".join(ch if ch.isprintable() else " " for ch in title)
        finally:
            try:
                self.command("Target.disposeBrowserContext", {"browserContextId": context}, timeout=5)
            except BrowserError:
                pass

    def close(self) -> None:
        for fd in (self.write_fd, self.read_fd):
            try:
                os.close(fd)
            except OSError:
                pass
        if self.pid:
            try:
                os.killpg(self.pid, signal.SIGKILL)
                os.waitpid(self.pid, 0)
            except (ProcessLookupError, ChildProcessError):
                pass
            self.pid = 0
        for _ in range(5):              # its last processes may still write
            shutil.rmtree(self.profile, ignore_errors=True)
            if not Path(self.profile).exists():
                break
            time.sleep(0.1)
