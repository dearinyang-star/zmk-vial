# ZMK Keymap Builder 사용자 테스트 — 중수 1 (ux-m1)

- 역할: QMK/Vial 을 1년 쓴 사용자. 레이어·Mod-Tap·Layer-Tap·콤보 개념은 알고, ZMK devicetree 는 읽는 정도만 가능하다.
- 테스트 일자: 2026-12-26
- 앱 주소: http://localhost:18104
- 브라우저: ego-browser (task space `ux-m1`)

## 2. 요약

과제 6개 중 5개를 끝냈고, 홈로우 모드는 일괄 기능을 찾지 못해 8개 키를 하나씩 설정했다(부분 성공). 생성된 소스의 hold/tap 인자 순서는 맞았고 좌우 펌웨어도 빌드·다운로드했다. 가장 큰 문제는 Mod-Tap 작성기에서 `Hold keycode` 바로 아래의 수정자 버튼이 hold 가 아니라 tap 키에 적용되어, 의도와 반대인 `&mt LSHFT LC(A)` 가 조용히 만들어지는 것이다. 반면 전체 기본값과 키별 값의 상속 표시, `Custom timing` 표시, 기본값 복원은 이해하기 쉬웠다.

## 3. 과제 결과

| 과제 | 결과 | 실제 관찰 |
|---|---|---|
| 1. 빌드 가능한 Corne 프로젝트 열기 | 성공 | 첫 화면 `Ready-to-import folders` 의 `Open corne · .` 한 번으로 열렸다. |
| 2. 홈로우 모드 | 부분 성공 | ⌘-click 으로 8키 선택은 됐다. "Keep each key's tap keycode" 같은 일괄 기능은 화면에서 찾지 못해 키별로 설정했다. 최종 8키는 의도대로다. |
| 3. 전체 기본값 + 새끼손가락 별도 타이밍 + 복원 | 성공 | `Properties` 에서 기본값 저장, 두 키 다중 선택 후 `Tapping term` 280 적용, 상속값은 회색 placeholder 로 구별됐다. `Use defaults for this key` 로 복원됐고 소스의 개별 behavior 도 사라졌다. |
| 4. Space Layer-Tap (lower) | 성공 | `Layer-tap` → `lower_layer` → `space` 검색으로 `&lt 1 SPACE` 를 만들었다. |
| 5. Source 확인 | 성공 | `&mt <hold> <tap>`, `&lt <layer> <tap>` 순서가 의도와 일치했다. |
| 6. 빌드·다운로드 | 성공 | `c1f62913 · succeeded`. left 425,472 B, right 344,576 B uf2 를 받았다. 완료까지 8분 이상 걸렸다(공용 머신이라 결함으로 보지 않는다). |

## 4. 최종 키맵

- 홈로우 모드: A=LCTRL, S=LALT, D=LGUI, F=LSHFT, J=RSHFT, K=RGUI, L=RALT, ;=RCTRL
- 엄지(Key 39): hold=lower_layer, tap=SPACE
- Hold-Tap 기본값: tapping term 230, quick tap 160, prior idle 125, `balanced`
- 새끼손가락 개별값(tapping term 280)은 확인 후 기본값으로 되돌렸다.

Source 탭 발췌(최종).

```
&kp LCTRL &mt LCTRL A &mt LALT S &mt LGUI D &mt LSHFT F &kp G   &kp H &mt RSHFT J  &mt RGUI K     &mt RALT L   &mt RCTRL SEMI &kp SQT
...
              &kp LGUI &mo 1 &lt 1 SPACE   &kp RET &mo 2 &kp RALT

// ZMK Keymap Builder timing {"defaults":{"flavor":"balanced","quick-tap-ms":160,"require-prior-idle-ms":125,"tapping-term-ms":230},"keys":{}}
&mt {
    flavor = "balanced";
    quick-tap-ms = <160>;
    require-prior-idle-ms = <125>;
    tapping-term-ms = <230>;
};
&lt {
    (동일한 4개 값)
};
// End ZMK Keymap Builder timing
```

개별값을 적용했던 시점의 발췌(복원 전, 당시 quick tap 160).

```
&kp LCTRL &zmk_vial_key_timing_1 LCTRL A ... &zmk_vial_key_timing_2 RCTRL SEMI &kp SQT

zmk_vial_key_timing_1: zmk-vial-key-timing-1 {
    compatible = "zmk,behavior-hold-tap";
    #binding-cells = <2>;
    bindings = <&kp>, <&kp>;
    tapping-term-ms = <280>;
    flavor = "balanced";
    quick-tap-ms = <160>;
    require-prior-idle-ms = <125>;
};
```

## 5. 수정이 필요한 부분

### M1-01 Mod-Tap 작성기의 수정자 버튼이 hold 가 아니라 tap 키에 적용된다
- 심각도: 치명 (의도와 반대인 키맵이 만들어진다)
- 유형: 사용성
- 재현 단계
  1. `&kp A` 또는 `&mt LSHFT F` 키를 선택한다(다중 선택도 같다).
  2. `Compose a ZMK binding` → `Behavior` = `Mod-Tap`.
  3. `Hold keycode` 입력란 바로 아래의 `Left Ctrl`(또는 `Left GUI`)을 누른다.
  4. 글자 `A`(또는 `F`)를 고르고 `Use this binding` 을 누른다.
- 기대 결과: hold 가 Ctrl(GUI)이 되어 `&mt LCTRL A` 가 된다.
- 실제 결과: `Hold keycode` 는 `LSHFT` 그대로이고 `&mt LSHFT LC(A)`, `&mt LSHFT LG(F)` 가 된다. tap 쪽 선택 영역에는 `Tap keycode` 같은 제목이 없고 `Find a key` 만 있다. 버튼은 눌린 표시가 되므로 hold 를 고른 것처럼 보인다.
- 재현 여부: 2회 재현(저장하지 않고 확인).
- 제안: 수정자 버튼 묶음과 키 선택기를 `Tap keycode` 제목의 상자 안에 넣는다. `Hold keycode` 에는 버튼을 누르면 값이 바뀌는 별도 수정자 선택을 둔다. 적용 전에 "길게 = Shift, 짧게 = Ctrl+A" 같은 풀이를 보여 준다.

### M1-02 홈로우 모드를 일괄로 만드는 방법이 없거나 찾을 수 없다
- 심각도: 높음
- 유형: 기능 부족 (있다면 발견성 문제)
- 재현 단계
  1. A S D F J K L ; 를 ⌘-click 으로 선택한다.
  2. `Compose a ZMK binding` → `Mod-Tap`, 그리고 `Selected key properties`, `Layer settings`, `Quick assign`, `Behaviors` 팔레트를 확인한다. 8키가 이미 `&mt` 인 상태에서도 확인했다.
- 기대 결과: 각 키의 글자는 유지하고 hold 만 지정하는 기능(예: "Keep each key's tap keycode").
- 실제 결과: 그런 항목이나 체크박스가 없었다. 다중 선택에 `Apply binding to selection` 을 하면 8키의 tap 이 모두 같은 글자가 된다. 작성기에는 tap 키 하나만 고를 수 있다. 결국 키마다 선택·입력·`Apply binding` 을 8번 반복했다.
- 재현 여부: 재현됨.
- 제안: 다중 선택 + Mod-Tap/Layer-tap 일 때 "각 키의 tap 유지" 옵션을 기본으로 켜 둔다. 홈로우 모드 프리셋(CAGS/GACS)도 있으면 좋다.

### M1-03 Hold-Tap 키캡 글자가 잘려 tap 글자가 안 보인다
- 심각도: 중간
- 유형: 사용성
- 재현 단계: 14번 키를 `&mt LCTRL A`, 17번을 `&mt LSHFT F` 로 저장하고 키보드 그림을 본다. 창 너비 약 1770px.
- 기대 결과: tap 글자를 크게, hold 를 작게 두 줄로 보여 준다(Vial 방식).
- 실제 결과: `LCTR...`, `LSHF...`, `RSHF...`, `RCTR...`, `1 SPA...` 로 보인다. 어느 키가 A 이고 F 인지 그림만으로는 알 수 없다. `&mo 1`, `&mo 2` 는 `1`, `2` 만 보여 레이어 키인지 숫자 키인지 헷갈린다.
- 재현 여부: 재현됨.
- 제안: 두 줄 표기(tap/hold), 레이어는 `MO lower` 처럼 종류와 이름을 함께 표시한다.

### M1-04 전체 기본값이 Mod-Tap 과 Layer-Tap 에 함께 적용되고 따로 정할 수 없다
- 심각도: 중간
- 유형: 기능 부족
- 재현 단계: `Properties` 에서 `Prior idle` 125, `Interrupt style` `Balanced` 를 저장한 뒤 Source 를 본다.
- 기대 결과: 홈로우(`&mt`)용 값과 엄지(`&lt`)용 값을 따로 정하거나, 적어도 적용 범위를 눈에 띄게 알려 준다.
- 실제 결과: `&mt` 와 `&lt` 에 같은 값이 들어간다. 화면에는 `Change a field to set it for all Hold-Tap behaviors.` 라고만 있다. `Recent typing within this window forces a tap.` 설명대로라면 타이핑 직후 Space 를 길게 눌러도 lower 가 아니라 Space 가 될 수 있다(실기기 미확인). 키별 값으로 `-1` 을 주는 우회는 가능해 보이지만 시험하지 않았다.
- 재현 여부: 소스 생성은 재현됨.
- 제안: `Mod-Tap` / `Layer-Tap` 탭을 나누어 기본값을 둔다.

### M1-05 작성기가 선택한 키의 현재 값을 채우지 않는다
- 심각도: 중간
- 유형: 사용성
- 재현 단계
  1. `&kp A`(또는 `&kp SPACE`)를 선택하고 `Mod-Tap`(또는 `Layer-tap`)을 고른다.
  2. `&mt LCTRL A` 를 저장한 뒤 `&mt RCTRL SEMI` 키를 선택해 작성기를 본다.
- 기대 결과: tap 에 현재 키(A, SPACE)가 채워지고, hold-tap 키는 자기 hold/tap 이 보인다.
- 실제 결과: tap 이 비어 있어 `Use this binding` 이 비활성이고, `Target layer` 는 현재 레이어인 `default_layer` 가 선택돼 있다. 23번 키(`&mt RCTRL SEMI`)의 작성기에 앞서 입력한 `LCTRL` 이 남아 있었다.
- 재현 여부: tap 미입력은 2회 재현, 이전 값 잔류는 1회 관찰.
- 제안: 선택한 키의 바인딩으로 작성기를 초기화한다. `&kp X` → Mod-Tap 전환 시 tap=X 를 기본값으로 둔다.

### M1-06 개별 타이밍 키의 화면 표기와 실제 소스가 다르다
- 심각도: 낮음
- 유형: 문구
- 재현 단계: 14번에 개별 `Tapping term` 을 준 뒤 키 패널과 Source 를 비교한다.
- 기대 결과: 패널이 실제 저장 내용을 말하거나, 생성된 behavior 와의 관계를 알려 준다.
- 실제 결과: 패널은 `Saved in config/corne.keymap · &mt LCTRL A`, 소스는 `&zmk_vial_key_timing_1 LCTRL A` 이다. 소스만 보면 어느 키의 어떤 설정인지 이름으로 알기 어렵다. 키캡의 주황 점은 범례가 없다(키를 선택하면 `Custom timing` 이 보인다).
- 재현 여부: 재현됨.
- 제안: 패널에 "개별 타이밍용 behavior 로 저장됨"을 덧붙이고, behavior 이름에 레이어·키 번호를 넣는다.

### M1-07 다중 적용 후 속성 폼만 보고는 적용된 값을 알 수 없다
- 심각도: 낮음
- 유형: 사용성
- 재현 단계: 14, 23번을 선택해 `Tapping term` 280 → `Apply options to selection`.
- 기대 결과: 선택 키들의 공통값(280)이 보인다.
- 실제 결과: 입력란이 `Keep current values` 로 표시된다. `Use defaults for selected keys` 활성화와 상단 `Keymap saved.` 로만 짐작했고, 키를 하나씩 열어야 값을 확인할 수 있었다.
- 재현 여부: 1회 관찰(적용 전에도 같은 placeholder 였다).
- 제안: 선택 키의 값이 모두 같으면 그 값을, 다르면 `Mixed` 를 보여 준다.

## 6. 잘 된 점

- `Open corne · .` 로 바로 시작할 수 있었다.
- ⌘-click 다중 선택 안내 문구와 `8 selected on default_layer` 상태 표시가 명확했다.
- 저장 전에는 `Pending change. Apply binding to save it to the selected keys.` 가 눈에 띄게 나왔고, 탭을 옮겼다 돌아와도 대기 중인 값이 남았다.
- 키 속성의 `Blank fields inherit the defaults.`, 회색 상속값(230/160/125), `Inherit default (Balanced)` 덕분에 상속과 개별값을 바로 구별했다. 기본값을 175 → 160 으로 바꾸자 개별 behavior 의 상속 항목도 160 으로 따라왔다.
- `Use defaults for this key` 로 복원하면 생성했던 behavior 가 소스에서 깔끔하게 제거됐다.
- 생성 behavior 의 `bindings = <&kp>, <&kp>` 와 `&mt` / `&lt` 인자 순서가 올바랐다.
- 빌드 화면이 좌우를 `Left half` / `Right half` 로 나눠 주고 각각 다운로드 링크와 로그를 보여 줬다.

## 7. 확인하지 못한 것

- 실기기 플래시와 hold/tap 체감 동작.
- M1-04 의 키별 `-1` 우회.
- 콤보 생성(이번 과제에 없어 `Edit combos` 화면만 열어 봤다).
- 좁은 창·모바일 너비에서의 배치.
- 역할 규칙에 따라 README 와 소스 코드는 보지 않았으므로, M1-02 의 일괄 기능이 화면의 다른 조건에서만 나타나는지는 확정하지 못했다.
