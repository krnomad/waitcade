# WAITCADE

Play a short round of a terminal game while Claude Code, Codex CLI or Antigravity CLI works. When a reply arrives, the game saves and pauses. Press **Enter** to read the reply, then resume the same round during your next task.

## Try it without an account

```sh
uv tool install waitcade
waitcade trial --lang en
```

The offline trial simulates a 12-second task and uses separate saves. You can also run `waitcade play --lang en` to open the library directly.

## Keep using your usual commands

After installing the CLI tools you use, connect them once in zsh or Bash.

```sh
waitcade enable --dry-run
waitcade enable
waitcade status
```

Open a new interactive terminal and type `codex`, `claude` or `agy` in your usual project. To select just one CLI, use `waitcade enable codex`. The selection replaces any previous one. Installation alone leaves settings unchanged.

WAITCADE adds a marked block to your shell startup file and stores the loader under `~/.config/waitcade/`. It adds user hooks to `$CODEX_HOME/hooks.json` (normally `~/.codex/hooks.json`) and `~/.gemini/config/hooks.json`. Claude gets per-session hooks. **Review the five new Codex commands in `/hooks` before trusting them.** Existing aliases and functions take precedence. Use `command codex` to bypass the integration once.

Run `waitcade disable` before removing the package, then `waitcade status` to confirm. Uninstall with your original tool, for example `uv tool uninstall waitcade`. Reopen your terminal. Saved games and project files remain.

## Launch an agent in a separate workspace

Install and sign in to the agent's own CLI first. Choose one command in a UTF-8 terminal with at least 80 columns and 24 rows.

```sh
WAITCADE_LANG=en waitcade claude
WAITCADE_LANG=en waitcade codex
WAITCADE_LANG=en waitcade agy
```

Each command starts a new session in a separate workspace. Review the folder and hooks before granting trust. Claude uses session-only settings. Codex and Antigravity create local hook files in their respective workspaces. Use `--workspace "$PWD"` to work in your current project. For Codex and Antigravity this can add a local hook file to that project.

After about three seconds, click the bottom row or press **F8** to resume and **F9** to browse. If the response arrives sooner, the invitation stays hidden. Ignore it to continue typing. Use the function keys if your terminal does not report clicks.

- Ten games include fishing, a boss rush, racing, sword duels, baseball, aerial swings, two survival games and two shop simulations.
- The launcher, MOONFIN and ECLIPSE support Korean and English. Eight games use Korean in-game. Korean is the default.
- Requires Python 3.9+ and a POSIX terminal. Tested on macOS. The games need no third-party Python dependencies.
- Saves live under `~/.local/state/waitcade` or your configured XDG state directory. WAITCADE does not store prompt or response text in its hook state.

## 한국어

`waitcade enable`을 한 번 실행하고 새 터미널에서 `codex`, `claude`, `agy`를 평소처럼 사용하세요. Codex는 `/hooks`에서 새 훅을 검토하고 승인해야 합니다. 삭제 전에는 `waitcade disable`을 먼저 실행하세요.

`waitcade trial`로 계정 없이 체험하거나 `waitcade claude`, `waitcade codex`, `waitcade agy`로 새 세션을 여세요. 작업 중 하단 안내에서 **F8**로 최근 게임을 이어가거나 **F9**로 게임 10종을 고를 수 있습니다. 응답이 오면 게임이 자동 저장되고 멈춥니다. **Enter**로 돌아가 답변을 확인하세요.
