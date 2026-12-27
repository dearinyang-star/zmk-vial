# ZMK Keymap Builder 사용자 테스트 — 초보 1 (ux2-b1)

- 역할: 첫 스플릿 키보드(Corne)를 막 산 사무직 사용자. 프로그래밍·펌웨어·ZMK·GitHub·"레이어"를 모른다.
- 테스트 일자: 2026-12-26
- 앱 주소: http://localhost:18101

## 요약

키맵 열기, Tab→Esc 변경, 저장, 펌웨어 빌드와 다운로드는 도움 없이 성공했다.
가장 큰 장벽은 한/영 키다. "한영", "hangul", "korean" 검색이 모두 "No matches"이고, "lang"으로 찾아야 20여 개의 코드가 설명 없이 나온다.
실행 취소 수단이 없어 잘못 바꾼 키는 원래 값을 외워서 다시 넣어야 한다.
`MO 1` 같은 레이어 키의 뜻과 `.uf2` 파일을 키보드에 넣는 방법도 화면이 알려 주지 않는다.

## 과제 결과

| 과제 | 결과 | 실제 관찰 |
|---|---|---|
| 1. 내 Corne 키맵 열기 | 성공 | 첫 화면의 "Ready-to-import folders" 아래 `Open corne · .` 버튼 한 번으로 열렸다. 버튼 이름 끝의 `· .`은 뜻을 알 수 없었다. |
| 2. Tab → Esc | 성공 | 키 클릭 → `esc` 검색 → `ESC` → `Apply binding`. 후보가 `ESC`, `ESCAPE`, `C_MENU_ESCAPE`, `C_MENU_ESC` 4개라 어느 것이 맞는지 망설였다. |
| 3. 엄지 키에 한/영 | 부분 성공 | `lang` 검색으로 `LANG_HANGEUL`을 찾아 42번 키에 저장했다. 한글·영문 단어 검색은 실패했고, Windows/Mac 중 무엇을 골라야 하는지는 화면만으로 알 수 없었다. 실기기 동작은 확인하지 못했다. |
| 4. 숫자 입력 방법 알아내기 | 부분 성공 | `lower_layer` 탭을 눌러 보고 1~0을 찾았다. 38번 키 `MO 1`을 "누르고 있어야" 한다는 안내는 없었다. |
| 5. 실수로 바꾼 키 되돌리기 | 실패(실행 취소 없음) | 2번 키를 Q→B로 바꾼 뒤 취소 버튼을 찾지 못했고 ⌘Z도 반응이 없었다. Q를 기억해서 직접 다시 지정했다. |
| 6. 저장 확인·펌웨어 받기 | 성공(후속 안내 부족) | 새로고침 후에도 변경이 유지됐다. 빌드 성공 후 좌우 `.uf2` 2개를 받았다. 안내는 "flash each file to its matching half" 한 줄뿐이다. |

## 최종 키맵

`default_layer` 변경은 두 곳이다.

- 1번 키: `&kp TAB` → `&kp ESC`
- 42번 키(오른쪽 바깥 엄지): `&kp RALT` → `&kp LANG_HANGEUL`
- 2번 키는 실수 재현 후 `&kp Q`로 복구했다.

Source 탭 발췌.

```
   &kp ESC   &kp Q &kp W &kp E &kp R &kp T   &kp Y &kp U  &kp I     &kp O   &kp P    &kp BSPC
   &kp LCTRL &kp A &kp S &kp D &kp F &kp G   &kp H &kp J  &kp K     &kp L   &kp SEMI &kp SQT
   &kp LSHFT &kp Z &kp X &kp C &kp V &kp B   &kp N &kp M  &kp COMMA &kp DOT &kp FSLH &kp ESC
                  &kp LGUI &mo 1 &kp SPACE   &kp RET &mo 2 &kp LANG_HANGEUL
```

받은 파일: `corne_left-nice_nano_v2-zmk.uf2`(421,376 B), `corne_right-nice_nano_v2-zmk.uf2`(344,576 B).

## 수정이 필요한 부분

### B1-01 — 한/영 키를 화면에서 찾고 고를 수 없다
- 심각도: 높음 / 유형: 기능 부족·사용성
- 재현: 엄지 키 선택 → `Find a keycode or behavior`에 `한영`, `hangul`, `korean` 입력.
- 기대: 한/영 전환 키가 검색되고, Windows/Mac에서 무엇을 써야 하는지 짧은 설명이 보인다.
- 실제: 세 검색어 모두 "No matches. Enter a custom binding above." `lang`을 입력하면 `LANGUAGE_1`, `LANG1`, `LANG_HANGEUL`, `LANGUAGE_2`, `LANG2`, `LANG_HANJA` … `LANG9`가 설명 없이 나열된다. 마우스를 올려도 `&kp LANG_HANGEUL`만 보인다. 42번 키의 기존 `Right Alt`가 한/영 용도로 쓰일 수 있다는 힌트도 없다.
- 재현 여부: `한영`·`hangul` 2회 확인.
- 제안: "한영/한글/hangul" 검색 별칭 추가, OS별 권장 코드 한 줄 설명, 같은 코드의 별칭(`LANGUAGE_1`/`LANG1`/`LANG_HANGEUL`)은 하나로 묶기.

### B1-02 — 적용한 변경을 되돌릴 방법이 없다
- 심각도: 높음 / 유형: 기능 부족
- 재현: 2번 키(Q) 선택 → `B` → `Apply binding` → 취소 버튼을 찾고 ⌘Z 누르기.
- 기대: 실행 취소 또는 "원래 값으로 되돌리기"가 있다.
- 실제: "Keymap saved."만 뜨고 Keymap·Source 탭에서 undo/revert에 해당하는 버튼을 찾지 못했다. ⌘Z 후에도 `B` 그대로다. 적용 후에는 패널의 "Saved in … · &kp B"가 새 값으로 바뀌어 원래 값이 화면에서 사라진다. 원래 값이 `&mo 1` 같은 것이면 초보는 복구하기 어렵다.
- 재현 여부: 2회(1번·2번 키 변경 후 모두 취소 수단 없음, ⌘Z 무반응).
- 제안: 저장 직후 "되돌리기" 알림, Keymap 탭의 Undo/Redo, 키 패널에 "처음 값" 표시와 복원 버튼.

### B1-03 — 레이어와 `MO 1`의 뜻을 알 수 없다
- 심각도: 높음 / 유형: 사용성·문구
- 재현: 키맵 화면에서 숫자 키를 찾기. 38번 키 클릭.
- 기대: "이 키를 누르고 있는 동안 lower_layer가 켜진다" 같은 설명.
- 실제: 탭 이름은 `default_layer`, `lower_layer`, `raise_layer`뿐이고 "Layers"가 무엇인지 설명이 없다. 키에는 `lower…` / `MO 1`, 패널에는 "Saved in config/corne.keymap · &mo 1"만 보인다. `Behaviors` 목록도 `&trans`, `&mo 1`, `&lt 1 SPACE`, `&mt LSHFT A` 코드만 있다. 다른 레이어의 `▽`도 설명이 없다.
- 재현 여부: 재확인함.
- 제안: 레이어 영역에 한 줄 설명, `MO`/`▽`에 풀어 쓴 툴팁, 레이어 탭 선택 시 "38번 키를 누른 상태" 표시와 해당 키 강조.

### B1-04 — 펌웨어 파일을 받은 뒤 할 일을 알 수 없다
- 심각도: 높음 / 유형: 문구·기능 부족
- 재현: Build 탭 → `Build firmware` → 성공 후 Firmware 영역 확인.
- 기대: USB 연결, 부트로더 진입(리셋 방법), 나타난 드라이브에 `.uf2` 복사, 좌우 반복 순서가 안내된다.
- 실제: "Download the firmware for each half, then flash each file to its matching half."가 전부다. 초보는 "flash"가 무엇인지 모른다. 왼쪽 패널의 "Flashing settings reset erases saved settings and Bluetooth pairings."도 해야 하는 일인지 헷갈린다.
- 재현 여부: 성공한 빌드 1건에서 확인.
- 제안: 다운로드 아래에 보드별 단계 안내(접을 수 있는 목록) 추가.

### B1-05 — 긴 키 이름이 잘려 무슨 키인지 안 보인다
- 심각도: 중간 / 유형: 사용성·접근성
- 재현: 42번 키를 `LANG_HANGEUL`로 지정. 37번 키 확인.
- 기대: `한/영`, `Win`, `RAlt`처럼 짧은 라벨.
- 실제: `LANG...`, `Left ...`, `Right ...`, `lower_...`, `raise_...`로 표시된다. 방금 지정한 한/영 키가 `LANG1`·`LANG2`와 구별되지 않는다. 툴팁은 `&kp …` 코드다.
- 재현 여부: 새로고침 후에도 동일.
- 제안: 키캡용 축약 라벨 사전, 툴팁에 사람이 읽는 이름.

### B1-06 — 용어와 입력란이 초보에게 과하다
- 심각도: 중간 / 유형: 문구·사용성
- 재현: 키 하나를 선택.
- 기대: 검색과 자주 쓰는 키가 먼저 보이고, 선택하면 어떻게 저장되는지 바로 알 수 있다.
- 실제: "ZMK binding", "Apply binding", "Compose a ZMK binding", `SQT`, `EXCL`, `DLLR`, `ASTRK` 같은 코드가 그대로 보인다. 팔레트에서 키를 골라도 키보드 그림은 그대로이고 `Apply binding`을 눌러야 바뀐다. 다만 "Pending change. Apply binding to save it to this keymap." 안내와 버튼 활성화가 있어 따라갈 수는 있었다.
- 재현 여부: 재확인함.
- 제안: 기호 키는 `!`, `$`, `'`로 표시, "Apply binding"을 "이 키에 저장" 수준의 표현으로.

### B1-07 — 이전 키에서 입력한 검색어가 남는다
- 심각도: 낮음 / 유형: 사용성
- 재현: 1번 키에서 `esc` 검색 → 42번 키 선택.
- 기대: 새 키를 고르면 검색어가 비거나, 남아 있음이 눈에 띈다.
- 실제: `esc` 결과 4개만 보인다. `lang`도 38번 키까지 남았다. `Letters`가 선택된 모양인데 글자가 안 보여 잠깐 헷갈렸다.
- 재현 여부: 2회(`esc`, `lang`).
- 제안: 키 변경 시 검색어 초기화, 검색 중에는 분류 버튼의 선택 표시 해제.

### B1-08 — 첫 화면의 열기 방법이 여러 개라 망설여진다
- 심각도: 낮음 / 유형: 문구
- 재현: 첫 접속.
- 기대: "내 키보드 열기"가 분명하다.
- 실제: `Open corne · .`, `GitHub`/`Mounted folder`/`Paste keymap`, `Import project`, `Open local keymap`, `Open demo`가 한 카드에 있다. 주 버튼 색은 GitHub 주소가 필요한 `Import project`에 있다.
- 재현 여부: 1회 관찰.
- 제안: 준비된 폴더가 있으면 그 버튼을 주 버튼으로 강조하고 `· .`을 제거.

## 잘 된 점

- 준비된 Corne 프로젝트가 첫 화면 맨 위에 있어 바로 열 수 있었다.
- 키보드 모양 그대로 보여 주어 Tab 위치를 즉시 찾았다.
- `lower_layer`를 누르면 숫자 배열이 한눈에 보인다.
- 미적용 상태를 "Pending change…"로 알리고, 다른 키를 누르면 "Discard the unapplied binding changes?" 확인창이 떠서 실수를 막아 준다.
- 저장 후 "Keymap saved."가 표시되고 새로고침하면 같은 프로젝트가 바로 열린다.
- 빌드 화면이 좌/우 상태를 따로 보여 주고, 파일 이름에 left/right가 들어 있다.

## 확인하지 못한 것

- 실기기 플래싱과 `LANG_HANGEUL`의 Windows/macOS 실제 동작.
- 빌드 실패 시의 오류 안내.
- `Open demo`, `Paste keymap`, GitHub 가져오기, `Quick assign`, 콤보, `Custom behaviors`, `Properties` 탭.
- 좁은 화면과 키보드만으로의 조작.
- 첫 화면의 빈 iframe(북마크 목록)은 브라우저 확장으로 보여 앱 결함에서 제외했다.
