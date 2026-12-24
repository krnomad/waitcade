"""Offline release gate. Use the shipped code from paths containing spaces."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DIST = ROOT / "dist"
VERSION = (HERE / "VERSION").read_text().strip()


def run(*args, **kwargs):
    print("+", *args, flush=True)
    subprocess.run(args, check=True, **kwargs)


def check():
    for line in (DIST / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split()
        if digest != hashlib.sha256((DIST / name).read_bytes()).hexdigest():
            raise ValueError(name)
    archive = DIST / f"WAITCADE-{VERSION}.zip"
    wheel = DIST / f"waitcade-{VERSION}-py3-none-any.whl"
    source = DIST / f"waitcade-{VERSION}.tar.gz"
    # ZIP and wheel must have exactly the same runtime.
    with zipfile.ZipFile(wheel) as w, zipfile.ZipFile(archive) as z:

        def runtime(files, prefix):
            return {
                p[len(prefix) :]: files.read(p)
                for p in files.namelist()
                if p.startswith(prefix) and not p.endswith("/")
            }

        shipped = runtime(w, "waitcade/app/")
        prefix = f"waitcade-{VERSION}/src/waitcade/app/"
        with tarfile.open(source) as tar:
            packaged = {
                f.name[len(prefix) :]: tar.extractfile(f).read()
                for f in tar
                if f.isfile() and f.name.startswith(prefix)
            }
        if shipped != packaged:
            raise ValueError("Source distribution does not match wheel")
        if not shipped or shipped != runtime(z, f"WAITCADE-{VERSION}/app/"):
            raise ValueError("Runtime differs between packages")
        for name in shipped:
            if name != "VERSION" and (
                not name.endswith(".py") or name.startswith("/") or ".." in Path(name).parts
            ):
                raise ValueError(name)
    with tempfile.TemporaryDirectory(prefix="WC test ") as tmp:
        home = Path(tmp).resolve()
        env = dict(
            os.environ,
            HOME=str(home),
            XDG_STATE_HOME=str(home / "state"),
            XDG_DATA_HOME=str(home / "data"),
            ECLIPSE_HOME=str(home / "eclipse"),
            PYTHONNOUSERSITE="1",
            PYTHONDONTWRITEBYTECODE="1",
        )
        for key in list(env):
            if key.startswith("WAITCADE_") or key in ("PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV"):
                del env[key]
        run("unzip", "-q", archive, "-d", home)
        portable = home / f"WAITCADE-{VERSION}"
        run("uv", "venv", "--offline", "--no-project", "--python", sys.executable, home / "venv")
        binary = home / "venv/bin"
        run("uv", "pip", "install", "--offline", "--no-index", "--python", binary / "python", wheel)
        env["PATH"] = str(binary) + os.pathsep + env["PATH"]
        for cli in (binary / "waitcade", portable / "waitcade"):
            version = subprocess.check_output([cli, "--version"], cwd=home, env=env, text=True)
            if version.strip() != f"WAITCADE {VERSION}":
                raise ValueError(version)
            for agent in ("agy", "codex", "claude"):
                config = json.loads(
                    subprocess.check_output([cli, "config", agent], cwd=home, env=env)
                )
                if str(home) not in str(config):
                    raise ValueError("Hook does not point to isolated install")
        for launcher in portable.glob("*.command"):
            if not os.access(launcher, os.X_OK):
                raise ValueError(launcher)
        # Import only the released modules. The test harness lives outside the checkout.
        tests = home / "tests"
        tests.mkdir()
        for name in ("test_library.py", "test_terminal.py", "test_collection.py"):
            shutil.copyfile(ROOT / "waitcade" / name, tests / name)
        installed = next((home / "venv/lib").glob("python*/site-packages/waitcade/app/waitcade"))
        for folder, cli, suite in [
            (installed, binary / "waitcade", ["test_library", "test_terminal", "test_collection"]),
            (portable / "app/waitcade", portable / "waitcade", ["test_terminal"]),
        ]:
            # The PTY harness launches a Python script. Forward to the public
            # entry point so a broken console script or shell wrapper fails too.
            proxy = tests / "launch.py"
            proxy.write_text(
                "import os, sys\n"
                f"command = {str(cli)!r}\n"
                "os.execv(command, [command, *sys.argv[1:]])\n"
            )
            run(
                binary / "python",
                "-c",
                "import unittest,sys,test_library,test_terminal;"
                "from pathlib import Path;"
                "test_library.SCRIPT=test_terminal.ARCADE=Path(sys.argv.pop(1));"
                "unittest.main(module=None,verbosity=2)",
                proxy,
                *suite,
                cwd=tests,
                env=dict(env, PYTHONPATH=str(folder)),
            )
    print("Release verified", VERSION)


if __name__ == "__main__":
    check()
