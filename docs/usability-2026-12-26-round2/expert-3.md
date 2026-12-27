# ZMK Keymap Builder 사용자 테스트 보고 — ux2-e3 (고수)

- 역할: 여러 ZMK 키보드(Corne, Lily58, 자작 배열)를 관리하며 빌드 파이프라인과 west 에 익숙한 사용자. 효율과 실패 시 진단을 따진다.
- 테스트 일자: 2026-12-26
- 앱 주소: http://localhost:18109

## 요약

핵심 흐름(가져오기 → 키맵 편집 → 좌우 빌드 → UF2 내려받기)은 완주했고, 헤더 자동 include 와 빌드 전후의 Kconfig 경고는 유용했다.
다만 마우스·RGB 바인딩에 필요한 `.conf` 설정을 앱에서 고칠 방법이 없어, 빌드는 `succeeded` 로 끝나지만 해당 키는 동작하지 않을 펌웨어가 나온다. `&bl` 은 경고조차 없다.
존재하지 않는 keycode 가 저장되고 문법 검사도 통과한 뒤, 빌드에서 레이어·키 번호 없이 `line 40 (column 299)` 로만 실패한다.
수동 빌드 대상은 board·shield 만 받으며 snippet·cmake-args 를 넣을 수 없다.

## 과제 결과

| 과제 | 결과 | 실제 관찰 |
|---|---|---|
| 1. Corne 프로젝트, GitHub 가져오기·오류 안내 | 성공 | `Open corne · .` 로 열림. 템플릿 저장소 가져오기 성공(키맵 없음 → `Create a keymap to start assigning keys.`). 없는 브랜치, GitHub 이 아닌 URL, `/tree/main` URL 은 오류 표시 |
| 2. 58키 새 키맵, Lily58, JSON 가져오기 | 성공 | 58 입력 시 `Automatic · Lily58 (58)` 자동 선택. 상단 `Layouts` 는 미리보기 전용이고 적용은 Keymap 의 `Keyboard layout` 에서 한다. 정상 JSON 은 적용, 깨진 JSON·스키마 없는 JSON·40키 JSON 은 거부(기존 키맵 유지) |
| 3. 일괄 지정·Quick assign·Compose 로 3레이어 | 성공 | ⌘-클릭 다중 선택, `&mmv`·`&msc`·`&mkp`·`&rgb_ug`·`LC(LS(Z))` 지정 성공. Quick assign 은 방향키·F키 등을 말없이 무시 |
| 4. include·.conf 안내 | 부분 성공 | include 는 자동 추가. `.conf` 는 Build 탭과 빌드 결과에 이름만 안내하고 앱에서 설정 불가. `&bl` 은 안내 없음 |
| 5. 대상 추가, snippet·cmake-args, build.yaml, 실패 진단 | 부분 성공 | 대상 추가·build.yaml 내려받기 성공. snippet·cmake-args 입력란 없음. 없는 shield 는 로그에 원인이 나오지만 요약에는 없음 |
| 6. 정상 빌드, 좌우 펌웨어 | 성공(경고 있음) | 빌드 2회 사용. `corne_left-nice_nano_v2-zmk.uf2` 421,376 B, `corne_right-nice_nano_v2-zmk.uf2` 344,576 B |

## 최종 키맵

- default_layer: 원본 유지.
- lower_layer: 27~30 `&kp LS(N1)` `&kp A` `&kp ESC` `&kp LC(LS(Z))`, 31~34 `&rgb_ug RGB_BRI` `&rgb_ug RGB_BRD` `&bl BL_TOG` `&kp C_VOL_UP`. 27~29 는 Quick assign 동작 확인용 값이다.
- raise_layer: 14 `&mkp LCLK`, 15~18 `&mmv` 4방향, 26 `&rgb_ug RGB_TOG`, 27~30 `&msc` 4방향.

Source 탭 발췌(최종 상태).

```
#include <dt-bindings/zmk/backlight.h> /* Added by ZMK Keymap Builder */
#include <dt-bindings/zmk/rgb.h> /* Added by ZMK Keymap Builder */
#include <dt-bindings/zmk/pointing.h> /* Added by ZMK Keymap Builder */
...
   &kp LSHFT  &trans       &kp LS(N1)       &kp A       &kp ESC       &kp LC(LS(Z))         &rgb_ug RGB_BRI   &rgb_ug RGB_BRD   &bl BL_TOG &kp C_VOL_UP    &trans &trans
...
   &kp LCTRL &mkp LCLK   &mmv MOVE_LEFT &mmv MOVE_DOWN   &mmv MOVE_UP   &mmv MOVE_RIGHT      &kp MINUS &kp EQUAL &kp LBKT  &kp RBKT &kp BSLH &kp GRAVE
   &kp LSHFT &rgb_ug RGB_TOG   &msc SCRL_LEFT &msc SCRL_DOWN   &msc SCRL_UP   &msc SCRL_RIGHT      &kp UNDER &kp PLUS  &kp LBRC  &kp RBRC &kp PIPE &kp TILDE
```

## 수정이 필요한 부분

### E3-01 필요한 Kconfig 를 앱에서 설정할 수 없어, 동작하지 않을 펌웨어가 `succeeded` 로 나온다
- 심각도: 높음 / 유형: 기능 부족
- 재현 단계: Corne raise_layer 에 `&mmv MOVE_LEFT`, `&rgb_ug RGB_TOG` 지정 → Build 탭 → `Build firmware`.
- 기대 결과: `.conf` 에 `CONFIG_ZMK_POINTING=y`, `CONFIG_ZMK_RGB_UNDERGLOW=y` 를 추가하는 버튼이나 편집기. 최소한 결과 상태가 성공과 구분된다.
- 실제 결과: 빌드 전 `Keymap features require CONFIG_ZMK_POINTING=y, CONFIG_ZMK_RGB_UNDERGLOW=y. Check your board’s .conf and hardware support.` 빌드 후 좌우 모두 `succeeded` + `Keymap features may be unavailable on this target. Effective Kconfig is missing ...`. 화면에서 `.conf` 를 열거나 고치는 곳을 찾지 못했다(Source 는 `.keymap` 전용). 바인딩을 지정하는 순간에는 `Keymap saved.` 만 뜬다.
- 재현 여부: 좌우 두 대상에서 동일. 실기기 동작은 확인하지 않았다.
- 원인: 감지와 경고만 있다. `server/source_tools.py:15`, `server/builds.py:209`, `web/builder.js:926`.
- 제안: `Add to <shield>.conf` 버튼, 바인딩 지정 시점 안내, 결과 상태 `succeeded with warnings`.

### E3-02 `&bl` 처럼 설정이 필요한 다른 behavior 는 경고가 없다
- 심각도: 높음 / 유형: 버그
- 재현 단계: lower_layer 33 에 `&bl BL_TOG` 지정 → 빌드.
- 기대 결과: backlight Kconfig(와 하드웨어 노드) 필요 안내.
- 실제 결과: `backlight.h` 는 자동 include 되지만 경고 문구에는 POINTING·RGB_UNDERGLOW 만 나오고 빌드는 `succeeded`.
- 재현 여부: Build 탭 안내와 좌우 빌드 결과에서 모두 누락.
- 원인: `server/source_tools.py:15-18` 의 `FEATURES` 에 두 항목만 있다.
- 제안: backlight, ext_power, soft_off, studio_unlock 등을 목록에 추가한다(뒤의 세 가지는 직접 시험하지 않았다).

### E3-03 없는 keycode 가 저장되고, 빌드 실패 로그로는 어느 키인지 찾기 어렵다
- 심각도: 높음 / 유형: 버그
- 재현 단계: 키에 `&kp NOTAKEY` 입력 후 Enter → Source 의 `Check syntax` → 빌드.
- 기대 결과: 저장 시점에 거부하거나 경고. 빌드 실패 시 `lower_layer, key 36` 안내.
- 실제 결과: `Keymap saved.`, `Devicetree syntax check passed.`. 빌드는 `devicetree error: .../config/corne.keymap:40 (column 299): parse error: expected number or parenthesized expression`. 대상 요약은 `west exited with status 1. See the build log.` 뿐이다. 12개 바인딩이 한 줄에 있어 column 299 를 직접 세어야 한다.
- 재현 여부: 저장 허용은 `&kp NOTAKEY`, `&kp ENTERR` 두 번. 빌드 실패는 1회.
- 원인: `server/keymap.py:205-228` 은 인자 개수와 레이어 번호만 검사한다. 오류 문구는 `server/builds.py:37`.
- 제안: keycode 카탈로그와 `#define` 목록으로 미지의 이름을 경고한다. 로그의 line/column 을 레이어·키로 변환해 결과 카드에 표시한다. (`&mo 7` 은 `&mo targets layer 7, but only layers 0–2 exist.` 로 잘 막는다.)

### E3-04 수동 대상에 snippet·cmake-args 를 넣을 수 없고 build.yaml 에 반영되지 않는다
- 심각도: 중간 / 유형: 기능 부족
- 재현 단계: Build 탭 → Board·Shield 입력 → `Add target` → `Download build.yaml`.
- 기대 결과: snippet, cmake-args, artifact-name 입력. 내려받은 파일에 추가 대상 포함.
- 실제 결과: 입력란은 Board, Shield 둘뿐. 추가 후 받은 파일도 원본 그대로 `board: [nice_nano_v2]` / `shield: [corne_left, corne_right]`.
- 재현 여부: 대상 추가 전후 두 번 내려받아 동일.
- 원인: `web/builder.js:939-948`(입력 두 개), `server/app.py:141-145`(원본 파일 전달). 빌더는 값이 있으면 처리한다(`server/builds.py:50`, `:197`).
- 제안: "고급" 접기에 snippet·cmake-args 를 두고, 현재 대상 목록으로 build.yaml 을 생성하는 선택지를 준다.

### E3-05 빌드 실패 원인이 요약에 없고 전체 로그에서 찾아야 한다
- 심각도: 중간 / 유형: 사용성
- 재현 단계: Shield `corne_middle` 대상을 추가해 빌드.
- 기대 결과: 대상 카드에 `No shield named 'corne_middle' found` 표시, 대상별 로그.
- 실제 결과: 카드는 `west exited with status 1. See the build log.`. 로그는 모든 대상이 한 상자에 이어지며, shield 오류 뒤에 200줄 안팎의 shield 목록이 붙고 마지막은 긴 cmake 명령이다.
- 재현 여부: 1회 관찰.
- 원인: `server/builds.py:37`.
- 제안: `No shield named`, `devicetree error:`, `undefined reference` 등의 첫 줄을 뽑아 카드에 보이고 로그의 해당 위치로 이동한다.

### E3-06 키캡이 잘려 방향·명령을 구분할 수 없다
- 심각도: 중간 / 유형: 사용성
- 재현 단계: raise_layer 15~18 에 `&mmv` 4방향, 27~30 에 `&msc` 4방향 지정.
- 기대 결과: `↑ ↓ ← →` 같은 구분 가능한 표시.
- 실제 결과: 네 키가 모두 `MOVE… / MMV`, 네 키가 `SCRL… / MSC`, RGB 는 `RGB_…`. 마우스를 올려야(title) 알 수 있다. `Left …`, `Right …`, `LC(LS…` 도 잘린다(폭 1770px 데스크톱 화면에서도).
- 재현 여부: 재현됨(두 레이어).
- 원인: `web/builder.css:176` 의 `text-overflow: ellipsis`, 짧은 표시명 부재.
- 제안: `MOVE_*`, `SCRL_*`, `RGB_*`, 보조키에 짧은 기호 라벨.

### E3-07 Quick assign 이 방향키·F키·기호 키를 말없이 무시한다
- 심각도: 중간 / 유형: 사용성
- 재현 단계: `Quick assign` 켜기 → 키 선택 → `F1`, `ArrowLeft`, `Home`, `-`, `[`, `` ` `` 입력.
- 기대 결과: 지정되거나, 지원하지 않는다는 안내.
- 실제 결과: 값도 커서도 그대로이고 메시지가 없다. 문자·숫자·Space·Enter·Esc·Backspace 만 동작한다. 안내 문구는 `Select a key, then type or choose a palette entry to save and advance.`
- 재현 여부: 두 번 재현.
- 원인: `web/builder.js:396-409` 의 변환표.
- 제안: `event.code` 전체를 ZMK keycode 로 매핑하고, 매핑 실패는 안내한다.

### E3-08 Compose 로 여러 키를 지정할 때 클릭이 많다
- 심각도: 중간 / 유형: 사용성
- 재현 단계: 마우스 이동 4방향을 Compose 로 지정.
- 기대 결과: 직전 behavior 유지, 한 번에 저장.
- 실제 결과(조작 횟수).
  - `&mmv` 한 키: 키 선택 → Behavior 선택 → Command 선택 → `Use this binding` → `Apply binding`(첫 키는 Compose 펼치기 추가). 4방향이면 약 21회.
  - `LC(LS(Z))`: 키, 펼치기, Ctrl, Shift, 검색 입력, Z 선택, Use, Apply 로 8회.
  - 키를 바꾸면 Behavior 가 `Key press` 로 초기화된다.
  - ZMK binding 칸에 직접 입력하고 Enter 치는 편이 3회로 훨씬 빠르다.
- 재현 여부: 재현됨.
- 원인: `web/builder.js:814` 의 `key` 에 선택 키가 들어 있어 선택이 바뀌면 컴포넌트가 새로 만들어진다.
- 제안: 마지막 behavior 기억, `Use this binding` 에서 바로 저장하는 선택지.

### E3-09 가져온 JSON 배열과 중복 프로젝트를 정리할 방법이 없다
- 심각도: 중간 / 유형: 기능 부족
- 재현 단계: (a) Lily58 키맵에 JSON 배열 가져오기 → 새로고침. (b) 같은 GitHub URL 을 다시 가져오기.
- 기대 결과: 배열 삭제 버튼, 중복 가져오기 확인, 프로젝트 삭제.
- 실제 결과: (a) 새로고침 뒤 `Automatic · LAYOUT · JSON` 이 되어 Automatic 이 Lily58 대신 JSON 을 고른다. 항목 이름은 `keyboard_name` 없이 `LAYOUT · JSON` 이다. 삭제 버튼은 찾지 못했다. (b) 확인 없이 `… · Copy f10885` 가 생기며 프로젝트 삭제 버튼이 없다.
- 재현 여부: (a)(b) 각 1회 관찰, 코드로 확인.
- 원인: `web/keyboard-layout.mjs:23-26`(가져온 배열 우선), `web/builder.js:87`.
- 제안: 배열 삭제·이름 표시, 같은 저장소는 기존 프로젝트 열기 제안.

### E3-10 GitHub 가져오기 오류에 서버 내부 경로와 git 원문이 그대로 나온다
- 심각도: 낮음 / 유형: 문구
- 재현 단계: Branch 에 `no-such-branch-xyz`.
- 기대 결과: `Branch "no-such-branch-xyz" not found.`
- 실제 결과: `GitHub import failed: Cloning into '/data/projects/.import-ec31…/source'... warning: Could not find remote branch no-such-branch-xyz to clone. fatal: ...`
- 재현 여부: 1회 관찰.
- 원인: `server/app.py:211`(stderr 끝 800자 전달).

### E3-11 배열 JSON 오류 문구가 원인을 알려 주지 않는다
- 심각도: 낮음 / 유형: 문구
- 실제 결과: 스키마가 다른 JSON(`{"foo":1}`) → `Layout Custom layout must contain 1 to 256 keys.` 40키 → `The JSON key count must match a keymap layer.`(양쪽 개수 미표시). 깨진 JSON → 브라우저의 `Unexpected token ']', ... is not valid JSON`.
- 재현 여부: 각 1회.
- 원인: `server/physical_layouts.py:34`, `server/app.py:277`.
- 제안: `QMK info.json 의 layouts.<name>.layout 이 필요합니다`, `JSON 40키, 키맵 58키` 형태.

### E3-12 Add target 의 placeholder 가 입력된 값처럼 보인다
- 심각도: 낮음 / 유형: 사용성
- 재현 단계: Shield 만 입력하고 `Add target`.
- 실제 결과: Board 칸의 `nice_nano_v2` 는 placeholder 라 추가되지 않고 브라우저 툴팁 `이 입력란을 작성하세요.` 가 뜬다. 바로 아래 `Settings reset board` 는 같은 글자가 실제 값이라 더 헷갈린다.
- 재현 여부: 두 번 재현.
- 원인: `web/builder.js:944-945`.
- 제안: 프로젝트의 board 를 기본값으로 채운다.

## 잘 된 점

- `&mmv`, `&msc`, `&rgb_ug`, `&bl` 지정 시 필요한 헤더가 표식 주석과 함께 자동 include 된다.
- 빌드 전 안내에 더해 대상별 실제 `.config` 를 검사해 누락을 알려 준다(POINTING·RGB 한정).
- 원본 키맵의 주석과 구조가 유지된 채 바뀐 바인딩만 갱신된다.
- 다중 선택 표시(`4 selected on raise_layer`), 미적용 변경 안내(`Pending change. Apply binding to save it`), 버릴 때의 확인창이 분명하다.
- JSON 가져오기 실패 시 기존 배열과 키맵이 그대로다.
- 없는 shield 는 로그에 사용 가능한 shield 목록까지 남는다.
- 좌우 구분(`Left half`, `Right half`)과 파일명이 명확하다.

## 확인하지 못한 것

- 실기기 플래시와 마우스·RGB·backlight 동작.
- `.conf` 를 앱 밖에서 고친 뒤의 빌드.
- snippet·cmake-args 가 적힌 build.yaml 프로젝트의 빌드(화면에서 만들 수 없었다).
- Settings reset 대상 빌드, Custom behaviors·Combos 편집, Rotary encoders.
- 58키 키맵(GitHub 템플릿 프로젝트)의 빌드.
- 세 번째 빌드는 사용하지 않았다.
