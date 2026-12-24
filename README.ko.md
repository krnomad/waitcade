# WAITCADE  [![PyPI](https://img.shields.io/pypi/v/waitcade)](https://pypi.org/project/waitcade/) [![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-3776AB)](https://pypi.org/project/waitcade/#files)

[English](README.md) · **한국어** · [게임 10종](#게임-10종) · [직접 설치](#pypi에서-설치하고-체험하기) · [에이전트 연결](#에이전트-연결하기)

**코딩 에이전트가 일하는 동안 터미널에서 한 판.** 답변이 오면 게임이 저장되고, 다음 작업에서 이어갈 수 있어요.

**아래 프롬프트를 복사해 코딩 에이전트에게 보내세요.**

```text
PyPI에서 waitcade를 설치해 줘. uv tool install waitcade를 우선 사용하고,
uv가 없으면 pipx나 별도 가상환경을 써 줘. 프로젝트와 에이전트 설정은 그대로 둬.
waitcade --version으로 설치를 확인하고 새 터미널에서 체험하는 방법과
내 컴퓨터에 설치된 Claude Code, Codex CLI, Antigravity CLI용 실행 명령을 알려 줘.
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

[WAITCADE on PyPI](https://pypi.org/project/waitcade/)에서 바로 설치할 수 있습니다. Python 3.9 이상과 UTF-8을 지원하는 POSIX 터미널이 필요합니다. macOS에서 검증했습니다.

```sh
pip install waitcade
waitcade trial
```

[uv](https://docs.astral.sh/uv/)를 쓴다면 `uv tool install waitcade`로 설치하거나 `uvx waitcade trial`로 바로 체험하세요. 체험 모드에서는 로그인 없이 12초짜리 모의 작업을 반복합니다. 실제 게임 기록과 체험 기록은 따로 저장됩니다.

## 작업 중에 한 판 즐기기

```text
🎮 기다리는 동안 한 판?  [F8 ECLIPSE 이어하기]  [F9 게임 목록]
```

작업 시작 약 3초 뒤에 하단 안내가 나타납니다. 게임을 선택하기 전까지는 에이전트에 계속 입력할 수 있습니다. 답변이 먼저 오면 안내를 건너뜁니다.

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

기본 언어는 한국어입니다. 영어는 `WAITCADE_LANG=en`, 시스템 언어에 맞추려면 `WAITCADE_LANG=auto`를 지정하세요. `WAITCADE_DELAY=1`을 붙이면 안내가 1초 뒤에 나타납니다.

## 내 컴퓨터에 저장되는 데이터

세 CLI와 단독 플레이는 `${XDG_STATE_HOME:-$HOME/.local/state}/waitcade/library/slots`의 저장 기록을 공유합니다. 훅 상태 파일에는 임의 토큰과 상태, 시각, 제공된 턴 ID만 기록합니다. 요청과 답변 본문은 여기에 저장하지 않습니다. 게임 중 에이전트 출력은 메모리에 보관합니다. 각 CLI의 대화 기록 설정은 별도로 적용됩니다.

[개발자 안내](waitcade/README.md) · [배포 검증](release/BUILD.md) · [문제 신고](https://github.com/krnomad/waitcade/issues)
