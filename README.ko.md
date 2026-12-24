# WAITCADE  [![PyPI](https://img.shields.io/pypi/v/waitcade)](https://pypi.org/project/waitcade/) [![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB)](https://pypi.org/project/waitcade/#files)

[English](README.md) · **한국어** · [게임 10종](#게임-10종) · [직접 설치](#pypi에서-설치하고-체험하기) · [에이전트 연결](#에이전트-연결하기) · [연결 해제와 삭제](#연결-해제와-삭제)

**코딩 에이전트가 일하는 동안 터미널에서 한 판.** 답변이 오면 게임이 저장되고, 다음 작업에서 이어갈 수 있어요.

**아래 프롬프트를 복사해 코딩 에이전트에게 보내세요.**

```text
PyPI에서 waitcade 0.2.0 이상을 사용자 전용으로 설치하거나 기존 설치를 업그레이드해 줘.
PyPI에 없다면 이 저장소에서 빌드한 0.2.0 wheel을 사용해 줘.
waitcade --version을 확인하고, waitcade enable --dry-run으로 변경 경로를 확인해 줘.
waitcade enable로 설치된 CLI를 내 셸에 연결하고 waitcade status로 검증해 줘.
기존 훅과 별칭을 보존하고 프로젝트 파일은 변경하지 마. Codex 훅 승인은 내가 할게.
새 터미널에서 평소 명령을 쓰는 방법을 알려 줘.
```

<p align="center">
  <a href="tui-game-3-eclipse/README.md"><img src="docs/previews/eclipse-dragon.gif" width="760" alt="ECLIPSE에서 달을 휘감은 천룡의 화염구를 방패로 반사하는 장면"></a><br>
  <strong>ECLIPSE</strong> · 천룡의 불꽃이 닿는 순간 <kbd>Space</kbd>로 반사하세요.
</p>

## 게임 10종

미리보기를 누르면 게임별 조작법이 열립니다. MOONFIN과 ECLIPSE는 한국어와 영어를, 나머지 8종은 한국어를 지원합니다. 일부 장면에 짧은 섬광이 있습니다.

<table>
  <tr>
    <td width="50%" valign="top">
      <a href="tui-game-3-eclipse/README.md"><img src="docs/previews/eclipse.gif" width="400" alt="기수를 향해 불꽃을 뿜는 주작"></a><br>
      <strong><a href="tui-game-3-eclipse/README.md">ECLIPSE</a></strong><br>
      주작이 뿜는 불꽃을 받아쳐 돌려보세요.
    </td>
    <td width="50%" valign="top">
      <a href="tui-game-2-car-racing/README.md"><img src="docs/previews/sunshift.gif" width="400" alt="해안 도로의 커브를 도는 민트색 쿠페"></a><br>
      <strong><a href="tui-game-2-car-racing/README.md">SUNSHIFT</a></strong><br>
      노을 진 해안 도로에서 차 사이를 파고드세요.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="tui-game/README.md"><img src="docs/previews/moonfin.gif" width="400" alt="알록달록한 물고기 사이로 내려가는 낚싯줄"></a><br>
      <strong><a href="tui-game/README.md">MOONFIN</a></strong><br>
      달빛 아래에서 입질을 기다렸다가 낚아채세요.
    </td>
    <td width="50%" valign="top">
      <a href="tui-game-9-skyhook/README.md"><img src="docs/previews/skyhook.gif" width="400" alt="공중 고리 사이를 건너는 주자"></a><br>
      <strong><a href="tui-game-9-skyhook/README.md">SKYHOOK</a></strong><br>
      고리를 놓는 타이밍을 맞춰 지붕을 뛰어넘으세요.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="tui-game-6-shadow-blade/README.md"><img src="docs/previews/shadow-blade.gif" width="400" alt="대숲에서 검을 맞대는 두 검객"></a><br>
      <strong><a href="tui-game-6-shadow-blade/README.md">SHADOW BLADE</a></strong><br>
      빗속에서 칼날을 튕겨 내고 반격하세요.
    </td>
    <td width="50%" valign="top">
      <a href="tui-game-8-moonshot/README.md"><img src="docs/previews/moonshot.gif" width="400" alt="분홍빛 하늘 아래 타자의 스윙"></a><br>
      <strong><a href="tui-game-8-moonshot/README.md">MOONSHOT</a></strong><br>
      공의 궤적을 읽고 담장 너머로 날리세요.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="tui-game-12-bungeoppang/README.md"><img src="docs/previews/bungeoppang.gif" width="400" alt="눈 내리는 노점에서 익어 가는 붕어빵"></a><br>
      <strong><a href="tui-game-12-bungeoppang/README.md">눈꽃 붕어빵</a></strong><br>
      틀 세 개로 갓 구운 붕어빵을 손님에게 건네세요.
    </td>
    <td width="50%" valign="top">
      <a href="tui-game-13-pcbang/README.md"><img src="docs/previews/pcbang.gif" width="400" alt="네온 간판 아래 PC방 좌석을 채우는 손님들"></a><br>
      <strong><a href="tui-game-13-pcbang/README.md">별밤 PC방</a></strong><br>
      심야 단체 손님을 위해 붙어 있는 자리를 남겨 두세요.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <a href="tui-game-10-black-rain/README.md"><img src="docs/previews/black-rain.gif" width="400" alt="빗속에서 조준점 아래 드러나는 윤곽"></a><br>
      <strong><a href="tui-game-10-black-rain/README.md">BLACK RAIN</a></strong><br>
      빗줄기가 갈라지는 곳에 숨은 표적을 맞히세요.
    </td>
    <td width="50%" valign="top">
      <a href="tui-game-11-backspace/README.md"><img src="docs/previews/backspace.gif" width="400" alt="글자 무리 사이를 누비는 커서"></a><br>
      <strong><a href="tui-game-11-backspace/README.md">BACKSPACE</a></strong><br>
      커서로 흩어진 글자들을 에워싸서 포획하세요.
    </td>
  </tr>
</table>

## PyPI에서 설치하고 체험하기

Python 3.9 이상과 UTF-8 POSIX 터미널이 필요합니다. macOS에서 검증했습니다. [PyPI](https://pypi.org/project/waitcade/) 설치와 일반 명령 연결은 별개입니다. **자동 연결은 0.2.0부터** 지원합니다.

```sh
uv tool install 'waitcade>=0.2.0'
waitcade --version
waitcade enable
waitcade status
```

기존 사용자는 설치에 쓴 도구로 업그레이드하세요. 예를 들어 `uv tool upgrade waitcade` 또는 `python3 -m pip install -U 'waitcade>=0.2.0'`를 사용합니다. PyPI에 0.1.0만 보이면 [이 저장소에서 빌드](release/BUILD.md)한 뒤 `uv tool install ./dist/waitcade-0.2.0-py3-none-any.whl`로 설치할 수 있습니다.

체험만 하려면 `uvx waitcade trial` 또는 설치 후 `waitcade trial`을 실행하세요. 로그인 없이 12초짜리 모의 작업을 반복합니다. 체험 기록은 따로 저장됩니다. 임시 실행 환경인 uvx에서 `enable`을 실행하지 마세요.

## 작업 중에 한 판 즐기기

```text
🎮 기다리는 동안 한 판?  [F8 ECLIPSE 이어하기]  [F9 게임 목록]
```

작업 시작 약 3초 뒤에 하단 안내가 나타납니다. 게임을 선택하기 전까지는 에이전트에 계속 입력할 수 있습니다. 답변이 먼저 오면 안내를 건너뜁니다.

1. **게임 목록**을 클릭하거나 **F9**를 누릅니다. ↑/↓로 게임을 고르고 Enter로 시작합니다. Esc로 목록을 닫습니다.
2. 응답이 오면 **Enter**로 돌아가 답변을 확인하거나 **Space**로 게임을 계속합니다.
3. 다음 작업에서 왼쪽 버튼을 클릭하거나 **F8**을 누르면 현재 화면에 맞는 가장 최근 저장 게임을 이어갑니다. 기록이 없으면 ECLIPSE를 시작합니다.

게임만 즐기려면 `waitcade play`를 실행하세요. **80열 24행** 이상이면 10종을 모두 즐길 수 있습니다. 72~79열에서는 MOONFIN과 ECLIPSE를 지원합니다. 마우스 클릭이 전달되지 않으면 F8·F9를 사용하세요. Mac에서는 Fn 키가 필요할 수 있습니다.

기본 언어는 한국어입니다. 영어는 `WAITCADE_LANG=en`, 시스템 언어에 맞추려면 `WAITCADE_LANG=auto`를 지정하세요. `WAITCADE_DELAY=1`을 붙이면 안내가 1초 뒤에 나타납니다.

## 에이전트 연결하기

`waitcade enable`을 한 번 실행하고 **새 터미널**을 여세요. 평소 작업 폴더에서 원래 쓰던 명령을 입력하면 됩니다. 기존 세션은 그대로 유지됩니다.

| 평소 명령 | 연결 방식 |
| --- | --- |
| `codex` | [사용자 훅](https://learn.chatgpt.com/docs/hooks)을 `$CODEX_HOME/hooks.json`에 추가합니다. 기본 위치는 `~/.codex/hooks.json`입니다. 처음에는 `/hooks`에서 WAITCADE 훅 5개를 직접 검토하고 신뢰하세요. |
| `claude` | 실행할 때만 `--settings`로 [Claude Code 훅](https://code.claude.com/docs/en/hooks)을 전달합니다. 기존 사용자 설정 파일을 수정하지 않습니다. |
| `agy` | [AGY 사용자 훅](https://antigravity.google/docs/hooks/?tab=cli)을 `~/.gemini/config/hooks.json`의 `waitcade` 그룹에 추가합니다. |

작업 시작과 종료는 훅으로 감지합니다. 하단 버튼과 게임 입력을 처리하려고 대화형 zsh 또는 Bash에서 셸 함수를 한 번 로드합니다. 연결 시 프로젝트에 파일을 쓰지 않습니다. 명령의 작업 폴더와 권한 설정은 유지합니다.

- 변경 경로만 확인하려면 `waitcade enable --dry-run`을 실행하세요. 기본값은 PATH에서 찾은 세 CLI입니다. `waitcade enable codex claude`처럼 선택하면 기존 연결 목록이 해당 목록으로 교체됩니다.
- zsh는 `.zshrc`, Bash는 `.bashrc`와 로그인 시작 파일에 표시된 블록을 추가합니다. 기본 셸이 다르면 `--shell zsh` 또는 `--shell bash`를 사용하세요. 설정 내역은 `~/.config/waitcade/`에 보관합니다.
- `waitcade status`는 파일 구성을 검사합니다. 새 셸에서 `type codex` 등으로 함수가 로드됐는지 확인하세요. 기존 별칭과 함수는 우선합니다. 한 번 건너뛰려면 `command codex`처럼 실행하세요. 파이프, `codex exec`, `claude -p`, `agy --print`는 그대로 전달합니다.
- 전용 폴더에서 시험하려면 기존 `waitcade codex`, `waitcade claude`, `waitcade agy`를 사용하세요. [수동 연결과 제한 사항](release/README.md)

## 연결 해제와 삭제

에이전트에게 아래 프롬프트를 복사해 보내세요.

```text
WAITCADE를 제거해 줘. 설치된 명령의 경로와 설치 방식을 먼저 확인해 줘.
0.2.0 이상이면 waitcade disable을 실행하고 waitcade status로 해제를 확인해 줘.
해제가 실패하면 패키지를 지우지 말고 원인을 알려 줘. 0.1.0은 해제 단계가 없어.
기존 설치 도구로 waitcade만 제거하고 게임 기록, 다른 훅, 프로젝트 파일은 보존해 줘.
새 셸에서 기존 CLI 명령이 원래대로 실행되는지 확인해 줘.
```

직접 제거하려면 **패키지 삭제 전에** `waitcade disable`을 실행하세요. 연결만 끄고 게임을 남겨도 됩니다. `waitcade status`에서 해제를 확인하고 설치 방법에 맞춰 `uv tool uninstall waitcade`, `pipx uninstall waitcade`, `python3 -m pip uninstall waitcade` 중 하나를 실행한 뒤 새 터미널을 여세요. 이전에 직접 만든 프로젝트 훅은 자동으로 지우지 않습니다.

## 내 컴퓨터에 저장되는 데이터

세 CLI와 단독 플레이는 `${XDG_STATE_HOME:-$HOME/.local/state}/waitcade/library/slots`의 저장 기록을 공유합니다. 훅 상태 파일에는 임의 토큰과 상태, 시각, 제공된 턴 ID만 기록합니다. 요청과 답변 본문은 여기에 저장하지 않습니다. 게임 중 에이전트 출력은 메모리에 보관합니다. 각 CLI의 대화 기록 설정은 별도로 적용됩니다.

[개발자 안내](waitcade/README.md) · [배포 검증](release/BUILD.md) · [문제 신고](https://github.com/krnomad/waitcade/issues)
