# ZMK 숙련자 관점의 첫 사용 점검

2026년 12월 24일, 로컬 테스트 앱의 첫 화면에서 출발한 모의 참가자 기록입니다. 참가자 역할은 ZMK를 수년간 사용해 DTS, zmk-config, west 빌드에 익숙하지만 이 편집기는 처음 쓰는 사람입니다.

## 참가자 기대

키를 골라 기존 바인딩을 읽고, 익숙한 `&kp ESC` 표현을 곧바로 넣을 수 있을 것으로 예상했습니다. 콤보는 물리 위치를 클릭해서 선택하고 그 결과로 생성된 `key-positions`를 확인하고 싶었습니다. Hold-Tap은 hold와 tap의 인자 순서를 소스에서 검토할 수 있기를 기대했습니다. 펌웨어를 얻으려면 현재 키맵이 어느 프로젝트에 저장됐는지, 좌우 빌드 대상은 어떻게 정해지는지, 어떤 파일을 다운로드해야 하는지 알 수 있어야 한다고 보았습니다.

## 과제별 결과

| 과제 | 결과 | 실제 관찰 |
| --- | --- | --- |
| ① 시작 키맵 열기 | 성공 | `Open demo`를 눌러 `corne.keymap`에서 42개 물리 위치가 보이는 Corne 레이아웃을 열었습니다. 이후 상단 `Import project`에서 `Mounted folder`를 선택하고 `Path inside the mount`의 예시인 `.`을 입력하니 별도로 가져온 `config/corne.keymap`이 열렸습니다. |
| ② Escape 재할당 | 성공 | 데모의 2번 키를 선택하고 `ZMK binding`을 `&kp ESC`로 바꿔 `Apply binding`을 눌렀습니다. `Keymap saved.`가 표시됐고, 레이아웃에서도 2번 키가 `ESC`로 바뀌었습니다. 마운트 사본에서는 기존 Tab이던 1번 키에 Escape를 설정했습니다. |
| ③ 두 물리 키를 누르는 Tab 콤보 | 성공 | `Custom behaviors` → `Combos`의 `Trigger keys`에서 데모의 3번과 4번을 클릭하고 `Result binding`에 `&kp TAB`을 입력했습니다. `Expert Tab`으로 저장하자 `Use a combo name starting with a letter, followed by letters, digits, underscores or hyphens.`라는 오류가 나왔습니다. 이름을 `expert_tab`으로 입력하고 나머지 필드를 다시 채우자 `expert_tab 2 keys → &kp TAB`이 목록에 나타났습니다. 데모 소스의 `key-positions = <2 3>;`로 번호 변환을 확인했습니다. 마운트 사본에서는 2번(Q)과 3번(W)을 지정했습니다. |
| ④ 짧게 눌러 A, 길게 눌러 Shift+A를 보내는 동작 생성과 할당 | 성공 | `Custom behaviors` → `Behaviors`의 `Auto Shift`를 골랐습니다. 화면이 `Tap`에 A, `Hold`에 Shift+A를 예시로 보여 줬습니다. 기본 200ms로 `Expert Auto Shift`를 만들고 `Assign to a key`를 눌러 데모의 기존 A(1번)를 클릭했습니다. 이 시점에는 할당 화면이 열렸으며, A가 선택된 상태에서 `Apply binding`을 눌러 저장했습니다. 데모 소스에서 `&zmk_vial_expert_auto_shift LS(A) A`와 두 `&kp` 바인딩을 확인했습니다. 마운트 사본의 기존 A는 14번이어서 같은 동작을 그 키에 할당했습니다. |

### ⑤ 저장과 펌웨어

- **저장 성공.** 데모에서 브라우저를 새로고침한 뒤에도 2번 Escape와 1번 Auto Shift가 레이아웃에 보였습니다. `Source`의 `Keymap source`에는 두 키 변경과 콤보가 남아 있었고, `Check syntax` 결과는 `Devicetree syntax check passed.`였습니다. `Download .keymap`으로 `corne.keymap` 다운로드를 확인했습니다. 마운트 사본도 구문 검사를 통과했고, 새로고침 뒤 레이아웃의 1번 Escape와 14번 Auto Shift, 소스의 `key-positions = <1 2>;`와 `&kp TAB`을 확인했습니다.
- **데모 빌드 경로 확인.** `Build`에는 `A west.yml manifest is required to build this project.`가 표시됐습니다. 안내대로 `nice_nano_v2`와 `corne_left`를 넣어 `Add target`으로 대상을 추가했지만 `Build firmware`는 비활성 상태였습니다.
- **마운트 사본 빌드와 펌웨어 다운로드 성공.** 별도로 가져와 편집한 `config/corne.keymap`은 `Build`에 `Saved keymap: config/corne.keymap`으로 표시됐고, 두 대상 `corne_left`, `corne_right`가 모두 `nice_nano_v2` 보드로 감지되고 선택돼 있었습니다. `Build firmware`를 누른 뒤 `Build log`에서 `west init`, `west update`, ZMK `v0.3.0` 가져오기와 컴파일 진행을 확인했습니다. 작업 `139f304c`와 두 대상 모두 `succeeded`로 표시됐습니다. `Firmware`에서 `corne_left-nice_nano_v2-zmk.uf2`와 `corne_right-nice_nano_v2-zmk.uf2` 링크를 각각 눌러 두 파일의 브라우저 다운로드가 완료되는 것을 확인했습니다.

## 사용 중 좋았던 점

- 물리 레이아웃에서 선택한 위치와 기존 ZMK 바인딩을 함께 볼 수 있었습니다. 키코드 검색에서 `Escape`로 `ESC`와 `ESCAPE`를 찾을 수 있었고, 아는 바인딩은 텍스트로 바로 넣을 수 있었습니다.
- 콤보 트리거를 고를 때 선택 수가 표시됐습니다. Auto Shift는 Tap과 Hold의 결과를 나란히 보여 줬고, 생성 후 `Assign to a key`가 키맵으로 이동해 할당 과정을 이어 줬습니다.
- `Source`에서 UI 작업으로 생성된 DTS를 확인하고 브라우저에서 바로 다운로드할 수 있었습니다. 마운트 사본의 `Build`에서는 좌우 대상과 보드, 현재 저장된 키맵, 진행 로그를 한 화면에서 확인할 수 있었습니다.

## 개선 우선순위

1. **펌웨어를 얻을 수 있는 시작 경로를 알려 주세요.** 첫 화면에서 `Open demo`로 금방 편집을 시작할 수 있지만, 빌드 제한과 재가져오기 필요는 모든 편집을 마친 뒤에야 드러났습니다. 데모 안내에 빌드 제한을 표시하고, `Build`의 manifest 안내에 빌드 가능한 마운트 프로젝트를 가져오는 경로를 연결하면 편집을 다시 하는 일을 줄일 수 있습니다. `Mounted folder`는 현재 `.`이라는 입력 예시만 보여 주므로, 마운트에 실제 프로젝트가 있을 때 발견된 경로를 선택할 수 있으면 좋겠습니다.
2. **프로젝트를 구별할 단서를 보여 주세요.** 새로고침 후 `Project` 선택 목록에 이름이 같은 `corne`이 두 개 있었고, 마운트 사본을 가져온 뒤 세 개가 됐습니다. 이 세션에서는 현재 선택을 유지해 본인 사본을 편집했지만, 목록만 보고 다시 고르려면 식별이 어렵습니다. 이름과 함께 데모 여부, 가져온 경로 또는 저장 위치를 표시하면 대상 착오를 줄일 수 있습니다.
3. **콤보 이름 규칙을 입력 중에 표시해 주세요.** 동작 이름 `Expert Auto Shift`에는 공백을 쓸 수 있었지만 콤보 이름은 공백 때문에 저장 요청이 거절됐습니다. 오류가 화면 상단에 나타났고 편집기를 옮겼다가 돌아오니 트리거와 결과를 다시 넣어야 했습니다. `Combo name` 필드 옆에 유효한 예시와 즉시 검증을 표시하면 차이를 바로 알 수 있습니다.

## 검증 범위

전용 Playwright 브라우저 세션에서 화면과 정상 브라우저 조작만 사용했습니다. 데모와 마운트 사본은 각각 이 세션에서 직접 열거나 가져왔습니다. 기기를 연결하거나 플래싱하지 않았으며 외부 계정을 사용하지 않았습니다. 실제 키 입력 타이밍, 콤보 발동, 운영체제에서의 문자 출력은 확인하지 않았습니다.
