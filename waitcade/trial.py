"""Offline two-way hook demo. No LLM, network or CLI credentials required."""

import json
import secrets
import subprocess
import sys
import time
from pathlib import Path

from waitcade_i18n import language


def main():
    en = language() == "en"
    session = secrets.token_hex(12)

    def hook(event):
        payload = {"conversationId": session, "hookEventName": event}
        subprocess.run(
            [sys.executable, Path(__file__).with_name("arcade.py"), "hook", "agy"],
            input=json.dumps(payload),
            text=True,
            stdout=subprocess.DEVNULL,
            check=True,
        )

    turn = 1
    while True:
        print(f"\n\033[1;96mWAITCADE  /  {'Demo turn' if en else '모의 작업'} {turn}\033[0m")
        print(
            "Working… Use the bottom row or F8 / F9. The task ends in 12s."
            if en
            else "작업 중… 하단 안내에서 게임을 클릭하거나 F8 / F9를 누르세요. 12초 뒤 작업이 끝납니다.",
            flush=True,
        )
        print("\033[?1000h\033[?1006h", end="", flush=True)
        hook("PreInvocation")
        try:
            time.sleep(12)
        finally:
            hook("Stop")
            print("\033[?1006l\033[?1000l", end="", flush=True)
        print("Response ready." if en else "모의 응답이 도착했습니다.")
        reply = input(
            "Enter  Next task & resume    Q  Quit  > "
            if en
            else "Enter  다음 작업에서 이어하기    Q  종료  > "
        )
        if reply.strip().lower() == "q":
            break
        turn += 1


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        pass
