"""Short integration check for the macOS launcher, real pause, demo and resize."""
import fcntl
import os
from pathlib import Path
import pty
import select
import struct
import shutil
import tempfile
import subprocess
import termios
import time
import unittest


class Terminal(unittest.TestCase):
    def test_winter(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for name in ("Snow.command","bungeoppang.py","stall.py","screens.py","pixels.py","winter.py"):
                shutil.copy2(Path(__file__).with_name(name),folder)
            launch = folder/"Snow.command"
            (folder/".best").write_text("123")
            self.launch(launch,b"w")
            path = folder/".winter.json"
            first = path.read_bytes()
            self.launch(launch,b"c")
            self.assertEqual((folder/".best").read_text(),"123")
            previous = path.read_bytes()
            self.launch(launch,b"w")
            self.assertEqual(next(folder.glob(".winter-*.json")).read_bytes(),previous)
            self.assertTrue(first)

    def test_launcher(self):
        self.launch(Path(__file__).resolve().with_name("Snow.command"))

    def launch(self,launcher,winter=None):
        master, slave = pty.openpty()

        def resize(w,h):
            fcntl.ioctl(slave,termios.TIOCSWINSZ,struct.pack("HHHH",h,w,0,0))

        def until(text):
            output = bytearray()
            deadline = time.monotonic()+3
            while text.encode() not in output:
                if select.select([master],[],[],.05)[0]:
                    output.extend(os.read(master,65536))
                self.assertLess(time.monotonic(),deadline,output[-200:])
            return output

        resize(80,24)
        original = termios.tcgetattr(slave)
        p = subprocess.Popen([str(launcher),
                              "--seed","12","--demo"],stdin=slave,stdout=slave,stderr=slave)
        try:
            until("자동 시연 중")
            os.write(master,b" ")
            until("첫 손님 팥 1개")
            if winter:
                os.write(master,winter)
                if winter==b"c":
                    until("* 일시정지 *")
                    os.write(master,b"p")
                    until("슈 0")
                else:
                    until("강변 정류장")
                    os.write(master,b"1")
                    until("*뒤집기")
                    os.write(master,b"1")
                    until("*꺼내기")
                    os.write(master,b"1")
                    until("단골 +1")
                resize(120,36)
                until("버스 기사")
                os.write(master,b"q")
                until("\033[?1049l")
                self.assertEqual(p.wait(timeout=2),0)
                self.assertEqual(termios.tcgetattr(slave),original)
                return
            os.write(master,b"1")
            until("앞면...")
            resize(30,15)
            until("80x24")
            time.sleep(1.2)
            resize(80,24)
            output = until("앞면...")
            self.assertIn("마감 48초".encode(),output)
            os.write(master,b"p")
            until("* 일시정지 *")
            os.write(master,b"\x03")
            until("\033[?1049l")
            self.assertEqual(p.wait(timeout=2),0)
            self.assertEqual(termios.tcgetattr(slave),original)
        finally:
            if p.poll() is None:
                p.kill()
                p.wait()
            os.close(slave)
            os.close(master)
