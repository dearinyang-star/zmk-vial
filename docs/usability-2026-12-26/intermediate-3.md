# ZMK Keymap Builder 사용자 테스트 — 중수 3 (ux-m3)

- 역할: 무선 Corne 를 노트북·태블릿 두 대에 연결해 쓰는 사용자. ZMK 구성 파일을 웹 편집기로 고쳐 본 적은 있지만 직접 코딩은 드물다.
- 테스트 일자: 2026-12-26
- 앱 주소: http://localhost:18106

## 요약

6개 과제를 모두 끝냈다. 레이어 복제·이동·삭제 때 `&mo` 번호와 조건부 레이어 참조는 매번 정확히 갱신됐고, 내려받은 `.keymap` 은 Source 와 Paste keymap 에서 내용이 그대로였으며, 좌우 펌웨어도 빌드됐다. 가장 큰 문제는 두 가지다. `Apply binding` 을 누르기 전에 다른 키나 프로젝트로 넘어가면 편집이 경고 없이 사라지고, 키캡 라벨이 잘려 `BT_SEL 0/1/2` 를 눈으로 구분할 수 없다. `&bootloader`·`&sys_reset`·`&out` 은 팔레트와 검색에 나오지 않아 접혀 있는 `Compose a ZMK binding` 을 찾아야 했다.

## 과제 결과

| 과제 | 결과 | 실제 관찰 |
|---|---|---|
| 1. 프로젝트와 데모 오가기 | 성공 | 헤더의 Project 목록으로 전환된다. 두 프로젝트 이름이 모두 `corne` 이고 부제(`Demo` / `Mounted folder · . · corne`)로만 구분된다. 적용 전 편집은 전환하면 사라진다(M3-01). |
| 2. System 레이어와 키 배치 | 성공 | BT 0~2, BT_CLR, OUT_TOG, bootloader, sys_reset 을 배치했다. 뒤의 셋은 `Compose a ZMK binding` 에서만 골랐다. |
| 3. 조건부 레이어 | 성공 | `Custom behaviors → Conditional layers` 에서 `if-layers = <1 2>`, `then-layer = <3>` 을 저장했다. 위치를 찾는 데 탭을 둘러봐야 했다. |
| 4. 복제·이동·삭제와 참조 갱신 | 성공 | 아래 "참조 갱신 확인" 표대로 모두 정확했다. 우선순위가 뒤집혀도 경고는 없다(M3-04). |
| 5. 내려받기·불러오기·Paste | 성공 | 내려받은 파일은 Source 내용과 같았다(3842자). `Load .keymap` 으로 다시 넣으면 `Check & apply` 가 비활성 상태였다. Paste keymap 으로 연 내용도 완전히 같았다. |
| 6. Settings reset 대상과 좌우 빌드 | 성공 | `settings_reset` 을 추가하고 체크를 해제한 뒤 빌드했다. 좌우 모두 `succeeded` 이고 `.uf2` 두 개를 받았다(422,912 / 344,576 바이트). |

### 참조 갱신 확인

검증용으로 raise_layer 의 Key 42 를 `&mo 3`(System)으로 바꿨다.

| 조작 | 레이어 순서 | `&mo`(default, default, raise Key 42) | 조건부 레이어 |
|---|---|---|---|
| 복제 직후 | default, lower, raise, System, System copy | 1, 2, 3 | `<1 2>` → 3 |
| 복제본을 앞으로 1칸 | …, raise, System copy, System | 1, 2, 4 | `<1 2>` → 4 |
| System 을 lower 앞까지 이동 | default, System, lower, raise, System copy | 2, 3, 1 | `<2 3>` → 1 |
| 복제본 삭제 | default, System, lower, raise | 2, 3, 1 | `<2 3>` → 1 |
| System 을 맨 뒤로 복귀 | default, lower, raise, System | 1, 2, 3 | `<1 2>` → 3 |

추가로 데모에서 조건부 레이어의 대상 레이어를 삭제해 보니 `This layer is used by a combo or conditional layer. Change that rule before deleting it.` 로 막혔다.

## 최종 키맵

마운트 프로젝트 `config/corne.keymap` 의 상태다. 기존 default/lower/raise 에서 바뀐 것은 raise_layer Key 42 의 `&kp RALT` → `&mo 3` 하나이며, 참조 갱신 확인용이다.

| Key | System 레이어 |
|---|---|
| 1 | `&bootloader` |
| 2, 3, 4 | `&bt BT_SEL 0`, `1`, `2` |
| 5 | `&bt BT_CLR` |
| 8 | `&out OUT_TOG` |
| 13 | `&sys_reset` |
| 나머지 | `&trans` |

Source 탭 발췌.

```
#include <dt-bindings/zmk/outputs.h> /* Added by ZMK Keymap Builder */
...
            System {
                bindings = <
                &bootloader &bt BT_SEL 0 &bt BT_SEL 1 &bt BT_SEL 2 &bt BT_CLR &trans &trans &out OUT_TOG &trans &trans &trans &trans
                &sys_reset &trans &trans &trans &trans &trans &trans &trans &trans &trans &trans &trans
                &trans &trans &trans &trans &trans &trans &trans &trans &trans &trans &trans &trans
                &trans &trans &trans &trans &trans &trans
                >;
            };
...
    conditional_layers {
        compatible = "zmk,conditional-layers";
        system_tri {
            if-layers = <1 2>;
            then-layer = <3>;
        };
    };
```

## 수정이 필요한 부분

### M3-01. 적용하지 않은 키 편집이 경고 없이 사라진다

- 심각도: 높음 / 유형: 버그·사용성
- 재현 단계
  1. 키를 선택하고 팔레트에서 코드를 누르거나 `Use this binding` 을 누른다. `Pending change. Apply binding to save it to this keymap.` 이 뜬다.
  2. `Apply binding` 을 누르지 않고 다른 키를 누르거나 Project 를 바꾼다.
  3. 원래 키로 돌아온다.
- 기대 결과: 확인 창이 뜨거나 초안이 남는다.
- 실제 결과: 확인 없이 이전 값으로 돌아가고 `Current binding is saved.` 가 표시된다. 같은 앱의 Source 초안은 프로젝트를 바꿀 때 `Discard unsaved source changes?` 를 묻는다.
- 재현: 키 전환 1회, 프로젝트 전환 2회.
- 제안: 팔레트 선택을 즉시 적용하거나(되돌리기 제공), 벗어날 때 Source 와 같은 확인을 띄운다.

### M3-02. 키캡 라벨이 잘려 Bluetooth 프로필을 구분할 수 없다

- 심각도: 높음 / 유형: 사용성·접근성
- 재현 단계: System 레이어에 `&bt BT_SEL 0`, `1`, `2`, `&bootloader`, `&sys_reset`, `&out OUT_TOG` 를 배치하고 키보드 그림을 본다. 창 너비 약 1770px.
- 기대 결과: `BT 0`, `BT 1`, `BT 2`, `Boot`, `Reset`, `USB/BLE` 처럼 구분되는 라벨.
- 실제 결과: 세 키가 모두 `BT_SE...` 이고 나머지는 `&boot...`, `&sys_...`, `OUT_...` 다. 하나씩 눌러야 확인할 수 있다.
- 재현: 레이어 순서를 바꾼 뒤의 화면에서도 같았다.
- 제안: behavior 별 짧은 라벨이나 두 줄 표기를 쓴다.

### M3-03. `&bootloader`·`&sys_reset`·`&out` 을 팔레트와 검색에서 찾을 수 없다

- 심각도: 중간 / 유형: 사용성·기능 부족
- 재현 단계
  1. 키를 선택하고 `System` 분류를 누른다.
  2. `Behaviors` 분류를 누른다.
  3. `Find a keycode or behavior` 에 `bootloader`, `usb`, `output`, `bluetooth` 를 입력한다.
- 기대 결과: 리셋·부트로더·출력 전환·BT 항목이 나온다.
- 실제 결과: `System` 에는 `SYSTEM_POWER`, `SYSTEM_SLEEP`, `SYSTEM_WAKE_UP` 계열만 있다. `Behaviors` 는 `&trans`, `&none`, `&mo 1`, `&tog 1`, `&lt 1 SPACE`, `&mt LSHFT A`, `&bt BT_SEL 0`, `&bt BT_CLR` 8개다. `bootloader`·`usb`·`output`·`bluetooth` 검색은 0건이고 `reset` 은 `&kp C_RESET` 만 나온다. 접혀 있는 `Compose a ZMK binding` 의 Behavior 목록에는 `Reset`, `Bootloader`, `Output`, `Bluetooth` 가 있다.
- 재현: 검색어별 1회 확인.
- 제안: 검색과 `Behaviors` 분류를 Compose 목록 전체와 일치시키고, `ZMK System` 같은 분류를 둔다.

### M3-04. 조건부 레이어의 대상이 원인 레이어보다 아래로 가도 경고가 없다

- 심각도: 중간 / 유형: 사용성
- 재현 단계: System(조건부 대상)을 `Move earlier` 로 lower 앞까지 옮긴다.
- 기대 결과: "lower/raise 의 키가 System 을 덮는다"는 경고.
- 실제 결과: `if-layers = <2 3>; then-layer = <1>;` 로 번호는 정확히 바뀌지만 안내가 없다. ZMK 는 번호가 큰 레이어가 우선하므로 System 의 키 상당수가 눌리지 않게 될 것으로 판단한다(실기기 미확인).
- 재현: 1회 관찰.
- 제안: 이동 직후와 Conditional layers 화면에 경고를 표시한다.

### M3-05. 조건부 레이어 설정을 찾기 어렵다

- 심각도: 중간 / 유형: 사용성
- 재현 단계: `Keymap` 탭의 `Layers`·`Layer settings` 에서 "두 레이어를 함께 누르면 켜기"를 찾는다.
- 기대 결과: 레이어 화면에서 설정하거나 이동할 수 있다.
- 실제 결과: `Custom behaviors` → `Conditional layers` 에 있다. `Layer settings` 에는 링크가 없다.
- 재현: 화면 구조상 항상 같다.
- 제안: `Layer settings` 에 `Activate with other layers` 링크를 둔다.

### M3-06. Source 초안이 남아 있으면 편집이 비활성화되는데 이유를 알려 주지 않는다

- 심각도: 중간 / 유형: 사용성·문구
- 재현 단계: Source 에서 `Load .keymap` 으로 내용이 다른 파일을 넣고, `Check & apply` 없이 `Keymap` 탭으로 간다.
- 기대 결과: 적용하거나 버리라는 안내와 버튼.
- 실제 결과: `Add layer`, `Quick assign`, 레이아웃 파일 선택이 흐리게 비활성화된다. 오른쪽 위에 작게 `Unsaved source changes` 가 있을 뿐이고, 키 패널은 `Current binding is saved.` 라고 표시한다.
- 재현: 1회 관찰.
- 제안: 편집 영역 위에 배너로 `Check & apply` / `Discard` 를 제공한다.

### M3-07. Settings reset 대상에 설명이 없고, 추가하면 바로 빌드에 포함되며, 지울 수 없다

- 심각도: 중간 / 유형: 문구·기능 부족
- 재현 단계: `Build` 탭에서 `Add reset firmware` 를 누른다.
- 기대 결과: 용도와 플래시 순서 안내, 기본 빌드 제외, 삭제 버튼.
- 실제 결과: `Reset target saved to build.yaml.` 만 뜨고 `settings_reset` 이 체크된 상태로 추가된다. 용도 설명(저장 설정과 BT 페어링 초기화)과 대상 삭제 버튼이 화면에 없다. 체크를 해제하면 그 상태는 탭·프로젝트를 오가도 유지됐다.
- 재현: 1회 관찰.
- 제안: 기본은 체크 해제로 추가하고, 설명 한 줄과 삭제 버튼을 둔다.

### M3-08. 데모와 실제 프로젝트가 헷갈린다

- 심각도: 낮음 / 유형: 문구
- 재현 단계: 데모를 열고 `Build` 탭을 본다.
- 기대 결과: 데모는 빌드용이 아니라는 안내.
- 실제 결과: 첫 화면에는 `The Corne demo is for practicing keymap editing.` 이라고 되어 있지만 데모 Build 탭은 `Using the mounted west workspace.` 와 `No targets were detected. Enter a board and shield.` 를 보여 주며 대상 추가를 권한다. 이름도 실제 프로젝트와 같은 `corne` 이다.
- 재현: 1회 관찰.
- 제안: 이름을 `Corne demo` 로 하고 Build 탭에 안내를 둔다.

### M3-09. 삭제를 확인한 뒤에야 삭제할 수 없다고 알려 준다

- 심각도: 낮음 / 유형: 사용성
- 재현 단계: 조건부 레이어가 쓰는 레이어에서 `Delete layer` → 확인.
- 기대 결과: 확인 창 전에 거부하고 해당 규칙으로 안내한다.
- 실제 결과: `Delete B? Direct layer references will fall back to the base layer.` 를 확인하면 그 뒤에 `This layer is used by a combo or conditional layer. Change that rule before deleting it.` 가 뜬다.
- 재현: 데모에서 반복 확인.

### M3-10. 레이어를 옮길 때마다 `Layer settings` 가 접힌다

- 심각도: 낮음 / 유형: 사용성
- 재현 단계: `Move earlier` 를 세 번 연속으로 하려고 한다.
- 실제 결과: 한 번 옮길 때마다 패널이 접혀 다시 펼쳐야 한다. `Compose a ZMK binding` 도 레이어를 바꾸면 접힌다.
- 제안: 펼침 상태를 유지하고, 레이어 탭 끌어 놓기를 지원한다.

### M3-11. 생성된 소스의 서식이 흐트러진다

- 심각도: 낮음 / 유형: 버그(표기)
- 재현 단계: 레이어를 추가·복제·삭제한 뒤 Source 를 본다.
- 실제 결과: `outputs.h` include 가 저작권 주석보다 위에 붙는다. 새 레이어의 들여쓰기가 기존 레이어와 다르고, 복제·삭제 뒤에는 닫는 `};` 의 들여쓰기가 깨지고 빈 줄이 남는다. 빌드에는 영향이 없었다.

### M3-12. 같은 파일을 불러오면 "변경 없음" 안내가 없다

- 심각도: 낮음 / 유형: 문구
- 실제 결과: `Devicetree syntax check passed.` 만 뜨고 `Check & apply` 가 비활성 상태라, 파일이 들어갔는지 알기 어렵다.
- 재현: 1회 관찰.
- 제안: `Loaded file matches the saved keymap.` 을 표시한다.

## 잘 된 점

- 레이어 이동·삭제 때 `&mo` 와 `if-layers`/`then-layer` 가 정확히 갱신된다.
- 규칙이 쓰는 레이어의 삭제를 막아 깨진 참조를 만들지 않는다.
- 내려받기·불러오기·Paste 왕복에서 내용이 그대로다.
- Source 초안은 프로젝트 전환 때 확인을 받는다.
- 빌드 화면이 좌우를 `Left half`·`Right half` 로 구분하고, 각 파일을 해당 쪽에 플래시하라고 안내한다.

## 확인하지 못한 것

- 실기기 동작 전부(BT 프로필 전환, 출력 전환, 부트로더·리셋, 조건부 레이어 우선순위). 리셋·부트로더 키가 분할 키보드의 어느 쪽에 적용되는지에 대한 안내는 화면에서 보지 못했다.
- `settings_reset` 펌웨어 빌드 자체(과제 지시에 따라 제외).
- GitHub 가져오기, `Save to local file`, `Open local keymap`, `Quick assign`, 좁은 화면(태블릿 크기)에서의 배치.
