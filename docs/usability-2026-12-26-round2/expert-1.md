# ZMK Keymap Builder 사용자 테스트 — 고수 (ux2-e1)

- 역할. zmk-config 를 수년간 손으로 관리해 온 사용자(behavior 속성을 거의 외움, 생성 코드 품질 중시)
- 테스트 일자. 2026-12-26
- 앱 주소. http://localhost:18107

## 요약

urob 스타일 timeless 홈로우 모드, 매개변수 매크로, 3단 탭댄스, mod-morph, sticky key/layer, caps word 를 모두 GUI 로 만들었고 좌우 펌웨어 빌드도 성공했다.
`Definitions` 의 Hold-Tap 편집기는 필요한 속성을 다 갖췄고, 생성 코드의 compatible·`#binding-cells`·키 위치(0 기반)도 정확했으며 기존 주석은 보존됐다.
가장 큰 문제는 검증이 얕다는 점이다. 없는 behavior, 없는 keycode, 인자 개수가 틀린 custom binding, 형식이 틀린 Hold-Tap `bindings` 가 모두 `Keymap saved.` 로 저장된다.
그 밖에 홈로우 키캡에 hold modifier 가 안 보이고, 키 편집 패널이 카드 밖으로 넘친다.

## 과제 결과

| 과제 | 결과 | 실제 관찰 |
|---|---|---|
| 1. Corne 프로젝트 열기 | 성공 | `Open corne · .` 한 번으로 열림 |
| 2. 좌우 분리 timeless HRM + 8키 할당 | 성공 | `Custom behaviors → Definitions → Hold-Tap` 에서 모든 속성 입력. 첫 화면(`Behaviors` 탭)의 Hold-Tap 에는 이 속성들이 없음(E1-05) |
| 3. 매개변수 매크로, 3단 탭댄스, mod-morph, sticky, caps word | 성공 | `Macro with one parameter`, `Tap Dance`, `Mod-Morph`(keep-mods), `&sk` override 모두 저장. `&sk LSHFT` 는 `Compose a ZMK binding`, `&sl 1`·`&caps_word` 는 `ZMK binding` 직접 입력으로 할당 |
| 4. GUI 로 못 하는 설정 목록 | 완료 | 아래 참조 |
| 5. Source 생성 코드 검토 | 완료 | 아래 참조 |
| 6. 빌드와 펌웨어 받기 | 성공 | 좌우 모두 `succeeded`. `corne_left` UF2 434,176 byte, `corne_right` UF2 344,576 byte 다운로드 |

### 4. GUI 로 못 하는 것(둘러본 화면 기준)

- `.conf`(Kconfig) 편집. `CONFIG_ZMK_SLEEP` 같은 설정을 넣을 화면이 없다(`Properties` 는 Hold-Tap 기본값만, `Build` 는 대상만).
- `#define` 상수 편집(urob 식 `KEYS_L`, `THUMBS` 같은 위치 그룹). 위치는 키를 하나씩 누르거나 숫자를 직접 적어야 한다.
- 기존 정의의 Devicetree label 변경(편집 화면에서 읽기 전용).
- 생성되는 노드의 배치 위치와 서식 지정.
- combo, conditional layer, encoder, 내장 behavior override 는 GUI 에 있다.

### 5. 생성 코드 검토 결과

| 항목 | 결과 |
|---|---|
| 노드 이름 | label `hm_l` → 노드 `hm-l`. 정상 |
| compatible | hold-tap, macro-one-param, tap-dance, mod-morph 정확 |
| `#binding-cells` | 2, 2, 1, 0, 0 정확 |
| include | 기존 `behaviors.dtsi`, `keys.h`, `bt.h` 유지. 빌드 통과 |
| 중복 정의 | 정의 이름 중복 없음. 다만 정의마다 `/ { behaviors { } };` 블록이 따로 생김(E1-07) |
| 주석·서식 | 기존 헤더·레이어 주석 보존. bindings 열 정렬은 깨짐(E1-09) |
| 키 위치 기준 | `hold-trigger-key-positions` 는 0 기반으로 정확(화면의 Key 7 → 6) |
| `bindings` 표기 | `<&kp &kp>`, `<&kp ESC &kp GRAVE &kp TILDE>` 처럼 한 그룹으로 생성. 빌드 통과 |

## 최종 키맵

default layer 에서 바꾼 키(화면 번호, 1 기반).

| 키 | binding |
|---|---|
| 1 | `&kspc N1` |
| 13 | `&caps_word` |
| 14~17 | `&hm_l LGUI A`, `&hm_l LALT S`, `&hm_l LCTRL D`, `&hm_l LSHFT F` |
| 20~23 | `&hm_r RSHFT J`, `&hm_r RCTRL K`, `&hm_r RALT L`, `&hm_r RGUI SEMI` |
| 25 | `&sk LSHFT` |
| 33 | `&mm_comma` |
| 36 | `&td3` |
| 42 | `&sl 1` |

`Source` 탭 발췌.

```dts
hm_l: hm-l {
    compatible = "zmk,behavior-hold-tap";
    #binding-cells = <2>;
    tapping-term-ms = <280>;
    quick-tap-ms = <175>;
    require-prior-idle-ms = <150>;
    flavor = "balanced";
    hold-trigger-on-release;
    hold-trigger-key-positions = <6 7 8 9 10 11 18 19 20 21 22 23 30 31 32 33 34 35 36 37 38 39 40 41>;
    bindings = <&kp &kp>;
    display-name = "HRM Left";
};
/* hm_r 은 같은 값에 hold-trigger-key-positions = <0 1 2 3 4 5 12 13 14 15 16 17 24 25 26 27 28 29 36 37 38 39 40 41> */

kspc: kspc {
    compatible = "zmk,behavior-macro-one-param";
    #binding-cells = <1>;
    bindings = <&macro_param_1to1 &kp MACRO_PLACEHOLDER &macro_tap &kp SPACE>;
    display-name = "Key then space";
};
td3: td3 {
    compatible = "zmk,behavior-tap-dance";
    #binding-cells = <0>;
    bindings = <&kp ESC &kp GRAVE &kp TILDE>;
    tapping-term-ms = <200>;
    display-name = "Three step";
};
mm_comma: mm-comma {
    compatible = "zmk,behavior-mod-morph";
    #binding-cells = <0>;
    bindings = <&kp COMMA &kp SEMI>;
    mods = <(MOD_LSFT|MOD_RSFT)>;
    keep-mods = <MOD_RSFT>;
    display-name = "Comma morph";
};

&sk {
    release-after-ms = <1500>;
    quick-release;
};
```

빌드는 위 상태로 했다. 빌드 뒤 검증 확인용으로 만든 임시 정의(`x2`~`x4`)와 임시 binding 은 지웠거나 되돌렸다. 그 결과 저장된 소스에 빈 `behaviors` 블록 3개가 남아 있다(E1-07).

## 수정이 필요한 부분

### E1-01. Hold-Tap 정의의 `bindings` 를 잘못 적어도 저장됨

- 심각도 높음 / 유형 버그
- 재현. `Definitions → New definition → Hold-Tap` → `bindings` 에 입력란 placeholder 그대로 `&kp A &kp B` → `tapping-term-ms` 200 → `Save definition`
- 기대. Hold-Tap 의 `bindings` 는 인자 없는 behavior 2개(`&kp &kp`)여야 하므로 저장을 막고 형식을 안내한다.
- 실제. `Keymap saved.` 가 뜨고 `bindings = <&kp A &kp B>;` 가 생성됨. DTS 단계에서 실패할 것으로 보이나 이 정의로는 빌드하지 않았다.
- 재현 여부. 1회 관찰(저장과 생성 코드 확인). 입력란 placeholder 가 `&kp A &kp B` 인 것은 여러 번 확인
- 원인. placeholder 가 behavior 종류와 무관하다. `server/behavior_catalog.py:92-98` `check_actions` 는 매크로가 아니면 결과 개수(2)만 센다.
- 제안. 종류별 placeholder(`&mo &kp`, `&kp A &kp B`)를 쓰고, hold-tap 은 인자 없는 phandle 2개만 받는다. 가능하면 hold·tap 드롭다운 2개로 바꾼다.

### E1-02. 없는 behavior·keycode·modifier, 틀린 인자 개수가 저장됨

- 심각도 높음 / 유형 버그
- 재현. 키 선택 → `ZMK binding` 에 입력 → `Apply binding`
  - `&nothing A`, `&kp NOPE`, `&hm_l LSHFT`(인자 2개 필요) 모두 저장
  - Mod-Morph `mods` 에 `MOD_FOO` 입력 → 저장(`mods = <MOD_FOO>;`)
  - Tap Dance `bindings` 에 `&nothing A` → 저장
- 기대. 정의되지 않은 label, 알 수 없는 keycode/modifier, custom behavior 의 `#binding-cells` 불일치를 저장 전에 알려준다.
- 실제. `Keymap saved.` 만 표시. `Source → Check syntax` 도 `&nothing A` 가 있는 상태에서 `Devicetree syntax check passed.` 를 낸다. 사용자는 긴 빌드를 돌려야 알 수 있다(빌드 실패 자체는 확인하지 않음).
- 재현 여부. `&nothing A` 는 두 번 재현, 나머지는 1회 관찰
- 참고. `&mo 9` 는 `default_layer, key(s) 3: &mo targets layer 9, but only layers 0–2 exist.` 로 잘 막는다.
- 원인. `server/keymap.py:205-228` `binding_problem` 은 `ARG_LIMITS` 에 있는 내장 behavior 만 검사하고 그 밖의 label 은 통과시킨다. `server/behavior_catalog.py:85` 의 cell 검사는 문자 형식만 본다.
- 제안. 소스의 label 과 `#binding-cells` 를 모아 검사하고, keycode·`MOD_*` 는 목록과 대조한다. 확신할 수 없으면 저장은 허용하되 경고한다.

### E1-03. 홈로우 키캡에 hold modifier 가 보이지 않음

- 심각도 중간 / 유형 사용성
- 재현. 8키에 `&hm_l`/`&hm_r` 할당 후 `Keymap` 화면 확인
- 기대. `&mt` 처럼 tap(`A`)과 hold(`LGUI`)가 함께 보인다.
- 실제. `A / HRM Left`, `J / HRM Ri…` 만 표시. GACS 배치가 맞는지 키를 하나씩 눌러 봐야 한다. `Comm…`, `Three …`, `&caps…`, `Key th…` 도 잘린다.
- 재현 여부. 재현됨
- 원인. `web/builder.js:60` 은 custom hold-tap 에서 `[capKey(second), custom.name]` 만 반환해 첫 인자를 버린다.
- 제안. 보조줄에 hold 값을 표시하고 behavior 이름은 tooltip 이나 색으로 구분한다. `&caps_word` 는 `Caps Word` 로 표기한다.

### E1-04. 키 편집 패널의 입력 요소가 카드 밖으로 넘침

- 심각도 중간 / 유형 버그(레이아웃)
- 재현. `Key then space · Macro with one parameter` 정의를 만든 뒤 아무 키나 선택(창 너비 1758px)
- 실제. `Custom behavior` select 가 329px, 카드가 310px. select 오른쪽 끝 1613px, 카드 1573px. `ZMK binding` 입력란과 Hold 카드, `Find a key` 상자도 같이 튀어나온다.
- 재현 여부. 재현됨(여러 키, 수치 확인)
- 원인. 추정. `web/builder.css:186` `.binding-panel form` 의 grid 열에 `minmax(0, 1fr)` 가 없어 가장 긴 option 너비로 늘어난다.
- 제안. `grid-template-columns: minmax(0, 1fr)` 를 지정하고 select 에 `max-width: 100%` 를 준다.

### E1-05. `Behaviors` 탭의 Hold-Tap 에는 고급 속성이 없고 안내도 없음

- 심각도 중간 / 유형 사용성
- 재현. `Custom behaviors` 진입 → 기본 탭 `Behaviors` → `Hold-Tap`
- 실제. `Name`, `Tap action`, `Hold action`, `Hold threshold (ms)`, `If another key interrupts` 뿐. `quick-tap-ms`, `hold-trigger-key-positions` 등은 `Definitions` 탭에만 있다. 처음에는 GUI 로 못 하는 줄 알았다.
- 재현 여부. 재현됨
- 제안. 두 편집기를 합치거나, 이 폼에 "고급 설정은 Definitions" 링크를 둔다.

### E1-06. 키 화면의 `Behaviors` 목록과 검색에 주요 behavior 가 없음

- 심각도 중간 / 유형 기능 부족
- 재현. 키 선택 → 분류 `Behaviors`, 또는 `Find a keycode or behavior` 에 `sticky`, `boot`, `td3` 입력
- 실제. 분류에는 `&trans &none &mo 1 &tog 1 &lt 1 SPACE &mt LSHFT A &bt …` 8개만 있다. `sticky`, `boot`, `td3` 검색 결과는 0건이고 `caps` 는 keycode 만 나온다. `&sk`, `&sl`, `&caps_word`, `&bootloader` 는 `Compose a ZMK binding` 안에 있다.
- 재현 여부. 재현됨
- 원인. `web/builder.js:31` 의 고정 배열, `web/builder.js:710`
- 제안. 검색 대상에 Compose 의 behavior 전체와 custom behavior 를 넣는다.

### E1-07. 정의를 지우면 빈 `behaviors` 블록이 남고, 정의마다 루트 블록이 새로 생김

- 심각도 낮음 / 유형 버그(코드 품질)
- 재현. 정의를 만들고 `Delete definition`
- 실제. `/ { behaviors { }; };` 껍데기가 남는다. 세 번 삭제하니 3개가 쌓였다. 생성 시에도 `/ { behaviors { … } };` 가 정의 수만큼 파일 끝에 붙는다.
- 재현 여부. 재현됨
- 원인. `server/behavior_catalog.py:145` 는 정의 노드만 잘라낸다. `server/behavior_catalog.py:119-123` `block` 은 항상 새 루트 블록을 추가한다.
- 제안. 기존 `behaviors`/`macros` 노드가 있으면 그 안에 삽입하고, 비게 되면 블록째 지운다.

### E1-08. Hold-Tap 편집기의 표기가 손으로 쓰는 사람에게 헷갈림

- 심각도 낮음 / 유형 문구
- 실제.
  - 키캡 번호는 1 기반(`Key 7`)인데 `hold-trigger-key-positions` 는 0 기반(`6`). 설명이 없다(생성값은 정확).
  - `280` 을 저장하고 다시 열면 `<280>` 로 보인다.
  - 위치 선택에 "반대손 + 엄지" 일괄 선택이 없어 24키를 하나씩 눌렀다.
- 재현 여부. 재현됨
- 제안. "0부터 센 값" 안내, 꺾쇠 숨김, 왼손/오른손/엄지 선택 버튼

### E1-09. 편집 후 bindings 열 정렬이 깨짐

- 심각도 낮음 / 유형 사용성
- 실제. 긴 binding 을 넣은 줄만 밀려 `&kspc N1   &kp Q` 와 `&hm_l LGUI A &hm_l LALT S …` 가 열을 맞추지 않는다. `Source` 의 `Format bindings` 가 있지만 자동 적용되지 않는다(이 버튼의 결과는 확인하지 않음).
- 재현 여부. 재현됨
- 제안. 저장 시 자동 정렬 옵션

### E1-10. 사용 중인 정의를 지울 때 확인창을 띄운 뒤에 거절함

- 심각도 낮음 / 유형 사용성
- 실제. `Delete Three step?` 확인 → `This behavior is still referenced. Remove its bindings before deleting it.` 어느 키에서 쓰는지는 알려주지 않는다.
- 재현 여부. 1회 관찰
- 제안. 참조 중이면 확인창 없이 바로 알리고 레이어와 키 번호를 보여준다.

## 잘 된 점

- `Definitions` 의 Hold-Tap 편집기가 balanced, quick-tap, require-prior-idle, hold-trigger 속성을 모두 제공하고 키보드 그림으로 위치를 고를 수 있다.
- `Duplicate` 로 값이 채워진 사본을 받아 좌우용 behavior 를 빠르게 만들었다.
- custom hold-tap 을 키에 할당하면 기존 키가 Tap 값으로 채워지고, Hold 만 고르면 된다.
- 생성 코드의 compatible, cells, include 가 정확했고 좌우 빌드가 한 번에 통과했다.
- 기존 주석을 건드리지 않았고, 참조 중인 정의의 삭제와 범위 밖 layer 번호를 막았다.
- 빌드 화면이 좌우 대상, 로그, UF2 다운로드, flash 안내를 한곳에 모았다.

## 확인하지 못한 것

- 실기기 동작(홈로우 타이밍, 탭댄스, mod-morph, sticky).
- E1-01·E1-02 의 잘못된 값이 실제로 빌드를 실패시키는지(빌드는 한 번만 수행).
- `Format bindings`, `Properties → Save defaults`, combo·conditional layer·encoder 저장, `Send String`.
- 빈 `behaviors` 블록이 남은 상태의 빌드.
