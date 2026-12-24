# WAITCADE · 에이전트를 기다리는 동안 한 판

배포본은 [설치 및 사용 안내](../release/README.md)를 참고한다. 이 문서의 경로는 소스에서 실행하는 경우다. 패키지에서는 `python3 waitcade/arcade.py` 대신 `waitcade`를 사용한다.

## 평소 CLI 명령으로 시작

0.2.0 이상을 설치한 뒤 `waitcade enable`을 한 번 실행한다. 새 대화형 zsh 또는 Bash에서 평소 쓰는 `codex`, `claude`, `agy` 명령이 현재 작업 폴더를 유지하며 하단 초대를 지원한다. 사용자 범위 변경은 `waitcade enable --dry-run`으로 미리 확인한다. Codex는 `/hooks`에서 검토가 필요하다. `waitcade status`로 구성을 검사하고 삭제 전에 `waitcade disable`로 해제한다. [설치와 삭제 프롬프트](../README.ko.md)를 참고한다. 아래 전용 실행기는 이 설정과 별도로 사용할 수 있다.

## Claude Code에서 바로 시작

macOS에서는 [Claude.command](Claude.command)를 더블 클릭하거나 터미널에서 실행한다.

```sh
./waitcade/Claude.command
# 현재 폴더를 사용하려면
./waitcade/Claude.command --workspace "$PWD"
```

기본 폴더는 `${XDG_STATE_HOME:-$HOME/.local/state}/waitcade/claude-playground`다. 처음에는 경로를 확인한 뒤 신뢰 여부를 선택한다. 이 폴더에서는 계획 모드로 시작한다. `--workspace`를 지정하면 원래 권한 설정을 유지한다. `--prepare`는 실행 파일, 폴더, 적용할 훅을 출력한다. CLI를 찾지 못하면 `WAITCADE_CLAUDE`에 경로를 지정한다.

[Claude Code 훅](https://code.claude.com/docs/en/hooks)을 이번 실행의 `--settings`로 전달한다. 기존 설정 파일은 수정하지 않는다. `--bare`에서는 훅이 실행되지 않는다. [전체 화면 설정](https://code.claude.com/docs/en/terminal-config)인 `CLAUDE_CODE_NO_FLICKER`가 없으면 이번 실행에 1을 사용한다. 일반 입력과 스크롤은 Claude가 담당한다. 약 3초 뒤 하단에서 최근 게임이나 10종 목록을 누른다. 마우스 입력이 전달되지 않으면 F8과 F9를 사용한다.

Claude Code 2.1.335 이상에서는 Interrupt도 연결한다. 구버전이나 버전 확인이 어려운 경우에는 UserPromptSubmit, PermissionRequest, Stop, StopFailure, SessionEnd를 전달하고 에이전트에 Esc 또는 Ctrl+C가 전달되면 안내를 닫는다. 구버전에서 키 입력 없이 작업이 취소되면 새 요청이 오기 전까지 안내가 남을 수 있다. 이미 WAITCADE를 수동 등록한 프로젝트는 `run claude`로 실행해 중복을 피한다.

## Antigravity에서 바로 시작

macOS에서는 [AGY.command](AGY.command)를 더블 클릭한다. 터미널에서는 저장소 최상위 폴더에서 `python3 waitcade/arcade.py agy`를 실행한다. 기본으로 전용 작업 폴더가 열리며 전역 설정은 유지된다. 처음 열 때 표시되는 작업 폴더 경로와 내용을 확인한다. AGY가 첫 모델 호출을 시작하고 약 3초가 지나면 맨 아래 한 줄에 안내가 표시된다. 요청 전처리 시간만큼 실제 표시가 늦어질 수 있다. 먼저 응답이 도착하면 안내가 생략된다.

```text
🎮 기다리는 동안 한 판?  [F8 ECLIPSE 이어하기]  [F9 게임 목록]
```

- 왼쪽 버튼을 클릭하면 최근 저장한 판으로 바로 돌아간다. 저장된 판이 없으면 ECLIPSE를 시작한다.
- 오른쪽 버튼을 클릭하면 10종 목록이 열린다. Esc로 AGY에 복귀한다.
- 마우스를 쓸 수 없으면 안내가 보이는 동안 **F8** 또는 **F9**를 누른다. Mac 키보드 설정에 따라 Fn을 함께 누른다.
- 아무것도 누르지 않으면 계속 AGY에 입력할 수 있다. 작업이 끝나면 안내만 사라진다.

실제 프로젝트에 적용하려면 아래 명령에서 경로를 바꾼다. **해당 프로젝트에 훅 설정 파일이 없을 때만** `.agents/hooks.json`을 만든다. 이 파일에는 로컬 실행 경로가 들어가므로 공유 저장소에 커밋하기 전에 확인한다.

```sh
python3 waitcade/arcade.py agy --workspace "/path/to/project"
```

기존 파일에 같은 WAITCADE 설정이 있으면 그대로 쓴다. 설정이 다르거나 심볼릭 링크이면 원본을 유지하고 실행을 중단한다. 이때 아래의 기존 프로젝트 연결 방법을 참고한다. 기존 프로젝트 설정에 반영하기 전 작동만 확인하려면 경로를 생략한다.

## Codex CLI 실기 테스트

macOS에서 [Codex.command](Codex.command)를 더블 클릭하거나 설치한 위치에서 아래처럼 실행한다. 저장소 최상위 폴더에서 실행한다. 10종을 모두 보려면 터미널을 80열 24행 이상으로 연다.

```sh
./waitcade/Codex.command
```

1. 처음에는 폴더 경로가 `${XDG_STATE_HOME:-$HOME/.local/state}/waitcade/codex-playground`인지 확인한다. 이 폴더를 신뢰한다면 **Trust and continue**를 선택한다.
2. **Review hooks** 또는 `/hooks`에서 이 폴더의 `.codex/hooks.json`에 등록된 UserPromptSubmit, PermissionRequest, Stop, Interrupt, SessionEnd를 확인한다. 다섯 명령 모두 이 설치본의 Python과 `waitcade/arcade.py hook codex`를 가리킨다. 경로와 내용을 검토한 뒤 신뢰할 항목만 승인한다. [Codex 훅 가이드](https://learn.chatgpt.com/docs/hooks)에 따르면 신뢰하지 않은 사용자 정의 훅은 실행되지 않는다.
3. 예를 들어 “도구 없이 터미널 게임 기획 5개를 조작법과 함께 자세히 써줘”라고 요청한다. 3초 안에 응답이 끝나면 안내가 생략된다. 짧은 작업을 시험하려면 `WAITCADE_DELAY=1 ./waitcade/Codex.command`로 실행한다.
4. 하단 **게임 목록**을 눌러 게임을 시작한다. 응답이 오면 저장·정지 안내에서 Enter로 돌아간다. 다음 요청에서는 왼쪽 버튼으로 이어간다. AGY와 같은 저장 기록에서 현재 화면에 맞는 가장 최근 게임을 고른다. 기록이 없으면 ECLIPSE를 시작한다.
5. 안내를 무시하고 입력 중이던 초안이 응답 뒤 유지되는지도 확인한다. Codex가 마우스 이벤트를 보내지 않는 환경에서는 **F8**로 최근 게임, **F9**로 목록을 연다. Mac에서는 Fn이 필요할 수 있다. 실행기가 강제로 마우스 모드를 바꾸지 않는다.

전용 폴더에서 `codex --no-daemon --sandbox read-only`를 실행한다. 읽기 전용 설정은 모델이 실행하는 명령에 적용되며 훅은 샌드박스 밖에서 실행될 수 있다. WAITCADE는 전역 훅을 설치하지 않는다. Codex 로그인과 기존 사용자 설정은 그대로 사용하고 프로젝트와 훅에 대한 신뢰 선택은 Codex가 저장한다.

다른 환경에서는 `python3 waitcade/arcade.py codex`를 사용한다. `--prepare`를 붙이면 로컬 훅만 준비하고 종료한다. 설치 경로는 `WAITCADE_CODEX`로 지정할 수 있다. `--workspace /path/to/project`를 명시하면 해당 기존 폴더에 훅 파일이 없을 때만 만들며 Codex의 기존 샌드박스 설정을 따른다. 훅 내용이 다르거나 설정 경로가 심볼릭 링크면 덮어쓰지 않고 중단한다.

## 두 작업에 걸쳐 한 판 이어 하기

macOS에서 [Trial.command](Trial.command)를 더블 클릭한다. 일반 터미널에서도 아래 명령으로 바로 체험할 수 있다. Python 3.9 이상, UTF-8 컬러 터미널이 필요하다. **10개 게임 전체는 80×24 이상**에서 실행된다. 72~79열에서는 MOONFIN과 ECLIPSE를 선택할 수 있다. 모의 작업에는 로그인, 네트워크, tmux가 필요 없다.

```sh
python3 waitcade/arcade.py trial
```

1. 12초짜리 모의 작업이 시작되고 약 3초 뒤 한 줄 안내가 뜬다. 게임 목록을 클릭한 뒤 원하는 게임을 클릭하거나 ↑↓와 Enter로 선택한다. ← →로 언어를 바꾸고 Esc로 닫는다.
2. 작업 응답이 오면 물리와 타이머가 멈춘다. **저장됨**을 확인하고 **Enter**로 복귀한다. **Space**로 그 자리에서 계속해도 된다.
3. 모의 작업 화면에서 Enter로 다음 작업을 시작한다. 하단의 최근 게임 **이어하기**를 클릭하면 그 상태에서 다시 시작한다. 복원 후 최대 1.25초 동안 조작할 여유를 준다. 조작하면 즉시 진행한다.
4. 게임에서 Q로 저장하고 돌아온다. 작업 화면에서는 Q를 입력한 뒤 Enter로 체험을 끝낸다.

### 수록 게임

게임 목록에서 이름을 클릭하거나 ↑↓로 선택한다. 첫 플레이는 Enter, 장편은 J를 누른다. 한·영 전환은 선택창과 응답 알림, MOONFIN 및 ECLIPSE에서 지원한다. 추가 8종의 게임 본문은 한국어다.

| 게임 | 짧은 모드 | 장편 | 첫 조작 |
|---|---|---|---|
| MOONFIN | 60초 낚시 | 달빛 원정 | ← → 조준, Space 낚시 |
| ECLIPSE | 보스 연전 | 수호신 여정 | 방향키 이동, 금색 신호에서 Space 반사, X 돌진 |
| SUNSHIFT | 고속 레이스 | 투어 | 카운트다운 후 ← → 조향 |
| SHADOW BLADE | 검술 대결 | 여정 | 화면에 표시되는 공격 전조 확인 |
| MOONSHOT | 홈런 대결 | 리그 | 방향키 조준, Space 타격 |
| SKYHOOK | 공중 곡예 | 원정 | Space로 고리 연결 및 해제 |
| BLACK RAIN | 빗속 사냥 | 야간 임무 | 방향키와 Space 또는 마우스 |
| BACKSPACE | 영역 전투 | 캠페인 | 방향키 이동 |
| 눈꽃 붕어빵 | 4일 장사 | 20일 겨울 | 1~3으로 반죽 붓기, 뒤집기, 꺼내기 |
| 별밤 PC방 | 4일 영업 | 시즌 | Enter로 손님 배정 |

ECLIPSE에는 번개 효과와 화면 흔들림이 있다.

### 저장 방식

- WAITCADE에서 시작한 게임마다 이 사용자에게 한 개의 이어하기 자리가 있다. 에이전트나 세션이 바뀌어도 공유하며, 같은 게임을 동시에 열어 저장을 덮어쓰지 않도록 잠근다. 새 한 판은 N, 장편은 J 또는 해당 메뉴 글자를 클릭한다. 저장 중인 판을 교체하려면 한 번 더 확인한다. 장편의 기존 체크포인트는 유지된다.
- 진행 중에는 5초마다, 응답·승인 알림이 왔을 때, 정상 복귀 및 Q 종료 시 JSON으로 저장한다. 강제 종료 시에는 마지막 저장 이후의 진행이 사라질 수 있다. 장편 체크포인트가 다른 실행에서 바뀌면 기존 체크포인트에서 시작한다. 끝난 판과 타이틀은 이어하기 목록에서 제외한다.
- MOONFIN은 물고기와 낚싯줄, 점수, 남은 시간, 난수 상태를 저장한다. ECLIPSE는 보스 순서, 체력, 공격 단계, 투사체, 무적 시간, 효과와 난수 상태를 저장한다. 언어 전환 시 직전의 일시적인 알림 문구는 생략될 수 있다.
- 기본 위치는 `${XDG_STATE_HOME:-$HOME/.local/state}/waitcade/library/slots`다. MOONFIN과 ECLIPSE는 각 게임의 원래 도감·기록·체크포인트를 함께 사용한다. 추가 8종의 기록은 별도 `library/data/<게임 이름>` 폴더에 둔다. 기존 단독 실행 기록은 자동으로 가져오지 않는다. `trial`과 `demo`는 각각 별도 폴더에 연습 기록을 보관한다. 게임 폴더의 기존 실행 파일을 직접 열면 원래 종료 방식이 유지된다.

### 다른 실행 방법

```sh
# 바로 게임 선택 화면 열기, 8초 후 모의 응답
python3 waitcade/arcade.py demo
# 에이전트 알림 없이 같은 저장으로 플레이
python3 waitcade/arcade.py play --lang en
```

## Antigravity CLI로 시험하기

[공식 CLI](https://antigravity.google/docs/getting-started/?tab=cli)가 설치된 Mac에서 [AGY.command](AGY.command)를 실행하거나 아래 명령을 쓴다. 일반 터미널과 tmux 모두 같은 실행기를 사용한다. 별도 tmux 팝업을 자동으로 띄우지 않는다.

```sh
python3 waitcade/arcade.py agy
# PATH 밖에 설치했다면 실행 파일 경로 지정
WAITCADE_AGY=/path/to/agy python3 waitcade/arcade.py agy
```

경로를 생략한 경우 전용 작업 폴더는 `${XDG_STATE_HOME:-$HOME/.local/state}/waitcade/agy-playground`이다. 이곳에만 `.agents/hooks.json`을 만들고 `agy --no-server`를 시작한다. 작업 파일은 종료 후에도 남는다. 내용이 다른 기존 설정은 덮어쓰지 않는다. 본래 작업 폴더나 전역 훅 설정에는 손대지 않는다. 전용 폴더 밖에서는 이 설정이 적용되지 않는다.

로그인 후 `/hooks`에서 waitcade의 PreInvocation과 Stop을 확인하고 시간이 조금 걸리는 작업을 요청한다. [Google 훅 문서](https://antigravity.google/docs/hooks/?tab=cli)에 따르면 모델을 호출할 때마다 PreInvocation이 실행되고 실행 루프가 끝나면 Stop이 발생한다. 같은 대화가 작업 중이면 한 시간 동안 반복 호출을 합친다. Stop이 누락되면 그동안 새 초대가 생략될 수 있다. agy의 별도 승인 대기 감지는 아직 지원하지 않는다.

## 기존 프로젝트에 연결하기

다음 명령은 현재 Python과 런처의 절대 경로를 담은 JSON을 출력한다. 자동 설치하지 않는다.

```sh
python3 waitcade/arcade.py config agy
python3 waitcade/arcade.py config codex
python3 waitcade/arcade.py config claude
```

- [Antigravity CLI](https://antigravity.google/docs/hooks/?tab=cli)는 프로젝트 `.agents/hooks.json`에 최상위 `waitcade` 항목을 병합한다.
- [Codex CLI](https://learn.chatgpt.com/docs/hooks)는 `.codex/hooks.json`의 `hooks`에 각 이벤트 핸들러를 추가한다. 프로젝트와 비관리형 훅을 검토하고 신뢰해야 실행된다.
- [Claude Code](https://code.claude.com/docs/en/hooks)는 `.claude/settings.local.json`의 `hooks`에 추가한다. 설치 버전이 지원하는 이벤트만 사용한다.
- 기존 파일이나 다른 훅을 덮어쓰지 않는다. 설치 경로를 옮기면 명령을 다시 생성한다. 제거할 때는 위에서 추가한 핸들러만 지운다. 절대 경로가 담긴 개인 설정은 공유 저장소에 올리지 않는다.

### 일반 터미널 실행

훅 설정을 마친 프로젝트에서 아래처럼 에이전트를 시작한다. 다른 프로젝트에서는 `waitcade/arcade.py` 대신 실제 절대 경로를 쓴다. CLI 옵션은 에이전트 이름 뒤에 붙인다.

```sh
python3 waitcade/arcade.py run codex
python3 waitcade/arcade.py run claude
python3 waitcade/arcade.py run agy
```

`run`은 현재 폴더를 유지하며 설정 파일을 쓰지 않는다. `run agy`에는 `--no-server`가, `run codex`에는 `--no-daemon`이 적용된다. 초대가 뜨려면 훅이 실행될 때 WAITCADE_BRIDGE 환경 변수가 전달되어야 한다. 일반 터미널에서 이미 실행 중인 CLI에 뒤늦게 연결하는 기능은 없다. tmux 안에서도 WAITCADE 실행기로 시작해야 하단 안내가 표시된다.

## 자동 초대 동작과 한계

훅은 화면이나 키보드를 직접 사용하지 않는다. 작업 이벤트를 기록한 후 `{}`로 반환한다. 작업 요청이나 승인을 대신 처리하지 않는다. 일반 터미널 실행기는 활성 화면에만 키 입력을 보내고 게임 중 들어오는 에이전트 출력은 메모리에 모아 돌아올 때 표시한다. 출력이 4 MiB를 넘으면 게임에 종료 신호를 보낸다. 전체 화면 CLI의 이전 화면 복원은 클라이언트가 창 크기 변경 신호에 반응해 다시 그리는 방식에 따라 달라진다. 데스크톱 앱의 자체 대화 화면에는 이 기능이 적용되지 않는다.

1. [AGY의 전체 화면 모드](https://antigravity.google/docs/settings/?tab=cli)를 실행 중인 세션에만 적용한다. AGY가 마우스 휠, 드래그 선택 및 자체 스크롤 기록을 관리한다. 기본 인라인 모드에서 터미널이 관리하는 스크롤 기록과는 차이가 있다. `run agy --settings ...`로 직접 설정을 지정하면 그 설정을 우선한다. 마우스 보고가 꺼져 있으면 F8·F9를 이용한다.
2. 실행 시 마지막 한 줄을 확보한다. 표시 시각은 `WAITCADE_DELAY`로 0~60초 범위에서 조절할 수 있다. 버튼이나 F8·F9를 누르기 전에는 AGY가 입력을 받는다. 일반 입력, 스크롤, 선택, 붙여넣기는 그대로 전달한다. 사용자가 직접 연 목록은 응답이 오면 자동으로 닫힌다. 게임에 들어간 뒤에는 자동 저장·정지 배너에서 복귀 여부를 고른다.
3. Codex와 Claude의 UserPromptSubmit은 작업을 시작하고 PermissionRequest, Stop, Interrupt 등으로 정지한다. Space로 계속하면 해당 알림 연결은 종료된다. Stop은 응답 종료 신호이며 작업 결과의 성공 여부는 판정하지 않는다.
4. 세션별 상태 파일은 위 상태 폴더에 남는다. 파일 이름은 실행 구분값과 에이전트, 세션 ID의 해시다. 내용은 임의 토큰, 제공된 턴 ID, 상태와 시각이다. 훅 본문, 사용자 요청, 코드, 답변, 도구 인수는 상태 파일이나 게임 저장 파일에 기록하지 않는다. 턴 ID가 없으면 같은 대화에서 늦게 도착한 과거 종료 이벤트를 구분하기 어렵다.

## 다국어와 검증

언어 선택 순서는 `--lang`, `WAITCADE_LANG`, 기본 한국어다. `auto`를 지정하면 LC_ALL, LC_MESSAGES, LANG 순으로 확인해 영어권에서는 영어를 쓴다. 각 게임의 `texts_en.py`에 번역을 추가한다. 한국어 원문은 누락 시 대체 문구다. 저장 파일의 장비와 축복 식별자는 바꾸지 않는다. 두 게임 폴더의 공통 모듈은 이 폴더를 가리키는 심볼릭 링크다. 게임만 따로 복사할 때는 `cp -RL` 등으로 링크의 실제 파일을 포함한다.

```sh
(cd tui-game && python3 -m unittest -q)
(cd tui-game-3-eclipse && python3 -m unittest -q)
python3 -m unittest discover -s waitcade -v
```

한·영 화면 폭, 저장 호환성, 모드별 저장 직후와 40프레임 뒤의 상태, 세션 분리 및 중복 호출을 검사한다. macOS에서 가상 터미널을 사용해 모의 agy가 실제 생성된 훅을 두 턴에 걸쳐 호출하고, 키 입력과 출력 및 종료 코드가 올바르게 전달되는지 확인했다. tmux 환경의 하단 안내 테스트는 tmux가 있을 때 실행된다. 추가 8종은 짧은 모드와 장편 모드 각각에서 저장 직후와 75프레임 뒤 상태·화면을 비교한다. 10종 전체에 대해 가상 터미널로 클릭, 중단, 복귀, 재선택을 검사한다.

### 실기 기록

2026-12-23 macOS에서 설치된 Antigravity CLI 1.6.3으로 전용 폴더의 `/hooks`에 PreInvocation 및 Stop 핸들러가 각각 하나씩 표시됨을 확인했다. 일반 터미널에서 실제 응답을 받아 ECLIPSE를 두 턴에 걸쳐 재개하고, 10종 선택창으로 눈꽃 붕어빵을 클릭하여 조작 후 자동 저장과 복귀를 확인했다. 짧은 요청을 시험하기 위해 초대 지연을 0.35초로 줄였다. 하단 안내 적용 후에는 기본 3초 설정으로 실제 AGY에서 목록 열기, ECLIPSE 직접 이어하기, 응답 후 저장·복귀를 확인했다. tmux에서 안내를 무시하고 작성한 초안과 커서가 응답 뒤에도 유지되는지 확인했다. 스크롤 및 드래그 이벤트가 변형 없이 전달되는지도 별도로 검사했다. 실계정 승인 대기·취소·장시간 부하 검증은 남아 있다.

같은 날 Codex CLI 0.179.0에서 전용 프로젝트 훅 5개가 검토 대상으로 표시됐다. 임시 홈과 로컬 모의 응답 서버를 사용해 실제 CLI에서 3초 뒤 안내, F9 목록, ECLIPSE 자동 저장, Enter 복귀, 다음 턴 F8 이어하기, 초안 보존 및 작업 중단을 확인했다. tmux로 인식된 환경에서는 마우스 보고가 꺼져 있었다. 일반 터미널 조건을 모사한 환경에서는 Codex가 마우스 보고를 켰고 두 버튼에 SGR 클릭 입력을 보내 동작을 확인했다. 승인 대기는 모의 훅으로만 검증했다. 실계정 모델 응답과 실제 마우스 조작은 추가 확인이 필요하다.

Claude Code 2.1.104에서 임시 홈과 로컬 모의 응답 서버로 세션 전용 훅을 확인했다. 실제 CLI 전체 화면에서 3초 뒤 목록 열기, ECLIPSE 자동 저장과 복귀, SGR 클릭 입력을 통한 다음 턴 재개, 취소 후 재요청과 초안 보존을 확인했다. 실계정 요청, 물리 마우스 클릭, 최신 Interrupt 훅은 실기 확인이 남아 있다.

## English quick start

Use `python3 waitcade/arcade.py claude` for Claude Code with session-only hooks. Run `python3 waitcade/arcade.py trial --lang en` for repeated offline tasks. Click the bottom bar or use F8 to resume and F9 for the library. Ignoring it keeps input with the agent. When the response arrives, Enter returns to the task and Space continues play. Press Enter for another task, then select Resume. Use `play --lang en` for a regular game. With hooks configured, launch `python3 waitcade/arcade.py run codex`, `run claude` or `run agy`. The launcher enables AGY’s own full-screen scrolling and selection for this session only. Use `python3 waitcade/arcade.py codex` for a dedicated read-only Codex playground. Review the folder and the five local hooks before trusting them. The separate `agy` command creates a dedicated Antigravity playground. Use `agy --workspace /path/to/project` for a project. All ten games support resume at 80×24 or larger. MOONFIN and ECLIPSE support English in-game. The other eight games use Korean.
