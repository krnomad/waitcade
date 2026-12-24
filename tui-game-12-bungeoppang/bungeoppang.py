#!/usr/bin/env python3
"""Snowflake Bungeoppang — POSIX terminal front end."""
import argparse
from functools import lru_cache
import os
from pathlib import Path
import select
import signal
import sys
import termios
import time
import tty
from screens import draw
from stall import Game
from winter import Winter, save, restore

CSI = "\033["
ENTER = "\033[?1049h\033[?25l\033[?7l"
LEAVE = "\033[0m\033[?7h\033[?25h\033[?1049l"
RECORD = Path(__file__).resolve().with_name(".best")


def read_best():
    try:
        return max(0, int(RECORD.read_text()))
    except (OSError, ValueError):
        return 0


def write_best(value):
    tmp = RECORD.with_suffix(".tmp")
    try:
        tmp.write_text(str(max(value, read_best())))
        tmp.replace(RECORD)
        return True
    except OSError:
        return False


@lru_cache(maxsize=8192)
def rgb(code, color):
    return f"{CSI}{code};2;{color>>16};{color>>8 & 255};{color & 255}m"


def paint(line):
    out = []
    fg = bg = None
    for cell in line:
        if cell is None:
            continue
        ch, ink, paper = cell
        if paper != bg:
            out.append(rgb(48,paper))
            bg = paper
        if ch != " " and ink != fg:
            out.append(rgb(38,ink))
            fg = ink
        out.append(ch)
    return "".join(out)


class Display:
    def __init__(self):
        self.size = None
        self.lines = {}

    def render(self, game, cols, rows):
        out = []
        if self.size != (cols,rows):
            self.size = cols,rows
            self.lines.clear()
            out.append(CSI+"0m"+CSI+"2J")
        if cols < 80 or rows < 24:
            msg = ("창을 80x24 이상으로 키워 주세요   Q 종료" if cols >= 42 else
                   "80x24  Q quit")
            return "".join(out)+CSI+"H"+msg[:cols]
        w, h = min(132,cols), min(40,rows)
        for y,line in enumerate(draw(game,w,h).rows()):
            if line != self.lines.get(y):
                out.append(f"{CSI}{(rows-h)//2+y+1};{(cols-w)//2+1}H"+paint(line))
                self.lines[y] = line
        return "".join(out)+CSI+"0m" if out else ""


def run(game, speed=1):
    path = RECORD.with_name(".winter.json")
    checkpoint = None
    def persist():
        nonlocal checkpoint
        try:
            save(game,path)
            game.save_failed = False
            checkpoint = (game.day,game.mode,game.book.spent,game.plan)
        except OSError:
            game.save_failed = True

    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    screen = Display()
    saved = game.best
    try:
        tty.setraw(fd)
        sys.stdout.write(ENTER)
        now = time.monotonic()
        escape = 0
        while not game.quit:
            before,now = now,time.monotonic()
            w,h = os.get_terminal_size()
            ready = w >= 80 and h >= 24
            if ready:
                game.step(min(.20,now-before)*speed)
            if game.winter and checkpoint != (game.day,game.mode,game.book.spent,game.plan):
                persist()
            if game.best > saved:
                game.save_failed = not write_best(game.best)
                saved = game.best
            sys.stdout.write(screen.render(game,w,h))
            sys.stdout.flush()
            if not select.select([fd],[],[],max(0,now+1/24-time.monotonic()))[0]:
                continue
            data = os.read(fd,256)
            if not data:
                break
            for ch in data:
                if ch == 27:
                    escape = 1
                    continue
                if escape and ch not in (3,113,81):
                    if escape == 1 and ch in (91,79):
                        escape = 2
                        continue
                    if escape == 2 and not 64 <= ch <= 126:
                        continue
                    escape = 0
                    if ch not in (32,112,80):
                        continue
                key = "q" if ch == 3 else chr(ch).lower()
                if ready or key == "q":
                    if game.mode=="ready" and not game.paused and key in ("w","c"):
                        try:
                            if key=="c":
                                game = restore(path,game.best)
                            else:
                                if path.exists():
                                    # Keep earlier runs intact, even if unreadable.
                                    backup = path.with_name(f".winter-{time.time_ns()}.json")
                                    with backup.open("xb") as out:
                                        out.write(path.read_bytes())
                                game = Winter(game.seed,game.best)
                            checkpoint = None
                        except (OSError,ValueError,KeyError,TypeError,IndexError):
                            game.notice = "저장 확인 실패  /  W 새 겨울   C 이어하기"
                    elif game.winter and game.mode=="result" and not game.paused and key in ("r"," "):
                        persist()
                        game = Game(game.seed,False,game.best)
                    else:
                        game.key(key)
    finally:
        termios.tcsetattr(fd,termios.TCSAFLUSH,old)
        sys.stdout.write(LEAVE)
        sys.stdout.flush()
        if game.winter:
            persist()


def stop(*_):
    raise KeyboardInterrupt


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="눈꽃 붕어빵")
    parser.add_argument("--demo", action="store_true", help="자동 데모")
    parser.add_argument("--seed", type=int, help="주문 난수 시드")
    args = parser.parse_args()
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        sys.exit("터미널에서 python3 bungeoppang.py 를 실행해 주세요.")
    for sig in (signal.SIGTERM,signal.SIGHUP):
        signal.signal(sig,stop)
    try:
        run(Game(args.seed,args.demo,read_best()))
    except KeyboardInterrupt:
        pass
