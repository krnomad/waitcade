# WAITCADE

[![PyPI](https://img.shields.io/pypi/v/waitcade)](https://pypi.org/project/waitcade/) [![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB)](https://pypi.org/project/waitcade/#files)

**코딩 에이전트가 일하는 동안 터미널에서 한 판 즐겨보세요.** Claude Code, Codex CLI, Antigravity CLI에서 게임 10종을 플레이할 수 있습니다. 답변이 도착하면 게임이 자동 저장되고 멈춥니다. Enter로 답변을 읽고 다음 작업에서 같은 판을 이어가세요.

[English](README.md) · **한국어** · [게임 10종](#게임-10종) · [빌드와 배포](release/BUILD.md)

```text
🎮 기다리는 동안 한 판?  [F8 ECLIPSE 이어하기]  [F9 게임 목록]
```

작업을 시작하고 약 3초가 지나면 하단에 한 줄만 표시됩니다. 게임을 선택하기 전까지는 계속 에이전트에 입력할 수 있습니다. 응답이 먼저 오면 안내를 건너뜁니다.

## PyPI에서 설치하고 체험하기

[WAITCADE on PyPI](https://pypi.org/project/waitcade/)에서 바로 설치할 수 있습니다. Python 3.9 이상과 UTF-8을 지원하는 POSIX 터미널이 필요합니다. macOS에서 검증했습니다.

```sh
pip install waitcade
waitcade trial
```

[uv](https://docs.astral.sh/uv/)를 쓴다면 `uv tool install waitcade`로 설치하거나 `uvx waitcade trial`로 바로 체험하세요. 체험 모드에서는 로그인 없이 12초짜리 모의 작업을 반복합니다. 실제 게임 기록과 체험 기록은 따로 저장됩니다.

1. **게임 목록**을 클릭하거나 **F9**를 누릅니다. ↑/↓로 게임을 고르고 Enter로 시작합니다. Esc로 목록을 닫습니다.
2. 응답이 오면 **Enter**로 돌아가 답변을 확인하거나 **Space**로 게임을 계속합니다.
3. 다음 작업에서 왼쪽 버튼을 클릭하거나 **F8**을 누르면 현재 화면에 맞는 가장 최근 저장 게임을 이어갑니다. 기록이 없으면 ECLIPSE를 시작합니다.

게임만 즐기려면 `waitcade play`를 실행하세요. **80열 24행** 이상이면 10종을 모두 즐길 수 있습니다. 72~79열에서는 MOONFIN과 ECLIPSE를 지원합니다. 마우스 클릭이 전달되지 않으면 F8·F9를 사용하세요. Mac에서는 Fn 키가 필요할 수 있습니다.

## 에이전트 연결하기

사용할 CLI를 설치하고 로그인한 뒤 아래 명령 하나를 실행하세요. 전용 폴더에서 새 세션이 열립니다. 이미 열려 있는 세션에는 영향을 주지 않습니다.

| 에이전트 | 명령 | 처음 실행할 때 |
| --- | --- | --- |
| Claude Code | `waitcade claude` | 이번 세션에만 훅 적용, 계획 모드 |
| Codex CLI | `waitcade codex` | 읽기 전용 샌드박스, `/hooks`에서 훅 5개 검토 |
| Antigravity CLI | `waitcade agy` | 프로젝트 전용 훅과 전체 화면 모드 |

현재 프로젝트 폴더에서 Claude Code와 함께 쓰려면 다음 명령을 실행하세요.

```sh
waitcade claude --workspace "$PWD"
```

**실제 프로젝트에 연결하기 전** 폴더와 실행 명령을 확인하세요. `--workspace "$PWD"`를 붙이면 현재 프로젝트의 권한 설정이 적용됩니다. Claude는 실행 중에만 훅을 전달합니다. Codex와 AGY는 각각 `.codex/hooks.json`, `.agents/hooks.json`을 만들 수 있습니다. 기존 설정과 다르면 파일을 보존하고 실행을 중단합니다. 로컬 설치 경로가 담긴 훅은 공유 저장소에 커밋하지 마세요. 자세한 내용은 [설치 및 제거 안내](release/README.md)를 참고하세요.

소스나 ZIP을 내려받았다면 macOS에서 `Trial.command`, `Claude.command`, `Codex.command` 또는 `AGY.command`를 열어도 됩니다. [소스 실행 안내](waitcade/README.md)를 참고하세요.

## 게임 10종

[![터미널에서 즐기는 MOONFIN 낚시](tui-game/preview.gif)](tui-game/README.md)

| 게임 | 한 판의 목표 | 게임 언어 |
| --- | --- | --- |
| [MOONFIN](tui-game/README.md) | 찌를 던지고 물고기를 낚아 올리세요 | 한국어·영어 |
| [ECLIPSE](tui-game-3-eclipse/README.md) | 네 수호신의 공격을 반사하세요 | 한국어·영어 |
| [SUNSHIFT](tui-game-2-car-racing/README.md) | 차선을 바꿔가며 차와 기름을 피하세요 | 한국어 |
| [SHADOW BLADE](tui-game-6-shadow-blade/README.md) | 비 내리는 대숲에서 칼을 받아치세요 | 한국어 |
| [MOONSHOT](tui-game-8-moonshot/README.md) | 투구를 읽고 홈런을 날리세요 | 한국어 |
| [SKYHOOK](tui-game-9-skyhook/README.md) | 고리를 타고 날아 안전하게 착지하세요 | 한국어 |
| [BLACK RAIN](tui-game-10-black-rain/README.md) | 빗속에 숨어 있는 표적을 찾으세요. 섬광에 주의하세요 | 한국어 |
| [BACKSPACE](tui-game-11-backspace/README.md) | 커서로 영역을 넓히세요 | 한국어 |
| [눈꽃 붕어빵](tui-game-12-bungeoppang/README.md) | 겨울 골목에서 붕어빵 가게를 운영하세요 | 한국어 |
| [별밤 PC방](tui-game-13-pcbang/README.md) | 심야 PC방의 손님과 좌석을 관리하세요 | 한국어 |

기본 언어는 한국어입니다. 영어는 `WAITCADE_LANG=en`, 시스템 언어에 맞추려면 `WAITCADE_LANG=auto`를 지정하세요. `WAITCADE_DELAY=1`을 붙이면 안내가 1초 뒤에 나타납니다.

## 내 컴퓨터에 저장되는 데이터

세 CLI와 단독 플레이는 `${XDG_STATE_HOME:-$HOME/.local/state}/waitcade/library/slots`의 저장 기록을 공유합니다. 훅 상태 파일에는 임의 토큰과 상태, 시각, 제공된 턴 ID만 기록합니다. 요청과 답변 본문은 여기에 저장하지 않습니다. 게임 중 에이전트 출력은 메모리에 보관합니다. 각 CLI의 대화 기록 설정은 별도로 적용됩니다.

[개발자 안내](waitcade/README.md) · [배포 검증](release/BUILD.md) · [문제 신고](https://github.com/krnomad/waitcade/issues)
