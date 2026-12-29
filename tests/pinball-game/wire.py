"""Client for an explicit private game's request and response directory."""
import os
from pathlib import Path
import time


class Wire:
    def __init__(self, folder, pid):
        self.WIRE = Path(folder).resolve(strict=True)
        self.pid = str(pid)
        if self.WIRE.name != "wire" or not self.pid.isdecimal() or int(self.pid) <= 0:
            raise ValueError("Give the launcher's wire folder and private game process number")
        for path in (self.WIRE / "in", self.WIRE / "out", self.WIRE.parent / "game"):
            if not path.is_dir() or path.resolve() != path:
                raise ValueError("Expected the launcher's disposable game and wire folders")
        self._check()

    def state(self):
        try:
            text = (self.WIRE / "state.txt").read_text(encoding="cp1252")
        except (FileNotFoundError, PermissionError):
            return {}
        return dict(line.split(" ", 1) for line in text.splitlines() if " " in line)

    def alive(self):
        try:
            age = time.time() - (self.WIRE / "state.txt").stat().st_mtime
        except OSError:
            return False
        return 0 <= age < 2 and self.state().get("process") == self.pid

    def _check(self):
        if not self.alive():
            raise RuntimeError("The requested private game is absent or stale")

    def order(self, kind, text, seconds=5):
        self._check()
        if kind not in ("script", "surrounding") or not 0 < seconds <= 30:
            raise ValueError("Expected a bounded pinball diagnostic request")
        payload = f"{kind}\n{text}\n".encode("cp1252")
        if len(payload) > 16384:
            raise ValueError("Request is too long")
        name = f"{time.time_ns()}{os.getpid()}.txt"
        request, reply = self.WIRE / "in" / name, self.WIRE / "out" / name
        writing = request.with_suffix(".new")
        if request.exists() or reply.exists():
            raise FileExistsError(name)
        with writing.open("xb") as out:
            out.write(payload)
        writing.rename(request)
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if reply.is_file():
                self._check()
                return reply.read_text(encoding="cp1252").strip()
            time.sleep(.04)
        request.unlink(missing_ok=True)       # cancel an unread request before a stalled game resumes
        raise TimeoutError(f"No reply to {kind}")

    def script(self, text, seconds=5):
        return self.order("script", text, seconds)
