# ZMK Keymap Builder 사용성 테스트 — 초보 (ux-b2)

- 역할: Vial 로 키 몇 개를 바꿔 본 적만 있는 ZMK 입문자. 코드는 읽지 못하며, "키를 누르고 팔레트에서 고르면 바로 적용"을 기대한다.
- 테스트 일자: 2026-12-26
- 앱 주소: http://localhost:18102

## 요약

과제 6개를 모두 끝냈고 좌우 펌웨어(`.uf2`)를 빌드해 받았다. 시작 화면의 안내 문구 덕분에 데모와 실제 프로젝트는 구분할 수 있었다. 다만 Vial 과 달리 팔레트에서 골라도 `Apply binding` 을 누르지 않으면 적용되지 않고, 다른 키를 누르면 선택이 말없이 사라진다. 키캡은 글자가 잘려 볼륨 올리기와 내리기가 똑같이 `C_VO…` 로 보이고, 레이어 키 `&mo 1`·`&mo 2` 는 숫자 `1`·`2` 로 보여 잘못 읽기 쉽다.

## 과제 결과

| 과제 | 결과 | 실제 관찰 |
|---|---|---|
| 1. 데모와 실제 프로젝트 구분, 빌드 가능한 쪽 열기 | 성공 | "The Corne demo is for practicing keymap editing. For firmware and board settings, open a ZMK project." 를 읽고 `Open corne · .` 를 골랐다. 버튼 이름의 `· .` 는 뜻을 알 수 없었다. |
| 2. lower 레이어에 화살표 | 성공 | H J K L 에는 이미 `LEFT`·`DOWN`·`UP`·`RIGHT` 가 있어 N M , . 에 지정했다. 처음에는 `Apply binding` 을 몰라 선택이 버려졌다. |
| 3. raise 레이어에 미디어 키, 일상어 검색 | 성공 | `volume`·`mute`·`play`·`pause`·`next` 는 검색된다. `sound`·`brightness`·`bri`·`볼륨` 은 "No matches. Enter a custom binding above." 가 나온다. 결과가 코드명뿐이라 고르기 어려웠다. |
| 4. 연속 지정으로 키 5개 | 성공 | `Quick assign` 을 쉽게 찾았고, 팔레트를 누를 때마다 저장되고 다음 키로 넘어갔다. |
| 5. 레이어 이름 변경 | 성공 | 키보드 아래에 접힌 `Layer settings` → `Display name` → `Rename layer` 로 바꿨다. |
| 6. 저장 확인과 빌드 | 성공 | 새로고침 후에도 내용이 유지됐다. 좌우 모두 `succeeded`, `.uf2` 두 개를 받았다. |

## 최종 키맵

- lower(`Arrows`): N M , . 위치(31~34번)에 `LEFT` `DOWN` `UP` `RIGHT` 추가. H J K L 의 기존 화살표는 그대로다.
- raise(`Media`): 14~18번에 `C_VOL_UP` `C_VOL_DN` `C_MUTE` `C_PP` `C_NEXT`.
- Quick assign 되돌리기 확인용으로 26번에 `Q` 를 넣었다가 `&trans` 로 복구했다.
- 데모 프로젝트의 Build 탭에 대상 `nice_nano_v2 corne_left` 1개를 추가해 둔 상태다(빌드는 하지 않았다).

Source 탭 발췌.

```
lower_layer { display-name = "Arrows";
...
   &bt BT_CLR &bt BT_SEL 0 &bt BT_SEL 1 &bt BT_SEL 2 &bt BT_SEL 3 &bt BT_SEL 4   &kp LEFT &kp DOWN &kp UP &kp RIGHT &trans &trans
   &kp LSHFT  &trans       &trans       &trans       &trans       &trans         &kp LEFT   &kp DOWN   &kp UP &kp RIGHT    &trans &trans

raise_layer { display-name = "Media";
...
   &kp LCTRL &kp C_VOL_UP   &kp C_VOL_DN &kp C_MUTE   &kp C_PP   &kp C_NEXT      &kp MINUS &kp EQUAL &kp LBKT  &kp RBKT &kp BSLH &kp GRAVE
   &kp LSHFT &trans   &trans &trans   &trans   &trans      &kp UNDER &kp PLUS  &kp LBRC  &kp RBRC &kp PIPE &kp TILDE
```

빌드 산출물: `corne_left-nice_nano_v2-zmk.uf2`(421,376 bytes), `corne_right-nice_nano_v2-zmk.uf2`(344,576 bytes).

## 수정이 필요한 부분

### B2-01. 적용하지 않은 선택이 경고 없이 버려진다
- 심각도: 높음 / 유형: 사용성
- 재현: lower 레이어에서 31번 키 선택 → 팔레트에서 `LEFT` 선택 → `Apply binding` 을 누르지 않고 32번 키 클릭.
- 기대: Vial 처럼 고르는 즉시 적용된다. 그렇지 않다면 최소한 버리기 전에 알려 준다.
- 실제: 고른 직후에는 "Pending change. Apply binding to save it to this keymap." 가 나오지만 키캡은 `▽` 그대로다. 다른 키를 누르면 선택이 사라지고, 31번으로 돌아오면 "Current binding is saved." 와 `&trans` 가 보인다.
- 재현 여부: 2회 재현.
- 제안: 팔레트 클릭 시 바로 적용하고 Undo 를 제공한다. 현재 방식을 유지한다면 키 이동 시 자동 적용하거나 확인을 받고, 키캡에 대기 중인 값을 표시한다.

### B2-02. 키캡 글자가 잘려 서로 다른 키가 똑같이 보인다
- 심각도: 높음 / 유형: 버그
- 재현: raise 레이어에 `C_VOL_UP`, `C_VOL_DN` 지정. 또는 lower 레이어의 왼쪽 홈로우 확인.
- 기대: 키캡만 보고 올리기·내리기·블루투스 번호를 구분할 수 있다.
- 실제: 두 볼륨 키가 모두 `C_VO…` 로 보인다. `BT_SEL 0`~`BT_SEL 4` 는 모두 `BT_SE…` 다. `C_MU…`, `C_NE…`, `COM…` 도 잘린다. 마우스를 올리면 전체 값이 나오지만 한눈에 검토할 수 없다.
- 재현 여부: 재현(여러 레이어, 새로고침 후에도 같음).
- 제안: `Vol+`, `Vol−`, `Mute`, `⏯`, `BT 1` 같은 짧은 표시명을 쓰고, 화살표는 `←↓↑→`, `COMMA` 는 `,` 로 표시한다.

### B2-03. 레이어 전환 키가 숫자 키처럼 보인다
- 심각도: 높음 / 유형: 사용성
- 재현: `default_layer` 의 38번, 41번 엄지 키 확인.
- 기대: "누르는 동안 Arrows 레이어" 처럼 레이어 키임을 알 수 있다.
- 실제: `&mo 1`, `&mo 2` 가 키캡에 `1`, `2` 로만 표시된다. 초보는 숫자 1·2 키로 읽는다. 그래서 새로 넣은 화살표를 어느 키로 켜는지 화면에서 알기 어려웠다.
- 재현 여부: 재현(새로고침 후에도 같음).
- 제안: `MO Arrows`, `MO Media` 처럼 동작과 레이어 이름을 함께 표시하고 색으로 구분한다.

### B2-04. 팔레트와 검색 결과가 코드명뿐이다
- 심각도: 중간 / 유형: 문구
- 재현: 키 선택 → `Find a keycode or behavior` 에 `volume` 입력. 또는 `Behaviors` 분류 클릭.
- 기대: "볼륨 올리기" 같은 설명이 있고, 대표 항목 하나가 먼저 보인다.
- 실제: `volume` 결과가 12개다(`C_VOL_UP`, `K_VOLUME_UP`, `K_VOL_UP`, `VOLU`, `C_VOLUME_UP`, `M_VOLU` 등). 어느 것을 골라야 하는지 알 수 없다. `Behaviors` 는 `&trans`, `&none`, `&mo 1`, `&tog 1`, `&lt 1 SPACE`, `&mt LSHFT A` 만 보여 뜻을 모르겠다. `▽` 의 뜻("아래 레이어 그대로")도 설명이 없다.
- 재현 여부: 재현.
- 제안: 항목마다 쉬운 설명을 붙이고(툴팁에 코드만 반복하지 않기), 같은 기능의 별칭은 하나로 묶는다.

### B2-05. Quick assign 은 바로 저장되는데 되돌리기가 없다
- 심각도: 중간 / 유형: 기능 부족
- 재현: `Quick assign` 켜기 → 키 선택 → 키보드로 `q` 입력.
- 기대: 실수하면 Undo 로 되돌린다.
- 실제: `&trans` 였던 키가 바로 `&kp Q` 로 저장된다. 화면에 Undo·Revert 버튼이 없어 원래 값을 기억해 `Behaviors` → `&trans` 로 직접 복구해야 했다. 지정 후에는 번호순으로 다음 키로 넘어가(18번 다음은 오른손 19번 `MINUS`) 한 번 더 누르면 기존 키를 덮어쓴다.
- 재현 여부: Undo 버튼 없음을 확인했다. 덮어쓰기는 다음 선택 위치만 확인했고 실제로 덮어쓰지는 않았다.
- 제안: Undo/Redo 를 추가하고 방금 바뀐 키와 이전 값을 알려 준다.

### B2-06. 데모에서도 펌웨어를 빌드할 수 있는 것처럼 보인다
- 심각도: 중간 / 유형: 사용성
- 재현: `Open demo` → `Build` 탭 → Board `nice_nano_v2`, Shield `corne_left` 입력 → `Add target`.
- 기대: 데모에서는 빌드할 수 없거나, 연습용이라는 안내가 Build 탭에도 있다.
- 실제: "Using the mounted west workspace." 가 나오고 `Build firmware` 버튼이 활성화된다. 시작 화면의 "For firmware and board settings, open a ZMK project." 와 어긋난다. 데모 화면의 표시는 제목 아래 작은 `Demo` 뿐이다.
- 재현 여부: 1회 관찰. 빌드 버튼은 누르지 않았으므로 눌렀을 때의 결과는 모른다.
- 제안: 데모의 Build 탭에 안내와 `Open a ZMK project` 버튼을 두고 빌드를 비활성화한다.

### B2-07. 레이어 이름 바꾸기를 찾기 어렵다
- 심각도: 낮음 / 유형: 사용성
- 재현: 레이어 탭을 더블클릭해 본다 → 아무 일도 없다 → 키보드 아래 `Layer settings` 를 편다.
- 기대: 탭을 더블클릭하거나 탭 옆 아이콘으로 바꾼다.
- 실제: 설정이 키보드 아래에 접혀 있고, 펼치면 버튼이 화면 아래로 밀려 잘린다. 레이어를 바꾸면 다시 접힌다.
- 재현 여부: 재현.
- 제안: 레이어 탭에서 바로 이름을 바꿀 수 있게 한다.

### B2-08. 일상어 검색이 일부만 된다
- 심각도: 낮음 / 유형: 기능 부족
- 재현: 검색창에 `sound`, `brightness`, `bri`, `볼륨` 입력.
- 기대: 관련 키가 나오거나 비슷한 단어를 안내한다.
- 실제: "No matches. Enter a custom binding above." 초보는 직접 binding 을 쓸 수 없다.
- 재현 여부: `sound`·`brightness`·`볼륨` 각 1회, `bri` 2회 관찰.
- 제안: 동의어(sound, brightness 등)를 검색 대상에 넣는다.

### B2-09. Quick assign 중에는 저장 완료 표시가 잘 보이지 않는다
- 심각도: 낮음 / 유형: 사용성
- 재현: `Quick assign` 으로 팔레트 항목 지정.
- 기대: 방금 지정한 키가 저장됐다는 표시가 보인다.
- 실제: `Apply binding` 방식에서는 탭 줄 오른쪽에 "Keymap saved." 가 보였지만, 연속 지정 중의 화면에는 보이지 않았다. 옆 패널의 "Current binding is saved." 는 이미 넘어간 다음 키에 대한 문구다.
- 재현 여부: 연속 지정 직후 화면에서 관찰. 잠깐 떴다가 사라졌는지는 확인하지 못했다.
- 제안: "Key 14 saved: C_VOL_UP" 처럼 남는 문구를 보여 준다.

### B2-10. 시작 화면의 프로젝트 버튼 이름이 암호 같다
- 심각도: 낮음 / 유형: 문구
- 재현: 첫 화면 확인.
- 실제: `Open corne · .`, 상단 선택 상자의 `corne · Mounted folder · .`. `.` 와 "Mounted folder", "Open local keymap" 의 차이를 모르겠다.
- 재현 여부: 재현.
- 제안: 루트 경로의 `.` 는 숨기고, "빌드 가능" 표시를 붙인다.

### B2-11. 펌웨어를 받은 뒤 굽는 방법 안내가 없다
- 심각도: 낮음 / 유형: 기능 부족
- 재현: 빌드 성공 화면 확인.
- 실제: "Download the firmware for each half, then flash each file to its matching half." 만 있다. 초보는 "flash" 방법(부트로더 진입, 파일 복사)을 모른다.
- 재현 여부: 1회 관찰.
- 제안: `.uf2` 를 굽는 짧은 단계 안내를 붙인다.

## 잘 된 점

- 시작 화면에서 데모는 연습용이고 펌웨어는 프로젝트를 열라고 분명히 알려 준다.
- 키보드 모양 배치가 실제 Corne 과 비슷해 H J K L 위치를 바로 찾았다.
- 대기 중 상태의 안내 문구가 눈에 띄는 색이고, `Navigation`·`Media` 분류로 원하는 키를 쉽게 찾았다.
- `volume`·`mute`·`play` 검색이 된다.
- `Quick assign` 은 버튼 이름과 설명("type or choose a palette entry to save and advance")만 보고 바로 쓸 수 있었다.
- 새로고침 후에도 저장 내용과 열었던 프로젝트가 유지된다.
- 빌드 중 좌우 진행 상태와 로그가 보이고, 끝나면 좌우를 구분한 다운로드 링크가 나온다. build target 도 자동으로 채워져 있다.

## 확인하지 못한 것

- 받은 펌웨어의 실기기 동작(키 입력, 미디어 키, 블루투스).
- 데모에서 `Build firmware` 를 눌렀을 때의 결과.
- 빌드 실패 시의 오류 안내.
- 적용 대기 중에 레이어나 탭을 바꿨을 때의 동작(키 이동만 확인했다).
- `Edit combos`, `Custom behaviors`, `Properties`, `Rotary encoders`, `Layouts`, GitHub 가져오기.
