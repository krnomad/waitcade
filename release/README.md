# WAITCADE

**에이전트가 일하는 동안, 터미널에서 한 판.** Claude Code, Codex CLI, Antigravity CLI와 함께 쓰는 터미널 게임 10종입니다. 작업을 시작하고 약 3초가 지나면 아래 안내가 한 줄 표시됩니다. 응답이 먼저 오면 안내를 건너뜁니다.

```text
🎮 기다리는 동안 한 판?  [F8 ECLIPSE 이어하기]  [F9 게임 목록]
```

## 바로 시작

macOS에서 Python 3.9 이상과 UTF-8 터미널이 필요합니다. 10종 모두 즐기려면 80열 24행 이상을 권장합니다. 72~79열에서는 MOONFIN과 ECLIPSE를 지원합니다. 이 패키지는 Python 표준 라이브러리를 사용합니다. 에이전트와 함께 쓰려면 해당 CLI를 따로 설치하고 로그인하세요.

[PyPI](https://pypi.org/project/waitcade/)에서 설치하면 어느 폴더에서나 `waitcade` 명령을 사용할 수 있습니다.

```sh
pip install waitcade
waitcade trial
```

uv를 사용한다면 `uv tool install waitcade`로 설치하거나 `uvx waitcade trial`로 바로 체험하세요.

**ZIP**을 풀고 macOS에서 `Trial.command`를 열면 계정 없이 모의 작업을 시작합니다. 실제 작업은 `Claude.command`, `Codex.command` 또는 `AGY.command`로 시작하세요. 다운로드한 실행 파일은 출처와 내용을 확인하세요. 터미널에서는 압축을 푼 폴더에서 다음 명령 중 하나를 실행합니다.

```sh
./waitcade trial
./waitcade claude
./waitcade codex
./waitcade agy
./waitcade play
```

**Python wheel**을 받았다면 다음처럼 설치할 수 있습니다. 설치 후에는 어느 폴더에서나 `waitcade` 명령을 사용합니다.

```sh
uv tool install ./waitcade-0.1.0-py3-none-any.whl
waitcade trial
waitcade claude
```

## 한 판 이어 하기

1. 먼저 `trial`에서 12초짜리 모의 작업을 시작합니다. 오른쪽 **게임 목록**을 누른 뒤 게임을 선택합니다. 마우스를 지원하지 않는 터미널이나 tmux에서는 F9를 사용합니다. Mac에서는 Fn 키가 필요할 수 있습니다.
2. 응답이 오면 게임이 저장되고 멈춥니다. Enter로 답변에 돌아가거나 Space로 게임을 계속합니다. 계속하면 해당 작업과의 연결은 끝납니다.
3. 다음 작업에서 왼쪽 버튼 또는 F8로 현재 화면에서 가능한 가장 최근 저장 게임을 이어갑니다. 저장 기록이 없으면 ECLIPSE로 시작합니다. 목록에서 ↑↓로 선택하고 Enter로 실행합니다. Esc로 돌아갑니다.
4. 안내를 무시하면 입력은 계속 에이전트로 전달되고 작업이 끝나면 안내만 사라집니다. 너무 빨리 끝나는 작업에는 `WAITCADE_DELAY=1 waitcade claude`처럼 지연 시간을 줄여 보세요.

## 실제 프로젝트에서 사용

기본 실행은 전용 폴더를 사용합니다. 실제 프로젝트에서 실행하려면 예를 들어 `waitcade claude --workspace "$PWD"`를 사용하세요. 실행 중인 세션에 나중에 연결할 수는 없습니다. 기존 CLI 명령은 그대로 유지됩니다.

| 명령 | 처음 실행할 때 |
| --- | --- |
| `waitcade claude` | [Claude Code](https://code.claude.com/docs/en/hooks)에 이번 실행용 훅을 전달합니다. 전용 폴더에서는 계획 모드로 시작합니다. 프로젝트 설정 파일을 만들지 않습니다. |
| `waitcade codex` | 전용 폴더에서는 읽기 전용 샌드박스를 선택합니다. 폴더와 `.codex/hooks.json`의 [훅 5개](https://learn.chatgpt.com/docs/hooks)를 확인하고 신뢰하는 항목만 승인하세요. `/hooks`에서 확인할 수 있습니다. |
| `waitcade agy` | 전용 폴더에 `.agents/hooks.json`을 만들고 세션에 [전체 화면 모드](https://antigravity.google/docs/settings/?tab=cli)를 적용합니다. |

- 기존 프로젝트를 지정하면 기본 전용 폴더의 계획 모드나 읽기 전용 옵션은 적용하지 않습니다. Codex와 AGY는 지정한 폴더에 훅 파일이 없을 때 만듭니다. 기존 훅이 다르면 보존하고 중단합니다. 설치 경로가 담긴 훅을 공유 저장소에 커밋하지 마세요.
- `--prepare`를 붙이면 에이전트 실행 전에 구성을 확인합니다. Claude는 실행용 설정을 출력하고 Codex와 AGY는 로컬 훅을 준비합니다. 훅은 코드를 실행하므로 경로와 내용을 검토하세요. WAITCADE는 승인을 대신 처리하지 않습니다.
- [Claude 전체 화면](https://code.claude.com/docs/en/terminal-config)은 환경 변수 설정이 없을 때만 활성화합니다. Claude Code 2.1.335 미만에서는 별도 중단 훅이 없어 Esc나 Ctrl+C를 에이전트로 전달하면서 안내를 숨깁니다.
- 상태 폴더는 `${XDG_STATE_HOME:-$HOME/.local/state}/waitcade`입니다. 실제 세 CLI와 `play`는 `library/slots`를 공유합니다. `trial`과 `demo`는 별도 저장소를 씁니다. 전용 폴더는 Claude의 경우 `claude-playground`, 나머지는 `installs/<설치 ID>/` 아래에 있습니다. 경로를 옮기면 새 폴더가 생길 수 있습니다.
- WAITCADE 훅은 요청과 답변 본문을 저장하지 않습니다. 작업 상태, 시각, 임의 토큰과 제공된 턴 ID를 로컬에 기록합니다. 각 CLI의 대화 기록 설정은 별도로 적용됩니다.
- 제거하려면 설치 방법에 맞춰 `pip uninstall waitcade` 또는 `uv tool uninstall waitcade`를 실행합니다. ZIP 사용자는 압축을 푼 폴더를 삭제합니다. 기존 프로젝트에 추가한 훅은 먼저 확인해 WAITCADE 항목만 제거하세요. 전용 폴더와 저장 기록은 남습니다.

## English

Play ten terminal games while Claude Code, Codex CLI or Antigravity CLI works. Requires Python 3.9+ and a UTF-8 POSIX terminal. Tested on macOS. Use 80×24 or larger. Install from [PyPI](https://pypi.org/project/waitcade/) with `pip install waitcade` or `uv tool install waitcade`, then run `waitcade trial --lang en`. In the extracted ZIP directory, run `./waitcade trial --lang en` for an offline demo. After installation use `WAITCADE_LANG=en waitcade claude`, `waitcade codex` or `waitcade agy`. Each CLI requires its own installation and login.

Click the bottom row or press F8 to resume and F9 to browse. Enter returns to the agent when a response arrives. Space continues playing. The launcher, MOONFIN and ECLIPSE support English and Korean. The other eight games use Korean in-game.

The default workspace is separate. Claude uses per-session hooks. Codex and AGY create local hook files. Review paths and commands before granting trust. Use `--workspace "$PWD"` for your current project. This can create local hook files for Codex and AGY. Existing configurations are preserved. Uninstalling leaves game saves and workspaces intact.
