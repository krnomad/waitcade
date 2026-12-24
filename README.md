# WAITCADE

**Play a round while your coding agent works.** Ten terminal games for Claude Code, Codex CLI and Antigravity CLI. When the reply arrives, your game saves and pauses. Press Enter to read the answer, then pick up where you left off during the next task.

**English** · [한국어](README.ko.md) · [Game library](#ten-games) · [Build and release](release/BUILD.md)

```text
🎮 A quick game?  [F8 Resume ECLIPSE]  [F9 Games]
```

The invitation appears about three seconds into a task. Until you choose a game, your input stays with the agent. If the task finishes first, the invitation never appears.

## Try it in one minute

Use Python 3.9+ in a UTF-8 POSIX terminal. Tested on macOS. At **80×24** or larger all ten games are available. At 72–79 columns, choose MOONFIN or ECLIPSE.

```sh
git clone https://github.com/krnomad/waitcade.git
cd waitcade
python3 waitcade/arcade.py trial --lang en
```

The trial simulates a 12-second task, needs no account and keeps separate saves. On macOS, you can also open [Trial.command](waitcade/Trial.command).

1. Click **Games** or press **F9**. Choose a game with ↑/↓ and Enter. Esc closes the library.
2. When the task finishes, press **Enter** to return to the reply or **Space** to keep playing.
3. Start another task. Click the left button or press **F8** to resume the most recent save that fits your terminal. With no saves, it starts ECLIPSE.

If clicks do not reach the CLI, use the function keys. Some Mac keyboards require Fn. To play independently, run `python3 waitcade/arcade.py play --lang en`.

## Use your agent

Install and sign in to your preferred CLI. Run one of these from the repository root. Each starts a new session in a dedicated workspace. Existing sessions stay separate.

| Agent | Command | macOS launcher | First launch |
| --- | --- | --- | --- |
| Claude Code | `WAITCADE_LANG=en python3 waitcade/arcade.py claude` | [Claude.command](waitcade/Claude.command) | Session-only hooks, plan mode |
| Codex CLI | `WAITCADE_LANG=en python3 waitcade/arcade.py codex` | [Codex.command](waitcade/Codex.command) | Read-only sandbox, review five local hooks with `/hooks` |
| Antigravity CLI | `WAITCADE_LANG=en python3 waitcade/arcade.py agy` | [AGY.command](waitcade/AGY.command) | Project-local hooks and full-screen mode |

To install the command locally with [uv](https://docs.astral.sh/uv/), build from this checkout using uv 0.10.x. The games have no third-party Python runtime dependencies.

```sh
python3 release/build.py
uv tool install ./dist/waitcade-0.1.0-py3-none-any.whl
WAITCADE_LANG=en waitcade claude --workspace "$PWD"
```

**Before using an existing project**, review the folder and commands. Adding `--workspace "$PWD"` uses the project's normal permissions. Claude passes hooks for this session only. Codex and AGY can create `.codex/hooks.json` or `.agents/hooks.json` in that project. If the hook settings conflict, WAITCADE stops and leaves them intact. Keep machine-specific paths out of shared commits. For setup and removal see the [installation guide](release/README.md).

## Ten games

[![MOONFIN fishing in the terminal](tui-game/preview.gif)](tui-game/README.md)

| Game | Your next move | In-game text |
| --- | --- | --- |
| [MOONFIN](tui-game/README.md) | Cast a line and reel in a catch | EN / KO |
| [ECLIPSE](tui-game-3-eclipse/README.md) | Reflect attacks from four guardians | EN / KO |
| [SUNSHIFT](tui-game-2-car-racing/README.md) | Weave through traffic and dodge oil slicks | KO |
| [SHADOW BLADE](tui-game-6-shadow-blade/README.md) | Time a parry in a rainy bamboo grove | KO |
| [MOONSHOT](tui-game-8-moonshot/README.md) | Read the pitch and hit a home run | KO |
| [SKYHOOK](tui-game-9-skyhook/README.md) | Swing through rings and land safely | KO |
| [BLACK RAIN](tui-game-10-black-rain/README.md) | Spot a hidden target in the falling rain (flashes) | KO |
| [BACKSPACE](tui-game-11-backspace/README.md) | Capture territory with your cursor | KO |
| [눈꽃 붕어빵](tui-game-12-bungeoppang/README.md) | Run a winter street pastry stall | KO |
| [별밤 PC방](tui-game-13-pcbang/README.md) | Manage a late-night PC café | KO |

The launcher defaults to Korean. Set `WAITCADE_LANG=en` for English or `auto` to follow your locale. Use `WAITCADE_DELAY=1` to show the invitation after one second.

## What stays on your machine

The three CLIs and standalone play share saves under `${XDG_STATE_HOME:-$HOME/.local/state}/waitcade/library/slots`. Hook state contains a token, status, timestamp and turn ID when available. WAITCADE does not write prompt or answer text to those files. While playing, agent output waits in memory. The agent's own history settings still apply.

[Developer notes](waitcade/README.md) · [Release checks](release/BUILD.md) · [Report an issue](https://github.com/krnomad/waitcade/issues)
