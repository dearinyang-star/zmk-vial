# ZMK Keymap Builder 사용자 테스트 보고서 — ux2-e2 (고수)

- 역할: 직접 짠 복잡한 `.keymap`을 가진 사용자. GUI와 텍스트 편집을 오가며, 도구가 코드를 망가뜨리지 않는지를 가장 중시한다.
- 테스트 일자: 2026-12-26
- 앱 주소: http://localhost:18108

## 요약

키 변경, 콤보 추가, 키별 타이밍은 내려받은 파일 diff 기준으로 필요한 곳만 바뀌었고 주석과 `#define`도 유지됐다. 두 탭 동시 편집은 덮어쓰지 않고 거절했으며, 매크로와 `#ifdef`가 섞인 최종본은 좌우 모두 빌드에 성공했다. 반면 레이어 이동은 `#define` 이름(`NAV`, `SYM`)을 숫자로 바꿔 이름 정의와 레이어 주석을 어긋나게 만든다. 또 바인딩 개수 불일치나 없는 behavior가 있어도 `Check & apply`는 "Syntax checked. Keymap applied."라고 알린다. 여러 키로 전개되는 매크로나 `#ifdef` 레이어가 하나만 있어도 GUI 편집 전체가 꺼진다.

## 과제 결과

| 과제 | 결과 | 실제 관찰 |
| --- | --- | --- |
| 1. Corne 프로젝트 열기 | 성공 | `Open corne · .` 한 번으로 열렸다. |
| 2. 복잡한 코드 입력 | 부분 성공 | 저장과 적용은 되고 원문이 그대로 남는다. 여러 키 매크로나 `#ifdef` 레이어가 있으면 Keymap 탭은 번호만 있는 빈 키가 된다. |
| 3. 문법 검사와 의도적 오류 | 부분 성공 | 세미콜론, `>`, `#endif`, 주석 미종결, 중괄호는 잡았고 위치 버튼으로 커서가 이동했다. 개수 불일치, `&foo`, `&kp JJJ`, `&mt` 인자 누락, 콤보 위치 99는 통과했다. |
| 4. GUI 편집 후 diff | 부분 성공 | 키 변경, 콤보 추가, 타이밍은 깨끗했다. 레이어 이동은 거절되거나(`#define` 줄 주석) 이름을 숫자로 바꿨다. |
| 5. 미저장 초안·두 탭 | 성공 | 탭 이동에는 초안이 남고, `Import project`·`New keymap`은 `Discard unsaved source changes?`로 확인한다. 낡은 탭의 저장은 거절됐다. 새로고침 경고는 눈으로 확인하지 못했다. |
| 6. 최종본 빌드 | 성공 | `corne_left` 432,640바이트, `corne_right` 344,576바이트 `.uf2`를 받았다. |

## 최종 키맵

`#define` 레이어 이름과 줄 주석, `HRM_A`·`HRM_S`(한 키 매크로), `THUMBS_L`·`ROW3`(여러 키 매크로), `#ifdef CONFIG_E2_EXTRA` 레이어, `&mt` 오버라이드, 직접 쓴 `hm` hold-tap, combos 2개, `email` 매크로, conditional layer를 담았다. 내려받은 파일은 입력본과 바이트 단위로 같았다.

```dts
#define BASE 0
#define NAV  1   // navigation layer
#define SYM  2   // symbol layer
#define HRM_A &mt LCTRL A
#define HRM_S &mt LALT S
#define THUMBS_L &kp LGUI &mo NAV &kp SPACE
#define ROW3 &kp LSHFT &kp Z &kp X &kp C &kp V &kp B
&mt {
    tapping-term-ms = <220>;   // my timing
    flavor = "tap-preferred";
};
...
            tapping-term-ms = <260>;          // hm
...
        combo_tab {
            key-positions = <4 5>;
            bindings = <&kp TAB>;
            layers = <NAV>;
        };
...
#ifdef CONFIG_E2_EXTRA
        extra_layer { bindings = <&kp A>; };
#endif
```

`combo_tab`과 `260`은 최종본에서는 텍스트로 넣었다. GUI로 넣었을 때의 결과는 아래 "잘 된 점"에 따로 적었다.

## 수정이 필요한 부분

### E2-01. 레이어 이동이 `#define` 이름을 숫자로 바꾸고 이름 정의·주석과 어긋나게 한다
- 심각도: 높음 / 유형: 버그
- 재현 단계:
  1. `#define NAV 1`, `#define SYM 2`(줄 주석 없음)를 쓰고, `nav_layer`·`sym_layer` 위에 `// === NAV ... ===`, `// === SYM ... ===` 주석을 둔다.
  2. Keymap 탭에서 `sym_layer`를 고르고 `Layer settings` → `Move earlier`를 누른다.
  3. Source를 내려받아 비교한다.
- 기대 결과: `&mo NAV`, `&mo SYM` 표기는 유지하고 `#define` 값이 새 번호로 바뀐다. 레이어 위 주석은 레이어를 따라간다.
- 실제 결과:
  - `&mo NAV`·`&mo SYM` → `&mo 2`·`&mo 1`, `if-layers = <NAV SYM>` → `<2 1>`
  - `#define NAV 1`, `#define SYM 2`는 그대로다. 1번은 이제 `sym_layer`라서, 나중에 `&mo NAV`를 쓰면 SYM으로 간다.
  - `// === NAV ===` 주석이 `sym_layer` 위에, `// === SYM ===` 주석이 `nav_layer` 위에 남는다.
  - 다시 `Move later`로 되돌려도 `&mo 1`, `&mo 2`, `<1 2>`로 남는다.
  - 화면에는 `Keymap saved.`만 나온다.
- 재현 여부: 2회 재현.
- 원인: `server/layers.py:108`, `:133`이 참조를 `str(new)` 숫자로 치환한다. `server/layers.py:193`은 노드 범위(`start`~`end`)만 교환해 앞의 주석이 제자리에 남는다.
- 제안: 이름이 `#define` 상수면 정의 값을 갱신하거나, 새 번호에 해당하는 상수 이름으로 치환한다. 앞에 붙은 주석 블록은 노드와 함께 옮긴다. 적용 전에 바뀔 줄을 보여준다.

### E2-02. 잘못된 키맵도 `Check & apply`가 "Syntax checked. Keymap applied."로 저장한다
- 심각도: 높음 / 유형: 버그
- 재현 단계: `default_layer`에서 `&kp BSPC` 하나를 지우고 `&kp H`를 `&foo H`로 바꾼다. `Check syntax`를 누른 뒤 `Check & apply`를 누른다.
- 기대 결과: 적용 전에 개수 불일치와 없는 behavior를 막거나, 최소한 경고를 유지한다.
- 실제 결과:
  - `Check syntax`: `Devicetree syntax check passed.`와 `The keymap layers have different binding counts.`가 나온다. `&foo`는 언급이 없다.
  - `Check & apply`: 경고가 사라지고 `Syntax checked. Keymap applied.`와 함께 Keymap 탭으로 넘어간다.
  - 배열 선택이 사라지고 `41 positions`의 격자 표시로 바뀐다. 첫 레이어는 지운 자리 뒤의 키 번호가 모두 하나씩 당겨져, 콤보의 `key-positions`가 다른 키를 가리킨다. 이 상태에서도 화면에 경고는 없었다.
  - 별도 시험에서 `&kp JJJ`, `&mt J`, `&hm LGUI`, `key-positions = <1 99>`도 경고 없이 통과했다. `&mo 9`만 `&mo targets layer 9, but only layers 0–3 exist.`로 잡혔다.
  - 여러 키 매크로가 있는 파일에서는 개수 불일치, `&mo 9` 경고조차 나오지 않고 `A macro expands to multiple keys; edit this keymap in Source.`만 나온다.
- 재현 여부: 개수 불일치와 `&foo` 모두 2회 이상. 이 상태의 빌드 결과는 확인하지 않았다(빌드 1회 제한).
- 원인: `web/builder.js:490`이 적용 성공 시 `sourceCheck: null`로 경고를 지운다. `server/source_tools.py:117-123`은 화면 모델을 못 만들면 개수·바인딩 검사를 건너뛴다. `server/keymap.py:218`은 `ARG_LIMITS`에 없는 behavior를 검사하지 않는다.
- 제안: 적용 시 경고를 유지하고 "경고가 있는데 저장할까요?"를 묻는다. 정의되지 않은 `&label`을 진단한다. "syntax check"는 문법만 본다는 점을 문구로 밝힌다.

### E2-03. 여러 키 매크로나 `#ifdef` 레이어 하나로 GUI 전체가 꺼진다
- 심각도: 높음 / 유형: 기능 부족
- 재현 단계: `#define THUMBS_L &kp LGUI &mo NAV &kp SPACE`를 바인딩에 쓰고 적용한다. 따로, 레이어 노드 하나를 `#ifdef`…`#endif`로 감싸고 적용한다.
- 기대 결과: 문제 없는 레이어·키는 보이고 편집할 수 있다. 막힌 부분만 잠근다.
- 실제 결과: 모든 레이어에서 키 이름이 사라지고 1–42 번호만 남는다. 문구는 `A macro expands to multiple keys; edit this keymap in Source.` 또는 `A layer or its bindings are conditional. Edit this keymap in Source.`다. 어느 매크로, 어느 줄인지는 알려주지 않는다. Properties 탭은 `Select a keymap with inline layers and Hold-Tap behaviors to set defaults.`라고 해 이유를 오해하게 한다.
- 재현 여부: 각각 재현.
- 원인: `server/keymap.py:76`, `:167`에서 예외를 던지고, `describe`(`server/keymap.py:177`)가 `layers: []`를 돌려준다.
- 제안: 읽기 전용 표시로 전개해서 보여주고, 해당 레이어·키만 잠근다. 원인 이름과 줄로 가는 버튼을 단다.

### E2-04. `#define NAV 1 // 주석`이면 레이어 이동이 거절되고 이유를 알 수 없다
- 심각도: 중간 / 유형: 버그
- 재현 단계: `#define NAV  1   // navigation layer` 상태에서 `Move earlier`를 누른다.
- 기대 결과: 이동된다.
- 실제 결과: `A layer reference cannot be resolved. Check Source before changing layer order.` 파일은 바뀌지 않는다. 같은 때 상태줄에는 `Keymap saved.`가 남아 있다. 주석을 지우면 이동된다.
- 재현 여부: 화면 1회 + 정규식 단독 확인(주석 있으면 불일치, 없으면 일치). 삭제(`Delete layer`)도 같은 함수를 쓰지만 화면에서는 시험하지 않았다.
- 원인: `server/layers.py:84`의 `fullmatch`가 지시문 뒤의 주석을 허용하지 않는다.
- 제안: 매칭 전에 주석을 제거한다. 오류 문구에 해석하지 못한 이름을 넣는다.

### E2-05. `Format bindings`가 손으로 맞춘 정렬을 없애고 곧바로 저장한다
- 심각도: 중간 / 유형: 사용성
- 재현 단계: 열을 맞추고 엄지 줄을 들여 쓴 바인딩에서, `Use physical rows when available`을 켠 채 `Format bindings`를 누른다.
- 기대 결과: 미리보기 후 적용하거나 되돌릴 수 있다. 열 정렬과 좌우 간격이 유지된다.
- 실제 결과: 모든 레이어가 공백 한 칸으로 붙고 엄지 줄도 왼쪽에 붙는다. 확인 없이 `Keymap saved.`가 된다. 주석 없는 레이어 전부가 대상이다.
- 재현 여부: 1회 관찰.
- 원인: `server/source_tools.py:89`가 `' '.join`으로 다시 조립한다. `web/builder.js:248`은 곧바로 `save`를 부른다.
- 제안: 결과를 초안에만 넣어 `Check & apply`로 확정하게 한다. 열 너비를 맞춘다.

### E2-06. 다른 곳에서 파일이 바뀌었을 때 다시 불러올 방법이 없다
- 심각도: 중간 / 유형: 사용성
- 재현 단계: 두 탭을 연다. B에서 키를 저장한 뒤 A에서 저장한다.
- 기대 결과: `Reload` 버튼과 내 초안 보존·비교 수단이 있다.
- 실제 결과: `The keymap changed. Reopen the file to load the saved version.` keymap 파일이 하나라 "다시 열" 조작이 화면에 없고, 새로고침해야 한다. Source 초안이 있으면 새로고침 때 잃으므로 직접 복사해 둬야 한다. A 화면은 계속 옛 값(`Key 1: &kp GRAVE`, 파일은 `&kp TAB`)을 보여준다.
- 재현 여부: 2회(Source 적용, GUI 적용).
- 원인: `server/app.py:272`는 409만 돌려준다.
- 제안: 오류 배너에 `Reload saved version`을 두고 초안은 유지하거나 내려받게 한다.

### E2-07. 매크로 키는 내용이 보이지 않고 타이밍을 바꿀 수 없다
- 심각도: 중간 / 유형: 기능 부족
- 재현 단계: `HRM_A`가 배치된 키를 선택한다.
- 기대 결과: `HRM_A = &mt LCTRL A`를 보여주고 Tap/Hold를 안내한다.
- 실제 결과: 키와 `ZMK binding` 칸에 `HRM_A`만 나온다. `&hm` 키에 있는 Tap/Hold와 `Key properties`가 없다.
- 재현 여부: 재현(`HRM_A`, `HRM_S`).
- 제안: 전개 결과를 읽기 전용으로 보여준다.

### E2-08. 닫는 중괄호 누락 진단이 루트 시작 줄을 가리킨다
- 심각도: 낮음 / 유형: 사용성
- 재현 단계: `conditional_layers` 안 `tri`의 `};` 하나를 지우고 `Check syntax`를 누른다(59행 부근).
- 실제 결과: `Line 24, column 1 Unexpected syntax near '/ { behaviors { // home row mod, hand-wr'.` 커서는 24행으로 간다. 보조 문구 `Unbalanced Devicetree braces.`에는 줄이 없다.
- 재현 여부: 2회.
- 원인: `server/source_syntax.py:93-102`가 ERROR 노드의 시작점을 그대로 쓴다.
- 제안: 짝이 맞지 않는 `{`를 따로 계산해 해당 줄을 알린다.

### E2-09. `Check & apply` 후 Source를 벗어난다
- 심각도: 낮음 / 유형: 사용성
- 실제 결과: 성공하면 항상 Keymap 탭으로 이동한다. 텍스트 편집을 이어 가려면 매번 되돌아와야 한다.
- 재현 여부: 재현.
- 원인: `web/builder.js:490`의 `tab: 'keys'`.

### E2-10. 정의 편집이 쓰지 않은 `display-name`을 추가한다
- 심각도: 낮음 / 유형: 버그
- 재현 단계: Custom behaviors → Definitions → `hm (1)`에서 `tapping-term-ms`만 `<260>`으로 바꾸고 저장한다.
- 실제 결과: 값 변경 외에 `display-name = "hm";` 한 줄이 추가됐다. 주석은 유지됐다.
- 재현 여부: 1회 관찰.
- 원인: `server/custom_behaviors.py:141`.

### E2-11. `#define` 이름을 쓴 conditional layer는 GUI에서 편집할 수 없다
- 심각도: 낮음 / 유형: 기능 부족
- 실제 결과: `if-layers = <NAV SYM>` 규칙 `tri` 옆에 `Edit in Source`만 나온다.
- 재현 여부: 1회 관찰. 코드로는 숫자만 허용함을 확인했다(`server/layers.py`의 `conditional_model`, `fullmatch(r'<\s*\d+...`).

## 잘 된 점

- 키 변경은 해당 줄 한 곳만 바뀌었다. 주석, `#define`, 다른 줄 서식은 그대로였다.
- 콤보 추가는 기존 `combos` 노드 안에 들여쓰기를 맞춰 6줄만 넣었다(`layers = <1>`).
- 키별 타이밍은 표시 주석이 있는 별도 블록을 덧붙인다. `Use defaults for this key`를 누르면 이 변경 전 파일과 완전히 같아졌다.
- `Save defaults` 후 `Restore source settings`도 원본과 완전히 같게 돌아왔다. 직접 쓴 `&mt` 오버라이드는 건드리지 않았다.
- 문법 오류의 `Line N, column M` 버튼은 커서와 스크롤을 정확히 옮겼다.
- 미저장 초안 보호와 동시 편집 거절이 동작해, 시험 중 조용한 덮어쓰기는 없었다.
- 여러 키 매크로와 `#ifdef`가 있는 원문이 그대로 빌드됐고 좌우 `.uf2`를 받았다.

## 확인하지 못한 것

- 새로고침·탭 닫기 경고. 코드에는 `beforeunload`가 있으나(`web/builder.js:133`) 자동화 도구에서는 대화상자가 보이지 않았다. 앱 결함으로 보지 않는다.
- 첫 타이밍 저장에서 200을 넣었는데 188이 저장됐다. 입력값을 확인하며 다시 한 210은 정확했다. 포커스된 숫자 칸 위에서 스크롤된 자동화 영향으로 보여 결함으로 적지 않았다. 실제 마우스 휠로도 생길 수 있는지는 확인하지 못했다.
- 잘못된 키맵(E2-02)의 빌드 결과.
- 레이어 삭제·복제·이름 변경, `Manage binding includes`, `Load .keymap`, `Save to local file`, 두 번째 프로젝트로 전환.
- 실기기 동작.
