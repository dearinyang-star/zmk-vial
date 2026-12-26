# Vial 사용 경험자의 ZMK 입문 사용성 평가

2026-12-24 검증. 로컬 테스트 컨테이너에서 브라우저로 입문자 역할을 재현했습니다.

ZMK(키보드 펌웨어)의 Keymap Builder는 물리 키의 출력과 동작을 편집하는 웹 앱입니다. 데모에서 키 재할당, 콤보, 길게 눌러 대문자 A를 내는 동작을 설정하고 새로고침 뒤 저장을 확인했습니다.

데모는 펌웨어 빌드에 필요한 `west.yml`이 없어 빌드를 시작할 수 없었습니다. 앱이 접근할 수 있는 마운트 폴더에서 Corne 프로젝트를 별도로 가져오니 좌우 펌웨어를 빌드하고 다운로드할 수 있었습니다.

첫 화면과 빌드 화면에서 이 차이와 다음 행동을 안내하는 것이 개선 우선순위입니다.

## 참가자 기대와 검증 범위

Vial에서 키 변경, 매크로, 콤보를 써 봤으며 ZMK는 처음 접하는 역할입니다. 화면에서 물리 키를 누르고 출력을 고를 수 있고, 콤보도 실제 키 위치 두 곳과 출력 키 하나를 지정하면 된다고 기대했습니다.

Vial에서는 연결된 키보드에 설정을 적용한 경험이 있어, 앱에서 저장한 설정을 어디서 다시 열 수 있는지, 펌웨어 파일은 어떻게 받는지 궁금했습니다.

Devicetree는 키맵을 표현하는 설정 문법입니다. 역할상 이 문법과 프로젝트 파일 구성을 처음 접합니다.

West(빌드 의존성을 관리하는 도구)와 플래싱(펌웨어를 키보드에 쓰는 작업)도 처음 접합니다.

별도 Playwright 브라우저 세션에서 앱 화면의 문구와 일반 조작만 사용했습니다. 데모와 마운트 폴더에서 각각 직접 연 프로젝트 사본만 편집했습니다.

## 과제 결과

| 과제 | 판정 | 화면에서 확인한 결과 |
| --- | --- | --- |
| 시작 키맵 열기 | 성공 | 첫 화면은 `GitHub` 탭을 기본으로 열었고 아래에 `Open demo`가 보였습니다. `Open demo`에서 Corne 모양의 42개 키와 `demo` 레이어가 있는 `corne.keymap`을 열었습니다. |
| 물리 키를 Escape로 재할당 | 성공 | Key 2(B)를 누르고 `Find a keycode or behavior`에서 `Escape`를 검색했습니다. `ESCAPE`를 선택한 뒤 `Apply binding`을 누르니 키 표시가 `ESCAPE`로 바뀌고 `Keymap saved.`가 나왔습니다. |
| 두 물리 키를 눌러 Tab을 내보내는 콤보 | 성공 | `Custom behaviors` 아래 `Combos`에서 `combo_tab`을 만들었습니다. 키보드 그림에서 Key 3(C)와 Key 4(D)를 선택하고 `Choose a keycode`의 검색으로 `TAB`을 지정했습니다. `Save combo` 뒤 목록에 `combo_tab 2 keys → &kp TAB`이 나타났습니다. |
| 짧게 눌러 A, 길게 눌러 Shift+A를 보내는 동작 생성 및 할당 | 성공 | `Custom behaviors`의 `Auto Shift` 설명인 `Hold a key to send it with Shift`와 `Tap A`, `Hold Shift + A` 미리보기로 목적에 맞는 유형을 골랐습니다. 기본 200ms로 `Tap A Hold Shift A`를 만들고 `Assign to a key`로 Key 1(A)을 골라 `Apply binding`을 눌렀습니다. 키에 사용자 정의 이름이 표시됐습니다. |
| 저장 확인 및 펌웨어 얻기 | 성공 | 새로고침 뒤 데모가 다시 열렸고 Escape, 콤보, Auto Shift 할당이 남아 있었습니다. `Source`에서 `Devicetree syntax check passed.`가 나왔으며 `Download .keymap`으로 키맵 설정 파일을 받았습니다. 마운트 폴더에서 가져온 Corne 사본에 같은 변경을 적용한 뒤 좌우 펌웨어를 모두 받았습니다. |

## 펌웨어 빌드 경로

데모의 `Build` 탭에는 `A west.yml manifest is required to build this project.`와 `No targets were detected. Enter a board and shield.`가 함께 표시됐습니다. `Board`와 `Shield`의 입력 예시인 `nice_nano_v2`와 `corne_left`를 추가했지만 `Build firmware`는 계속 비활성 상태였습니다.

`Import project`의 `Mounted folder`에서 `Path inside the mount`의 예시인 `.`으로 프로젝트를 가져왔습니다. 별도 Corne 항목이 추가됐고, 열려 있는 키맵이 `config/corne.keymap`으로 표시됐습니다.

이 사본에서도 원래 Tab이었던 Key 1을 Escape로, Key 3(W)와 Key 4(E)의 조합을 Tab으로 설정했습니다. 기존 A인 Key 14에 Auto Shift를 할당했고 `Keymap saved.`를 확인했습니다.

이 사본의 `Build`는 `Saved keymap: config/corne.keymap`을 표시했습니다. `corne_left`와 `corne_right`가 모두 선택된 상태에서 `Build firmware`를 눌렀고, 두 대상이 `queued`(대기)로 표시됐습니다.

새로고침 뒤 이 사본에서도 Escape와 Auto Shift 키가 남아 있었습니다. `Download build.yaml` 링크로 빌드 대상 설정 파일을 받았습니다.

요청 약 2분 뒤에도 대기 상태와 `Waiting for build output…`만 보였습니다. 약 3분 뒤 다시 확인했을 때 빌드 `4d5b2654`와 두 대상 모두 `succeeded`로 표시됐습니다.

`Firmware` 영역의 두 다운로드 링크를 눌러 `corne_left-nice_nano_v2-zmk.uf2`와 `corne_right-nice_nano_v2-zmk.uf2`를 각각 받았습니다.

## 도움이 된 화면 요소

- 재할당과 콤보 모두 키보드 그림에서 물리 위치를 바로 고를 수 있었습니다. 콤보는 선택한 키 수를 표시해 트리거 선택 상태를 확인할 수 있었습니다.
- Auto Shift 카드는 원하는 동작을 일상적인 문장으로 설명했습니다. 짧게 누를 때와 길게 누를 때의 출력을 미리 보여 줬고, 생성 후 `Assign to a key` 버튼을 제공했습니다.
- 프로젝트 설정이 준비된 Corne에서는 보드와 쉴드 이름을 입력할 필요 없이 좌우 빌드 대상을 확인할 수 있었습니다.

## 발견한 문제와 개선 우선순위

1. **높음. 데모에서 빌드 가능한 프로젝트로 이어지는 안내를 추가합니다.**

   데모에서 `Build firmware`가 비활성인 이유는 `west.yml` 요구 문구로 표시됐습니다. 이 파일이 빌드에 필요한 프로젝트 설정이라는 설명과 다음 행동은 화면에서 찾기 어려웠습니다.

   바로 아래의 보드와 쉴드 추가 폼이 해결 단계처럼 보여 실제로 시도했습니다.

   `Open demo`와 `Build`에서 데모의 빌드 제한을 알리고, 빌드 가능한 예제나 프로젝트 가져오기로 연결하면 입문자가 다음 행동을 고르기 쉬울 것으로 판단합니다.

2. **높음. 프로젝트 목록에서 출처와 사본을 구별할 수 있게 합니다.**

   초기 Corne, 데모, 마운트에서 가져온 사본이 모두 `corne`로 표시됐습니다. 목록만 보면 어느 프로젝트를 열지 구별하기 어려워, 열린 뒤에 키맵 경로와 레이어 이름으로 판단했습니다.

   이름 옆에 `Demo`, 마운트 경로 등 출처나 사본 이름이 보이면 다른 프로젝트를 여는 실수를 줄일 수 있습니다.

3. **중간. 콤보 진입점과 출력 고르기를 앞에 둡니다.**

   `Combos`는 `Custom behaviors`를 연 뒤에 보였습니다. 콤보 폼은 `Result binding`과 `&kp ESC` 예시부터 보여 주고 `Choose a keycode`는 접혀 있었습니다.

   키맵 탭에서 콤보 메뉴로 바로 이동할 수 있고 키 선택 도구가 기본으로 열리면 Vial에서 익힌 방식으로 시작하기 쉽습니다.

4. **중간. 편집 중인 값과 저장된 값을 더 분명하게 표시합니다.**

   `ESCAPE`를 고른 직후 편집 칸만 바뀌었고 `Apply binding`을 눌러야 키 그림에 반영됐습니다. Auto Shift를 만든 직후에도 키 선택과 적용이 필요했습니다.

   `Apply binding` 가까이에 적용 전 상태와 저장 대상 파일을 표시하면 이미 저장했다고 오해할 가능성을 줄일 수 있습니다.

5. **중간. 빌드 대기와 완료 뒤 다음 단계를 안내합니다.**

   대기 중에는 제목 아래에 `queued`가 보이고 로그에는 `Waiting for build output…` 한 줄만 있었습니다. 완료 후에는 파일별 다운로드 링크가 나타났습니다.

   대기 중에도 화면이 계속 갱신된다는 안내를 보여 주고, 완료 화면에서 어떤 파일이 어느 쪽 키보드용인지 쉽게 읽을 수 있게 하면 다음 행동을 찾기 쉽습니다.

## 검증 한계

이 보고서는 한 가지 입문자 역할의 브라우저 사용 기록입니다. 실기기에 연결하거나 펌웨어를 플래싱하지 않았으므로 실제 키 입력과 길게 누르기 타이밍은 검증 범위 밖입니다.

GitHub 계정이나 저장소에 접근하지 않았습니다. 키맵 구문 검사와 빌드 결과는 이 테스트 환경에서 앱이 표시한 상태를 근거로 판단했습니다.
