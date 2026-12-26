# ZMK Keymap Builder 사용자 테스트 — 고수 (ux-e3)

- 역할. 여러 ZMK 키보드(Corne, Lily58, 자작 배열)를 관리하며 빌드 파이프라인과 west 에 익숙한 사용자.
- 테스트 일자. 2026-12-26
- 앱 주소. http://localhost:18109
- 빌드 횟수. 2회(허용 3회). 1회는 일부러 실패, 1회는 좌우 정상 빌드.

## 요약

가져오기, 새 키맵, 레이아웃 적용, 다중 선택, Quick assign, 빌드와 내려받기까지 과제 흐름은 모두 끝까지 갔다. 그러나 `&mmv`·`&msc`·`&mkp`·`&rgb_ug` 를 넣으면 앱이 헤더만 자동 추가하고 `.conf` 설정은 알려 주지 않는다. 그 상태로 빌드가 `succeeded` 가 되는데, 빌드 로그의 컴파일 목록에는 마우스·RGB 드라이버가 없어 해당 키가 동작하지 않는 펌웨어가 나온 것으로 판단한다(실기기 미확인). 그 밖에 `build.yaml` 내려받기에 직접 추가한 대상이 빠지고, snippet·cmake-args 입력란이 없으며, 빌드 실패 원인이 화면 요약에 나오지 않는다.

## 과제 결과

| 과제 | 결과 | 실제 관찰 |
|---|---|---|
| 1. Corne 열기, GitHub 템플릿 가져오기·오류 안내 | 성공 | `Open corne · .` 로 열림. 템플릿 가져오기 성공(대상 0개). 잘못된 URL 은 안내 문구, 없는 브랜치는 git stderr 원문 노출. 같은 저장소를 다시 가져오면 경고 없이 중복 프로젝트가 생김 |
| 2. 58키 새 키맵, Lily58, 자작 JSON | 성공 | Lily58 적용과 정상 JSON 가져오기 성공, 새로고침 후 유지. 깨진 JSON·형식 오류·좌표 타입 오류·40키 JSON 은 모두 거부됨 |
| 3. 다중 선택·Quick assign·Compose 로 3레이어 | 성공 | 5키 일괄 지정, 팔레트 F1~F5 연속 지정, `LC(LS(T))` 조합, 마우스·RGB 지정 가능. Compose 는 클릭 수가 많음 |
| 4. include·.conf 안내 | 부분 성공 | include 는 자동 추가. `.conf`/Kconfig 안내는 없음 |
| 5. 빌드 대상·snippet·cmake-args·build.yaml·실패 진단 | 부분 성공 | 대상 직접 추가와 실패 로그 확인 가능. snippet·cmake-args 입력 불가, 직접 추가한 대상은 build.yaml 에 없음 |
| 6. 정상 빌드와 좌우 펌웨어 | 부분 성공 | 빌드·내려받기 성공. `corne_left-nice_nano_v2-zmk.uf2` 421,376 B, `corne_right-nice_nano_v2-zmk.uf2` 344,576 B. 마우스·RGB 기능은 빠진 것으로 판단(E3-01) |

## 최종 키맵

`config/corne.keymap`, 3레이어(42키). Source 탭 발췌.

```
#include <dt-bindings/zmk/rgb.h> /* Added by ZMK Keymap Builder */
#include <dt-bindings/zmk/pointing.h> /* Added by ZMK Keymap Builder */
...
lower_layer
   &kp TAB    &kp F1 ... &kp F5   &kp N6 &kp N7 &kp N8 &kp N9 &kp N0 &kp BSPC
   &bt BT_CLR &bt BT_SEL 0 ... 4  &kp LEFT &kp DOWN &kp UP &kp RIGHT &kp LC(LS(T)) &mkp LCLK
   &kp LSHFT  &trans ...          &mmv MOVE_LEFT &mmv MOVE_DOWN &mmv MOVE_UP &mmv MOVE_RIGHT &msc SCRL_DOWN &msc SCRL_UP
raise_layer
   (기호 열은 기존 유지)
   &rgb_ug RGB_TOG &rgb_ug RGB_EFF &trans ...
```

`default_layer` 는 기존 그대로다. Lily58 연습용 키맵(`config/lily.keymap`, 템플릿 사본)은 58개 `&none` 이다.

## 수정이 필요한 부분

### E3-01. Kconfig 가 필요한 바인딩을 경고 없이 빌드해 동작하지 않는 키가 생김
- 심각도. 치명 / 유형. 버그·기능 부족
- 재현. Corne 프로젝트 → Compose 에서 `Mouse movement`, `Mouse scroll`, `Mouse button`, `RGB underglow` 지정 → Build → Build firmware.
- 기대. 필요한 `CONFIG_ZMK_POINTING=y`, `CONFIG_ZMK_RGB_UNDERGLOW=y` 를 알려 주거나, `.conf` 에 추가할 수 있게 하거나, 빌드 전·후에 경고.
- 실제. 화면에 `.conf`·`CONFIG_` 문구가 없다. 빌드는 `succeeded`, "Download the firmware for each half, then flash each file to its matching half." 로 안내한다.
  - 빌드 로그의 병합 설정은 `zmk/app/prj.conf` 와 `corne_left.conf`/`corne_right.conf` 뿐이다.
  - 컴파일된 `behaviors/*.c` 목록에 `behavior_rgb_underglow.c`, `behavior_mouse_key_press.c` 등 마우스·RGB 소스가 없다.
- 재현 여부. 빌드 1회 관찰. 실기기 동작은 확인하지 못했다.
- 원인. `server/source_tools.py:8` 의 `HEADERS` 와 `:31` `manage_includes` 는 include 만 다룬다(`server/app.py:349` 에서 저장 때 호출). `server/`·`web/` 에 `.conf`/`CONFIG_` 를 다루는 코드는 찾지 못했다.
- 제안. 헤더 표에 Kconfig 심볼을 함께 두고, 저장 시 `.conf` 누락을 배너로 알리며 "설정 추가" 버튼을 제공한다. Build 화면에서도 같은 검사를 한다.

### E3-02. `Download build.yaml` 에 직접 추가한 대상이 빠지고, 새로고침하면 대상이 사라짐
- 심각도. 높음 / 유형. 버그
- 재현. Build → Shield `corne_lefty` 로 `Add target` → `Download build.yaml`. 이어서 새로고침.
- 기대. 화면의 대상 목록이 반영되거나, "저장되지 않는 임시 대상"이라고 표시.
- 실제. 파일 내용은 `board: [nice_nano_v2]` / `shield: [corne_left, corne_right]` 뿐이다. 새로고침 후 추가한 대상은 없어진다. 반면 `Add reset firmware` 는 `build.yaml` 에 저장한다고 코드에 되어 있어 동작이 서로 다르다.
- 재현 여부. 재현함(내려받기 1회, 새로고침 1회, 코드로 확인).
- 원인. `web/builder.js:888-892` 는 대상을 `manual` 상태에만 넣고 `:256` 에서 초기화한다. `server/app.py:134` 는 디스크의 파일을 그대로 보낸다.
- 제안. 직접 추가한 대상을 `build.yaml` 의 `include` 에 저장하거나, 화면 목록으로 `build.yaml` 을 생성한다.

### E3-03. snippet·cmake-args·artifact-name 을 화면에서 입력할 수 없음
- 심각도. 중간 / 유형. 기능 부족
- 재현. Build 화면의 대상 추가 폼 확인.
- 기대. Board, Shield 외에 snippet(`studio-rpc-usb-uart` 등), cmake-args 입력.
- 실제. `Board`, `Shield` 두 칸뿐이다. 서버는 `build.yaml` 에서 읽은 값은 지원한다(`server/builds.py:40`, `:174-184`). ZMK Studio 빌드를 하려면 파일을 직접 고쳐야 한다.
- 재현 여부. 재현함.
- 제안. "고급" 접기 영역에 세 입력란을 추가하고 `build.yaml` 에 저장한다.

### E3-04. 빌드 실패 요약에 원인이 없고 로그에서 직접 찾아야 함
- 심각도. 중간 / 유형. 사용성
- 재현. 없는 shield `corne_lefty` 만 선택해 빌드.
- 기대. "No shield named 'corne_lefty' found" 가 대상 옆에 표시.
- 실제. "west exited with status 1. See the build log." 만 나온다. 로그는 221줄이고 원인은 15번째 줄이며 그 뒤로 shield 전체 목록이 이어진다. 로그 창은 맨 위에서 열리고, 긴 줄은 가로 스크롤이 필요하다. 로그 내려받기·검색·오류 줄 이동은 없다. 이번에는 원인이 앞쪽이라 바로 보였지만, 컴파일 오류는 뒤쪽에 있을 것이다.
- 재현 여부. 1회(빌드 횟수 제한).
- 원인. `server/builds.py:27` 의 고정 문구, `web/builder.js:938` 의 단순 `<pre>`.
- 제안. `error:`, `FATAL`, `No shield named`, devicetree 오류 줄을 뽑아 요약에 표시하고 해당 줄로 이동·강조한다.

### E3-05. `Use this binding` 만 누르고 다른 키를 고르면 조합한 값이 사라짐
- 심각도. 중간 / 유형. 사용성
- 재현. Quick assign 끔 → 키 선택 → Compose 에서 값 구성 → `Use this binding` → 다른 키 클릭 → 원래 키 클릭.
- 기대. 바로 저장되거나, 미적용 상태를 알리고 이동 전에 확인.
- 실제. `&tog 0` 이 아무 안내 없이 버려지고 `&kp ESC` 로 돌아온다. `Apply binding` 버튼은 패널 위쪽에 있어, Compose 를 쓰는 동안 화면 밖으로 밀린다. Quick assign 을 켜면 같은 버튼이 즉시 저장하므로 같은 문구가 두 가지로 동작한다.
- 재현 여부. 2회 재현.
- 원인. `web/builder.js:315-323` `selectKey` 가 `binding` 초안을 덮어쓴다. `web/binding-tools.js:61`, `web/builder.js:769`.
- 제안. `Use this binding` 을 `Apply` 로 통일해 바로 저장하거나, 버튼 옆에 `Apply binding` 을 두고 조합 결과를 미리 보여 준다.

### E3-06. 키캡 라벨로는 레이어 키와 여러 behavior 를 구분할 수 없음
- 심각도. 중간 / 유형. 사용성
- 재현. Corne `default_layer`, `lower_layer`, `raise_layer` 확인.
- 기대. `MO 1`, `BT 0`, `RGB TOG` 처럼 종류가 보임.
- 실제. `&mo 1`, `&mo 2` 는 `1`, `2` 로만 표시된다(`&to`·`&tog`·`&sl` 도 코드상 같음). `&bt BT_SEL 0~4` 는 다섯 키 모두 `BT_SE...`, `&rgb_ug ...` 는 `RGB_...` 로 잘린다. `LC(LS(T))` 는 `LC(LS...` 다. 마우스를 올리면 title 로 전체 값은 볼 수 있다.
- 재현 여부. 재현함.
- 원인. `web/builder.js:45-49` `displayBinding` 이 behavior 이름을 버리고, `web/builder.css:175` 가 말줄임한다.
- 제안. behavior 약어를 작은 윗줄로, 인자를 아랫줄로 나눠 표시한다.

### E3-07. 같은 저장소를 다시 가져오면 중복 프로젝트가 생기고 지울 수 없음
- 심각도. 중간 / 유형. 기능 부족
- 재현. 템플릿 URL 로 `Import project` 를 두 번 실행.
- 기대. "이미 가져온 저장소" 안내, 열기·갱신 선택, 삭제 기능.
- 실제. 프로젝트 목록에 `... · Copy b25a8b`, `... · Copy 3402e4` 두 개가 남는다. 삭제·이름 변경 UI 는 찾지 못했다.
- 재현 여부. 재현함.
- 원인. `server/app.py:242` 가 항상 새 ID 를 만든다. `:61-67` 에 DELETE 처리가 없다. `web/builder.js:74`.
- 제안. 저장소+브랜치 중복 검사와 프로젝트 삭제를 추가한다.

### E3-08. Compose 로 마우스·RGB 키를 연속 지정할 때 클릭이 많음
- 심각도. 낮음 / 유형. 사용성
- 실제. Quick assign 을 켜도 마우스 이동 4키에 키마다 behavior 선택, command 선택, `Use this binding` 이 필요했다. 레이어를 바꾸면 Compose 가 다시 접힌다. 다중 선택은 같은 값만 넣을 수 있어 방향 4키에는 쓸 수 없다. 또 Compose 안의 키 선택기와 아래 `Find a keycode or behavior` 팔레트가 거의 같은 모양으로 겹쳐 있다.
- 비교. Function 팔레트는 F1~F5 를 클릭 5번에 끝냈다.
- 제안. 마우스·RGB·BT 명령을 팔레트 카테고리의 원클릭 항목으로 제공한다.

### E3-09. 가져오기 실패 시 git 원문과 서버 내부 경로가 그대로 노출됨
- 심각도. 낮음 / 유형. 문구
- 재현. Branch `no-such-branch-e3` 로 가져오기.
- 실제. "GitHub import failed: Cloning into '/data/projects/.import-76b3818e.../source'... warning: Could not find remote branch no-such-branch-e3 to clone. fatal: ..."
- 원인. `server/app.py:204`.
- 제안. "브랜치 또는 태그 'x' 를 찾을 수 없습니다" 로 바꾸고 원문은 접어 둔다.

### E3-10. 레이아웃 JSON 오류 문구가 부족함
- 심각도. 낮음 / 유형. 문구
- 실제. 깨진 파일은 "Unexpected end of JSON input"(파일 이름·설명 없음), 키 수 불일치는 "The JSON key count must match a keymap layer."(JSON 40키, 레이어 58키라는 수치 없음). 가져온 배열은 `keyboard_name` 대신 `LAYOUT · JSON` 으로 표시된다.
- 원인. `web/builder.js:605`, `server/app.py:270`.
- 제안. 두 숫자를 함께 표시하고 `keyboard_name` 을 이름에 쓴다.

### E3-11. `Manage binding includes` 가 결과를 알려 주지 않음
- 심각도. 낮음 / 유형. 사용성
- 실제. 누락이 없는 상태에서 눌렀을 때 패널이 열리지 않고 상태 문구도 "Keymap saved." 뿐이라 무엇을 했는지 알 수 없다. 버튼 이름은 관리 화면이 열릴 것처럼 읽힌다. 자동 추가 include 는 파일 맨 위(저작권 주석 앞)에 들어간다.
- 재현 여부. 1회 관찰.
- 원인. `server/app.py:343-344`, `server/source_tools.py:31`.
- 제안. "추가 N개 / 제거 M개" 를 알려 준다.

## 잘 된 점

- 마우스·RGB 바인딩을 넣으면 `rgb.h`, `pointing.h` include 가 표식과 함께 자동 추가된다.
- ⌘/Ctrl 클릭 다중 선택과 일괄 지정이 빠르고 "Saved changes to 5 selected keys." 로 결과를 알려 준다.
- Quick assign 은 저장 후 다음 키로 넘어가며 타이핑과 팔레트 모두 지원한다.
- Lily58 물리 배열 표시가 읽기 좋고, 가져온 JSON 배열은 새로고침 후에도 유지된다.
- 잘못된 JSON 네 종류를 모두 거부하고 기존 배열을 유지한다.
- 빌드 이력, 좌우 구분 표시, 대상별 내려받기, 파일명이 명확하다. 실행한 `west build` 명령 전체가 로그 첫 줄에 있어 재현하기 좋다.

## 확인하지 못한 것

- 실기기 플래시와 실제 마우스·RGB·BT 동작.
- `.conf` 를 추가한 상태의 빌드(화면에서 편집할 방법이 없었다).
- snippet·cmake-args 가 있는 `build.yaml` 의 빌드, `Add reset firmware`.
- Combos, Custom behaviors, encoder, Paste keymap, Mounted folder 입력.
- 다른 보드·자작 shield(west 모듈)의 빌드. 자작 배열은 표시용 JSON 만 확인했다.
