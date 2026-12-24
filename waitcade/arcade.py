#!/usr/bin/env python3
"""Waitcade: opt-in terminal and tmux invitations driven by agent hooks."""

import argparse
import fcntl
import json
import os
import re
import secrets
import select
import shlex
import shutil
import subprocess
import sys
import tempfile
import termios
import time
import tty
from hashlib import sha256
from pathlib import Path

from catalog import GAMES, LABELS, NAMES
from invitation import library
from waitcade_gate import current
from waitcade_i18n import language

SCRIPT = Path(__file__).resolve()
ROOT = SCRIPT.parents[1]
RELEASE = ROOT / "VERSION"
EVENTS = {
    "agy": {"PreInvocation": "working", "Stop": "finished"},
    "codex": {
        "UserPromptSubmit": "working",
        "PermissionRequest": "attention",
        "Stop": "finished",
        "Interrupt": "interrupted",
        "SessionEnd": "interrupted",
    },
    "claude": {
        "UserPromptSubmit": "working",
        "PermissionRequest": "attention",
        "Stop": "finished",
        "StopFailure": "interrupted",
        "Interrupt": "interrupted",
        "SessionEnd": "interrupted",
    },
}


def claude_version(binary):
    try:
        output = subprocess.check_output(
            [binary, "--version"],
            stdin=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
            text=True,
        )
    except (OSError, subprocess.SubprocessError, UnicodeError):
        return ()
    match = re.search(r"\b(\d+)\.(\d+)\.(\d+)\b", output)
    return tuple(map(int, match.groups())) if match else ()


def config(agent, version=()):
    command = shlex.join([sys.executable, str(SCRIPT), "hook", agent])
    handler = {"type": "command", "command": command, "timeout": 3}
    if agent == "agy":
        return {"waitcade": {name: [handler] for name in EVENTS[agent]}}
    events = dict(EVENTS[agent])
    if agent == "claude" and version < (2, 1, 335):
        events.pop("Interrupt")
    return {"hooks": {name: [{"hooks": [handler]}] for name in events}}


def state_dir():
    return (
        Path(os.getenv("XDG_STATE_HOME") or Path.home() / ".local/state") / "waitcade"
    ).resolve()


def handle(agent, payload):
    # Never log or forward prompts, tool arguments, transcripts, or responses.
    sid = payload.get("session_id") or payload.get("conversationId")
    event = payload.get("hook_event_name") or payload.get("hookEventName")
    status = EVENTS[agent].get(event)
    if (
        not status
        or not isinstance(sid, str)
        or not sid
        or payload.get("agent_id")
        or payload.get("rootConversationId") not in (None, "", sid)
    ):
        return
    bridge = os.getenv("WAITCADE_BRIDGE", "")
    tag = sha256((bridge + "/" + agent + "/" + sid).encode()).hexdigest()[:32]
    folder = state_dir()
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    path = folder / (tag + ".json")
    turn = payload.get("turn_id", "")
    if not isinstance(turn, str):
        return
    with (folder / "events.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        old = current(path)
        if status == "working":
            # PreInvocation can fire repeatedly in the same agy loop.
            if (
                agent != "claude"
                and old.get("turn") == turn
                and (turn or (old.get("status") == "working" and time.time() - old["time"] < 3600))
            ):
                return
            token = secrets.token_hex(12)
        else:
            if not old or (turn and old["turn"] != turn) or old["status"] != "working":
                return
            token = old["token"]
        state = {"token": token, "turn": turn, "status": status, "time": time.time()}
        with tempfile.NamedTemporaryFile(dir=folder, mode="w", delete=False) as tmp:
            json.dump(state, tmp)
        os.replace(tmp.name, path)
    if status == "working" and re.fullmatch("[0-9a-f]{32}", bridge):
        with tempfile.NamedTemporaryFile(dir=folder, mode="w", delete=False) as tmp:
            json.dump({"tag": tag, "token": token}, tmp)
        os.replace(tmp.name, folder / ("terminal-" + bridge + ".json"))


def active(path, token):
    state = current(path)
    return state.get("token") == token and state.get("status") == "working"


def delay_seconds():
    try:
        return max(0.0, min(60.0, float(os.getenv("WAITCADE_DELAY", "3"))))
    except ValueError:
        return 3.0


def read_key(fd):
    """Read one key, including split CSI arrows and SGR mouse events."""
    key = os.read(fd, 1)
    if key == b"\x1b" and select.select([fd], [], [], 0.05)[0]:
        key += os.read(fd, 1)
        if key in (b"\x1b[", b"\x1bO"):
            while len(key) < 40 and select.select([fd], [], [], 0.05)[0]:
                part = os.read(fd, 1)
                if not part:
                    return b""
                key += part
                if 64 <= part[0] <= 126:
                    break
    return key


def progress(save):
    state = save["state"]
    if "cp" in state:
        return f" {state['cp'][0] + 1}/40"
    if "voyage" in state:
        return f" {state['voyage'][0] + 1}/20"
    if "trip" in state and not state["trip"]["calm"]:
        return f" {max(0, 60 - int(state['trip']['elapsed']))}s"
    if state.get("order"):
        return f" {state['round_no']}/{len(state['order'])}"
    return ""


def pad(text, width):
    return text + " " * max(0, width - sum(2 if "가" <= ch <= "힣" else 1 for ch in text))


def menu(w, h, en, selected, saves, confirm, top, col):
    out = ["\033[0m\033[2J"]

    def line(row, x, text, style="97"):
        out.append(f"\033[{top + row};{col + x}H\033[{style}m{text}\033[0m")

    if w < 72 or h < 24:
        return "\033[0m\033[2J\033[H72x24 minimum   Esc"
    line(-4, 1, "W A I T C A D E", "1;93")
    line(-4, 42, "← →  English / 한국어", "96")
    line(-2, 1, "Play while your agent works?" if en else "작업하는 동안 한 판 즐길까요?")
    for i, name in enumerate(NAMES):
        label = LABELS[i][int(en)]
        if saves[i]:
            label = ("Resume" if en else "이어하기") + progress(saves[i])
        if w < 80 and i >= 2:
            label = "80x24"
        mark = "›" if i == selected else " "
        line(
            i % 5,
            34 * (i // 5),
            f"{mark} {pad(name, 14)}{pad(label, 16)}",
            "30;106" if i == selected else "97;44",
        )
    if confirm:
        line(6, 1, "Replace saved round?" if en else "진행 중인 한 판을 교체할까요?", "93")
        line(7, 1, "Enter Confirm    Esc Cancel" if en else "Enter 확인       Esc 취소")
    else:
        line(
            6, 1, ("N New round    " if en else "N 새 게임      ") if saves[selected] else "", "93"
        )
        line(6, 16 if saves[selected] else 1, "J Long game" if en else "J 장편 시작 / 계속", "93")
        line(
            7,
            1,
            "Click to play  /  ↑↓ Choose  Enter Play"
            if en
            else "게임 클릭으로 시작  /  ↑↓ 선택  Enter 시작",
        )
        if en:
            line(8, 1, "MOONFIN & ECLIPSE in English  ·  Other games in Korean", "96")
        elif w < 80:
            line(8, 1, "전체 게임을 선택하려면 80열 이상으로 넓혀주세요.", "96")
        line(9, 1, "Esc   Back" if en else "Esc   돌아가기")
    return "".join(out)


def offer(path, token, lang, demo=False, direct=None):
    fd = sys.stdin.fileno()
    original = termios.tcgetattr(fd)
    storage = state_dir() / ("demo" if demo else "library")
    slots = storage / "slots"
    saves, selected = library(slots, os.get_terminal_size().columns)
    if direct is not None:
        selected = direct
    if saves[selected] and lang is None:
        lang = saves[selected]["lang"]
    lang = language(lang)
    previous = None
    fresh = long_game = False
    confirm = None
    if direct is None:
        try:
            tty.setcbreak(fd)
            print("\033[?1049h\033[?25l\033[?1000h\033[?1006h", end="", flush=True)
            while not path or active(path, token):
                w, h = os.get_terminal_size()
                en = lang == "en"
                allowed = len(GAMES) if w >= 80 else 2
                if selected >= allowed:
                    selected = 1
                    confirm = None
                if previous != (w, h, lang, selected, confirm):
                    previous = w, h, lang, selected, confirm
                    col, top = max(1, w // 2 - 33), max(5, h // 2)
                    print(menu(w, h, en, selected, saves, confirm, top, col), end="", flush=True)
                if not select.select([fd], [], [], 0.1)[0]:
                    continue
                key = read_key(fd)
                click = re.fullmatch(rb"\x1b\[<0;(\d+);(\d+)M", key)
                if confirm:
                    if click:
                        x, y = map(int, click.groups())
                        if y == top + 7 and col <= x < col + 14:
                            key = b"\r"
                        else:
                            key = b"\x1b"
                    if key in (b"\r", b"\n") and w >= 72 and h >= 24:
                        fresh = True
                        long_game = confirm == b"j"
                        break
                    if key in (b"q", b"Q", b"\x1b", b""):
                        confirm = None
                    continue
                if click and w >= 72 and h >= 24:
                    x, y = map(int, click.groups())
                    row = y - top
                    if col <= x < col + 66 and (x - col) % 34 < 32 and 0 <= row < 5:
                        target = row + 5 * ((x - col) // 34)
                        if target < allowed:
                            selected = target
                            break
                    if col <= x < col + 34 and row == 6:
                        key = b"n" if saves[selected] and x < col + 15 else b"j"
                    if col + 42 <= x < col + 66 and row == -4:
                        lang = "ko" if en else "en"
                    if col <= x < col + 16 and row == 9:
                        return
                if key in (b"q", b"Q", b"\x1b", b""):
                    return
                if key in (b"\x1b[A", b"\x1b[B", b"\x1bOA", b"\x1bOB"):
                    selected = (selected + (1 if key[-1:] == b"B" else -1)) % allowed
                if key in (b"\x1b[C", b"\x1b[D", b"\x1bOC", b"\x1bOD"):
                    lang = "ko" if en else "en"
                if key.lower() in (b"n", b"j") and saves[selected] and w >= 72 and h >= 24:
                    confirm = key.lower()
                    continue
                if key.lower() == b"j" and not saves[selected] and w >= 72 and h >= 24:
                    long_game = True
                    break
                if key in (b"\r", b"\n") and w >= 72 and h >= 24:
                    break
            else:
                return
        finally:
            termios.tcsetattr(fd, termios.TCSANOW, original)
            print("\033[?1006l\033[?1000l\033[0m\033[?25h\033[?1049l", end="", flush=True)
    if path and not active(path, token):
        return
    directory, filename = GAMES[selected]
    if not fresh and saves[selected]:
        old = saves[selected]["state"]
        long_game = old.get("long") or any(k in old for k in ("voyage", "cp", "gear"))
    if path:
        os.environ.update(WAITCADE_EVENT=str(path), WAITCADE_TOKEN=token)

    os.environ.update(
        WAITCADE_SLOTS=str(slots),
        WAITCADE_FRESH="1" if fresh else "0",
        WAITCADE_LONG="1" if long_game else "",
    )
    os.chdir(ROOT / directory)
    args = [sys.executable, filename, "--lang", lang]
    if selected >= 2:
        os.environ["WAITCADE_LANG"] = lang
        args = [sys.executable, str(SCRIPT.with_name("extra.py")), Path(filename).stem]
    if long_game and selected == 1:
        args.append("--journey")
    if demo:
        os.environ.update(
            WAITCADE_DEMO_SECONDS="8",
            XDG_DATA_HOME=str(storage),
            ECLIPSE_HOME=str(storage / "eclipse"),
        )
    os.execv(sys.executable, args)


def playground(workspace=None, agent="agy", prepare=False):
    """Start the real CLI in a dedicated persistent workspace, without global hooks."""
    override = "WAITCADE_" + agent.upper()
    binary = shutil.which(os.getenv(override) or agent)
    if not binary:
        sys.exit(f"{agent} 실행 파일을 찾을 수 없습니다. {override}=/path/to/{agent}")
    base = state_dir()
    if RELEASE.is_file() and agent != "claude":
        # AGY and Codex trust absolute hook paths. Separate relocated installs,
        # but share the same save slots and never replace an existing hook.
        install = sha256(json.dumps([sys.executable, str(SCRIPT)]).encode()).hexdigest()[:16]
        base = base / "installs" / install
    folder = workspace.resolve() if workspace else base / f"{agent}-playground"
    if workspace and not folder.is_dir():
        sys.exit(f"No such workspace: {folder}")
    if folder.is_symlink():
        sys.exit(f"Existing link preserved. Check {folder}")
    if agent == "claude":
        # Inline settings keep the hook path scoped to this process, even in existing projects.
        binary = os.path.abspath(binary)
        version = claude_version(binary)
        settings = config(agent, version)
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        if prepare:
            print(f"claude · {binary}\n{folder}\n{json.dumps(settings, indent=2)}")
            return
        cmd = [binary, "--settings", json.dumps(settings)]
        if not workspace:
            cmd.extend(["--permission-mode", "plan"])
        os.chdir(folder)
        os.environ.setdefault("CLAUDE_CODE_NO_FLICKER", "1")
        launch(cmd, legacy_claude=version < (2, 1, 335))
        return
    hooks = folder / (".agents" if agent == "agy" else ".codex") / "hooks.json"
    if hooks.parent.is_symlink() or hooks.is_symlink():
        sys.exit(f"Existing link preserved. Check {hooks}")
    hooks.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    expected = config(agent)
    data = json.dumps(expected, indent=2) + "\n"
    try:
        with hooks.open("x", encoding="utf8") as out:
            out.write(data)
    except FileExistsError:
        existing = current(hooks)
        if not isinstance(existing, dict) or any(existing.get(k) != v for k, v in expected.items()):
            sys.exit(f"Existing settings preserved. Check {hooks}")
    if prepare:
        print(f"{agent} · {os.path.abspath(binary)}\n{hooks}")
        return
    cmd = [os.path.abspath(binary)]
    if agent == "codex":
        cmd.append("--no-daemon")
        if not workspace:
            cmd.extend(["--sandbox", "read-only"])
    else:
        cmd = agy_command(cmd)
    os.chdir(folder)
    launch(cmd)


def agy_command(cmd):
    # Use AGY's native scrolling, selection and SGR mouse support for this run.
    if not any(arg == "--settings" or arg.startswith("--settings=") for arg in cmd):
        cmd = [
            cmd[0],
            "--no-server",
            "--settings",
            '{"altScreenMode":"always"}',
            *(x for x in cmd[1:] if x != "--no-server"),
        ]
    return cmd


def launch(cmd, *, legacy_claude=False):
    import terminal

    raise SystemExit(terminal.run(cmd, state_dir(), SCRIPT, delay_seconds(), legacy_claude))


def auto(agent, args):
    """The shell function leaves cwd, permissions and user arguments intact."""
    from integration import interactive

    binary = shutil.which(agent)
    if not binary:
        sys.exit(f"{agent} not found")
    if not interactive(agent, args):
        os.execv(binary, [binary, *args])
    if agent == "claude":
        version = claude_version(binary)
        settings = json.dumps(config(agent, version))
        os.environ.setdefault("CLAUDE_CODE_NO_FLICKER", "1")
        launch([binary, "--settings", settings, *args], legacy_claude=version < (2, 1, 335))
    elif agent == "codex":
        launch([binary, *([] if "--no-daemon" in args else ["--no-daemon"]), *args])
    else:
        launch(agy_command([binary, *args]))


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "_auto" and sys.argv[2] in EVENTS:
        return auto(sys.argv[2], sys.argv[3:])
    cli = argparse.ArgumentParser(
        prog="waitcade",
        description="Play while your coding agent works. Run without arguments for all ten games.",
        epilog="Try 'waitcade trial' offline. Use F8 to resume or F9 to browse when the invitation appears.",
    )
    version = RELEASE if RELEASE.is_file() else ROOT / "release" / "VERSION"
    cli.add_argument(
        "--version",
        action="version",
        version="WAITCADE " + (version.read_text().strip() if version.exists() else "dev"),
    )
    sub = cli.add_subparsers(dest="action", required=True)
    enable = sub.add_parser(
        "enable", help="Connect ordinary CLI commands in your interactive shell"
    )
    enable.add_argument(
        "agents", nargs="*", metavar="AGENT", help="codex, claude, agy (default: all installed)"
    )
    enable.add_argument("--shell", choices=("bash", "zsh"), help="Default: your login shell")
    disable = sub.add_parser("disable", help="Remove user integration and keep game saves")
    for parser in (enable, disable):
        parser.add_argument(
            "--dry-run", action="store_true", help="Show changes without writing files"
        )
    sub.add_parser("status", help="Check installed shell and hook settings")
    for name in ("agy", "codex", "claude"):
        setup = sub.add_parser(name, help=f"Start {name} with WAITCADE in a dedicated folder")
        setup.add_argument("--workspace", type=Path, help="Use an existing project folder")
        setup.add_argument(
            "--prepare",
            action="store_true",
            help="Prepare hooks and exit (Claude prints session settings)",
        )
    sub.add_parser("trial", help="Run repeatable offline tasks in a plain terminal").add_argument(
        "--lang", choices=("ko", "en", "auto")
    )
    runner = sub.add_parser("run", help="Launch a hook-configured CLI in this terminal")
    runner.add_argument("agent", choices=EVENTS)
    runner.add_argument("args", nargs=argparse.REMAINDER)
    for cmd in ("config", "hook"):
        label = "Print hook settings" if cmd == "config" else "Handle one agent event"
        sub.add_parser(cmd, help=label).add_argument("agent", choices=EVENTS)
    labels = {
        "play": "Open your game library",
        "demo": "Try an eight-second response",
        "offer": "Open a pending invitation",
    }
    for cmd in ("offer", "play", "demo"):
        parser = sub.add_parser(cmd, help=labels[cmd])
        if cmd == "offer":
            parser.add_argument("--direct", type=int, choices=range(len(GAMES)))
            parser.add_argument("path", type=Path)
            parser.add_argument("token")
        parser.add_argument("--lang", choices=("ko", "en", "auto"), default=None)
    a = cli.parse_args(sys.argv[1:] or ["play"])
    if a.action in ("play", "demo", "agy", "codex", "claude", "offer", "run", "trial") and not (
        getattr(a, "prepare", False) or sys.stdin.isatty() and sys.stdout.isatty()
    ):
        sys.exit("Please run Waitcade in an interactive terminal.")
    if a.action in ("enable", "disable", "status"):
        import integration

        try:
            integration.manage(a, config, SCRIPT)
        except (OSError, ValueError, KeyError, TypeError) as error:
            sys.exit(f"WAITCADE: {error}")
    elif a.action in ("agy", "codex", "claude"):
        playground(a.workspace, a.action, a.prepare)
    elif a.action == "trial":
        folder = state_dir() / "trial"
        os.environ.update(
            XDG_STATE_HOME=str(folder),
            XDG_DATA_HOME=str(folder),
            ECLIPSE_HOME=str(folder / "eclipse"),
        )
        if a.lang:
            os.environ["WAITCADE_LANG"] = a.lang
        launch([sys.executable, str(SCRIPT.with_name("trial.py"))])
    elif a.action == "run":
        binary = os.getenv("WAITCADE_" + a.agent.upper())
        executable = shutil.which(binary or a.agent)
        if not executable:
            sys.exit(f"{a.agent} not found")
        args = a.args
        if a.agent == "agy" and "--no-server" not in args:
            args = ["--no-server", *args]
        if a.agent == "codex" and "--no-daemon" not in args:
            args = ["--no-daemon", *args]
        cmd = [executable, *args]
        if a.agent == "claude":
            os.environ.setdefault("CLAUDE_CODE_NO_FLICKER", "1")
            launch(cmd, legacy_claude=claude_version(executable) < (2, 1, 335))
        else:
            launch(agy_command(cmd) if a.agent == "agy" else cmd)
    elif a.action == "config":
        print(json.dumps(config(a.agent), indent=2))
    elif a.action == "hook":
        try:
            handle(a.agent, json.load(sys.stdin))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass
        print("{}")
    elif a.action == "offer":
        offer(a.path, a.token, a.lang or os.getenv("WAITCADE_LANG"), direct=a.direct)
    else:
        offer(None, "", a.lang or os.getenv("WAITCADE_LANG"), a.action == "demo")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
