"""A local terminal multiplexer for a single agent and one short-lived game."""

import errno
import fcntl
import os
import pty
import re
import secrets
import select
import signal
import struct
import sys
import termios
import time
import tty

from invitation import Invitation, Router
from waitcade_gate import current


def write_all(fd, buf):
    view = memoryview(buf)
    while view:
        view = view[os.write(fd, view) :]


def resize(fd, size):
    fcntl.ioctl(fd, termios.TIOCSWINSZ, size)


class Child:
    def __init__(self, cmd, env, original, size):
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            try:
                for sig in (signal.SIGHUP, signal.SIGTERM, signal.SIGINT, signal.SIGPIPE):
                    signal.signal(sig, signal.SIG_DFL)
                termios.tcsetattr(0, termios.TCSANOW, original)
                resize(0, size)
                os.execvpe(cmd[0], cmd, env)
            except (OSError, ValueError, termios.error) as error:
                print(error, file=sys.stderr, flush=True)
                os._exit(127)
        os.set_inheritable(self.fd, False)
        self.code = None
        self.queue = bytearray()
        os.set_blocking(self.fd, False)

    def read(self):
        try:
            return os.read(self.fd, 65536)
        except BlockingIOError:
            return None
        except OSError as e:
            if e.errno != errno.EIO:
                raise
            return b""

    def flush(self):
        try:
            count = os.write(self.fd, self.queue)
            del self.queue[:count]
        except BlockingIOError:
            pass
        except OSError as e:
            if e.errno != errno.EIO:
                raise

    def signal(self, sig):
        if self.code is None:
            try:
                os.kill(self.pid, sig)
            except ProcessLookupError:
                pass

    def exited(self):
        if self.code is None:
            pid, status = os.waitpid(self.pid, os.WNOHANG)
            if pid:
                self.code = os.waitstatus_to_exitcode(status)
        return self.code is not None

    def close(self):
        if self.fd is None:
            return
        try:
            if not self.exited():
                self.signal(signal.SIGHUP)
                deadline = time.monotonic() + 1
                while not self.exited() and time.monotonic() < deadline:
                    time.sleep(0.01)
                if not self.exited():
                    self.signal(signal.SIGKILL)
                    self.code = os.waitstatus_to_exitcode(os.waitpid(self.pid, 0)[1])
        finally:
            os.close(self.fd)
            self.fd = None


# Restore the outer application's input modes after the game has used the terminal.
MODES = {1, 25, 47, 1047, 1049, 1000, 1002, 1003, 1004, 1005, 1006, 1015, 2004}
ALT = {47, 1047, 1049}


class Screen:
    def __init__(self):
        self.enabled = {25}
        self.tail = b""

    def show(self, data):
        chunk = self.tail + data
        for match in re.finditer(rb"\x1b\[\?([0-9;]{1,60})([hl])", chunk):
            if match.end() <= len(self.tail):
                continue
            for code in match[1].split(b";"):
                if code and int(code) in MODES:
                    if match[2] == b"h":
                        self.enabled.add(int(code))
                    else:
                        self.enabled.discard(int(code))
        self.tail = chunk[-65:]
        write_all(1, data)

    def switch(self, restore=False):
        out = bytearray(b"\x1b[0m\x1b[?7h")
        for mode in sorted(self.enabled & ALT):
            out.extend(f"\033[?{mode}{'h' if restore else 'l'}".encode())
        for mode in sorted(MODES - ALT):
            active = mode in self.enabled if restore else mode == 25
            out.extend(f"\033[?{mode}{'h' if active else 'l'}".encode())
        write_all(1, out)


def agent_size(window):
    # Reserve the action row before the first frame, never resize on invitation.
    rows, cols, x, y = struct.unpack("HHHH", window)
    return struct.pack("HHHH", max(1, rows - 1), cols, x, y)


def live(path, token):
    state = current(path)
    return state.get("token") == token and state.get("status") == "working"


def run(cmd, folder, script, delay, legacy_claude=False):
    """Hook writes a tiny per-launch mailbox. Agent output stays in memory."""
    bridge = secrets.token_hex(16)
    mailbox = folder / ("terminal-" + bridge + ".json")
    original = termios.tcgetattr(0)

    def size():
        return fcntl.ioctl(0, termios.TIOCGWINSZ, b"\0" * 8)

    def stop(*_):
        raise KeyboardInterrupt

    window = size()
    screen = Screen()
    agent = game = None
    pending = None
    seen = None
    output = bytearray()
    bar = None
    router = Router()
    next_poll = 0.0
    signals = {s: signal.signal(s, stop) for s in (signal.SIGHUP, signal.SIGTERM)}
    try:
        tty.setraw(0)
        agent = Child(cmd, dict(os.environ, WAITCADE_BRIDGE=bridge), original, agent_size(window))
        while True:
            now = time.monotonic()
            if now >= next_poll:
                next_poll = now + 0.08
                new = size()
                if new != window:
                    if bar:
                        if bar.height <= os.get_terminal_size().lines:
                            write_all(1, bar.clear)
                        bar = None
                    window = new
                    resize(agent.fd, window if game else agent_size(window))
                    if game:
                        resize(game.fd, window)
                event = current(mailbox)
                if event and event.get("token") != seen:
                    seen = event.get("token")
                    tag = event.get("tag", "")
                    if bar:
                        write_all(1, bar.clear)
                        bar = None
                    pending = None
                    if re.fullmatch("[a-f0-9]{32}", tag) and re.fullmatch(
                        "[a-f0-9]{24}", seen or ""
                    ):
                        pending = (folder / (tag + ".json"), seen, now + delay)
                if pending and not game:
                    path, token, due = pending
                    if not live(path, token):
                        if bar:
                            write_all(1, bar.clear)
                        pending = bar = None
                    elif not bar and now >= due:
                        width, height = os.get_terminal_size()
                        if width >= 72 and height >= 24:
                            bar = Invitation(folder, width, height)
                            write_all(1, bar.show)
            focus = game or agent
            readers = [agent.fd]
            if game:
                readers.append(game.fd)
            if len(focus.queue) < 65536:
                readers.append(0)
            readable, writable, _ = select.select(
                readers, [child.fd for child in (agent, game) if child and child.queue], [], 0.04
            )
            if 0 in readable or (router.tail and time.monotonic() >= router.deadline):
                keys = os.read(0, 4096) if 0 in readable else b""
                if 0 in readable and not keys:
                    return 0
                passed, action = router.feed(keys, time.monotonic(), bar)
                focus.queue.extend(passed)
                # Old Claude versions lack Interrupt. Dismiss only our invitation
                # on a standalone cancel key, without swallowing it or ending a turn.
                if legacy_claude and pending and not router.paste and passed in (b"\033", b"\x03"):
                    if bar:
                        write_all(1, bar.clear)
                    pending = bar = None
                if action and bar and pending:
                    path, token, _ = pending
                    write_all(1, bar.clear)
                    if live(path, token):
                        args = [
                            sys.executable,
                            str(script),
                            "offer",
                            str(path),
                            token,
                            "--lang",
                            bar.lang,
                        ]
                        if action == "recent":
                            args.extend(["--direct", str(bar.index)])
                        screen.switch()
                        game = Child(args, os.environ, original, window)
                        # Force a full repaint of an alternate-screen client on return.
                        if screen.enabled & ALT:
                            resize(agent.fd, window)
                    bar = pending = None
            for child in (agent, game):
                if child and child.fd in writable:
                    child.flush()
            if agent.fd in readable:
                data = agent.read()
                if data == b"":
                    break
                if data:
                    if game:
                        output.extend(data)
                        # Bound memory without dropping the agent's response.
                        if len(output) > 4 * 1024 * 1024:
                            game.signal(signal.SIGTERM)
                    else:
                        cleared = bar and re.search(rb"\x1b\[(?:0|2|3)?J", screen.tail[-5:] + data)
                        screen.show(data)
                        if cleared:
                            write_all(1, bar.show)
            elif agent.exited():
                break
            if game:
                data = game.read() if game.fd in readable else None
                if data:
                    write_all(1, data)
                elif data == b"" or game.exited():
                    game.close()
                    game = None
                    termios.tcflush(0, termios.TCIFLUSH)
                    screen.switch(restore=True)
                    screen.show(output)
                    output.clear()
                    resize(agent.fd, agent_size(window))
                    agent.signal(signal.SIGWINCH)
        if game:
            game.close()
            write_all(1, b"\033[?1049l")
            screen.switch(restore=True)
            screen.show(output)
        agent.close()
        return agent.code if agent.code >= 0 else 128 - agent.code
    finally:
        try:
            if game:
                game.close()
            if agent:
                agent.close()
            mailbox.unlink(missing_ok=True)
        finally:
            termios.tcsetattr(0, termios.TCSANOW, original)
            if bar:
                write_all(1, bar.clear)
            for sig, handler in signals.items():
                signal.signal(sig, handler)
            if game:
                write_all(1, b"\033[?1049l")
            screen.switch()
