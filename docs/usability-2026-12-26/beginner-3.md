# 사용성 테스트 보고서 — ux-b3 (초보, 키보드 위주)

- 역할: ZMK 를 전혀 모르고 실수가 잦은 사용자. 마우스가 불편해 Tab·Enter·Space 를 주로 쓰고 좁은 창도 쓴다.
- 테스트 일자: 2026-12-26
- 앱 주소: http://localhost:18103
- 도구: ego-browser. 폭 1024·400 은 뷰포트 에뮬레이션으로 확인했다.

## 요약

Caps Lock 지정, J+K → Esc 설정, 좌우 펌웨어 빌드와 다운로드는 모두 끝냈다. 그러나 ZMK binding 입력란이 `&kp FOO`, `&mo 9`, `&kp`, `&caps` 같은 틀린 값을 그대로 저장한다. `&kp A B` 는 JavaScript 오류 문구를 띄우면서 실제로는 저장되고, 새로고침하면 키맵 편집 화면 전체가 잠긴다. 초보는 Source 탭에서 devicetree 를 직접 고치지 않으면 복구할 수 없다. 포커스 테두리는 잘 보이지만, 키를 고른 뒤 편집 패널까지 Tab 을 수십 번 눌러야 한다.

## 과제 결과

| 과제 | 결과 | 실제 관찰 |
|---|---|---|
| 1. Corne 열기, 키보드 진행 | 성공 | `Open corne · .` 를 Tab 2번 + Enter 로 열었다. 확인한 버튼·입력·select 에 2px 민트색 포커스 테두리가 있었고 순서는 화면 배치와 같았다. 방향키로는 키 사이를 이동할 수 없다. |
| 2. Caps Lock 지정 | 부분 성공 | 검색 `caps` → 후보 5개 중 `CAPS` 선택 → 미적용 상태에서 실수 시험. 이후 잘못된 값 시험으로 편집 화면이 잠겨 Source 에서 고친 뒤 `&kp CAPSLOCK` 을 적용했다. |
| 3. 두 키 동시 → Esc | 성공 | `Edit combos` 버튼을 눌러 보고서야 그 기능임을 알았다. `combo_esc`, J+K, `&kp ESC` 저장. |
| 4. 일부러 실수 | 완료(결함 다수) | 아래 항목 참조. |
| 5. 폭 1024 / 400 | 성공 | 키맵·콤보·빌드 모두 가로 스크롤과 화면 밖 넘침이 없었다. 키 라벨이 잘리고 400 에서 키가 약 22px 이었다. |
| 6. 저장·빌드·받기 | 성공 | 빌드 `03f8e988 · succeeded`. `corne_left-nice_nano_v2-zmk.uf2`(424,960 B), `corne_right-nice_nano_v2-zmk.uf2`(344,576 B) 를 키보드로 받았다. |

### 실수 시험 결과

| 실수 | 경고 | 작업 보존 |
|---|---|---|
| 미적용 상태로 다른 키 선택 | 없음 | 사라짐 |
| 미적용 상태로 다른 레이어 선택 | 없음 | 사라짐(키 선택도 해제) |
| 미적용 상태로 다른 탭 이동 | 없음 | 보존됨 |
| 작성 중 콤보에서 탭·하위 탭 이동 | 없음 | 보존됨 |
| 작성 중 콤보에서 `New combo` | 없음 | 사라짐 |
| Source 수정 후 탭 이동 | `Unsaved source changes` 표시 | 보존됨 |
| 새로고침(binding·콤보·Source 초안) | 경고창 관찰되지 않음 | 콤보·Source 초안 사라짐 확인 |
| 빈 값, `caps lock`, `&kp 캡스`, `CAPSLOCK` 적용 | `Enter one ZMK binding, for example &kp A or &lt 1 SPACE.` | 저장 안 됨(정상) |
| `&kp FOO`, `&mo 9`, `&kp`, `&caps`, `&kp Caps` 적용 | 없음, `Keymap saved.` | **틀린 값이 저장됨** |
| 콤보 이름에 한글·공백 | `Start with a letter and use only letters, numbers, underscores or hyphens.` | 저장 버튼 비활성(정상) |
| 콤보 이름 중복 | `This name is already in use.` | 정상 |
| 콤보 Timeout 0 | 브라우저 검증 문구 `값은 1 이상이어야 합니다.` (화면 안에는 표시 안 됨) | 저장 버튼 비활성 |
| 레이어 표시 이름에 한글·공백 | 없음 | 저장됨 |
| 새 keymap 파일명에 한글·공백 | `Enter a filename such as corne.keymap.` | 생성 안 됨(정상) |
| 콤보 삭제 뒤 취소 | 확인창 `Delete combo_esc?` | 취소 시 보존됨 |

## 최종 키맵

- 키 13(왼쪽 가운데 줄 첫 키, 원래 `LCTRL`): `&kp CAPSLOCK`
- 콤보 `combo_esc`: 키 20(J) + 키 21(K) → `&kp ESC`, timeout 50ms
- 시험 흔적: `default_layer` 에 `display-name = "default_layer";` 가 추가됐다(이름을 한글로 바꿨다가 되돌림).

Source 탭 발췌.

```
default_layer { display-name = "default_layer";
    ...
    bindings = <
   &kp TAB   &kp Q &kp W &kp E &kp R &kp T   &kp Y &kp U  &kp I     &kp O   &kp P    &kp BSPC
   &kp CAPSLOCK &kp A &kp S &kp D &kp F &kp G   &kp H &kp J  &kp K     &kp L   &kp SEMI &kp SQT
    ...

/ {
    combos {
        compatible = "zmk,combos";
        combo_esc {
            key-positions = <19 20>;
            bindings = <&kp ESC>;
            timeout-ms = <50>;
        };
    };
};
```

## 수정이 필요한 부분

### B3-01 — 존재하지 않는 키·behavior 가 그대로 저장됨
- 심각도 치명 / 버그
- 재현: 키 선택 → `ZMK binding` 에 `&kp FOO`, `&mo 9`, `&kp`, `&caps`, `&kp Caps` 중 하나 입력 → Enter.
- 기대: 저장을 거부하고 무엇이 틀렸는지, 비슷한 이름이 무엇인지 알려 준다.
- 실제: `Keymap saved.` 와 `Current binding is saved.` 가 나온다. 키캡에 `FOO` 가 표시된다. `&caps` 는 Source 에서도 확인했다.
- 재현 여부: 여러 값으로 반복 재현.
- 비고: 이 값들로는 빌드하지 않았으므로 빌드 실패 여부는 확인하지 않았다.
- 제안: 저장 전에 behavior 이름, keycode 이름, 인자 수, 레이어 번호를 검증한다.

### B3-02 — `&kp A B` 적용 시 내부 오류가 노출되면서 파일에는 저장되고 편집 화면이 잠김
- 심각도 치명 / 버그
- 재현: 키 선택 → `&kp A B` 입력 → Enter → 새로고침.
- 기대: 값을 거부하고 파일은 바뀌지 않는다.
- 실제: 상단에 `Cannot read properties of undefined (reading 'keys')` 가 뜨고 화면은 이전 값을 `Saved in` 으로 보여 준다. 그런데 Source 를 새로 읽으면 `&kp A B` 가 저장돼 있다. 이어서 다른 값을 적용하면 `The keymap changed. Reopen the file to load the saved version.` 이 나온다. 새로고침하면 `A binding has extra cells or an unresolved key macro; edit it in Source.` 만 남고 키에는 번호만 보이며 편집할 수 없다.
- 재현 여부: 2회 재현.
- 제안: 저장 전에 검증하고, 저장 결과와 화면 상태를 일치시킨다. `Reopen` 버튼과 "마지막 변경 되돌리기"를 제공한다.

### B3-03 — 잘못된 binding 하나로 전체 키맵 편집이 막히고 위치를 알려 주지 않음
- 심각도 높음 / 사용성
- 재현: B3-02 뒤 Keymap 탭.
- 기대: 문제 키만 빨갛게 표시하고 그 키를 화면에서 고칠 수 있다. 최소한 레이어·키 번호·값을 알려 준다.
- 실제: 문구에 위치가 없다. `Edit source` 로 가면 전체 devicetree 가 나오고 `Check syntax` 는 `Devicetree syntax check passed.` 와 같은 오류를 함께 보여 준다. 초보는 무엇을 고쳐야 하는지 알 수 없다.
- 재현 여부: 2회.
- 제안: 오류에 레이어·키 번호·원문을 넣고 Source 의 해당 줄로 이동시킨다.

### B3-04 — 적용하지 않은 binding 이 키·레이어를 바꾸면 말없이 사라짐
- 심각도 높음 / 사용성
- 재현: 키 13 선택 → 후보 `CAPS` 선택(`Pending change. Apply binding to save it to this keymap.`) → 키 14 를 선택하거나 `lower_layer` 선택.
- 기대: 확인창을 띄우거나 초안을 유지한다. 또는 후보 선택 즉시 적용하고 되돌리기를 제공한다.
- 실제: 경고 없이 버려진다. 탭 이동 때는 보존돼 동작이 일관되지 않다.
- 재현 여부: 키 전환·레이어 전환에서 확인.

### B3-05 — 키를 고른 뒤 편집 패널까지 Tab 이 너무 많이 필요함
- 심각도 중간 / 접근성
- 재현: 키 13 에 포커스 → Enter → Tab 반복.
- 기대: 키 선택 시 포커스가 `ZMK binding` 으로 가거나 바로 가는 방법이 있다. 키보드 그림은 Tab 1번 + 방향키 이동이다.
- 실제: 포커스가 키에 남는다. 나머지 키 29개와 `Layer settings`, `Rotary encoders` 를 지나 32번째 Tab 에서 입력란에 닿는다. 후보 버튼까지는 더 눌러야 한다. 방향키는 동작하지 않는다.
- 재현 여부: 1회 계수, 방향키는 1회 관찰.

### B3-06 — 화면 전환 뒤 포커스가 문서 처음으로 사라짐
- 심각도 중간 / 접근성
- 재현: `Open corne · .`, `Edit combos`, `Save combo` 를 Enter 로 실행.
- 기대: 새 화면의 제목이나 첫 입력으로 포커스가 옮겨진다.
- 실제: `document.activeElement` 가 `BODY` 다.
- 재현 여부: 위 세 동작에서 확인.

### B3-07 — 콤보 초안이 `New combo` 와 새로고침에서 경고 없이 사라짐
- 심각도 중간 / 사용성
- 재현: 콤보 이름·키·출력 입력 → `New combo`. 또는 새로고침.
- 기대: 미저장 확인.
- 실제: 바로 초기화된다. 새로고침은 자동화 도구 기준으로 경고창이 관찰되지 않았다.
- 재현 여부: `New combo` 1회, 새로고침은 콤보 1회·Source 1회.

### B3-08 — "두 키를 동시에 누르기" 기능을 찾는 단서가 없음
- 심각도 중간 / 문구
- 재현: Keymap 화면에서 동시 누르기 설정을 찾는다.
- 기대: "Combos — press two keys together to send another key" 같은 설명.
- 실제: `Edit combos` 버튼과 `Custom behaviors` 탭뿐이고 설명이 없다. 편집 화면에도 `Trigger keys`, `Result` 만 있다.
- 재현 여부: 화면 확인.

### B3-09 — `caps` 검색 후보 5개의 차이를 알 수 없음
- 심각도 중간 / 문구
- 재현: `Find a keycode or behavior` 에 `caps`.
- 실제: `CAPS`, `CAPSLOCK`, `CLCK`, `LOCKING_CAPS`, `LCAPS` 가 설명 없이 나열된다. 툴팁도 `&kp CAPS` 처럼 이름만 있다. 검색 중에도 `Letters` 분류가 선택된 것처럼 강조된다. 콤보 출력 검색에도 `Escape`, `ESCAPE`, `C_MENU_ESCAPE`, `C_MENU_ESC` 가 나온다.
- 재현 여부: 1회 관찰.
- 제안: 별칭은 한 항목으로 합치고 "Caps Lock (보통은 이것)" 처럼 설명을 붙인다.

### B3-10 — 지난 오류와 성공 문구가 함께 남음
- 심각도 낮음 / 버그
- 실제: 오류 배너와 `Keymap saved.` 가 동시에 보인다. 새 keymap 폼을 `Close` 한 뒤에도 `Enter a filename such as corne.keymap.` 배너가 남았다.
- 재현 여부: 여러 번 관찰.

### B3-11 — 좁은 창에서 키 라벨이 잘리고 키가 작음
- 심각도 낮음 / 접근성
- 재현: 폭 1024, 400 에서 Keymap.
- 실제: 1024 에서 `CAP...`, `LSH...`, `CO...`, `SPA...`. 400 에서는 `C...`, `LS...`, `SE...` 이고 키가 약 22×22px 이다. 1280 이상에서도 `CAPS...`, `COM...` 로 잘린다.
- 제안: `Caps`, `Shift`, `,` 같은 짧은 표기를 쓰고 좁은 창에서는 좌우를 위아래로 쌓는다.

### B3-12 — `Save combo` 가 비활성인 이유가 일부 안 보임
- 심각도 낮음 / 사용성
- 실제: 콤보 `Timeout (ms)` 에 0 을 넣으면 버튼만 비활성이고 입력란 근처에 문구가 없었다. 이름 placeholder `combo_escape` 는 이미 입력된 값처럼 보인다. `2 selected. Choose at least two.` 는 조건을 채운 뒤에도 남는다.
- 재현 여부: 1회 관찰.

## 잘 된 점

- 포커스 테두리가 뚜렷하고 Tab 순서가 화면 배치와 맞는다. 키 버튼에 `Key 13: &kp LCTRL` 같은 접근성 이름이 있다.
- 키 선택, 콤보 트리거 선택, 저장, 빌드, 다운로드를 모두 키보드로 할 수 있다.
- `Pending change...` / `Current binding is saved.` 구분이 이해하기 쉽다.
- 콤보 이름 오류와 중복 안내가 입력란 바로 아래에 나온다. 삭제에는 확인창이 있다.
- 폭 1024·400 에서 가로 스크롤이 없다.
- 빌드 화면은 좌우 대상, 진행 상태, 받기 버튼, "각 파일을 해당 반쪽에 플래시" 안내가 분명하다.

## 확인하지 못한 것

- 실기기 동작(Caps Lock, J+K 콤보).
- B3-01 의 틀린 값이 들어간 상태에서의 빌드 결과와 빌드 오류 문구(빌드는 정상 키맵으로 1회만 했다).
- `&kp FOO`·`&mo 9`·`&caps` 각각이 새로고침 뒤에도 편집 화면을 잠그는지.
- 사람이 직접 누른 새로고침에서의 이탈 경고(자동화로만 확인).
- 화면 낭독기 동작.
- 한글 레이어 표시 이름이 키보드 화면(OLED)에 어떻게 나오는지.
