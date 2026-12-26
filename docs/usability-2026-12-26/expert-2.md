# ZMK Keymap Builder 사용자 테스트 — 고수 (ux-e2)

- 역할. 직접 짠 복잡한 `.keymap` 을 가진 사용자. GUI 와 텍스트 편집을 오가며, 도구가 코드를 망가뜨리지 않는지를 가장 중시한다.
- 테스트 일자. 2026-12-26
- 앱 주소. http://localhost:18108

## 요약

GUI 편집(키 변경, 콤보 추가, 타이밍 변경, `&mt` 오버라이드, 레이어 이동)은 주석·매크로·서식을 거의 그대로 보존했다. 반면 `#ifdef` 나 여러 키로 전개되는 매크로가 하나만 있어도 GUI 편집 전체가 잠기고, `&mt` 를 쓰는 HRM `#define` 만 있어도 레이어 이동이 거부된다. 존재하지 않는 behavior·레이어 이름과 바인딩 개수 불일치는 막히지 않고 프로젝트 파일에 저장된다. 최종 키맵은 좌우 모두 빌드에 성공했다.

## 과제 결과

| 과제 | 결과 | 실제 관찰 |
|---|---|---|
| 1. Corne 프로젝트 열기 | 성공 | `Open corne · .` 한 번으로 열림 |
| 2. 복잡한 코드 직접 입력 | 부분 성공 | 주석·한 키 매크로·behaviors/macros/combos/conditional_layers/`&mt` 오버라이드는 적용됨. bindings 안의 `#ifdef` 는 문법 오류로 거부. 노드 단위 `#ifdef` 와 여러 키 매크로는 적용되지만 GUI 전체가 잠김 |
| 3. 문법 검사·진단 | 부분 성공 | 세미콜론·`)`·`>` 누락은 위치 이동이 쓸 만함. `}` 누락은 위치가 부정확. 바인딩 개수 불일치와 없는 behavior 참조는 검사 통과 후 저장됨 |
| 4. GUI 편집 후 diff | 부분 성공 | 키·콤보·타이밍·`&mt` 는 최소 diff. `display-name` 이 임의 추가됨. 레이어 이동은 `#define` 을 제거해야 가능 |
| 5. 초안 이동·두 탭 편집 | 부분 성공 | 탭 이동 시 초안 유지, `Import project`·`New keymap` 은 확인창 표시. 두 탭 충돌은 감지하지만 복구 수단 없음. 새로고침 경고는 확인 못 함 |
| 6. 빌드와 펌웨어 | 성공 | `corne_left`(432,640 B)·`corne_right`(344,576 B) `.uf2` 내려받음 |

## 최종 키맵

빌드에 쓴 내용은 다음과 같다. `#ifdef` 와 여러 키 매크로는 GUI 편집을 위해 제거한 상태다.

- `#define BASE 0 / NAV 1 / SYM 2`, `HRM_A`, `HRM_S`, `UNDO`, `COPY`
- `&mt` 오버라이드(250 ms, balanced), hold-tap `hm`(300 ms), 매크로 `e2_hello`
- 콤보 `combo_esc`(직접 작성), `combo_gui`(GUI), conditional layer `tri`
- 레이어 4개. 1번 키는 `&kp GRAVE`, 2번 키는 `&kp Z`

```
#define HRM_A &mt LCTRL A
#define HRM_S &mt LSHFT S
...
&mt { tapping-term-ms = <250>; flavor = "balanced"; };
...
                        tapping-term-ms = <300>;
                        ...
                        bindings = <&kp>, <&kp>;
                    display-name = "hm";
...
            combo_gui {
                key-positions = <2 3>;
                bindings = <&kp B>;
                timeout-ms = <50>;
            };
...
   &kp GRAVE   &kp Z &kp W &kp E &kp R &kp T   &kp Y &kp U  &kp I     &kp O   &kp P    &kp BSPC
   &kp LCTRL HRM_A HRM_S &hm LALT D &kp F &kp G   &kp H &kp J  &kp K     &kp L   &kp SEMI &kp SQT
   &kp LSHFT &kp UNDO &kp COPY &kp C &kp V &kp B   &kp N &kp M  &kp COMMA &kp DOT &e2_hello &kp ESC
                  &kp LGUI &mo NAV &kp SPACE   &kp RET &mo SYM &kp RALT   // 엄지 매크로
```

## 수정이 필요한 부분

치명 항목은 없다.

### E2-01. 없는 behavior·레이어 이름이 검사를 통과해 저장됨
- 심각도/유형. 높음 / 버그
- 재현. Source 에서 `&kp Z` 를 `&nope Z` 로(또는 `&mo NAV` → `&mo NAVV`, `&kp DOT` → `&kp DOTT`) 바꾸고 `Check syntax`, `Check & apply`.
- 기대. 없는 참조를 줄 번호와 함께 알려 주고, 적용 전에 확인을 받는다.
- 실제. `Devicetree syntax check passed.` 만 표시되고 `Syntax checked. Keymap applied.` 로 프로젝트 파일에 저장된다. 경고가 하나도 없다.
- 재현 여부. 재현됨(`&nope` 2회, 나머지 1회씩).
- 원인. 검사는 파서 오류만 본다(`server/source_syntax.py:77`). 경고 함수에도 참조 검사가 없다(`server/source_tools.py:72-110`).
- 제안. 정의된 label·`#define`·include 키코드와 대조해 경고를 낸다. 최소한 "참조는 빌드에서만 확인된다"고 안내한다.

### E2-02. 바인딩 개수가 모자란 키맵이 그대로 적용·저장됨
- 심각도/유형. 높음 / 버그
- 재현. default_layer 첫 줄에서 `&kp Z` 하나를 지우고 `Check syntax`, `Check & apply`.
- 기대. 어느 레이어가 몇 개인지 알려 주고 적용 전에 확인을 받는다.
- 실제. 검사 때 `Devicetree syntax check passed.` 와 `The keymap layers have different binding counts.` 가 함께 뜨고, 적용은 막히지 않는다. 적용하면 Keymap 탭으로 넘어가 경고가 사라진다. `41 positions` 와 함께 물리 배열이 격자로 바뀌고 이후 키가 한 칸씩 밀려 보인다. Build 탭에도 경고가 없고 `Build firmware` 가 활성이다.
- 재현 여부. 재현됨(2회). 이 상태의 빌드 결과는 확인하지 않았다.
- 원인. 개수 불일치를 경고로만 둔다(`server/source_tools.py:95`). 적용 후 `sourceCheck` 를 비우고 탭을 옮긴다(`web/builder.js:449-457`).
- 제안. 레이어별 개수를 표시하고 적용 시 확인창을 띄운다. 경고는 Keymap·Build 탭에도 남긴다.

### E2-03. `#ifdef` 나 여러 키 매크로 하나로 GUI 편집 전체가 잠김
- 심각도/유형. 높음 / 기능 부족
- 재현. (a) adjust_layer 노드를 `#ifdef E2_WIN … #endif` 로 감싸고 적용. (b) `#define THUMBS &kp LGUI &mo NAV &kp SPACE` 를 default_layer 에서 사용하고 적용.
- 기대. 해당 레이어나 해당 키만 읽기 전용이 되고 나머지는 편집할 수 있다.
- 실제. (a) `Conditional keymaps can be edited in Source.` (b) `A macro expands to multiple keys; edit this keymap in Source.` 모든 레이어 탭이 사라지고 번호만 있는 배열과 `Edit source` 만 남는다. 어느 매크로·몇 번째 줄인지 알 수 없다.
- 재현 여부. 재현됨(각 2회).
- 원인. 파서가 파일 전체에 예외를 던진다(`server/keymap.py:74`, `server/keymap.py:108`). `#define` 용 `#ifdef` 처럼 bindings 와 무관한 조건문도 같은 경로다.
- 제안. 레이어 단위로 편집 불가를 판정하고, 원인 매크로 이름과 줄을 표시한다.

### E2-04. bindings 안의 `#ifdef` 를 문법 오류로 거부
- 심각도/유형. 높음 / 버그
- 재현. `bindings = <` 안에 `#ifdef E2_WIN / #else / #endif` 로 첫 줄 두 가지를 넣고 `Check syntax`.
- 기대. 전처리기 구문으로 인정한다(안내 문구도 `The firmware build resolves includes, macros and behaviors.` 라고 한다).
- 실제. `Fix the source syntax before applying it.` 아래에 `Line 115, column 1 Unexpected syntax near '#ifdef'.` 등 3건이 뜨고 적용할 수 없다.
- 재현 여부. 1회 관찰. 이 형태의 빌드는 따로 확인하지 않았다.
- 원인. 검사가 전처리 전의 원문을 devicetree 파서에 넣는다(`server/source_syntax.py:77` `check_source`, 보정은 `:18` 의 단독 매크로 문장에만 적용).
- 제안. 지시문 줄을 공백으로 가리고 파싱하거나, 조건 구간의 오류는 경고로 낮춘다.

### E2-05. HRM `#define`(`&mt`)이 있으면 레이어 이동이 거부됨
- 심각도/유형. 높음 / 버그
- 재현. `#define HRM_A &mt LCTRL A` 가 있는 키맵에서 lower_layer 선택 → `Layer settings` → `Move later`. `&mo` 참조를 숫자로 바꾸고 `NAV`·`SYM` define 을 지워도 같다.
- 기대. `&mt` 는 레이어 인자가 없으므로 이동되고 참조 번호가 갱신된다.
- 실제. `A preprocessor macro defines a layer binding. Change its references in Source.` 로 거부. 원본은 바뀌지 않는다. HRM define 두 개를 `&mt …` 로 풀어 쓰면 이동이 성공하고 `&mo` 와 `if-layers` 번호가 정확히 갱신된다.
- 재현 여부. 재현됨(거부 2회, define 제거 후 성공 1회). 삭제·복제 동작은 확인하지 않았다.
- 원인. `server/layers.py:31-34` 가 bindings 가 2개인 behavior 를 모두 `actions` 에 넣는다. 레이어 인자가 없어도 빈 tuple 로 들어간다. `server/timing.py:65-71` 이 기본 `&mt` 를 정의에 포함하고, `server/layers.py:83-87` 은 키 존재 여부만 검사한다.
- 제안. 빈 tuple 은 `actions` 에 넣지 않는다. 메시지에 매크로 이름과 줄을 적는다.

### E2-06. `Format bindings` 가 열 정렬과 엄지 들여쓰기를 없앰
- 심각도/유형. 중간 / 사용성
- 재현. 손으로 열을 맞춘 키맵에서 Source 의 `Format bindings`(기본값 `Keys per line` 12, `Use physical rows when available` 체크).
- 기대. 열이 정렬되고, 실행 전에 미리 보거나 되돌릴 수 있다.
- 실제. 모든 칸이 공백 한 칸으로 붙고 엄지 행 들여쓰기가 사라진 채 바로 저장된다(`Keymap saved.`). 주석이 있는 default_layer 는 아무 안내 없이 건너뛴다. 되돌리기 버튼이 없다.
- 재현 여부. 재현됨(2회, 결과 동일).
- 원인. `' '.join` 으로만 행을 만든다(`server/source_tools.py:64`). 주석이 있으면 `continue` 한다(`server/source_tools.py:58`).
- 제안. 열 너비 정렬, 미리보기와 되돌리기, 건너뛴 레이어 안내.

### E2-07. 두 탭 충돌 후 초안을 살려 다시 열 방법이 없음
- 심각도/유형. 중간 / 사용성
- 재현. 탭 A·B 로 같은 프로젝트를 연다. B 에서 Source 초안을 만들고, A 에서 키를 바꾼 뒤, B 에서 `Check & apply`.
- 기대. 저장된 본과 내 초안의 차이를 보여 주거나 `Reload` 버튼을 준다.
- 실제. `The keymap changed. Reopen the file to load the saved version.` 덮어쓰기는 막히고 초안은 남는다. 파일 선택 목록에는 `config/corne.keymap` 하나뿐이라 "Reopen" 할 조작이 없다. 새로고침하면 초안이 사라지므로 내려받아 손으로 합쳐야 한다.
- 재현 여부. 1회 관찰.
- 원인. revision 비교 후 409 만 돌려준다(`server/app.py:264-265`).
- 제안. 충돌 배너에 `초안 내려받기`·`저장본 다시 읽기`·`diff 보기` 를 둔다.

### E2-08. 타이밍 저장 시 요청하지 않은 `display-name` 이 추가됨
- 심각도/유형. 중간 / 버그
- 재현. 직접 작성한 `hm`(display-name 없음) → `Custom behaviors` → `Definitions` → `hm (1)` → `tapping-term-ms` 변경 → `Save definition`.
- 기대. 바꾼 값 한 줄만 달라진다.
- 실제. diff 에 `+                    display-name = "hm";` 가 추가된다. 들여쓰기도 주변(24칸)과 다른 20칸이다.
- 재현 여부. 재현됨(2회).
- 원인. 항상 `display-name` 을 채운다(`server/behavior_catalog.py:172`). 삽입 들여쓰기는 닫는 괄호 + 4칸 고정이다(`server/combos.py:123`).
- 제안. 사용자가 이름을 바꾼 경우에만 쓰고, 형제 속성의 들여쓰기를 따른다.

### E2-09. `}` 누락 진단이 파일 앞쪽을 가리킴
- 심각도/유형. 중간 / 사용성
- 재현. `hm` 노드의 닫는 `};` 를 지우고 `Check syntax`.
- 기대. 짝이 맞지 않기 시작한 노드 근처를 알려 준다.
- 실제. `Line 23, column 1 Unexpected syntax near '/ { behaviors { // 직접 만든 hold-tap'.` 와 줄 번호 없는 `Unbalanced Devicetree braces.` 누락 지점은 10여 줄 아래다.
- 재현 여부. 1회 관찰.
- 원인. 파서 ERROR 노드의 시작점을 그대로 쓴다(`server/source_syntax.py:56-74`).
- 제안. 들여쓰기 기반으로 누락 후보 줄을 함께 제시한다.

### E2-10. `#define` 레이어 이름을 쓴 콤보는 GUI 에서 편집 불가
- 심각도/유형. 중간 / 기능 부족
- 재현. `layers = <BASE>;` 인 콤보를 적용하고 `Edit combos`.
- 기대. define 을 해석해 편집하고 저장 때 이름을 유지한다.
- 실제. `combo_esc` 가 비활성이고 `Edit this definition in Source` 만 표시된다. 이유가 없다.
- 재현 여부. 재현됨(적용할 때마다 동일).
- 원인. 셀 값을 정수 리터럴만 허용한다(`server/combos.py:8`, `:88`). 화면 문구는 `web/combos.js:92`.
- 제안. 단순 숫자 define 은 해석한다. 편집할 수 없으면 이유를 적는다.

### E2-11. 진단·안내 문구가 원인을 말하지 않음
- 심각도/유형. 낮음 / 문구
- 재현·실제. 세미콜론 누락은 `Unexpected syntax near '<300> quick-tap-ms ='.` 로만 나온다(줄 29 는 정확하나 `;` 언급 없음). 괄호·`>` 누락에는 `Expected ')'.` 외에 `A binding list is empty or incomplete.` 가 덧붙는다.
- 재현 여부. 재현됨(세미콜론 2회, 괄호 1회).
- 제안. `';' 가 빠졌을 수 있음` 처럼 바꾸고 파생 메시지는 숨긴다.

### E2-12. 초안이 있으면 GUI 버튼이 이유 없이 비활성
- 심각도/유형. 낮음 / 사용성
- 재현. Source 를 수정한 뒤 Keymap·Custom behaviors·Properties 탭으로 이동.
- 실제. 버튼들이 비활성이고 안내는 우상단의 작은 `Unsaved source changes` 뿐이다. Build 탭은 `Save source changes before building.` 로 설명한다.
- 재현 여부. 1회 관찰.
- 원인. `busy || this.changed()`(`web/builder.js:683-744`).
- 제안. 각 탭에 같은 안내와 `Source 로 이동` 링크를 둔다.

## 잘 된 점

- 키 변경·콤보 추가·타이밍·`&mt` 수정의 diff 가 바꾼 부분에 한정됐다(E2-08 제외). 주석, `#define`, 매크로 호출이 전개되지 않았다.
- `&mt` 오버라이드 폼이 소스의 기존 값(220, balanced)을 읽어 채웠다.
- 레이어 이동이 가능한 경우 노드 안의 주석까지 함께 옮기고 `&mo`·`if-layers` 번호를 갱신했다.
- 안전하게 다시 쓸 수 없을 때 조용히 망가뜨리지 않고 거부했다.
- `)`·`>` 누락은 줄·열이 정확하고 진단 버튼이 커서를 옮겨 줬다.
- 탭을 오가도 초안이 유지되고, 다른 프로젝트·새 파일로 나갈 때 `Discard unsaved source changes?` 를 물었다.
- 두 탭 동시 편집에서 나중 저장이 앞선 저장을 덮어쓰지 않았다.

## 확인하지 못한 것

- 새로고침 시 브라우저 이탈 경고. 코드에는 `beforeunload` 처리가 있으나(`web/builder.js:112-120`) 자동화에서는 경고창을 확인하지 못했다. 새로고침 뒤 초안은 사라졌다. 결함으로 세지 않았다.
- `Save to local file`. 시스템 파일 선택창이 필요해 확인하지 못했다.
- E2-01·E2-02·E2-04 상태의 펌웨어 빌드 결과.
- 레이어 삭제·복제, 실기기 동작.
- 참고로 빌드 로그에 `"UNDO" redefined`, `"COPY" redefined` 경고가 있었다. ZMK 의 구식 이름과 겹치게 지은 테스트 코드 탓이며 앱 결함은 아니다.
