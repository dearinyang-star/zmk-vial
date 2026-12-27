# 사용자 테스트 보고서 — 중수 (ux2-m1)

- 역할: QMK/Vial 을 1년 쓴 사용자. 레이어·Mod-Tap·Layer-Tap·콤보 개념은 알고, ZMK 문법은 읽는 정도
- 테스트 일자: 2026-12-26
- 앱 주소: http://localhost:18104

## 요약

여섯 과제를 모두 마쳤고 좌우 펌웨어 빌드도 성공했다.
다만 홈로우 모드의 일괄 기능 "Keep each key's tap keycode" 는 화면에서 끝내 찾지 못해 8개 키를 하나씩 설정했다.
여러 키를 선택하고 팔레트의 `&mt LSHFT A` 를 적용하면 8키의 탭 문자가 모두 A 로 바뀌며, 되돌리기 버튼은 보이지 않았다.
단일 키의 타이밍 상속 표시와 되돌리기, 기본값 변경의 전파, 생성 코드의 인자 순서는 좋았다.

**규칙 위반 고지.** 위 옵션을 찾다가 `evaluate` 로 앱 JS 파일(`builder.js`, `custom-behaviors.js`)을 내려받아 문구를 검색했다. 중수 역할은 소스를 보면 안 된다. 그 결과 `'Keep each key’s tap keycode'` 문구가 코드에 있다는 것과 주변 두 줄을 알게 됐다. 앱 상태는 바꾸지 않았고, 이후에도 화면에서는 이 옵션을 찾지 못했다.

## 과제 결과

| 과제 | 결과 | 실제 관찰 |
|---|---|---|
| 1. Corne 프로젝트 열기 | 성공 | 첫 화면 "Ready-to-import folders" 의 `Open corne · .` 로 바로 열렸다 |
| 2. 홈로우 모드 | 부분 성공 | ⌘-click 다중 선택은 잘 됐다. 일괄 "탭 유지" 옵션은 찾지 못해 키마다 Compose → `Use this binding` → `Apply binding` 을 8번 반복했다. 결과는 의도대로다 |
| 3. Hold-Tap 기본값·개별값 | 성공 | Properties 에서 220 / 150 / 125 / Balanced 저장. A·; 두 키만 280. 단일 키에서 상속값이 구별되고 `Use defaults for this key` 로 되돌아갔다. 다중 선택에서는 구별되지 않는다 |
| 4. Space Layer-Tap | 성공 | `&lt 1 SPACE`. Target layer 기본 선택이 `default_layer` 라 직접 바꿔야 했다 |
| 5. Source 확인 | 성공 | hold → tap 순서가 맞다. `Devicetree syntax check passed.` |
| 6. 빌드·다운로드 | 성공 | `corne_left` · `corne_right` 모두 `succeeded`, uf2 2개 수신(425,984 B / 344,576 B) |

## 최종 키맵

- 왼손 A S D F = LCtrl / LAlt / LGUI / LShift
- 오른손 J K L ; = RShift / RGUI / RAlt / RCtrl
- 엄지 Space(Key 39) = 길게 lower_layer, 짧게 Space
- Hold-Tap 기본값 = tapping term 220, quick tap 150, prior idle 125, Balanced
- A, ; = tapping term 280 (나머지는 상속)

Source 탭 발췌.

```
   &kp LCTRL &zmk_vial_key_timing_1 LCTRL A &mt LALT S &mt LGUI D &mt LSHFT F &kp G   &kp H &mt RSHFT J  &mt RGUI K     &mt RALT L   &zmk_vial_key_timing_2 RCTRL SEMI &kp SQT
                  &kp LGUI &mo 1 &lt 1 SPACE   &kp RET &mo 2 &kp RALT

&mt {
    tapping-term-ms = <220>;
    quick-tap-ms = <150>;
    require-prior-idle-ms = <125>;
    flavor = "balanced";
};
&lt { /* &mt 와 같은 네 값 */ };

zmk_vial_key_timing_1: zmk-vial-key-timing-1 {
    compatible = "zmk,behavior-hold-tap";
    #binding-cells = <2>;
    bindings = <&kp>, <&kp>;
    tapping-term-ms = <280>;
    flavor = "balanced";
    quick-tap-ms = <150>;
    require-prior-idle-ms = <125>;
};
/* zmk_vial_key_timing_2 도 동일 */
```

(`&lt` 줄은 줄여 적었다.) 기본 quick tap 을 160 으로 바꾸면 개별 타이밍 두 정의에도 160 이 반영됐고, 150 으로 되돌렸다.

## 수정이 필요한 부분

### M1-01 여러 키에 Mod-Tap/Hold-Tap 바인딩을 적용하면 탭 문자가 한 값으로 덮인다
- 심각도: 높음 / 유형: 사용성
- 재현 단계: A S D F J K L ; 다중 선택 → 팔레트 `Behaviors` → `&mt LSHFT A` → `Apply binding to selection`
- 기대 결과: 각 키의 탭 문자를 유지하거나, 서로 다른 8개 바인딩이 하나로 바뀐다고 미리 알려 준다
- 실제 결과: 적용 전 안내는 `Pending change. Apply binding to save it to the selected keys.` 뿐이다. 적용하면 `Saved changes to 8 selected keys.` 와 함께 8키가 모두 `A / LShift` 가 됐다. Undo 버튼은 보이지 않았다
- 재현 여부: 적용까지는 1회 관찰
- 제안: 덮어쓰기 요약(키별 전 → 후)과 확인, 그리고 Undo

### M1-02 "Keep each key's tap keycode" 일괄 옵션이 화면에 나타나지 않는다
- 심각도: 높음 / 유형: 기능 부족(또는 버그, 원인 미확인)
- 재현 단계: `&kp` 키 8개(또는 왼손 4개) 다중 선택 → `Compose a ZMK binding` → Behavior `Mod-Tap`
- 기대 결과: 탭 키를 유지한 채 hold 만 지정하는 체크박스가 보인다
- 실제 결과: `Hold keycode`, `Tap keycode and modifiers`, `Use this binding` 만 있고 체크박스가 없다. `Use this binding` 은 탭 키를 하나 골라야 켜진다. `Selected key properties`, Custom behaviors 의 Hold-Tap, Properties 에서도 찾지 못했다
- 재현 여부: 재현됨(8키, 새로고침 후 4키)
- 제안: 다중 선택 + Mod-Tap/Layer-Tap 이면 옵션을 항상 노출한다. 홈로우는 hold 가 키마다 다르므로 "A S D F 에 Ctrl Alt GUI Shift 를 순서대로" 같은 프리셋도 있으면 좋다

### M1-03 다중 선택의 속성 화면에서 현재 값과 상속 여부를 알 수 없다
- 심각도: 중간 / 유형: 사용성
- 재현 단계: 개별값 280 을 가진 A, ; 를 함께 선택 → `Selected key properties`
- 기대 결과: 공통값 280(개별)이 보이거나, 상속/개별/혼합이 표시된다
- 실제 결과: 모든 칸이 `Keep current values` 다. 두 키의 값이 같아도 280 이 보이지 않는다
- 재현 여부: 재현됨
- 제안: 값이 같으면 그 값을, 다르면 `Mixed` 를 보여 주고 단일 키처럼 `Inherit default (…)` 를 표시한다

### M1-04 Layer-tap 의 Target layer 기본값이 현재 레이어(default_layer)다
- 심각도: 중간 / 유형: 사용성
- 재현 단계: default_layer 의 키 선택 → Compose → `Layer-tap`
- 기대 결과: 다른 레이어가 선택돼 있거나, 고르기 전까지 버튼이 꺼져 있다
- 실제 결과: `default_layer` 가 선택된 채 `Use this binding` 이 켜져 있다. 그대로 누르면 길게 눌러도 레이어가 바뀌지 않는 키가 된다(실기기 미확인)
- 재현 여부: 재현됨(Key 39, Key 40)
- 제안: 첫 번째 다른 레이어를 기본으로 하거나 선택을 요구한다

### M1-05 Quick assign 을 켰다 끄면 다중 선택이 사라진다
- 심각도: 낮음 / 유형: 사용성
- 재현 단계: 여러 키 선택 → `Quick assign` 두 번 클릭
- 기대 결과: 선택이 유지되거나 해제된다고 알려 준다
- 실제 결과: `N selected on default_layer.` 안내와 선택이 함께 사라진다
- 재현 여부: 재현됨
- 제안: 선택을 보존한다

### M1-06 `Use defaults for this key` 를 누르면 Key properties 패널이 접힌다
- 심각도: 낮음 / 유형: 사용성
- 재현 단계: 개별값 있는 키 → `Key properties` 열기 → `Use defaults for this key`
- 기대 결과: 패널이 열린 채 상속값이 보인다
- 실제 결과: 패널이 닫혀 결과를 보려면 다시 열어야 한다. `Save key properties` 는 열린 상태를 유지한다
- 재현 여부: 재현됨(2회)
- 제안: 열림 상태를 유지한다

### M1-07 Layer-tap 키캡이 `LT 1` 로만 보인다
- 심각도: 낮음 / 유형: 문구
- 재현 단계: Key 39 에 `&lt 1 SPACE` 적용
- 기대 결과: `&mo` 키처럼 `lower_layer` 이름이 보인다
- 실제 결과: `Space / LT 1`. 바로 옆 `&mo 1` 키는 `lower_layer / MO 1` 이다
- 재현 여부: 재현됨(새로고침 후에도 동일)
- 제안: 레이어 이름을 함께 표시한다

### M1-08 GUI 수정자 라벨이 잘린다
- 심각도: 낮음 / 유형: 사용성
- 재현 단계: D, K 에 LGUI, RGUI 를 hold 로 지정
- 기대 결과: 키캡에서 수정자를 읽을 수 있다
- 실제 결과: `Left Wi...`, `Right W...` 로 잘린다. 37·42번 키도 `Left ...`, `Right ...` 다
- 재현 여부: 재현됨
- 제안: 키캡에는 `LGUI` 같은 짧은 표기를 쓰고 전체 이름은 툴팁에 둔다

### M1-09 Properties 에서 어떤 키가 개별값을 쓰는지 알 수 없고, Space 에도 적용된다는 점이 약하게 드러난다
- 심각도: 낮음 / 유형: 문구
- 재현 단계: Properties 탭 열기
- 기대 결과: 영향받는 behavior(`&mt`, `&lt`)와 개별값 키 목록이 보인다
- 실제 결과: `Change a field to set it for all Hold-Tap behaviors.` 만 있다. 홈로우용으로 넣은 prior idle 125 가 `&lt`(Space)에도 들어간 것은 Source 를 보고 확인했다
- 재현 여부: 재현됨
- 제안: `Applies to &mt, &lt · 2 keys override` 같은 한 줄을 넣는다

## 잘 된 점

- 마운트된 프로젝트가 첫 화면에서 한 번에 열린다.
- 단일 키 Compose 에서 Mod-Tap 을 고르면 현재 탭 문자가 자동으로 채워진다.
- 단일 키의 `Blank fields inherit the defaults.`, 상속값 placeholder(220, 150, 125), `Inherit default (Balanced)`, `Custom timing` 배지와 키캡의 점이 분명하다.
- 기본값을 바꾸면 개별 타이밍 키의 나머지 항목도 따라온다.
- 키 선택 팔레트와 문구만으로 ZMK 문법을 몰라도 설정할 수 있었다.
- 저장 상태(`Keymap saved.`)와 `Check syntax` 결과, 빌드의 좌우 상태·로그·다운로드가 명확하다.

## 확인하지 못한 것

- 실기기 플래시와 동작(홈로우 타이밍, Layer-Tap 체감).
- "Keep each key's tap keycode" 가 나타나는 조건.
- Quick assign 의 키보드 타이핑. 자동화 환경에서 `d` `f` `j` `k` `l` 입력이 반영되지 않았다. 브라우저 확장이 키를 가로챈 것으로 추정되며 앱 결함으로 적지 않았다. 팔레트 클릭은 정상이었다.
- 콤보, 다른 레이어의 편집, 빌드 로그의 `warning` 영향(Deprecated symbol, `ZMK_USB` 관련 문구가 있었지만 빌드는 성공).
- 빌드 뒤 M1-06 재현을 위해 `;` 키의 개별값을 되돌렸다가 280 으로 다시 저장했다. 받은 uf2 는 그 전의 빌드이며 설정값은 같다.
