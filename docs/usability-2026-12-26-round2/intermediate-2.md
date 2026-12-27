# ZMK Keymap Builder 사용자 테스트 보고서 — 중수 2 (M2)

- 역할: 중수. Vial 에서 매크로·콤보·탭댄스를 적극적으로 쓰던 사용자. ZMK 는 몇 달 썼고 바인딩 표기(`&kp`, `&mo`)를 안다.
- 테스트 일자: 2026-12-26
- 앱 주소: http://localhost:18105

## 요약

과제 6개를 모두 끝냈고, 좌우 펌웨어(uf2)를 받았다. 생성된 소스는 설정한 의도와 일치했고, 사용 중인 동작의 삭제는 차단되며 이름을 바꿔도 참조가 깨지지 않았다.
가장 크게 막힌 곳은 문자열 변환이다. 매크로를 만드는 `Behaviors` 화면에는 없고 `Definitions` → `Macro` → 접힌 `Macro shortcuts` 안에 있다.
또 콤보·정의 저장이 거부되면 오류가 화면 맨 위에만 떠서, 아래쪽 저장 버튼을 누른 사용자는 아무 일도 없었다고 느끼기 쉽다.

## 과제 결과

| 과제 | 결과 | 실제 관찰 |
|---|---|---|
| 1. 빌드 가능한 Corne 프로젝트 열기 | 성공 | 첫 화면의 `Open corne · .` 한 번으로 열렸다. |
| 2. 저장 단축키 매크로, 문자열 매크로 생성·할당 | 성공 | 단계 추가, ←/→ 순서 변경, `Remove` 가 정상 동작했다. 문자열 변환(`Append text`)은 `Hello, World!` 를 정확히 변환했지만 위치를 찾기 어려웠다. lower 레이어 키 26, 27 에 할당했다. |
| 3. 콤보 3개, 중복·겹침, 수정·삭제 | 성공 | J+K=Esc, D+F=Tab, lower 전용 M+`,` 생성. 중복 이름은 입력 즉시 `This name is already in use.` 와 함께 저장 버튼이 비활성화됐다. 같은 키 조합은 저장 시 거부됐다(오류 위치 문제, M2-02). 한 키만 겹치는 J+L 은 안내 없이 저장됐다. lower 콤보 결과를 수정하고 J+L 콤보를 삭제했다. |
| 4. 탭댄스, Mod-Morph 생성·할당 | 성공 | `Definitions` 에서 ZMK 표기를 직접 입력해 만들었다. 키 23 에 `&td_semi`, 키 12 에 Mod-Morph 를 할당했다. |
| 5. 사용 중인 동작 이름 변경·삭제 | 성공 | 표시 이름 `Bspc Del` → `Shift Delete` 변경 후 키·콤보 참조가 유지됐다. `Devicetree label` 은 저장 후 읽기 전용이다. 사용 중인 동작 2개의 삭제는 모두 `This behavior is still referenced. Remove its bindings before deleting it.` 로 차단됐다. |
| 6. Source 검사 후 빌드 | 성공 | `Devicetree syntax check passed.` 빌드 `2d0c3dc2 · succeeded`. `corne_left-nice_nano_v2-zmk.uf2`(430,592 바이트), `corne_right-nice_nano_v2-zmk.uf2`(344,576 바이트)를 받았다. |

## 최종 키맵

- default 레이어: 키 12 `&bspc_del`(Shift+Backspace → Delete), 키 23 `&td_semi`(1타 `;`, 2타 `:`)
- lower 레이어: 키 26 `&zmk_vial_save_shortcut`, 키 27 `&email_sig`
- 콤보: `combo_escape`(J+K), `combo_tab`(D+F), `combo_lower_del`(M+`,`, lower 전용. 결과는 `&kp DEL` → `&kp BSPC` → `&bspc_del` 순으로 바꿨다)

Source 탭 발췌:

```dts
zmk_vial_save_shortcut: zmk-vial-save-shortcut {
    display-name = "Save shortcut";
    compatible = "zmk,behavior-macro";
    #binding-cells = <0>;
    wait-ms = <15>;
    tap-ms = <30>;
    bindings = <&macro_press &kp LCTRL &macro_tap &kp S &macro_release &kp LCTRL>;
};

email_sig: email-sig {
    compatible = "zmk,behavior-macro";
    #binding-cells = <0>;
    bindings = <&macro_tap>, <&kp LS(H)>, <&kp E>, <&kp L>, <&kp L>, <&kp O>, <&kp COMMA>, <&kp SPACE>, <&kp LS(W)>, <&kp O>, <&kp R>, <&kp L>, <&kp D>, <&kp LS(N1)>;
    display-name = "Email signature";
};

combo_escape    { key-positions = <19 20>; bindings = <&kp ESC>;   timeout-ms = <50>; };
combo_tab       { key-positions = <15 16>; bindings = <&kp TAB>;   timeout-ms = <50>; };
combo_lower_del { key-positions = <31 32>; bindings = <&bspc_del>; timeout-ms = <50>; layers = <1>; };

td_semi: td-semi {
    compatible = "zmk,behavior-tap-dance";
    #binding-cells = <0>;
    bindings = <&kp SEMI &kp COLON>;
    display-name = "Semi colon dance";
};

bspc_del: bspc-del {
    compatible = "zmk,behavior-mod-morph";
    #binding-cells = <0>;
    bindings = <&kp BSPC &kp DEL>;
    mods = <(MOD_LSFT|MOD_RSFT)>;
    display-name = "Shift Delete";
};
```

(콤보 3개는 읽기 쉽게 한 줄씩으로 줄여 옮겼다.)

## 수정이 필요한 부분

### M2-01. 문자열 변환과 탭댄스·Mod-Morph 를 찾기 어렵다

- 심각도: 높음 / 유형: 사용성
- 재현 단계: `Custom behaviors` → `Behaviors` 의 `Create a custom behavior` 에서 `Macro` 를 고르고 문자열 입력 방법을 찾는다.
- 기대 결과: 매크로 편집기 안에 "텍스트 입력" 이 있다. 탭댄스도 같은 생성 화면에서 고를 수 있다.
- 실제 결과: 이 화면의 유형은 `Macro`, `Hold-Tap`, `Auto Shift` 뿐이고 텍스트 입력이 없다. 문자열 변환은 `Definitions` → `Behavior type` 을 `Macro` 로 변경 → 접힌 `Macro shortcuts` 를 펼쳐야 `Text to type (US layout)` 이 나온다. `Tap Dance`, `Mod-Morph` 도 `Definitions` 의 드롭다운에만 있다. 두 매크로 편집기는 모양과 조작 방식도 다르다.
- 재현 여부: 재현됨(화면 구조)
- 제안: 시각 매크로 편집기에 `Add text` 를 넣는다. `Behaviors` 의 유형 카드에 Tap Dance, Mod-Morph 를 추가하거나 `Definitions` 로 가는 안내를 둔다.

### M2-02. 저장 거부 오류가 화면 맨 위에만 표시된다

- 심각도: 높음 / 유형: 사용성
- 재현 단계: J+K 콤보가 있는 상태에서 `New combo` → J, K 선택 → 결과 키 선택 → 아래쪽 `Save combo` 클릭.
- 기대 결과: 저장 버튼 근처에 이유가 보이거나 오류 위치로 스크롤된다. 가능하면 키를 고른 시점에 알려 준다.
- 실제 결과: 버튼은 활성 상태이고, 눌러도 화면에 변화가 없다. `Combo combo_escape already uses these keys on an overlapping layer.` 는 뷰포트 위 약 500px 밖에 있다. 위로 올리면 상단 상태 문구는 여전히 `Keymap saved.` 라서 저장된 것으로 오해하기 쉽다.
- 재현 여부: 재현됨(2회)
- 제안: 중복 이름처럼 인라인으로 표시하고 `Save combo` 를 비활성화한다. 오류가 나면 직전의 `Keymap saved.` 를 지운다.

### M2-03. Mod-Morph 오류 문구가 채운 항목까지 빠졌다고 한다

- 심각도: 중간 / 유형: 문구
- 재현 단계: `Definitions` → `Mod-Morph` → 이름, label, `bindings` 에 `&kp A &kp B` 입력, `mods` 는 비움 → `Save definition`.
- 기대 결과: 빠진 `mods` 만 지목한다.
- 실제 결과: `Mod-Morph needs bindings, mods.`. `bindings` 를 채웠는데도 빠진 것처럼 읽힌다. `mods` 칸의 흐린 `<(MOD_LSFT | MOD_RSFT)>` 는 placeholder 인데 기본값처럼 보여 비워 둔 채 저장하기 쉽다.
- 재현 여부: 재현됨(2회)
- 제안: 빠진 속성만 나열하고 해당 칸에 표시한다. `mods` 는 Shift/Ctrl/Alt/GUI 토글로 제공한다.

### M2-04. `Assign to a key` 후 다른 키를 고르면 고른 동작이 사라진다

- 심각도: 중간 / 유형: 사용성
- 재현 단계: `Behaviors` 에서 `Assign to a key` → 키 A 클릭 → 마음을 바꿔 키 B 클릭 → 확인창 수락.
- 기대 결과: 고른 동작이 키 B 로 옮겨 온다. 아직 적용 전이므로 키를 바꾸는 것은 자연스러운 조작이다.
- 실제 결과: `Discard the unapplied binding changes?` 확인창이 뜬다. 수락하면 `Custom behavior` 가 `Standard or direct binding` 으로 돌아가 드롭다운에서 다시 골라야 한다. lower 레이어로 바꿔 첫 키를 잘못 골랐을 때도 같다.
- 재현 여부: 재현됨(2회)
- 제안: `Assign to a key` 로 시작한 경우에는 적용할 때까지 키를 바꿔도 선택한 동작을 유지한다.

### M2-05. 탭댄스·Mod-Morph 는 ZMK 표기를 직접 쳐야 한다

- 심각도: 중간 / 유형: 기능 부족
- 재현 단계: `Definitions` → `Tap Dance` 또는 `Mod-Morph` 작성.
- 기대 결과: 콤보나 매크로처럼 키 선택기가 있고, "1번 탭 / 2번 탭", "기본 / Shift 누름" 처럼 칸의 뜻이 보인다.
- 실제 결과: `bindings` 텍스트 칸(예시 `&kp A &kp B`)과 `Edit action sequence` 의 텍스트 입력뿐이다. 탭댄스는 `1 tap`, `2 taps` 라벨이 있지만 Mod-Morph 는 `Action 1`, `Action 2` 라서 어느 쪽이 Shift 결과인지 알 수 없다. `mods`, `keep-mods`, `tapping-term-ms`, `wait-ms` 는 속성 이름만 있고 설명이 없다.
- 재현 여부: 재현됨
- 제안: 콤보의 키 선택기를 재사용하고 속성마다 한 줄 설명과 기본값을 보여 준다.

### M2-06. 사용 중인 동작을 삭제할 때 어디서 쓰는지 알려 주지 않는다

- 심각도: 중간 / 유형: 사용성
- 재현 단계: 키나 콤보에 할당된 정의를 열고 `Delete definition` → 확인.
- 기대 결과: 확인창 전에 차단하고, 참조 위치(레이어·키 번호·콤보 이름)를 보여 준다.
- 실제 결과: `Delete Shift Delete?` 를 확인한 뒤에야 `This behavior is still referenced. Remove its bindings before deleting it.` 가 화면 상단에 뜬다. 위치는 알 수 없다. 목록의 `(2)` 는 무슨 숫자인지 설명이 없다.
- 재현 여부: 재현됨(동작 2개)
- 제안: `Used by: default_layer key 12, combo_lower_del` 처럼 표시한다.

### M2-07. `Devicetree label` 을 직접 지어야 하고, 저장 후 잠기는 이유가 없다

- 심각도: 낮음 / 유형: 사용성
- 재현 단계: `Definitions` 에서 `Display name` 만 채우고 `Save definition`. 저장된 정의를 다시 연다.
- 기대 결과: 이름에서 label 을 자동 생성하고, 잠긴 이유를 알려 준다.
- 실제 결과: 비어 있으면 브라우저 필수 입력 안내로 막힌다. `Behaviors` 화면은 label 을 자동 생성하므로 두 화면이 다르다. 저장 후에는 설명 없이 읽기 전용이 된다.
- 재현 여부: 1회 관찰
- 제안: 자동 채움과 "label 은 생성 후 바꿀 수 없음" 안내를 넣는다.

### M2-08. 콤보 목록이 키 번호만 보여 준다

- 심각도: 낮음 / 유형: 사용성
- 재현 단계: J+K 콤보 저장 후 목록 확인, 이어서 Source 확인.
- 기대 결과: `J + K → Esc` 처럼 보인다.
- 실제 결과: `Keys 20, 21 → &kp ESC`. 화면 번호는 1부터이고 Source 의 `key-positions = <19 20>` 은 0부터라서 대조할 때 헷갈린다.
- 재현 여부: 재현됨
- 제안: 키 이름을 함께 표시한다.

### M2-09. 콤보를 전환해도 이전 검색어가 남는다

- 심각도: 낮음 / 유형: 버그
- 재현 단계: `Find a key` 에 `tab` 을 입력해 콤보를 저장한 뒤 목록에서 다른 콤보를 연다.
- 기대 결과: 검색어가 초기화된다.
- 실제 결과: `Selected output &kp DEL` 인 콤보에 검색어 `tab` 과 `TAB` 검색 결과가 보인다. 저장 값은 바뀌지 않았다.
- 재현 여부: 1회 관찰
- 제안: 콤보를 전환할 때 검색어를 비운다.

### M2-10. 작은 표시·문구

- 심각도: 낮음 / 유형: 문구·사용성
- 재현 단계: 각 화면에서 확인.
- 기대 결과와 실제 결과
  - 키 2개를 고른 뒤에도 `2 selected. Choose at least two.` 가 남는다. 조건을 채우면 뒷문장은 빼는 편이 낫다.
  - `Definitions` 목록의 `Duplicate` 버튼이 이름 아래 줄에 놓여 어느 항목의 것인지 모호하다. 항목에 따라 같은 줄에 붙기도 한다.
  - `Behaviors` 에서 만든 매크로만 `&zmk_vial_save_shortcut` 처럼 도구 접두어가 붙는다. 긴 이름 때문에 Source 의 lower 레이어 3행이 다른 행과 열이 어긋난다.
- 재현 여부: 재현됨
- 제안: 위 항목별로 다듬는다.

## 잘 된 점

- 매크로 단계 편집기는 Vial 사용자가 바로 이해할 수 있다. 단계 카드, `Tap`/`Press`/`Release`, ←/→/`Remove` 가 한곳에 있다.
- `Append text` 는 대문자(`LS(H)`)와 `!`(`LS(N1)`)를 정확히 변환했다.
- 콤보의 키 선택이 실제 키보드 배열 위에서 이뤄지고, lower 전용 콤보를 열면 미리보기 레이어도 lower 로 바뀐다.
- 중복 콤보 이름은 입력 즉시 인라인으로 막는다. 같은 키 조합 콤보도 저장되지 않는다.
- 사용 중인 정의는 삭제가 차단되고, 표시 이름을 바꿔도 참조가 유지된다.
- 미적용 바인딩과 삭제에는 확인 절차가 있고, `Pending change. Apply binding to save it to this keymap.` 안내가 분명하다.
- Source 검사와 빌드가 한 번에 통과했고, 빌드 상태·로그·좌우별 다운로드가 명확하다.

## 확인하지 못한 것

- 실기기 동작(매크로 타이밍, 탭댄스·콤보 감도, Shift+Backspace → Delete).
- `Timing` 값 변경, 정의 `Duplicate`, 내장 동작 재정의, `Send String (experimental firmware)`.
- 참조를 모두 해제한 뒤의 삭제, `Behaviors` 에서 만든 매크로의 이름 변경.
- 콤보의 `Prior idle`, `Release after all trigger keys are released`.
