"""Drive the actual terminal using only its visible output. No demo commands."""
import codecs
import fcntl
import os
from pathlib import Path
import pty
import re
import select
import struct
import subprocess
import sys
import tempfile
import termios
import time

# Use a disposable score file in this project, even on failed checks.
BOOT = """import bungeoppang as app,sys
app.RECORD=app.Path(sys.argv[1])
app.run(app.Game(1), float(sys.argv[2]))
"""
CSI = re.compile(r"\033\[([?;0-9]*)([a-zA-Z])")
POS = re.compile(r"\033\[(\d+);1H")
SPEED = 1 if "--real" in sys.argv else 3


def main(path):
    master, slave = pty.openpty()
    original = termios.tcgetattr(slave)
    def resize(w,h):
        fcntl.ioctl(slave,termios.TIOCSWINSZ,struct.pack("HHHH",h,w,0,0))
    resize(80,24)
    process = subprocess.Popen([sys.executable,"-c",BOOT,str(path),str(SPEED)],
                               stdin=slave,stdout=slave,stderr=slave)
    buf = ""
    decode = codecs.getincrementaldecoder("utf-8")()
    def read():
        nonlocal buf
        if select.select([master],[],[],.08)[0]:
            buf += decode.decode(os.read(master,65536))
        if process.poll() is not None and process.returncode:
            raise AssertionError(buf[-800:])
    def send(keys):
        os.write(master,keys.encode())
    def wait(s,timeout=3):
        nonlocal buf
        start = time.monotonic()
        while s not in buf:
            read()
            assert time.monotonic()-start < timeout, (s,CSI.sub("",buf[-900:]))
        buf = buf.split(s,1)[1]
    def screen(frame):
        pieces = POS.split(frame)
        lines = {}
        for j in range(1,len(pieces)-1,2):
            line = CSI.sub("",pieces[j+1])
            if "\033" not in line and sum(1+(ord(ch)>=0xac00) for ch in line)==120:
                lines[int(pieces[j])] = line
        return lines
    try:
        wait("첫 손님 팥 1개")
        start = time.monotonic()
        send("1")
        wait("*뒤집기")
        send("1")
        wait("*꺼내기")
        send("1")
        wait("단골 +1")
        elapsed = (time.monotonic()-start)*SPEED
        assert elapsed < 5
        print(f"첫 거래 {elapsed:.2f}초",flush=True)
        send("p")
        wait("* 일시정지 *")
        resize(45,17)
        wait("80x24")
        resize(120,36)
        wait("* 일시정지 *")
        send("p")
        wait("P 일시정지")
        resize(40,14)
        wait("80x24")
        time.sleep(.35)
        resize(120,36)
        for day in range(1,5):
            start = time.monotonic()
            rows = {}
            switch = 0
            while time.monotonic()-start < 55/SPEED+2:
                read()
                if "정산" in buf or "동네 명물 달성!" in buf or "목표 미달" in buf:
                    break
                if "\033[0m" not in buf:
                    continue
                frame,buf = buf.rsplit("\033[0m",1)
                rows.update(screen(frame))
                if not all(k in rows for k in (16,18,31,32)):
                    continue
                # Count outstanding orders, supply in grills and the next arrival.
                actions = re.findall(r"\[(\d)\] ([^ ]+)",rows[31])
                if len(actions) != (3 if day==1 else 4):
                    continue
                keys = "".join(i for i,a in actions if a.startswith(("*","!","X")))
                if keys:
                    send(keys)
                    rows.pop(31)
                    continue
                empty = [i for i,a in actions if a=="붓기"]
                if not empty:
                    continue
                supply = re.findall(r"슈크림|팥",rows[32])
                if len(supply)!=len(actions):
                    continue
                held = [s for s,(_,a) in zip(supply,actions) if a!="붓기"]
                order = re.findall(r"(팥|슈크림) (\d+)개",rows[16])
                forecast = rows[18]
                match = re.search(r"(\d+)초 후 (?:축제단 )?(팥|슈크림) (\d+)개",forecast)
                if match and int(match[1])<=4:
                    order.append((match[2],match[3]))
                for name,count in re.findall(r"(팥|슈) (\d+)",forecast.split("보온")[-1]):
                    held += ["팥" if name=="팥" else "슈크림"]*int(count)
                need = [f for f,count in order for _ in range(int(count))]
                for f in held:
                    if f in need:
                        need.remove(f)
                if need and time.monotonic()>switch:
                    if need[0] not in forecast[:11]:
                        send("f")
                        switch = time.monotonic()+.09
                    else:
                        send("".join(empty[:need.count(need[0])]))
                        rows.pop(31)
                        switch = time.monotonic()+.08
            if day<4:
                wait("정산")
                print(day,"일 마감",rows.get(2),flush=True)
                send("p")
                wait("* 일시정지 *")
                send("p")
                wait("정산")
                send(str((1,3,2)[day-1]))
                wait("구입 완료!")
                send(" ")
                wait(f"{day+1}일 / 4")
                wait("[4] 붓기")
                print("투자 확인",flush=True)
                resize(80,24)
                wait("\033[2J")
                wait("P 일시정지")
                resize(120,36)
            else:
                wait("동네 명물 달성!")
                wait("신기록!")
                print("축제 성공",path.read_text(),flush=True)
        send("r")
        wait("첫 손님 팥 1개")
        send("q")
        wait("\033[?1049l")
        assert process.wait(2)==0
        restored = termios.tcgetattr(slave)
        assert restored == original,(original,restored)
        print("재도전, 종료, 터미널 복원 확인")
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
        os.close(master)
        os.close(slave)


if __name__=="__main__":
    with tempfile.TemporaryDirectory(dir=".") as d:
        main(Path(d)/"record")
