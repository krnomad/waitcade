# WAITCADE  [![PyPI](https://img.shields.io/pypi/v/waitcade)](https://pypi.org/project/waitcade/) [![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB)](https://pypi.org/project/waitcade/#files)

**English** · [한국어](README.ko.md) · [Ten games](#ten-games) · [Manual install](#install-from-pypi-and-try-it) · [Use your agent](#use-your-agent)

**Play a round while your coding agent works.** Your game saves when the reply arrives. Resume it on the next task.

**Copy this prompt into your coding agent to install WAITCADE.**

```text
Install waitcade from PyPI with uv tool install waitcade, pipx, or a dedicated
virtual environment. Leave my projects and agent settings unchanged. Verify
waitcade --version. Show me how to run the English trial in a new terminal
and launch it with whichever of Claude Code, Codex CLI or Antigravity I have.
```

<p align="center">
  <a href="tui-game-3-eclipse/README.md"><img src="docs/previews/eclipse-dragon.gif" width="760" alt="A rider reflecting a fireball from the dragon coiled around the moon in ECLIPSE"></a><br>
  <strong>ECLIPSE</strong> · Press <kbd>Space</kbd> just as the dragon’s fireball reaches you.
</p>

## Ten games

Click a preview for the controls. MOONFIN and ECLIPSE support English and Korean. The other eight games use Korean. Some scenes contain brief flashes.

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="tui-game-3-eclipse/README.md"><img src="docs/previews/eclipse.gif" width="400" alt="A phoenix fires at the rider"></a><br>
      <strong><a href="tui-game-3-eclipse/README.md">ECLIPSE</a></strong><br>
      Reflect the phoenix’s fire back at it.
    </td>
    <td width="50%" valign="top">
      <a href="tui-game-2-car-racing/README.md"><img src="docs/previews/sunshift.gif" width="400" alt="A mint coupe rounding a coastal bend"></a><br>
      <strong><a href="tui-game-2-car-racing/README.md">SUNSHIFT</a></strong><br>
      Dodge traffic on a sunset coastal drive.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="tui-game/README.md"><img src="docs/previews/moonfin.gif" width="400" alt="A fishing line drops among colorful fish"></a><br>
      <strong><a href="tui-game/README.md">MOONFIN</a></strong><br>
      Wait for a bite, then reel in your catch.
    </td>
    <td width="50%" valign="top">
      <a href="tui-game-9-skyhook/README.md"><img src="docs/previews/skyhook.gif" width="400" alt="A runner swings between floating rings"></a><br>
      <strong><a href="tui-game-9-skyhook/README.md">SKYHOOK</a></strong><br>
      Let go at the top of your swing to clear the rooftops.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="tui-game-6-shadow-blade/README.md"><img src="docs/previews/shadow-blade.gif" width="400" alt="Two swordsmen clash in a bamboo grove"></a><br>
      <strong><a href="tui-game-6-shadow-blade/README.md">SHADOW BLADE</a></strong><br>
      Parry a sword strike in the rain and counterattack.
    </td>
    <td width="50%" valign="top">
      <a href="tui-game-8-moonshot/README.md"><img src="docs/previews/moonshot.gif" width="400" alt="A batter swings at a pitch under a pink sky"></a><br>
      <strong><a href="tui-game-8-moonshot/README.md">MOONSHOT</a></strong><br>
      Read the pitch and send it over the fence.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="tui-game-12-bungeoppang/README.md"><img src="docs/previews/bungeoppang.gif" width="400" alt="Golden pastries cooking at a snowy street stall"></a><br>
      <strong><a href="tui-game-12-bungeoppang/README.md">Snowy Bungeoppang</a></strong><br>
      Fill three molds and serve hot fish-shaped pastries.
    </td>
    <td width="50%" valign="top">
      <a href="tui-game-13-pcbang/README.md"><img src="docs/previews/pcbang.gif" width="400" alt="Players filling the rows of a neon PC café"></a><br>
      <strong><a href="tui-game-13-pcbang/README.md">Starlight PC Café</a></strong><br>
      Seat late-night gaming groups together as your café grows.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="tui-game-10-black-rain/README.md"><img src="docs/previews/black-rain.gif" width="400" alt="Rain reveals a silhouette under the crosshair"></a><br>
      <strong><a href="tui-game-10-black-rain/README.md">BLACK RAIN</a></strong><br>
      Aim where the rain breaks to hit an invisible target.
    </td>
    <td width="50%" valign="top">
      <a href="tui-game-11-backspace/README.md"><img src="docs/previews/backspace.gif" width="400" alt="A cursor weaving through a swarm of text"></a><br>
      <strong><a href="tui-game-11-backspace/README.md">BACKSPACE</a></strong><br>
      Draw a loop with your cursor to capture stray text.
    </td>
  </tr>
</table>

## Install from PyPI and try it

[WAITCADE on PyPI](https://pypi.org/project/waitcade/) requires Python 3.9+ and a UTF-8 POSIX terminal. Tested on macOS.

```sh
pip install waitcade
waitcade trial --lang en
```

Prefer [uv](https://docs.astral.sh/uv/)? Install with `uv tool install waitcade` or try it directly with `uvx waitcade trial --lang en`. The offline trial simulates a 12-second task, needs no account and keeps separate saves.

## Play while you wait

```text
🎮 A quick game?  [F8 Resume ECLIPSE]  [F9 Games]
```

The invitation appears about three seconds into a task. Until you choose a game, your input stays with the agent. If the task finishes first, the invitation never appears.

1. Click **Games** or press **F9**. Choose a game with ↑/↓ and Enter. Esc closes the library.
2. When the task finishes, press **Enter** to return to the reply or **Space** to keep playing.
3. Start another task. Click the left button or press **F8** to resume the most recent save that fits your terminal. With no saves, it starts ECLIPSE.

To play independently, run `waitcade play --lang en`. At **80×24** or larger all ten games are available. At 72–79 columns, choose MOONFIN or ECLIPSE. If clicks do not reach the CLI, use F8 and F9. Some Mac keyboards require Fn.

## Use your agent

Install and sign in to your preferred CLI, then run one of the commands below. Each starts a new session in a dedicated workspace. Existing sessions stay separate.

| Agent | Command | First launch |
| --- | --- | --- |
| Claude Code | `WAITCADE_LANG=en waitcade claude` | Session-only hooks, plan mode |
| Codex CLI | `WAITCADE_LANG=en waitcade codex` | Read-only sandbox, review five local hooks with `/hooks` |
| Antigravity CLI | `WAITCADE_LANG=en waitcade agy` | Project-local hooks and full-screen mode |

To use Claude Code in your current project, run this from the project directory.

```sh
WAITCADE_LANG=en waitcade claude --workspace "$PWD"
```

**Before using an existing project**, review the folder and commands. Adding `--workspace "$PWD"` uses the project's normal permissions. Claude passes hooks for this session only. Codex and AGY can create `.codex/hooks.json` or `.agents/hooks.json` in that project. If the hook settings conflict, WAITCADE stops and leaves them intact. Keep machine-specific paths out of shared commits. For setup and removal see the [installation guide](release/README.md).

If you have the source or portable ZIP, macOS also supports `Trial.command`, `Claude.command`, `Codex.command` and `AGY.command`. See the [source guide](waitcade/README.md).

The launcher defaults to Korean. Set `WAITCADE_LANG=en` for English or `auto` to follow your locale. Use `WAITCADE_DELAY=1` to show the invitation after one second.

## What stays on your machine

The three CLIs and standalone play share saves under `${XDG_STATE_HOME:-$HOME/.local/state}/waitcade/library/slots`. Hook state contains a token, status, timestamp and turn ID when available. WAITCADE does not write prompt or answer text to those files. While playing, agent output waits in memory. The agent's own history settings still apply.

[Developer notes](waitcade/README.md) · [Release checks](release/BUILD.md) · [Report an issue](https://github.com/krnomad/waitcade/issues)
