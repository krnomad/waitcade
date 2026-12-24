# WAITCADE

Play a short round of a terminal game while Claude Code, Codex CLI or Antigravity CLI works. When a reply arrives, the game saves and pauses. Press **Enter** to read the reply, then resume the same round during your next task.

## Try it without an account

```sh
uv tool install waitcade
waitcade trial --lang en
```

The offline trial simulates a 12-second task and uses separate saves. You can also run `waitcade play --lang en` to open the library directly.

## Launch an agent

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

`waitcade trial`로 계정 없이 체험하거나 `waitcade claude`, `waitcade codex`, `waitcade agy`로 새 세션을 여세요. 작업 중 하단 안내에서 **F8**로 최근 게임을 이어가거나 **F9**로 게임 10종을 고를 수 있습니다. 응답이 오면 게임이 자동 저장되고 멈춥니다. **Enter**로 돌아가 답변을 확인하세요.
