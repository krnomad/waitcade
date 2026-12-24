"""Stage only runtime code, then build both release formats from that same tree."""

import hashlib
import os
import re
import runpy
import shutil
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DIST = ROOT / "dist"
VERSION = (HERE / "VERSION").read_text().strip()
GAMES = runpy.run_path(str(ROOT / "waitcade/catalog.py"))["GAMES"]
MODULES = {
    "waitcade": "arcade catalog extra game_state integration invitation terminal trial waitcade_gate waitcade_i18n",
    "moonfin": "art ocean screens suspend texts_en voyage waitcade_gate waitcade_i18n",
    "eclipse": "battle beasts dragon effects guardians journey moon_ui pixels screens sky suspend texts_en waitcade_gate waitcade_i18n",
    "sunshift": "art race screens tour",
    "shadow_blade": "duel grove ink road road_ui scenery stage steel",
    "moonshot": "derby league paint park players scene",
    "skyhook": "art expedition flight stage",
    "black_rain": "hunt night route scene shapes storm",
    "backspace": "campaign engine pilot screen",
    "bungeoppang": "pixels screens stall winter",
    "pcbang": "art club season simulate ui",
}
LAUNCHERS = {"AGY": "agy", "Codex": "codex", "Claude": "claude", "Trial": "trial", "Demo": "demo"}


def stage(app):
    groups = {"waitcade": MODULES["waitcade"]}
    for directory, filename in GAMES:
        name = Path(filename).stem
        groups[directory] = name + " " + MODULES[name]
    for directory, modules in groups.items():
        (app / directory).mkdir(parents=True)
        for name in modules.split():
            path = Path(directory) / (name + ".py")
            src = (ROOT / path).resolve(strict=True)
            src.relative_to(ROOT)
            shutil.copyfile(src, app / path)
    shutil.copyfile(HERE / "VERSION", app / "VERSION")


def portable(app, path):
    with zipfile.ZipFile(path, "w") as archive:

        def write(name, content, executable=False):
            entry = zipfile.ZipInfo(f"WAITCADE-{VERSION}/{name}")
            entry.create_system = 3
            entry.external_attr = (0o100755 if executable else 0o100644) << 16
            archive.writestr(entry, content, compress_type=zipfile.ZIP_DEFLATED)

        for file in sorted(app.rglob("*")):
            if file.is_file():
                write(file.relative_to(app.parent).as_posix(), file.read_bytes())
        write("README.md", (HERE / "README.md").read_bytes())
        write(
            "waitcade",
            '#!/bin/sh\nexec python3 "$(dirname "$0")/app/waitcade/arcade.py" "$@"\n',
            True,
        )
        for label, action in LAUNCHERS.items():
            write(
                label + ".command",
                "#!/bin/zsh -l\n"
                'export PATH="$PATH:$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin"\n'
                'exec "${0:A:h}/waitcade" ' + action + ' "$@"\n',
                True,
            )


def main():
    if not re.fullmatch(r"\d+\.\d+\.\d+", VERSION):
        raise ValueError("Expected major.minor.patch")
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)
        package = project / "src/waitcade"
        stage(package / "app")
        shutil.copyfile(HERE / "entry.py", package / "__init__.py")
        (package / "__main__.py").write_text("from . import main\n\nmain()\n")
        shutil.copyfile(HERE / "PYPI.md", project / "README.md")
        (project / "pyproject.toml").write_text(
            (HERE / "pyproject.toml.in").read_text().replace("@VERSION@", VERSION)
        )
        subprocess.run(
            ["uv", "build", "--offline", "--no-config"],
            cwd=project,
            env=dict(os.environ, SOURCE_DATE_EPOCH="315532800"),
            check=True,
        )
        (wheel,) = (project / "dist").glob("*.whl")
        (source,) = (project / "dist").glob("*.tar.gz")
        archive = project / f"WAITCADE-{VERSION}.zip"
        portable(package / "app", archive)
        sums = []
        with tarfile.open(source) as tar:
            for member in tar:
                if member.isdir():
                    continue
                if (
                    not member.isfile()
                    or str(Path.home()).encode() in tar.extractfile(member).read()
                ):
                    raise ValueError(f"Unexpected file or local path in {member.name}")
        for artifact in (archive, wheel):
            with zipfile.ZipFile(artifact) as z:
                if z.testzip() or any(str(Path.home()).encode() in z.read(f) for f in z.namelist()):
                    raise ValueError(f"Invalid archive or local path in {artifact.name}")
        DIST.mkdir(exist_ok=True)
        for artifact in (archive, wheel, source):
            sums.append(f"{hashlib.sha256(artifact.read_bytes()).hexdigest()}  {artifact.name}\n")
            shutil.copyfile(artifact, DIST / artifact.name)
        (DIST / "SHA256SUMS").write_text("".join(sums))
        print("".join(sums), end="")


if __name__ == "__main__":
    main()
