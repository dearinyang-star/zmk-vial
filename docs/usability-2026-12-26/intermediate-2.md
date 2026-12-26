# ZMK Keymap Builder 사용자 테스트 — 중수 2 (ux-m2)

- 역할: Vial 에서 매크로·콤보·탭댄스를 적극적으로 쓰던 사용자. ZMK 사용 몇 달, 바인딩 표기(`&kp`, `&mo`)는 앎.
- 테스트 일자: 2026-12-26
- 앱 주소: http://localhost:18105
- 방식: ego-browser 로 화면 조작. README·소스 코드는 보지 않음. 데스크톱 화면 폭(1770px)에서만 확인.

## 요약

과제 6개를 모두 끝냈고, 좌우 펌웨어 빌드와 다운로드에 성공했다. 이름 중복 콤보 차단, 참조 중인 동작의 삭제 차단, 삭제 확인창은 잘 동작했다.
가장 큰 문제는 **트리거 키와 레이어가 똑같은 콤보 두 개가 아무 경고 없이 저장되는 것**이다.
그 밖에는 문자열 입력 기능이 접힌 메뉴 속에 있고, 탭댄스·Mod-Morph 를 ZMK 원문으로 직접 써야 해서 Vial 사용자에게는 문턱이 있다.

## 과제 결과

| 과제 | 결과 | 실제 관찰 |
|---|---|---|
| 1. Corne 프로젝트 열기 | 성공 | 첫 화면의 `Open corne · .` 한 번으로 열림 |
| 2. 저장 단축키 매크로 + "Hello, World!" 매크로, 키 할당 | 성공 | 단계 추가·순서 변경(←)·삭제 정상. 문자열 변환은 `Definitions` → `Macro shortcuts` 를 펼쳐야 나옴. 변환 결과(대문자 `LS()`, `!` = `LS(N1)`, 쉼표·공백)는 정확. lower 레이어 키 23·24 에 할당 |
| 3. 콤보 3개, 겹침·중복 이름, 수정·삭제 | 성공 (결함 발견) | J+K=ESC, D+F=TAB, lower 전용 (N1+N2)=DEL 생성. 중복 이름은 차단됨. K 를 공유하는 콤보, J+K 가 완전히 같은 콤보는 경고 없이 저장됨. timeout 수정(50→40), 두 개 삭제 |
| 4. 탭댄스(; / :), Mod-Morph(Bspc / Del) | 성공 | `Definitions` 에서 ZMK 원문 입력. 기본 레이어 키 23·12 에 할당 |
| 5. 사용 중인 동작 이름 변경·삭제 | 성공 | 표시 이름 변경 후 키·콤보·다른 정의의 참조 유지. Devicetree label 은 생성 후 읽기 전용. 참조 중 삭제는 거부됨 |
| 6. Source 검사 후 빌드 | 성공 | `Devicetree syntax check passed.` → 빌드 `4b6fe703 · succeeded`, `corne_left`·`corne_right` uf2 다운로드 |

## 최종 키맵

- 기본 레이어: 키 12 `&bspc_del`, 키 23 `&td_semi_colon`
- lower 레이어: 키 23 `&zmk_vial_save_shortcut`, 키 24 `&email_sig`
- 콤보: `combo_esc`, `combo_tab`, `combo_lower_del`
- `email_sig` 는 표시 이름만 "Signature" 로 바꿈

Source 탭 발췌.

```dts
zmk_vial_save_shortcut: zmk-vial-save-shortcut {
    ...
    wait-ms = <15>;
    tap-ms = <30>;
    bindings = <&macro_press &kp LCTRL &macro_tap &kp S &macro_release &kp LCTRL>;
};
email_sig: email-sig {
    ...
    bindings = <&macro_tap &kp LS(H) &kp E &kp L &kp L &kp O &kp COMMA &kp SPACE &kp LS(W) &kp O &kp R &kp L &kp D &kp LS(N1)>;
    display-name = "Signature";
};
combo_esc       { key-positions = <19 20>; bindings = <&kp ESC>; timeout-ms = <40>; };
combo_tab       { key-positions = <15 16>; bindings = <&kp TAB>; timeout-ms = <50>; };
combo_lower_del { key-positions = <1 2>;   bindings = <&kp DEL>; timeout-ms = <50>; layers = <1>; };
td_semi_colon: td-semi-colon { ... bindings = <&kp SEMI &kp COLON>; tapping-term-ms = <200>; };
bspc_del: bspc-del { ... bindings = <&kp BSPC &kp DEL>; mods = <(MOD_LSFT|MOD_RSFT)>; };
```

## 수정이 필요한 부분

### M2-01 트리거 키와 레이어가 같은 콤보가 경고 없이 저장됨
- 심각도: **높음** / 유형: 버그(검증 누락)
- 재현: `combo_esc`(J+K, All layers)가 있는 상태에서 `New combo` → 이름 `combo_same_keys` → J, K 선택 → RET 선택 → `Save combo`
- 기대: 같은 트리거를 쓰는 콤보가 있다고 알리고 저장을 막거나 확인을 받는다.
- 실제: 경고 없이 `Keymap saved.` 가 뜨고 목록에 두 콤보가 함께 남는다. 둘 중 하나는 의도대로 동작하지 않을 것으로 보이나, 실기기 동작은 확인하지 못했다.
- 재현 여부: 2회 재현
- 제안: 같은 키 집합 + 겹치는 레이어면 `combo_esc already uses these keys.` 처럼 상대 콤보 이름을 보여 준다.

### M2-02 적용 전 선택이 다른 키를 누르면 말없이 사라짐
- 심각도: 중간 / 유형: 사용성
- 재현: lower 레이어 키 23 선택 → `Custom behavior` 에서 `Save shortcut · Macro` 선택 → `Apply binding` 을 누르지 않고 다른 키 클릭
- 기대: 자동 적용하거나, 버려진다고 확인을 받는다.
- 실제: 선택이 버려지고 키 23 은 `&trans` 그대로다. 패널의 `Pending change. Apply binding to save it to this keymap.` 는 다른 키를 누르는 순간 함께 사라진다. 첫 할당 때 실제로 하나를 놓쳤다.
- 재현 여부: 2회 재현
- 제안: Vial 처럼 선택 즉시 적용(되돌리기 제공)하거나, 키맵 위에 미적용 표시를 남긴다.

### M2-03 문자열 입력 기능을 찾기 어려움
- 심각도: 중간 / 유형: 사용성
- 재현: `Custom behaviors` → `Behaviors` → `Macro`
- 기대: 매크로를 만드는 기본 화면에 Vial 의 "Text" 동작 같은 문자열 입력이 있다.
- 실제: 기본 화면에는 키 하나씩 넣는 방법만 있다. `Definitions` → `New definition` → `Behavior type: Macro` → 접힌 `Macro shortcuts` 를 펼쳐야 `Text to type (US layout)` / `Append text` 가 나온다.
- 재현 여부: 화면 구조상 항상
- 제안: `Behaviors` 의 매크로 편집기에 `Type text` 단계를 넣는다.

### M2-04 참조 중인 동작 삭제: 확인부터 받고 거부하며, 사용처를 알려 주지 않음
- 심각도: 중간 / 유형: 사용성
- 재현: 키·콤보·다른 정의에서 쓰는 `Signature (3)` → `Delete definition` → 확인창 `Delete Signature?` 에서 확인
- 기대: 삭제를 누르면 사용처(레이어/키, 콤보 이름, 정의 이름)를 바로 보여 준다.
- 실제: 확인한 뒤에야 `This behavior is still referenced. Remove its bindings before deleting it.` 가 뜬다. 어디서 쓰는지는 나오지 않아 직접 뒤져야 한다. 목록의 `(3)` 이 무엇인지도 설명이 없다.
- 재현 여부: 1회 관찰
- 제안: 사용처 목록과 바로 가기를 보여 준다. `(3)` 은 `3 uses` 로 표기한다.

### M2-05 Mod-Morph 의 placeholder 가 입력된 값처럼 보이고, 오류 문구가 부정확함
- 심각도: 중간 / 유형: 문구·사용성
- 재현: `New definition` → `Mod-Morph` → 이름·label·`bindings` 입력, `mods` 는 그대로 두고 `Save definition`
- 기대: 비어 있는 항목(`mods`)만 지적한다.
- 실제: `mods` 칸에 `<(MOD_LSFT | MOD_RSFT)>`, `keep-mods` 칸에 `<MOD_LSFT>` 가 회색으로 보여 이미 설정된 것으로 읽힌다. 저장하면 `Mod-Morph needs bindings, mods.` 가 뜬다. `bindings` 는 채워 둔 상태였다. 오류는 버튼에서 먼 페이지 맨 위에 뜨고, 옆에는 `Keymap saved.` 가 함께 남아 있다.
- 재현 여부: 1회 관찰
- 제안: placeholder 앞에 `예:` 를 붙이거나 Shift/Ctrl/Alt/GUI 체크박스를 제공한다. 누락 항목만 해당 칸 옆에 표시한다.

### M2-06 탭댄스·Mod-Morph 는 ZMK 원문을 직접 써야 함
- 심각도: 중간 / 유형: 기능 부족
- 재현: `Definitions` → `Tap Dance` 또는 `Mod-Morph`
- 기대: 매크로·콤보처럼 "1번 탭 / 2번 탭", "평소 / Shift 와 함께" 칸에서 키를 골라 넣는다.
- 실제: `bindings` 텍스트 상자에 `&kp SEMI &kp COLON` 을 직접 쳐야 하고 키 검색기가 없다. 항목 이름도 `tapping-term-ms`, `keep-mods` 원문 그대로다. `Behaviors` 탭의 쉬운 생성에는 Macro·Hold-Tap·Auto Shift 만 있어 탭댄스를 어디서 만드는지 먼저 헤맨다.
- 재현 여부: 항상
- 제안: `Behaviors` 탭에 Tap Dance·Mod-Morph 를 추가하고 기존 키 선택기를 재사용한다.

### M2-07 콤보 목록에서 어떤 키·레이어인지 알 수 없음
- 심각도: 중간 / 유형: 사용성
- 재현: 콤보 2개 이상 생성 후 목록 확인
- 기대: `J + K → ESC · All layers`
- 실제: `2 keys → &kp ESC` 만 표시된다. lower 전용인지도 하나씩 열어야 알 수 있고, 키맵 화면에도 콤보 표시가 없다. M2-01 같은 충돌을 눈으로 찾기 어렵다.
- 재현 여부: 항상
- 제안: 키 이름과 레이어를 목록에 함께 표시한다.

### M2-08 Devicetree label 을 직접 지어야 하고 형식 오류가 막연함
- 심각도: 낮음 / 유형: 문구
- 재현: `New definition` → label 에 `email sig`(공백 포함) → `Save definition`
- 기대: 표시 이름에서 label 을 자동 생성하고, 오류에는 허용 문자를 적는다.
- 실제: 브라우저 기본 문구 `요청한 형식과 일치시키세요.` 만 뜬다. `Behaviors` 탭에서 만들면 label 이 자동 생성되는 것과도 다르다.
- 재현 여부: 1회 관찰

### M2-09 생성 후 label 이 읽기 전용인데 겉모습이 같음
- 심각도: 낮음 / 유형: 접근성·사용성
- 재현: 저장한 정의를 열고 `Devicetree label` 수정 시도
- 기대: 비활성 모양과 이유를 표시한다.
- 실제: 다른 입력칸과 똑같이 보이며 입력만 되지 않는다.
- 재현 여부: 1회 관찰

### M2-10 상태 문구가 모순되거나 오래 남음
- 심각도: 낮음 / 유형: 문구
- 실제:
  - 키를 2개 고른 뒤에도 `2 selected. Choose at least two.` 가 뜬다(항상).
  - `Pick a key, then apply the behavior to save it.` 가 Source·Build 탭으로 옮겨도 계속 남는다.
- 제안: 조건을 채우면 `2 selected.` 만 보여 주고, 탭을 옮기면 안내를 지운다.

### M2-11 키 위의 동작 이름이 잘림
- 심각도: 낮음 / 유형: 사용성
- 실제: `Save s...`, `Email ...`, `Bspc ...`, `Semi ...` 로 잘려 비슷한 이름은 구분하기 어렵다(항상).

### M2-12 그 밖의 다듬기
- 심각도: 낮음 / 유형: 사용성
- 키를 공유하는 콤보(J+K 와 K+L)는 저장되는데 겹친다는 안내가 없다. ZMK 에서 허용되는 구성이라 정보 안내 정도면 충분하다.
- `New combo` 를 눌러도 `Find a key` 검색어(`del`)가 남아 있다.
- `Definitions` 목록의 `Duplicate` 버튼이 항목마다 줄바꿈이 달라 어느 항목의 복제 버튼인지 헷갈린다.
- 정의를 삭제한 뒤 소스에 빈 `/ { behaviors { }; };` 블록이 남는다(1회 관찰). 빌드에는 영향이 없었다.

## 잘 된 점

- 매크로 단계 편집기(Tap/Press/Release, ←/→, Remove)가 Vial 감각으로 바로 이해된다.
- 문자열 변환 결과가 Shift 문자까지 정확했다.
- 콤보의 트리거 키를 실제 배열에서 눌러 고르고, 미리보기 레이어를 바꿀 수 있어 편했다.
- 중복 콤보 이름은 `This name is already in use.` 로 즉시 표시되고 저장 버튼이 비활성화된다.
- 콤보·정의 삭제에 확인창이 있고, 참조 중인 동작은 삭제되지 않는다. 참조 수에는 키·콤보·다른 정의가 모두 반영됐다.
- `Assign to a key` 를 누르면 키맵으로 이동해 `Select a key for Signature, then choose Apply binding.` 안내가 나온다.
- Source 문법 검사와 빌드, 좌우 파일 다운로드 안내가 명확했다.

## 확인하지 못한 것

- 실기기 동작(매크로 입력, 콤보 타이밍, 탭댄스, Shift+Backspace, 동일 트리거 콤보의 실제 결과).
- `Duplicate`, `Override a built-in behavior`, Hold-Tap·Auto Shift, Conditional layers.
- `Append text` 를 두 번 눌렀을 때의 동작, 한글 등 US 배열 밖 문자 입력.
- 좁은 화면·모바일, 키보드만으로의 조작.
