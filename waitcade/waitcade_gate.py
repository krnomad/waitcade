"""Freeze a connected game without routing any gameplay keys to the agent."""

import copy
import fcntl
import hashlib
import json
import os
import select
import sys
import tempfile
import termios
import time
from pathlib import Path

from waitcade_i18n import language


def current(path):
    try:
        return json.loads(path.read_text(encoding="utf8"))
    except (OSError, ValueError):
        return {}


def restore_fields(target, fields, exclude, optional=()):
    expected = set(vars(target)) - exclude
    if not expected <= fields.keys() <= expected.union(optional):
        raise ValueError("Incompatible state")
    for k, v in fields.items():
        if isinstance(getattr(target, k, None), tuple):
            v = tuple(v)
        setattr(target, k, v)


def restore_rng(rng, state):
    version, vector, gauss = state
    rng.setstate((version, tuple(vector), gauss))


def snapshot(path):
    try:
        if path.stat().st_size > 4_194_304:
            return None
        wrapper = current(path)
        body = wrapper["body"]
        if hashlib.sha256(body.encode()).hexdigest() != wrapper["checksum"]:
            return None
        data = json.loads(body)
        if data["version"] == 1 and data["game"] == path.stem:
            return data
    except (OSError, ValueError, AttributeError, KeyError, TypeError, RecursionError):
        pass
    return None


class Slot:
    """Single-writer lease. Snapshot files contain data only, never executable objects."""

    def __init__(self, folder, name):
        self.path = Path(folder) / (name + ".json")
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.lock = self.path.with_suffix(".lock").open("a")
        try:
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.lock.close()
            raise

    def restore(self, game):
        if hasattr(game, "codec"):
            restore = game.codec.restore
        else:
            from suspend import restore

        data = snapshot(self.path)
        if not data:
            return False
        try:
            candidate = copy.copy(game)
            if restore(candidate, data["state"]):
                candidate.draw(80, 24)
                vars(game).update(vars(candidate))
                return True
        except (
            ValueError,
            KeyError,
            IndexError,
            TypeError,
            AttributeError,
            ArithmeticError,
            RecursionError,
        ):
            pass
        return False

    def save(self, game):
        if hasattr(game, "codec"):
            game.checkpoint()
            capture = game.codec.capture
        else:
            from suspend import capture

        state = capture(game)
        if state is None:
            self.path.unlink(missing_ok=True)
            return False
        body = json.dumps(
            {
                "version": 1,
                "game": self.path.stem,
                "lang": language(),
                "time": time.time(),
                "state": state,
            },
            allow_nan=False,
            separators=(",", ":"),
        )
        with tempfile.NamedTemporaryFile(dir=self.path.parent, mode="w", delete=False) as out:
            tmp = Path(out.name)
            try:
                json.dump(
                    {"body": body, "checksum": hashlib.sha256(body.encode()).hexdigest()}, out
                )
                if out.tell() > 4_194_304:
                    raise ValueError("Save too large")
                out.close()
                tmp.replace(self.path)
            finally:
                tmp.unlink(missing_ok=True)
        return True


class Gate:
    def __init__(self):
        self.path = Path(os.environ["WAITCADE_EVENT"]) if os.getenv("WAITCADE_EVENT") else None
        self.token = os.getenv("WAITCADE_TOKEN")
        seconds = os.getenv("WAITCADE_DEMO_SECONDS", "")
        self.demo = (
            time.monotonic() + int(seconds) if seconds.isdecimal() and len(seconds) < 4 else None
        )
        self.check_at = 0.0

        self.slot = None
        self.grace = 0.0
        self.next_save = time.monotonic() + 5

    def start(self, game, name):
        folder = os.getenv("WAITCADE_SLOTS")
        if not folder:
            return False
        self.slot = Slot(folder, name)
        if os.getenv("WAITCADE_FRESH") != "1" and self.slot.restore(game):
            self.grace = time.monotonic() + 1.25
            return True
        return False

    def save(self, game):
        if not self.slot:
            return ""
        try:
            if self.slot.save(game):
                return "Saved" if language() == "en" else "저장됨"
        except (OSError, TypeError, ValueError):
            return "Save failed" if language() == "en" else "저장 실패"
        return ""

    def poll(self, now, game):
        if self.slot and now >= self.next_save:
            self.save(game)
            self.next_save = now + 5
        if now < self.check_at or not (self.path or self.demo):
            return
        self.check_at = now + 0.12
        if self.demo:
            if now < self.demo:
                return
            status = "demo"
        else:
            state = current(self.path)
            status = state.get("status") if state.get("token") == self.token else "interrupted"
            if status == "working":
                return
        self.path = self.demo = None
        en = language() == "en"
        messages = {
            "finished": ("Agent response ready", "에이전트 응답 도착"),
            "attention": ("Approval requested", "승인 확인 필요"),
            "demo": ("Demo: response ready", "데모 · 응답 도착"),
            "interrupted": ("Session changed", "작업 중단 또는 세션 변경"),
        }
        title = messages.get(status, messages["interrupted"])[0 if en else 1]
        note = self.save(game)
        if note:
            title += " · " + note
        hint = "Enter Return   Space Resume" if en else "Enter 복귀   Space 계속"
        fd = sys.stdin.fileno()
        time.sleep(0.12)
        termios.tcflush(fd, termios.TCIFLUSH)
        while True:
            w, h = os.get_terminal_size()
            print(
                f"\033[0m\033[{max(1, h // 2)};{max(1, w // 2 - 17)}H\033[30;103m {title} "
                f"\033[{max(1, h // 2 + 1)};{max(1, w // 2 - 17)}H\033[30;106m {hint} \033[0m",
                end="",
                flush=True,
            )
            if not select.select([fd], [], [], 0.6)[0]:
                continue
            key = os.read(fd, 64)
            if key in (b"\r", b"\n", b"q", b"Q", b""):
                return "return"
            if key == b" ":
                return "resume"
