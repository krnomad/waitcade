# WAITCADE  [![PyPI](https://img.shields.io/pypi/v/waitcade)](https://pypi.org/project/waitcade/) [![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB)](https://pypi.org/project/waitcade/#files)

**English** · [한국어](README.ko.md) · [Ten games](#ten-games) · [Manual install](#install-from-pypi-and-try-it) · [Use your agent](#use-your-agent) · [Uninstall](#disconnect-and-uninstall)

**Play a round while your coding agent works.** Your game saves when the reply arrives. Resume it on the next task.

**Copy this prompt into your coding agent to install WAITCADE.**

```text
Install or upgrade waitcade from PyPI to 0.2.0+ for my user account.
If unavailable, use the 0.2.0 wheel built from this checkout.
Check waitcade --version and preview changes with waitcade enable --dry-run.
Run waitcade enable for my installed CLIs, then verify with waitcade status.
Keep existing hooks, aliases and project files. Leave Codex hook trust to me.
Show me how to use my normal commands in a new terminal.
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

Use Python 3.9+ and a UTF-8 POSIX terminal. Tested on macOS. Installing from [PyPI](https://pypi.org/project/waitcade/) adds the command. **Version 0.2.0+** also supports one-time shell setup.

```sh
uv tool install 'waitcade>=0.2.0'
waitcade --version
waitcade enable
waitcade status
```

For an existing installation, upgrade with the same tool, for example `uv tool upgrade waitcade` or `python3 -m pip install -U 'waitcade>=0.2.0'`. If PyPI still lists only 0.1.0, [build from this checkout](release/BUILD.md) and run `uv tool install ./dist/waitcade-0.2.0-py3-none-any.whl`.

For a quick preview, run `uvx waitcade trial --lang en` or `waitcade trial --lang en` after installation. The offline trial simulates a 12-second task and keeps separate saves. Use a persistent installation for `enable` because the hooks reference its location.

## Play while you wait

```text
🎮 A quick game?  [F8 Resume ECLIPSE]  [F9 Games]
```

The invitation appears about three seconds into a task. Until you choose a game, your input stays with the agent. If the task finishes first, the invitation never appears.

1. Click **Games** or press **F9**. Choose a game with ↑/↓ and Enter. Esc closes the library.
2. When the task finishes, press **Enter** to return to the reply or **Space** to keep playing.
3. Start another task. Click the left button or press **F8** to resume the most recent save that fits your terminal. With no saves, it starts ECLIPSE.

To play independently, run `waitcade play --lang en`. At **80×24** or larger all ten games are available. At 72–79 columns, choose MOONFIN or ECLIPSE. If clicks do not reach the CLI, use F8 and F9. Some Mac keyboards require Fn.

The launcher defaults to Korean. Set `WAITCADE_LANG=en` for English or `auto` to follow your locale. Use `WAITCADE_DELAY=1` to show the invitation after one second.

## Use your agent

After running `waitcade enable` once, **open a new terminal**. Use your usual commands in any project. Existing sessions stay separate.

| Usual command | How it connects |
| --- | --- |
| `codex` | Adds [user hooks](https://learn.chatgpt.com/docs/hooks) to `$CODEX_HOME/hooks.json`, normally `~/.codex/hooks.json`. Review and trust the five WAITCADE hooks yourself in `/hooks` on first launch. |
| `claude` | Passes [Claude Code hooks](https://code.claude.com/docs/en/hooks) via `--settings` for this session only. Your Claude settings file stays untouched. |
| `agy` | Adds a `waitcade` group to [AGY user hooks](https://antigravity.google/docs/hooks/?tab=cli) in `~/.gemini/config/hooks.json`. |

Hooks signal task progress. Interactive zsh and Bash functions connect the terminal for the bottom row and game controls. Setup leaves project files, working directory and agent permission settings alone.

- Preview with `waitcade enable --dry-run`. By default it connects supported CLIs on PATH. Rerunning with names, for example `waitcade enable codex claude`, replaces the previous selection.
- A marked block loads from `.zshrc` or from `.bashrc` and the Bash login profile. Override shell detection with `--shell zsh` or `--shell bash`. Setup records live in `~/.config/waitcade/`.
- `waitcade status` checks files. Use `type codex` in a new shell to verify the function loaded. Existing aliases and functions take precedence. Use `command codex` to skip once. Pipes, `codex exec`, `claude -p` and `agy --print` pass through.
- For a separate playground, you can still use `waitcade codex`, `waitcade claude` or `waitcade agy`. [Manual setup and limitations](release/README.md)

## Disconnect and uninstall

Copy this prompt into your coding agent.

```text
Find my WAITCADE installation and how it was installed. For 0.2.0 or later,
run waitcade disable first and confirm with waitcade status. If that fails,
stop before uninstalling and tell me why. Version 0.1.0 has no disable step.
Use the original package manager to remove just waitcade. Preserve game saves,
other hooks and project files. Verify the original commands in a new shell.
```

For manual removal, **run `waitcade disable` before uninstalling**. You can stop there and keep the games. Check `waitcade status`, then use the matching command, `uv tool uninstall waitcade`, `pipx uninstall waitcade` or `python3 -m pip uninstall waitcade`. Open a fresh terminal. Previously added project hooks are left intact.

## What stays on your machine

The three CLIs and standalone play share saves under `${XDG_STATE_HOME:-$HOME/.local/state}/waitcade/library/slots`. Hook state contains a token, status, timestamp and turn ID when available. WAITCADE does not write prompt or answer text to those files. While playing, agent output waits in memory. The agent's own history settings still apply.

[Developer notes](waitcade/README.md) · [Release checks](release/BUILD.md) · [Report an issue](https://github.com/krnomad/waitcade/issues)
