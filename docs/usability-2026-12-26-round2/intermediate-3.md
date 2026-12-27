# ZMK Keymap Builder 사용자 테스트 — ux2-m3 (중수)

- 역할. 무선 Corne 를 노트북·태블릿 두 대에 연결해 쓰는 사용자. ZMK 구성 파일을 웹 편집기로 고쳐 본 적은 있으나 직접 코딩은 드물다.
- 테스트 일자. 2026-12-26
- 앱 주소. http://localhost:18106

## 요약

여섯 과제를 모두 끝냈고 좌우 펌웨어 빌드와 다운로드도 성공했다. 레이어 복제·이동·삭제 때 `&mo` 번호와 조건부 레이어 참조는 모두 올바르게 갱신됐고, 내려받은 `.keymap` 은 다시 넣어도 내용이 같았다. 치명 문제는 없었다. 가장 크게 막힌 곳은 Bluetooth·부트로더·리셋 키 찾기다. 키 검색창에서 `bluetooth`, `bootloader`, `sys_reset` 이 모두 "No matches" 였고, 접혀 있는 "Compose a ZMK binding" 안에서만 고를 수 있었다.

## 과제 결과

| 과제 | 결과 | 실제 관찰 |
|---|---|---|
| 1. Corne 프로젝트와 데모 열고 오가기 | 성공 (혼동 여지 있음) | 상단 Project 선택으로 전환된다. 데모에서 바꾼 키는 Corne 에 섞이지 않았고 새로고침 후에도 선택과 값이 남았다. 다만 두 프로젝트의 제목이 모두 `corne` 이다. |
| 2. System 레이어와 키 배치 | 부분 성공 | 레이어 추가와 저장은 정상이다. `&bt BT_SEL 0~2`, `&bt BT_CLR`, `&out OUT_TOG`, `&bootloader`, `&sys_reset` 을 배치했다. 검색으로는 `BT_SEL 0`, `BT_CLR` 만 나와서 조합 메뉴를 찾아야 했다(M3-01). |
| 3. lower+raise 조건부 레이어 | 성공 | Custom behaviors → Conditional layers 에서 만들었다. Source 에 `if-layers = <1 2>; then-layer = <3>;` 이 생겼다. |
| 4. 복제·이동·삭제와 참조 갱신 | 성공 | 아래 표 참고. |
| 5. 다운로드, 불러오기, Paste keymap | 성공 | 다운로드 파일은 Source 와 같았다(3861자). Load .keymap 후 "Devicetree syntax check passed." 이고 내용이 같았다. Paste keymap 으로 연 Source 도 같았다. 기본 파일명으로 붙여넣으면 배열이 평면 격자가 된다(M3-03). |
| 6. Settings reset 대상, 좌우 빌드 | 성공 | `settings_reset` 이 선택 해제 상태로 추가되고 안내가 나왔다. 빌드 e0bdaadf 가 succeeded 였고 UF2 두 개(422,912 / 344,576 바이트)를 받았다. |

### 과제 4 상세 (Source 확인)

순서를 옮기며 참조를 보려고 lower_layer 25번 키에 `&mo 3`(System)을 임시로 넣었다.

| 단계 | 레이어 순서 | `&mo` | 조건부 규칙 |
|---|---|---|---|
| 복제 직후 | default, lower, raise, System, System copy | 1, 2, 3 | `<1 2>` → `<3>` |
| 복제본 앞으로 1회 | …, raise, System copy, System | 1, 2, 4 | `<1 2>` → `<4>` |
| 앞으로 2회 | default, lower, System copy, raise, System | 1, 3, 4 | `<1 3>` → `<4>` |
| 뒤로 1회 | default, lower, raise, System copy, System | 1, 2, 4 | `<1 2>` → `<4>` |
| 복제본 삭제 | default, lower, raise, System | 1, 2, 3 | `<1 2>` → `<3>` |

삭제를 추가로 두 가지 시험했다.

- 조건부 규칙의 대상인 복제본을 삭제하면 "This layer is used by a combo or conditional layer. Change that rule before deleting it." 로 차단됐다.
- `&mo` 로만 참조되는 레이어를 삭제하면 그 키가 `&mo 0` 이 됐다(M3-02).

## 최종 키맵

- System 레이어(3번). 2~4번 키 `&bt BT_SEL 0/1/2`, 5번 `&bt BT_CLR`, 8번 `&out OUT_TOG`, 9번 `&bootloader`, 10번 `&sys_reset`, 나머지 `&trans`.
- 조건부 규칙 `system_tri`. lower(1)+raise(2) → System(3).
- 시험용 `&mo` 키는 `&trans` 로 되돌렸다.
- 빌드 대상. `corne_left`, `corne_right`(선택), `settings_reset`(선택 해제).

```dts
#include <dt-bindings/zmk/outputs.h> /* Added by ZMK Keymap Builder */
...
#include <behaviors.dtsi>
#include <dt-bindings/zmk/keys.h>
#include <dt-bindings/zmk/bt.h>
...
   &kp LGUI &mo 1 &kp SPACE   &kp RET &mo 2 &kp RALT
...
        System {
                bindings = <
                &trans &bt BT_SEL 0 &bt BT_SEL 1 &bt BT_SEL 2 &bt BT_CLR &trans &trans &out OUT_TOG &bootloader &sys_reset &trans &trans
                &trans &trans &trans &trans &trans &trans &trans &trans &trans &trans &trans &trans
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

### M3-01 키 검색창에서 Bluetooth·출력·부트로더·리셋 동작을 찾을 수 없다

- 심각도. 높음
- 유형. 사용성
- 재현 단계. 키 선택 → "Find a keycode or behavior" 에 `bluetooth`, `bootloader`, `sys_reset`, `usb`, `profile` 입력. 또는 "System", "Behaviors" 분류 선택.
- 기대 결과. 해당 ZMK 동작이 검색되거나, "System" 분류에 부트로더·리셋·출력 전환이 있다.
- 실제 결과. "No matches. Enter a custom binding above." 가 나온다. "Behaviors" 분류에는 `&trans, &none, &mo 1, &tog 1, &lt 1 SPACE, &mt LSHFT A, &bt BT_SEL 0, &bt BT_CLR` 뿐이다. "System" 분류는 `SYSTEM_POWER`, `SYSTEM_SLEEP` 같은 PC 전원 키다. `BT_SEL 1/2`, `&out`, `&bootloader`, `&sys_reset` 은 접힌 "Compose a ZMK binding" → Behavior 목록에만 있다.
- 재현 여부. 재현함(Corne 와 데모 두 곳).
- 제안. 조합 메뉴의 동작 전체를 검색 결과에도 넣고 `bluetooth`, `usb`, `reset` 같은 동의어로 찾게 한다. 안내 문구에 조합 메뉴를 언급한다.

### M3-02 `&mo` 로 참조되는 레이어를 삭제하면 키가 `&mo 0` 으로 바뀌는데 어느 키인지 알려 주지 않는다

- 심각도. 중간
- 유형. 사용성
- 재현 단계. 레이어 추가 → 다른 레이어의 키에 그 번호의 `&mo` 지정 → Layer settings → Delete layer → 확인.
- 기대 결과. 영향받는 키의 개수와 위치를 알려 주고, `&trans` 나 `&none` 으로 바꾸는 선택지를 준다.
- 실제 결과. 확인창은 "Delete temp? Direct layer references will fall back to the base layer." 만 보여 준다. 삭제 후 키는 `&mo 0` 이고 저장 상태는 "Keymap saved." 다.
- 재현 여부. 재현함(2회).
- 제안. 확인창에 "lower_layer 26번 키 1개가 `&mo 0` 이 됩니다" 처럼 적는다.

### M3-03 Paste keymap 을 기본 파일명으로 열면 Corne 배열이 아니라 평면 격자가 된다

- 심각도. 중간
- 유형. 사용성
- 재현 단계. Import project → Paste keymap → Filename 을 비워 둔 채 42키 Corne 키맵 붙여넣기 → Import project.
- 기대 결과. 42키 Corne 배열로 보이거나, 배열을 고르라는 안내가 나온다.
- 실제 결과. "Keyboard layout" 이 "Automatic" 이고 1~42번이 17개씩 세 줄로 나열된다. 좌우 구분이 없다. 파일명을 `corne.keymap` 으로 넣으면 "Automatic · Corne (42)" 가 된다.
- 재현 여부. 두 파일명으로 비교 확인(평면 격자 1회 관찰).
- 제안. 키 수가 42개면 Corne 를 기본 제안하거나, 격자 위에 "Keyboard layout 에서 배열을 고르세요" 를 표시한다.

### M3-04 이름이 `corne` 인 프로젝트가 여러 개라 구분이 약하다

- 심각도. 중간
- 유형. 사용성
- 재현 단계. Open corne → Open demo → Paste keymap(파일명 `corne.keymap`).
- 기대 결과. 연습용 데모와 실제 프로젝트가 한눈에 구분된다.
- 실제 결과. 목록에 `corne · Mounted folder · .`, `corne · Demo`, `corne · Pasted keymap` 이 생기고 본문 제목은 모두 `corne` 이다. 구분은 작은 회색 부제("Demo", "Pasted keymap")뿐이다. 붙여넣은 프로젝트를 지우는 버튼은 화면에서 찾지 못했다.
- 재현 여부. 재현함.
- 제안. 데모는 제목이나 상단에 "Demo · 펌웨어에 반영되지 않음" 배지를 붙인다. 프로젝트 이름 변경·삭제를 제공한다.

### M3-05 System 레이어의 키 이름이 잘려 보인다

- 심각도. 낮음
- 유형. 문구
- 재현 단계. System 레이어에 `&out OUT_TOG`, `&bootloader`, `&sys_reset` 배치 → Keymap 화면 확인.
- 기대 결과. `Boot`, `Reset`, `USB/BLE` 처럼 짧은 이름이 보인다.
- 실제 결과. 키에 `OUT_…`, `&boot…`, `&sys_…` 로 표시된다.
- 재현 여부. 재현함.
- 제안. 자주 쓰는 동작에 짧은 표시 이름을 둔다.

### M3-06 레이어 복제·이동·삭제 뒤 Source 의 들여쓰기와 빈 줄이 어지럽다

- 심각도. 낮음
- 유형. 사용성
- 재현 단계. 레이어 추가 → 복제 → 순서 이동 → 삭제 → Source 확인.
- 기대 결과. 기존 레이어와 같은 모양의 블록이 남는다.
- 실제 결과. 복제본이 `System_copy { display-name = "System copy";` 한 줄로 시작한다. 새 레이어는 기존과 들여쓰기가 다르고, 삭제 자리에 빈 줄이 남는다. `outputs.h` include 는 저작권 주석보다 위에 붙는다. 빌드에는 영향이 없었다.
- 재현 여부. 1회 관찰.
- 제안. 저장할 때 바뀐 블록만 주변 형식에 맞춰 정리한다.

### M3-07 Build 의 알림 문구가 다른 탭에도 남는다

- 심각도. 낮음
- 유형. 사용성
- 재현 단계. Build → Add reset firmware → Keymap 탭 이동.
- 기대 결과. 탭을 옮기면 알림이 사라진다.
- 실제 결과. Keymap 화면 오른쪽 위에 "Reset target saved to build.yaml. Select it when you need to build it." 가 남는다.
- 재현 여부. 1회 관찰.
- 제안. 알림을 잠시 뒤 지우거나 Build 탭 안에 둔다.

## 잘 된 점

- 레이어를 옮기고 지워도 `&mo` 번호와 조건부 레이어 참조가 정확히 따라갔다.
- 조건부 규칙이 가리키는 레이어는 삭제를 막고 이유를 알려 줬다.
- `&out` 을 넣자 필요한 `outputs.h` include 가 자동으로 추가됐고 빌드가 통과했다.
- 적용하지 않은 키 변경이 있는 상태로 다른 키를 누르면 "Discard the unapplied binding changes?" 로 물었다.
- Settings reset 대상은 선택 해제 상태로 추가되고, 페어링이 지워진다는 경고가 있었다.
- 빌드 결과가 Left half / Right half 로 나뉘어 어느 파일을 어디에 넣을지 분명했다.

## 확인하지 못한 것

- 실기기 동작. 플래싱, BT 프로필 전환, USB/BLE 전환, 부트로더 진입, 조건부 레이어 동작은 확인하지 않았다.
- Settings reset 펌웨어 빌드(과제에 따라 제외했다).
- 태블릿 크기 화면에서의 편집기 모양.
- GitHub 가져오기, Mounted folder 직접 입력, Open local keymap.
- 데모 프로젝트에서 빌드를 시도할 때의 안내.
